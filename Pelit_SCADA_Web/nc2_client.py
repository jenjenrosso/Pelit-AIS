"""
Pelit RES — Nordex Control 23.9.20 Salt Okunur (Read-Only) Paralel SOAP İstemcisi
Hiçbir kontrol/start/stop/yazma komutu içermez.
"""
import datetime
import http.cookiejar
import json
import math
import os
import re
import ssl
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Tuple

TURBINES: List[Tuple[str, str, str]] = [
    ("WTG01", "01WEA94976", "01/94976 N163d"),
    ("WTG02", "02WEA94977", "02/94977 N163d"),
    ("WTG03", "03WEA94978", "03/94978 N163d"),
    ("WTG04", "04WEA94979", "04/94979 N163d"),
    ("WTG05", "05WEA94980", "05/94980 N163d"),
    ("WTG06", "06WEA94981", "06/94981 N163d"),
    ("WTG07", "07WEA94982", "07/94982 N163d"),
    ("WTG08", "08WEA94983", "08/94983 N163d"),
    ("WTG09", "09WEA94984", "09/94984 N163d"),
    ("WTG10", "10WEA94985", "10/94985 N163d"),
    ("WTG11", "11WEA94986", "11/94986 N163d"),
    ("WTG12", "12WEA94987", "12/94987 N163d"),
    ("WTG13", "13WEA94988", "13/94988 N163d"),
    ("WTG14", "14WEA94989", "14/94989 N163d"),
]

NOMINAL_TURBINE_KW = 5900.0
FARM_RATED_KW = NOMINAL_TURBINE_KW * len(TURBINES)  # 82,600 kW = 82.60 MW

REF_AIR_DENSITY = 0.975
PC25_FALLBACK_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pelit_pc25.json")
DB_DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pelit_stream.db")

# Fallback if DB/JSON missing — populated dynamically from SQLite power_curve_pc25
N163_STD_CURVE: List[Tuple[float, float]] = [
    (0.0, 0.0), (2.5, 0.0), (3.0, 19.0), (4.0, 216.0), (5.0, 522.0),
    (6.0, 955.0), (7.0, 1554.0), (8.0, 2347.0), (9.0, 3254.0), (10.0, 4122.0),
    (11.0, 4894.0), (12.0, 5450.0), (13.0, 5770.0), (14.0, 5900.0), (25.0, 5900.0), (26.0, 0.0),
]


def load_pc25_and_assets(db_path: str = DB_DEFAULT_PATH, json_path: str = PC25_FALLBACK_PATH):
    """Load official Pelit PC25 power curve (ref 0.975 kg/m3) and 14 turbine assets from SQLite (or JSON)."""
    curve: List[Tuple[float, float, Optional[float], Optional[float]]] = []
    assets: Dict[str, Dict] = {}
    ref_density = REF_AIR_DENSITY

    if os.path.exists(db_path):
        try:
            import sqlite3
            con = sqlite3.connect(db_path)
            rows = con.execute("SELECT wind_ms, power_kw, cp, ct, ref_density FROM power_curve_pc25 ORDER BY wind_ms ASC").fetchall()
            if rows:
                curve = [(float(r[0]), float(r[1]), r[2], r[3]) for r in rows]
                if rows[0][4]:
                    ref_density = float(rows[0][4])
            arows = con.execute("SELECT name, serial, nominal_kw, lat, lon, altitude_m, hub_height_m, pc_sheet FROM turbine_assets").fetchall()
            for r in arows:
                norm_name = r[0].replace("T", "WTG") if r[0].startswith("T") and not r[0].startswith("WTG") else r[0]
                assets[norm_name] = {
                    "serial": r[1],
                    "nominal_kw": float(r[2] or 5900.0),
                    "lat": r[3],
                    "lon": r[4],
                    "altitude_m": r[5],
                    "hub_height_m": float(r[6] or 108.0),
                    "rotor_diameter_m": 163.0,
                    "pc_sheet": r[7] or "PC25",
                }
            con.close()
        except Exception:
            pass

    if (not curve or not assets) and os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                j = json.load(f)
            if not curve:
                ref_density = float(j.get("ref_air_density", REF_AIR_DENSITY))
                curve = [(float(x["wind_ms"]), float(x["power_kw"]), x.get("cp"), x.get("ct")) for x in j.get("curve", [])]
            if not assets:
                for x in j.get("turbines", []):
                    nm = x["name"]
                    norm_name = nm.replace("T", "WTG") if nm.startswith("T") and not nm.startswith("WTG") else nm
                    assets[norm_name] = {
                        "serial": x.get("serial"),
                        "nominal_kw": float(x.get("nominal_kw", 5900.0)),
                        "lat": x.get("lat"),
                        "lon": x.get("lon"),
                        "altitude_m": x.get("altitude_m"),
                        "hub_height_m": float(x.get("hub_height_m", 108.0)),
                        "rotor_diameter_m": 163.0,
                        "pc_sheet": x.get("pc_sheet", "PC25"),
                    }
        except Exception:
            pass

    if not curve:
        curve = [(v, p, None, None) for v, p in N163_STD_CURVE]
    return curve, ref_density, assets

