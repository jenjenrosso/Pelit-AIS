"""
Pelit RES — 14 Türbin Anlık AIS Bekçisi & Microsoft Teams Bildirim Servisi (Salt Okunur)
Hiçbir ek Python paketi gerektirmez (yalnızca Python 3 standart kütüphanesi).

Kullanım:
  python ais_anlik_bekci.py            -> Tek tarama: Auto->Off / Arıza geçişinde anlık Teams uyarısı
  python ais_anlik_bekci.py --ozet     -> 14 türbinin tam özet kartını Teams'e gönderir
  python ais_anlik_bekci.py --daemon   -> Sunucu sürekli çalışma modu (2 dk'da bir bekçi + 60 dk'da bir özet)
"""
import datetime
import http.cookiejar
import json
import os
import re
import ssl
import sys
import time
import urllib.parse
import urllib.request

TURBINES = [
    ("WTG01", "01WEA94976"),
    ("WTG02", "02WEA94977"),
    ("WTG03", "03WEA94978"),
    ("WTG04", "04WEA94979"),
    ("WTG05", "05WEA94980"),
    ("WTG06", "06WEA94981"),
    ("WTG07", "07WEA94982"),
    ("WTG08", "08WEA94983"),
    ("WTG09", "09WEA94984"),
    ("WTG10", "10WEA94985"),
    ("WTG11", "11WEA94986"),
    ("WTG12", "12WEA94987"),
    ("WTG13", "13WEA94988"),
    ("WTG14", "14WEA94989"),
]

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

AIS_FAULT_CODES = {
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

BASE_KKS = ["ANA457", "ANA581", "ANA582", "ANA486", "UZT10CT001", "MDL10FS001", "ANA285", "ANA523", "ANA524"]


def load_env(path):
    env = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def nc2_login(env):
    ctx = ssl._create_unverified_context()
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        urllib.request.HTTPCookieProcessor(cj),
    )
    data = urllib.parse.urlencode(
        {
            "connection": "basic",
            "client": "nc2",
            "userName": env["SCADA_USERNAME"],
            "pw": env["SCADA_PASSWORD"],
            "language": "en",
        }
    ).encode("utf-8")
    op.open(
        urllib.request.Request(
            "https://10.231.77.228/23.9.20.83ddf14/nc2/services/login",
            data=data,
            method="POST",
        ),
        timeout=15,
    )
    session_id = ""
    for c in cj:
        if c.name == "NC2SESSIONID":
            session_id = c.value
            break
    return op, session_id


def soap_call(op, session_id, body_xml):
    envelope = (
        "<?xml version='1.0' encoding='utf-8'?>"
        '<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/">'
        f'<SOAP-ENV:Header><ns1:session xmlns:ns1="http://nordex-online.com/xml/nc2/client/16/">{session_id}</ns1:session></SOAP-ENV:Header>'
        f"<SOAP-ENV:Body>{body_xml}</SOAP-ENV:Body>"
        "</SOAP-ENV:Envelope>"
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://10.231.77.228/23.9.20.83ddf14/nc2/services/MessageService",
        data=envelope,
        method="POST",
        headers={"Content-Type": "text/xml; charset=utf-8"},
    )
    with op.open(req, timeout=15) as r:
        return r.read().decode("utf-8", errors="replace")


def read_turbine_ais(op, session_id, rfc_name):
    fault_keys = list(AIS_FAULT_CODES.keys())
    kks_list = BASE_KKS + fault_keys
    kks_xml = "".join(f"<kks>{k}</kks>" for k in kks_list)
    sub_body = (
        f"<subscribeRealTimeValues><RFCName>{rfc_name}</RFCName>"
        "<fetchInterval>1000</fetchInterval><maxMissedFetches>5</maxMissedFetches>"
        "<options><returnValue>1</returnValue><returnStatus>1</returnStatus></options>"
        f"<kksList>{kks_xml}</kksList></subscribeRealTimeValues>"
    )
    resp1 = soap_call(op, session_id, sub_body)
    m = re.search(r"<handle>(\d+)</handle>", resp1)
    if not m:
        return None
    handle = m.group(1)
    time.sleep(1.1)

    resp2 = soap_call(op, session_id, f"<getRealTimeValuesByHandle><handle>{handle}</handle></getRealTimeValuesByHandle>")
    try:
        soap_call(op, session_id, f"<unsubscribeRealTimeValues><handle>{handle}</handle></unsubscribeRealTimeValues>")
    except Exception:
        pass

    vals = {}
    km = re.search(r"<kksArray>([^<]+)</kksArray>", resp2)
    if km:
        pairs = re.findall(r"\{([^,]+),([^}]+)\}", km.group(1))
        for k, (v, _st) in zip(kks_list, pairs):
            vals[k] = v
    return vals