AIS_FAULT_CODES: Dict[str, str] = {
    "FM1520": "AIS Blade 1 current interruption",
    "FM1521": "AIS Blade 2 current interruption",
    "FM1522": "AIS Blade 3 current interruption",
    "FM1523": "AIS Blade 1 ref current deviation",
    "FM1524": "AIS Blade 2 ref current deviation",
    "FM1525": "AIS Blade 3 ref current deviation",
    "FM5023": "PLC SIS SafeAISystem Failure",
    "FM5142": "AIS SIS Contactor Hub not Open",
    "FM5157": "AIS SIS SF21 System Safe Off",
    "FM5197": "AIS SIS Contactor Hub Fb Invalid + Current",
    "FM5198": "AIS SIS Contactor Hub Fb invalid",
    "FM5199": "AIS SIS Sensor Subsystem invalid",
    "FM5269": "AIS SIS Contactor MCV Failure",
    "FM5270": "AIS SIS Contactor Hub Failure",
    "FM10035": "AIS current meas PN comm error",
    "FM10036": "AIS measuring clamp error",
    "FM10037": "AIS current meas wire break",
    "FM10038": "AIS temp PowerBox wire break",
    "FM10039": "AIS PowerBox Temp H Warn",
    "FM10040": "AIS PowerBox Temp L Warn",
    "FM344": "LVL Insulation Alarm while AIS On",
}

CORE_KKS: List[str] = [
    # Production & Electrical
    "BHA10FE012",  # Active Power (kW)
    "BHA10FE013",  # Reactive Power (kVAr)
    "BHA10FE021",  # Power Factor
    "BHA10CE011",  # Grid Voltage L1-L2 (V)
    # Met & Rotor
    "MDL10FS001",  # Wind Speed (m/s)
    "MDL10FG001",  # Wind Direction (deg)
    "MDL20CG001",  # Nacelle Position (deg)
    "UZT10CT001",  # Ambient Temp Ch1 (C)
    "ANA067",      # Air Pressure (hPa)
    "ANA024",      # Rotor Speed (RPM)
    "ANA060",      # Pitch Angle Blade 1 (deg)
    # Status & Alarms
    "ANA085",      # TSC WTG Operatingstate
    "ANA107",      # TSC WTG Systemstatus
    "FM0",         # WTG System ok
    "_ALFE_FM",    # Primary stopping alarm
    "_ALLE_FM",    # Latest active warning/alarm
    # Derate / Curtailment
    "ANA114",      # TSC GridActPwr MaxSetpoint (active limit kW)
    "ANA350",      # TSC GridActPwr MaxSetpoint w/o lim (nominal kW)
    "ANA355",      # WTG-ProtectiveFunctions Max kW
    "ANA356",      # WTG-OperatingFunctions Max kW
    "ANA359",      # CWE MaxSetpoint (Grid/Farm curtailment kW)
    "ANA381",      # OLM MaxSetpoint (Thermal derate kW)
    "ANA360",      # GridActPwr Limit ID Cause
    "ANA348",      # TSC Powermode
    "ST62",        # TSC Limit Active
    # Drivetrain Thermal & Vibration
    "MKA10CT002",  # Gen Winding Temp 1 (C)
    "MDK10CT001",  # GBX Oil Temp Sump (C)
    "MDD10CT001",  # Main Bearing Temp 1 (C)
    "UMC10CT001",  # Nacelle Temp (C)
    "BHA10FE022",  # Vib Side-Side Ampl (cm/s2)
    "ANA012",      # Vib Fore-Aft Ampl (cm/s2)
    # AIS & Icing
    "ANA457",      # AIS SIS Operation Mode (0:Auto 1:Off 2:On 3:PermOn)
    "ANA581",      # AIS System State (1:Deact 2:Init 3:Operable 4:Error)
    "ANA582",      # AIS Operating State
    "ANA486",      # AIS Heating Power (kW)
    "ANA477",      # AIS Heater Current Blade 1 (A)
    "ANA478",      # AIS Heater Current Blade 2 (A)
    "ANA479",      # AIS Heater Current Blade 3 (A)
    "ANA487",      # AIS Ref Current Blade 1 (A)
    "ANA488",      # AIS Ref Current Blade 2 (A)
    "ANA489",      # AIS Ref Current Blade 3 (A)
    "ANA285",      # Labkotec Ice Sensor Level (%)
    "ANA523",      # AIS Nacelle Ice Detection Timer (s)
    "ANA524",      # AIS WTG Ice Detection Timer (s)
    "ST1131",      # MET WTG Icing possible
]

ALL_KKS: List[str] = CORE_KKS + list(AIS_FAULT_CODES.keys())

MODE_MAP = {0: "Auto", 1: "Off", 2: "On", 3: "PermanentOn"}
SYS_MAP = {1: "Deactivated", 2: "Init", 3: "Operable", 4: "Error"}
OP_MAP = {
    1: "Off",
    2: "Automatic locked",
    3: "Automatic active",
    4: "Manual locked",
    5: "Manual On",
    6: "Manual Permanent On",
}


def load_env(paths: List[str]) -> Dict[str, str]:
    env: Dict[str, str] = {}
    for p in paths:
        if os.path.exists(p):
            with open(p, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    env[k.strip()] = v.strip()
            break
    return env


def load_kks_dictionary(xml_paths: List[str]) -> Dict[str, str]:
    """Load official FM/FE/ST/KKS display names from description.xml."""
    mapping: Dict[str, str] = {}
    for p in xml_paths:
        if os.path.exists(p):
            try:
                tree = ET.parse(p)
                for el in tree.getroot().findall(".//param"):
                    name = el.attrib.get("name", "")
                    disp = el.attrib.get("display", "")
                    if name and disp:
                        mapping[name] = disp
                break
            except Exception:
                pass
    return mapping


def compute_air_density(pressure_hpa: Optional[float], temp_c: Optional[float]) -> float:
    """Compute moist/dry air density rho (kg/m3) from live pressure (hPa) and temperature (C)."""
    p_hpa = pressure_hpa if (pressure_hpa and 600.0 < pressure_hpa < 1100.0) else 778.0
    t_k = (temp_c + 273.15) if (temp_c is not None and -50.0 < temp_c < 60.0) else 278.15
    return (p_hpa * 100.0) / (287.058 * t_k)


def compute_possible_power_kw(
    wind_ms: Optional[float],
    rho: float,
    curve: Optional[List[Tuple[float, float, Optional[float], Optional[float]]]] = None,
    ref_density: float = REF_AIR_DENSITY,
) -> Tuple[float, Optional[float]]:
    """IEC 61400-12-1 air-density-corrected possible power & Cp using official Pelit PC25 (ref 0.975 kg/m3)."""
    if wind_ms is None or wind_ms < 2.8 or wind_ms > 26.0:
        return 0.0, None
    c = curve if curve else [(v, p, None, None) for v, p in N163_STD_CURVE]
    v_eff = wind_ms * ((rho / ref_density) ** (1.0 / 3.0))
    if v_eff < c[0][0]:
        return 0.0, None
    if v_eff > c[-1][0]:
        return 0.0, None
    for i in range(len(c) - 1):
        v0, p0, cp0, _ = c[i]
        v1, p1, cp1, _ = c[i + 1]
        if v0 <= v_eff <= v1:
            if v1 == v0:
                return p0, cp0
            frac = (v_eff - v0) / (v1 - v0)
            p = p0 + (p1 - p0) * frac
            cp = (cp0 + (cp1 - cp0) * frac) if (cp0 is not None and cp1 is not None) else None
            return p, cp
    return 0.0, None


def angular_diff(a: Optional[float], b: Optional[float]) -> Optional[float]:
    """Signed shortest angle difference a - b in [-180, 180]."""
    if a is None or b is None:
        return None
    d = (a - b + 180.0) % 360.0 - 180.0
    return round(d, 1)


class NC2Client:
    def __init__(self, env: Dict[str, str], kks_dict: Dict[str, str]):
        self.env = env
        self.kks_dict = kks_dict
        self.base_host = "https://10.231.77.228"
        self.version = "23.9.20.83ddf14"
        self.ctx = ssl._create_unverified_context()
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=self.ctx),
            urllib.request.HTTPCookieProcessor(self.cj),
        )
        self.session_id: str = ""
        self.farm_summary: Dict[str, str] = {}
        self.pc_curve, self.ref_air_density, self.assets = load_pc25_and_assets()

    def fetch_indexdata(self) -> Dict[str, str]:
        try:
            raw = self.opener.open(f"{self.base_host}/indexdata", timeout=8).read().decode("utf-8", errors="replace")
            m_ver = re.search(r'"longApplicationVersion"\s*:\s*"([^"]+)"', raw)
            if m_ver:
                self.version = m_ver.group(1)
            m_sum = re.search(r'"summary"\s*:\s*(\{[^}]+\})', raw)
            if m_sum:
                self.farm_summary = json.loads(m_sum.group(1))
        except Exception:
            pass
        return self.farm_summary

    def login(self) -> bool:
        self.fetch_indexdata()
        data = urllib.parse.urlencode(
            {
                "connection": "basic",
                "client": "nc2",
                "userName": self.env.get("SCADA_USERNAME", ""),
                "pw": self.env.get("SCADA_PASSWORD", ""),
                "language": "en",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_host}/{self.version}/nc2/services/login",
            data=data,
            method="POST",
        )
        self.opener.open(req, timeout=15).read()
        self.session_id = ""
        for c in self.cj:
            if c.name == "NC2SESSIONID":
                self.session_id = c.value
                break
        return bool(self.session_id)

    def _soap(self, body_xml: str) -> str:
        envelope = (
            "<?xml version='1.0' encoding='utf-8'?>"
            '<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/">'
            f'<SOAP-ENV:Header><ns1:session xmlns:ns1="http://nordex-online.com/xml/nc2/client/16/">{self.session_id}</ns1:session></SOAP-ENV:Header>'
            f"<SOAP-ENV:Body>{body_xml}</SOAP-ENV:Body>"
            "</SOAP-ENV:Envelope>"
        ).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_host}/{self.version}/nc2/services/MessageService",
            data=envelope,
            method="POST",
            headers={"Content-Type": "text/xml; charset=utf-8"},
        )
        with self.opener.open(req, timeout=15) as r:
            return r.read().decode("utf-8", errors="replace")

    def poll_all_turbines(self) -> Dict:
        """
        Poll all 14 Pelit turbines in two fast 7-turbine batches (respects NC2's 10-handle session limit!).
        100% read-only.
        """
        t0 = time.time()
        if not self.session_id:
            self.login()

        kks_xml = "".join(f"<kks>{k}</kks>" for k in ALL_KKS)
        raw_by_code: Dict[str, Dict[str, str]] = {}

        # Batch 7 turbines at a time so we never hit NC2's max-10-handles limit
        for batch in (TURBINES[:7], TURBINES[7:]):
            handles: List[Tuple[str, str, str, str]] = []
            for code, rfc, label in batch:
                sub_xml = (
                    f"<subscribeRealTimeValues><RFCName>{rfc}</RFCName>"
                    "<fetchInterval>1000</fetchInterval><maxMissedFetches>10</maxMissedFetches>"
                    "<options><returnValue>1</returnValue><returnStatus>1</returnStatus></options>"
                    f"<kksList>{kks_xml}</kksList></subscribeRealTimeValues>"
                )
                try:
                    resp = self._soap(sub_xml)
                    if "fault" in resp.lower() and "session" in resp.lower():
                        self.login()
                        resp = self._soap(sub_xml)
                    m = re.search(r"<handle>(\d+)</handle>", resp)
                    if m:
                        handles.append((code, rfc, label, m.group(1)))
                except Exception:
                    try:
                        self.login()
                        resp = self._soap(sub_xml)
                        m = re.search(r"<handle>(\d+)</handle>", resp)
                        if m:
                            handles.append((code, rfc, label, m.group(1)))
                    except Exception:
                        pass

            if handles:
                time.sleep(1.15)
                for code, rfc, label, h in handles:
                    try:
                        r2 = self._soap(f"<getRealTimeValuesByHandle><handle>{h}</handle></getRealTimeValuesByHandle>")
                        km = re.search(r"<kksArray>([^<]+)</kksArray>", r2)
                        if km:
                            pairs = re.findall(r"\{([^,]+),([^}]+)\}", km.group(1))
                            raw_by_code[code] = {k: v for k, (v, _st) in zip(ALL_KKS, pairs)}
                    except Exception:
                        pass
                    finally:
                        try:
                            self._soap(f"<unsubscribeRealTimeValues><handle>{h}</handle></unsubscribeRealTimeValues>")
                        except Exception:
                            pass

        self.fetch_indexdata()
        turbines_out = [self._parse_turbine(code, rfc, label, raw_by_code.get(code)) for code, rfc, label in TURBINES]
        return self._build_farm_snapshot(turbines_out, time.time() - t0)

    def _parse_turbine(self, code: str, rfc: str, label: str, vals: Optional[Dict[str, str]]) -> Dict:
        if not vals:
            return {
                "code": code,
                "rfc": rfc,
                "label": label,
                "online": False,
                "status": "OFFLINE",
                "status_label": "Bağlantı Yok",
                "active_power_kw": 0.0,
                "reactive_power_kvar": 0.0,
                "power_factor": 0.0,
                "possible_power_kw": 0.0,
                "capacity_factor_pct": 0.0,
                "wind_ms": None,
                "wind_dir_deg": None,
                "nacelle_pos_deg": None,
                "yaw_error_deg": None,
                "temp_c": None,
                "air_density": None,
                "rotor_rpm": 0.0,
                "pitch_deg": None,
                "derate_active": False,
                "derate_source": "-",
                "derate_limit_kw": 0.0,
                "derate_nominal_kw": NOMINAL_TURBINE_KW,
                "derate_cwe_kw": 0.0,
                "derate_olm_kw": 0.0,
                "derate_loss_kw": 0.0,
                "thermal": {},
                "ais": {"status": "OFFLINE", "label": "Bilinmiyor", "mode": "-", "system_state": "-", "heat_kw": 0.0, "i1_a": 0.0, "i2_a": 0.0, "i3_a": 0.0, "ref1_a": 60.0, "ref2_a": 60.0, "ref3_a": 60.0, "ice_level_pct": None, "ice_detected": False, "nacelle_timer_s": 0, "wtg_timer_s": 0, "faults": []},
            }

        def fnum(k: str, default: Optional[float] = None) -> Optional[float]:
            v = vals.get(k)
            if v is None:
                return default
            try:
                f = float(v)
                return None if math.isnan(f) else f
            except Exception:
                return default

        pwr = fnum("BHA10FE012", 0.0) or 0.0
        q_kvar = fnum("BHA10FE013", 0.0) or 0.0
        cos_phi = fnum("BHA10FE021", 0.0) or 0.0
        volt_v = fnum("BHA10CE011", 0.0) or 0.0

        wind = fnum("MDL10FS001", 0.0) or 0.0
        wind_dir = fnum("MDL10FG001", None)
        nac_pos = fnum("MDL20CG001", None)
        yaw_err = angular_diff(wind_dir, nac_pos)
        temp_c = fnum("UZT10CT001", None)
        press_hpa = fnum("ANA067", None)
        rho = compute_air_density(press_hpa, temp_c)
        rpm = max(0.0, fnum("ANA024", 0.0) or 0.0)
        pitch = fnum("ANA060", 0.0) or 0.0

        possible_raw, cp_ref = compute_possible_power_kw(wind, rho, self.pc_curve, self.ref_air_density)
        possible_kw = round(possible_raw, 1)
        asset = self.assets.get(code, {})
        nom_kw = asset.get("nominal_kw", NOMINAL_TURBINE_KW)
        cap_factor_pct = round(max(0.0, pwr) / nom_kw * 100.0, 1)
        deviation_pct = round((pwr - possible_kw) / possible_kw * 100.0, 1) if possible_kw >= 100.0 else None

        # Status & Alarms
        fm0 = int(round(fnum("FM0", 1.0) or 0.0))
        op_state = int(round(fnum("ANA085", 0.0) or 0.0))
        sys_stat = int(round(fnum("ANA107", 0.0) or 0.0))
        alfe = (vals.get("_ALFE_FM") or "").strip()
        alle = (vals.get("_ALLE_FM") or "").strip()

        alfe_text = self.kks_dict.get(alfe, alfe) if alfe and alfe != "FM0" else ""
        alle_text = self.kks_dict.get(alle, alle) if alle and alle != "FM0" else ""

        # Derate / Curtailment analysis
        max_sp = fnum("ANA114", NOMINAL_TURBINE_KW) or 0.0
        max_sp_nolim = fnum("ANA350", NOMINAL_TURBINE_KW) or NOMINAL_TURBINE_KW
        cwe_lim = fnum("ANA359", NOMINAL_TURBINE_KW) or NOMINAL_TURBINE_KW
        olm_lim = fnum("ANA381", NOMINAL_TURBINE_KW) or NOMINAL_TURBINE_KW
        prot_lim = fnum("ANA355", NOMINAL_TURBINE_KW) or NOMINAL_TURBINE_KW
        oper_lim = fnum("ANA356", NOMINAL_TURBINE_KW) or NOMINAL_TURBINE_KW
        lim_cause = int(round(fnum("ANA360", 0.0) or 0.0))
        pwr_mode = fnum("ANA348", 0.0) or 0.0
        st62 = int(round(fnum("ST62", 0.0) or 0.0))

        nominal_ref = max_sp_nolim if max_sp_nolim > 100.0 else NOMINAL_TURBINE_KW
        derate_active = False
        derate_source = "Yok"
        derate_limit_kw = nominal_ref
        derate_loss_kw = 0.0

        if fm0 == 1 and max_sp > 10.0 and (max_sp < nominal_ref - 50.0):
            derate_active = True
            derate_limit_kw = round(max_sp, 1)
            # Determine exact derate source
            if abs(cwe_lim - max_sp) <= 35.0 and cwe_lim < nominal_ref - 50.0:
                derate_source = "CWE / Şebeke Kısıtı"
            elif abs(olm_lim - max_sp) <= 35.0 and olm_lim < nominal_ref - 50.0:
                derate_source = "OLM / Termal Kısıt"
            elif abs(prot_lim - max_sp) <= 35.0 and prot_lim < nominal_ref - 50.0:
                derate_source = "Koruma Fonksiyonu"
            elif abs(oper_lim - max_sp) <= 35.0 and oper_lim < nominal_ref - 50.0:
                derate_source = "İşletme / Gürültü Modu"
            else:
                derate_source = f"Aktif Limit (ID:{lim_cause})"
            if possible_kw > max_sp:
                derate_loss_kw = round(max(0.0, possible_kw - max(pwr, 0.0)), 1)

        # Primary Turbine Operational Classification
        if fm0 == 0 or (alfe and alfe != "FM0" and pwr <= 5.0 and rpm < 0.5):
            status = "FAULT"
            status_label = "ARIZA / DURUŞ"
        elif derate_active and pwr > 10.0:
            status = "DERATED"
            status_label = "KISITLI ÜRETİM"
        elif pwr > 10.0:
            status = "PRODUCING"
            status_label = "ÜRETİMDE"
        elif wind < 3.0:
            status = "LOW_WIND"
            status_label = "DÜŞÜK RÜZGAR"
        else:
            status = "STANDBY"
            status_label = "BEKLEMEDE"

        # AIS Analysis
        ais_mode_i = int(round(fnum("ANA457", -1.0) if fnum("ANA457") is not None else -1))
        ais_sys_i = int(round(fnum("ANA581", -1.0) if fnum("ANA581") is not None else -1))
        ais_op_i = int(round(fnum("ANA582", -1.0) if fnum("ANA582") is not None else -1))
        ais_heat_kw = round(max(0.0, fnum("ANA486", 0.0) or 0.0), 2)
        i1 = round(fnum("ANA477", 0.0) or 0.0, 1)
        i2 = round(fnum("ANA478", 0.0) or 0.0, 1)
        i3 = round(fnum("ANA479", 0.0) or 0.0, 1)
        r1 = round(fnum("ANA487", 60.0) or 60.0, 1)
        r2 = round(fnum("ANA488", 60.0) or 60.0, 1)
        r3 = round(fnum("ANA489", 60.0) or 60.0, 1)
        ice_lvl = fnum("ANA285", None)
        nac_t = round(fnum("ANA523", 0.0) or 0.0, 0)
        wtg_t = round(fnum("ANA524", 0.0) or 0.0, 0)
        icing_possible = int(round(fnum("ST1131", 0.0) or 0.0)) == 1

        ais_faults = []
        for fm, desc in AIS_FAULT_CODES.items():
            v = fnum(fm, 0.0)
            if v and v >= 0.5:
                ais_faults.append({"code": fm, "name": desc})

        if ais_sys_i == 4 or ais_faults:
            ais_status = "ERROR"
            ais_label = "ARIZA"
        elif ais_mode_i == 1 or ais_op_i == 1:
            ais_status = "OFF"
            ais_label = "KAPALI (Off)"
        elif ais_heat_kw > 1.0:
            ais_status = "HEATING"
            ais_label = "ISITIYOR"
        elif ais_mode_i == 0 and ais_sys_i == 3:
            ais_status = "AUTO_WAIT"
            ais_label = "Auto Beklemede"
        else:
            ais_status = "OTHER"
            ais_label = f"{MODE_MAP.get(ais_mode_i, ais_mode_i)}"

        ice_detected = (ice_lvl is not None and ice_lvl < 95.0) or nac_t > 0 or wtg_t > 0

        # Performance ratio vs Possible Power (when producing & wind >= 4.5 m/s & not derated)
        perf_ratio = None
        if possible_kw >= 300.0 and status == "PRODUCING":
            perf_ratio = round((pwr / possible_kw) * 100.0, 1)

        return {
            "code": code,
            "rfc": rfc,
            "label": label,
            "online": True,
            "status": status,
            "status_label": status_label,
            "active_power_kw": round(pwr, 1),
            "reactive_power_kvar": round(q_kvar, 1),
            "power_factor": round(cos_phi, 3),
            "voltage_v": round(volt_v, 1),
            "possible_power_kw": possible_kw,
            "deviation_pct": deviation_pct,
            "cp_ref": round(cp_ref, 3) if cp_ref is not None else None,
            "lat": asset.get("lat"),
            "lon": asset.get("lon"),
            "altitude_m": asset.get("altitude_m"),
            "hub_height_m": asset.get("hub_height_m", 108.0),
            "rotor_diameter_m": asset.get("rotor_diameter_m", 163.0),
            "pc_sheet": asset.get("pc_sheet", "PC25"),
            "capacity_factor_pct": cap_factor_pct,
            "perf_ratio_pct": perf_ratio,
            "wind_ms": round(wind, 2),
            "wind_dir_deg": round(wind_dir, 1) if wind_dir is not None else None,
            "nacelle_pos_deg": round(nac_pos, 1) if nac_pos is not None else None,
            "yaw_error_deg": yaw_err,
            "temp_c": round(temp_c, 1) if temp_c is not None else None,
            "pressure_hpa": round(press_hpa, 1) if press_hpa is not None else None,
            "air_density": round(rho, 3),
            "rotor_rpm": round(rpm, 2),
            "pitch_deg": round(pitch, 2),
            "op_state": op_state,
            "sys_status": sys_stat,
            "fm0_ok": fm0 == 1,
            "alarm_primary": alfe if alfe and alfe != "FM0" else None,
            "alarm_primary_text": alfe_text,
            "alarm_warning": alle if alle and alle != "FM0" else None,
            "alarm_warning_text": alle_text,
            "derate_active": derate_active,
            "derate_source": derate_source,
            "derate_limit_kw": derate_limit_kw,
            "derate_nominal_kw": round(nominal_ref, 1),
            "derate_cwe_kw": round(cwe_lim, 1),
            "derate_olm_kw": round(olm_lim, 1),
            "derate_loss_kw": derate_loss_kw,
            "derate_limit_id": lim_cause,
            "power_mode": pwr_mode,
            "st62_limit_active": st62 == 1,
            "thermal": {
                "gen_winding_c": round(fnum("MKA10CT002", 0.0) or 0.0, 1),
                "gbx_oil_c": round(fnum("MDK10CT001", 0.0) or 0.0, 1),
                "main_bearing_c": round(fnum("MDD10CT001", 0.0) or 0.0, 1),
                "nacelle_c": round(fnum("UMC10CT001", 0.0) or 0.0, 1),
                "vib_ss": round(fnum("BHA10FE022", 0.0) or 0.0, 2),
                "vib_fa": round(fnum("ANA012", 0.0) or 0.0, 2),
            },
            "ais": {
                "status": ais_status,
                "label": ais_label,
                "mode": MODE_MAP.get(ais_mode_i, str(ais_mode_i)),
                "system_state": SYS_MAP.get(ais_sys_i, str(ais_sys_i)),
                "op_state": OP_MAP.get(ais_op_i, str(ais_op_i)),
                "heat_kw": ais_heat_kw,
                "i1_a": i1,
                "i2_a": i2,
                "i3_a": i3,
                "ref1_a": r1,
                "ref2_a": r2,
                "ref3_a": r3,
                "ice_level_pct": round(ice_lvl, 1) if ice_lvl is not None else None,
                "ice_detected": ice_detected,
                "icing_possible": icing_possible,
                "nacelle_timer_s": int(nac_t),
                "wtg_timer_s": int(wtg_t),
                "faults": ais_faults,
            },
        }

    def _build_farm_snapshot(self, turbines: List[Dict], poll_sec: float) -> Dict:
        now = datetime.datetime.now()
        online_t = [t for t in turbines if t.get("online")]
        total_active_kw = sum(max(0.0, t["active_power_kw"]) for t in online_t)
        total_reactive_kvar = sum(t.get("reactive_power_kvar", 0.0) for t in online_t)
        total_possible_kw = sum(t["possible_power_kw"] for t in online_t)
        total_derate_loss_kw = sum(t["derate_loss_kw"] for t in online_t)
        total_fault_loss_kw = sum(t["possible_power_kw"] for t in online_t if t["status"] == "FAULT")
        total_ais_heat_kw = sum(t["ais"].get("heat_kw", 0.0) for t in online_t)

        winds = [t["wind_ms"] for t in online_t if t.get("wind_ms") is not None]
        temps = [t["temp_c"] for t in online_t if t.get("temp_c") is not None]
        rhos = [t["air_density"] for t in online_t if t.get("air_density") is not None]

        counts = {
            "total": len(turbines),
            "online": len(online_t),
            "producing": sum(1 for t in online_t if t["status"] == "PRODUCING"),
            "derated": sum(1 for t in online_t if t["status"] == "DERATED"),
            "fault": sum(1 for t in online_t if t["status"] == "FAULT"),
            "low_wind": sum(1 for t in online_t if t["status"] in ("LOW_WIND", "STANDBY")),
            "ais_heating": sum(1 for t in online_t if t["ais"]["status"] == "HEATING"),
            "ais_auto": sum(1 for t in online_t if t["ais"]["status"] == "AUTO_WAIT"),
            "ais_off": sum(1 for t in online_t if t["ais"]["status"] == "OFF"),
            "ais_error": sum(1 for t in online_t if t["ais"]["status"] == "ERROR"),
            "ice_detected": sum(1 for t in online_t if t["ais"].get("ice_detected")),
        }

        # Aggregate active alarms list
        alarms = []
        for t in online_t:
            if t.get("alarm_primary"):
                alarms.append(
                    {
                        "turbine": t["code"],
                        "severity": "CRITICAL",
                        "category": "WTG",
                        "code": t["alarm_primary"],
                        "message": t["alarm_primary_text"],
                    }
                )
            for af in t["ais"].get("faults", []):
                alarms.append(
                    {
                        "turbine": t["code"],
                        "severity": "CRITICAL",
                        "category": "AIS",
                        "code": af["code"],
                        "message": af["name"],
                    }
                )
            if t["ais"]["status"] == "OFF":
                alarms.append(
                    {
                        "turbine": t["code"],
                        "severity": "WARNING",
                        "category": "AIS",
                        "code": "ANA457=OFF",
                        "message": "AIS Kapalı (Off) modunda bırakılmış",
                    }
                )
            if t.get("alarm_warning") and t["alarm_warning"] != t.get("alarm_primary"):
                alarms.append(
                    {
                        "turbine": t["code"],
                        "severity": "WARNING",
                        "category": "WTG",
                        "code": t["alarm_warning"],
                        "message": t["alarm_warning_text"],
                    }
                )

        return {
            "timestamp": now.strftime("%d.%m.%Y %H:%M:%S"),
            "iso_ts": now.isoformat(timespec="seconds"),
            "poll_duration_s": round(poll_sec, 2),
            "farm": {
                "name": "Pelit RES",
                "oem": f"Nordex Control {self.version}",
                "rated_mw": round(FARM_RATED_KW / 1000.0, 2),
                "active_mw": round(total_active_kw / 1000.0, 2),
                "active_kw": round(total_active_kw, 1),
                "reactive_mvar": round(total_reactive_kvar / 1000.0, 2),
                "possible_mw": round(total_possible_kw / 1000.0, 2),
                "possible_kw": round(total_possible_kw, 1),
                "capacity_factor_pct": round(total_active_kw / FARM_RATED_KW * 100.0, 1),
                "perf_ratio_pct": round((total_active_kw / total_possible_kw * 100.0), 1) if total_possible_kw > 100 else 0.0,
                "derate_loss_mw": round(total_derate_loss_kw / 1000.0, 2),
                "fault_loss_mw": round(total_fault_loss_kw / 1000.0, 2),
                "ais_heat_kw": round(total_ais_heat_kw, 1),
                "mean_wind_ms": round(sum(winds) / len(winds), 2) if winds else 0.0,
                "mean_temp_c": round(sum(temps) / len(temps), 1) if temps else 0.0,
                "mean_air_density": round(sum(rhos) / len(rhos), 3) if rhos else 0.975,
                "summary_total_mwh": self.farm_summary.get("totalProduction", "-"),
                "summary_avail": self.farm_summary.get("availability", "-"),
                "counts": counts,
            },
            "turbines": turbines,
            "alarms": alarms,
            "ref_air_density": self.ref_air_density,
            "pc_sheet": "PC25",
            "reference_curve": [[v, p] for v, p, _, _ in self.pc_curve],
        }