def classify(vals):
    def fnum(k, default=None):
        try:
            return float(vals.get(k))
        except Exception:
            return default

    mode_i = int(round(fnum("ANA457", -1)))
    sys_i = int(round(fnum("ANA581", -1)))
    op_i = int(round(fnum("ANA582", -1)))
    heat = fnum("ANA486", 0.0) or 0.0
    temp = fnum("UZT10CT001", None)
    wind = fnum("MDL10FS001", None)
    ice = fnum("ANA285", None)
    nac_t = fnum("ANA523", 0.0) or 0.0
    wtg_t = fnum("ANA524", 0.0) or 0.0

    # Collect active AIS fault codes
    active_faults = []
    for fm, desc in AIS_FAULT_CODES.items():
        v = fnum(fm, 0.0)
        if v and v >= 0.5:
            active_faults.append(f"{fm} ({desc})")

    if sys_i == 4 or active_faults:
        status = "ERROR"
        fault_txt = ", ".join(active_faults) if active_faults else "AIS System State=Error"
        badge = f"🔴 ARIZA [{fault_txt}]"
    elif mode_i == 1 or op_i == 1:
        status = "OFF"
        badge = "⚪ KAPALI (Off)"
    elif heat > 1.0:
        status = "HEATING"
        badge = f"🟢 ISITIYOR ({heat:.1f} kW)"
    elif mode_i == 0 and sys_i == 3:
        status = "AUTO_WAIT"
        badge = f"🟡 Auto Beklemede"
    else:
        status = "OTHER"
        badge = f"ℹ️ {MODE_MAP.get(mode_i, mode_i)}/{SYS_MAP.get(sys_i, sys_i)}"

    ice_detected = (ice is not None and ice < 95.0) or nac_t > 0 or wtg_t > 0
    if ice is None:
        ice_str = "-"
    elif ice_detected:
        ice_str = f"❄️ BUZ VAR (%{ice:.1f})"
    else:
        ice_str = f"Yok (%{ice:.1f})"

    return {
        "status": status,
        "badge": badge,
        "faults": active_faults,
        "heat_kw": heat,
        "temp_c": temp,
        "wind_ms": wind,
        "ice_pct": ice,
        "ice_str": ice_str,
    }


def send_teams(webhook_url, title, body_lines):
    if not webhook_url:
        return False
    card_body = [
        {"type": "TextBlock", "text": title, "weight": "Bolder", "size": "Medium", "wrap": True},
    ]
    for line in body_lines:
        card_body.append({"type": "TextBlock", "text": line, "wrap": True, "spacing": "Small"})

    payload = {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "type": "AdaptiveCard",
                    "version": "1.4",
                    "body": card_body,
                },
            }
        ],
    }
    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={"Content-Type": "application/json"},
    )
    ctx = ssl._create_unverified_context()
    with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
        return r.status in (200, 202)


def run_once(env, state_file, force_summary=False):
    webhook = env.get("TEAMS_WEBHOOK_URL", "").strip()
    prev = {}
    if os.path.exists(state_file):
        try:
            prev = json.load(open(state_file, "r", encoding="utf-8"))
        except Exception:
            prev = {}

    op, sid = nc2_login(env)
    now_str = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
    print(f"\n=== Pelit RES 14 Türbin Canlı AIS Durumu ({now_str}) ===")

    curr = {}
    alerts = []
    summary_lines = []

    for code, rfc in TURBINES:
        vals = read_turbine_ais(op, sid, rfc)
        if not vals:
            print(f"  {code}: Veri alınamadı")
            summary_lines.append(f"**{code}:** ⚠️ Veri alınamadı")
            continue

        info = classify(vals)
        curr[code] = info
        t_str = f"{info['temp_c']:.1f}°C" if info["temp_c"] is not None else "-"
        w_str = f"{info['wind_ms']:.1f} m/s" if info["wind_ms"] is not None else "-"
        row_txt = f"**{code}:** {info['badge']} | Buz: {info['ice_str']} | T: {t_str} | Rüzgar: {w_str}"
        print(" ", row_txt.replace("**", ""))
        summary_lines.append(row_txt)

        old_status = prev.get(code, {}).get("status")
        if old_status and old_status != info["status"]:
            if info["status"] in ("OFF", "ERROR"):
                alerts.append(f"🚨 **{code}** `{old_status}` → {info['badge']} | Buz: {info['ice_str']} | T: {t_str} | Rüzgar: {w_str}")
            elif old_status in ("OFF", "ERROR"):
                alerts.append(f"✅ **{code}** düzeldi (`{old_status}` → {info['badge']}) | T: {t_str} | Rüzgar: {w_str}")

    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(curr, f, ensure_ascii=False, indent=2)

    if webhook:
        if alerts:
            ok = send_teams(webhook, f"🚨 Pelit RES — Anlık AIS Durum Uyarısı ({now_str})", alerts)
            print(f"Teams anlık uyarı gönderildi: {ok}")
        if force_summary:
            ok = send_teams(webhook, f"📊 Pelit RES — 14 Türbin AIS Özeti ({now_str})", summary_lines)
            print(f"Teams 14 türbin özeti gönderildi: {ok}")
    else:
        print("[TEST MODU] TEAMS_WEBHOOK_URL tanımlı değil.")


def main():
    app_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(app_dir)
    env_path = os.path.join(parent_dir, ".env")
    if not os.path.exists(env_path):
        env_path = os.path.join(app_dir, ".env")
    env = load_env(env_path)
    state_file = os.path.join(app_dir, "son_durum.json")

    if "--daemon" in sys.argv:
        check_interval_sec = 120    # 2 dakikada bir anlık Off/Arıza kontrolü
        summary_interval_sec = 3600 # 60 dakikada bir 14 türbin tam özeti
        last_summary = 0.0
        print("Pelit RES AIS Bekçisi (DAEMON MODU) başlatıldı — 2 dk kontrol / 60 dk özet.")
        while True:
            try:
                now_ts = time.time()
                do_sum = (now_ts - last_summary) >= summary_interval_sec
                run_once(env, state_file, force_summary=do_sum)
                if do_sum:
                    last_summary = now_ts
            except Exception as e:
                print(f"[HATA] {datetime.datetime.now()}: {type(e).__name__}: {e}")
            time.sleep(check_interval_sec)
    else:
        run_once(env, state_file, force_summary=("--ozet" in sys.argv))


if __name__ == "__main__":
    main()
