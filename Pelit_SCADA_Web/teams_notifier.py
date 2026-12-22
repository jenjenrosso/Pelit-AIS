"""
Pelit RES — Tek Çatı Teams Alarm Motoru
Kurallar:
  - Bildirim Saatleri: YALNIZCA 08:00 - 20:00 arası gönderilir (20:00 - 08:00 sessiz).
  - Periyodik Özet: 60 dakikada bir (14 türbin özet kartı).
  - Türbin Arıza Bildirimi (AIS'ten bağımsız): 15 dk (900 s) içinde devreye girmezse gönderilir.
    (Kısa süreli / kendi kendine resetlenen arızalar bildirilmez.)
  - Possible Power Sapma Uyarısı (Arızasız türbinler): > %10 altında sapma >= 3 dk sürerse
    (türbin başına 60 dk cooldown). Rüzgar hızı, anlık üretim, Possible Power içerir.
  - AIS Bildirimi: Auto -> Off veya yeni AIS arıza kodu oluştuğunda / düzeldiğinde.
"""
import datetime
import json
import sqlite3
import ssl
import time
import urllib.request
from typing import Any, Dict, List, Optional

QUIET_START_HOUR = 20  # 20:00
QUIET_END_HOUR = 8     # 08:00
FAULT_DELAY_SEC = 15 * 60        # 15 dk
UNDERPERF_PCT = 10.0             # > %10 sapma
UNDERPERF_MIN_POSS_KW = 300.0    # Anlamlı üretim eşiği (gürültü önleme)
UNDERPERF_SUSTAIN_SEC = 3 * 60   # 3 dk kesintisiz
UNDERPERF_COOLDOWN_SEC = 60 * 60 # Türbin başına 60 dk cooldown
SUMMARY_INTERVAL_SEC = 60 * 60   # 60 dk özet


def is_notification_window(now: Optional[datetime.datetime] = None) -> bool:
    """True only between 08:00 (inclusive) and 20:00 (exclusive)."""
    dt = now or datetime.datetime.now()
    return QUIET_END_HOUR <= dt.hour < QUIET_START_HOUR


class TeamsNotifier:
    def __init__(self, webhook_url: str, db_path: str):
        self.webhook_url = (webhook_url or "").strip()
        self.db_path = db_path
        self.enabled: bool = True

        # State tracking (kept live even during quiet hours!)
        self.fault_since: Dict[str, float] = {}          # code -> epoch when FAULT started
        self.fault_alerted: Dict[str, bool] = {}         # code -> whether 15-min alert was sent
        self.underperf_since: Dict[str, float] = {}      # code -> epoch when >10% drop started
        self.underperf_last_sent: Dict[str, float] = {}  # code -> epoch last alert sent
        self.prev_ais_status: Dict[str, str] = {}        # code -> previous AIS status
        self.last_summary_sent: float = 0.0

        self._init_table()

    def _init_table(self) -> None:
        con = sqlite3.connect(self.db_path)
        con.execute(
            """
            CREATE TABLE IF NOT EXISTS teams_alerts_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                epoch REAL NOT NULL,
                category TEXT NOT NULL,
                turbine TEXT,
                title TEXT NOT NULL,
                message TEXT NOT NULL,
                sent_ok INTEGER NOT NULL,
                suppressed_reason TEXT
            )
            """
        )
        con.commit()
        con.close()

    def _log_db(self, category: str, turbine: str, title: str, message: str, sent_ok: bool, reason: str = "") -> None:
        con = sqlite3.connect(self.db_path)
        con.execute(
            "INSERT INTO teams_alerts_log (ts, epoch, category, turbine, title, message, sent_ok, suppressed_reason) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.datetime.now().strftime("%d.%m.%Y %H:%M:%S"),
                time.time(),
                category,
                turbine,
                title,
                message,
                1 if sent_ok else 0,
                reason,
            ),
        )
        con.commit()
        con.close()

    def get_recent_logs(self, limit: int = 30) -> List[Dict[str, Any]]:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT ts, category, turbine, title, message, sent_ok, suppressed_reason FROM teams_alerts_log ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        con.close()
        return [dict(r) for r in rows]

    def _send_adaptive_body(self, card_body: List[Dict[str, Any]]) -> bool:
        if not self.webhook_url:
            return False
        payload = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "content": {
                        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                        "type": "AdaptiveCard",
                        "version": "1.4",
                        "msteams": {"width": "Full"},
                        "body": card_body,
                    },
                }
            ],
        }
        req = urllib.request.Request(
            self.webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
            return r.status in (200, 202)

    def _banner(self, title: str, subtitle: str, style: str = "accent") -> Dict[str, Any]:
        return {
            "type": "Container",
            "style": style,
            "bleed": True,
            "items": [
                {"type": "TextBlock", "text": title, "weight": "Bolder", "size": "Large", "wrap": True},
                {"type": "TextBlock", "text": subtitle, "size": "Small", "isSubtle": True, "spacing": "None", "wrap": True},
            ],
        }

    def _dispatch_card(self, category: str, turbine: str, title: str, card_body: List[Dict[str, Any]], summary_text: str) -> bool:
        if not self.enabled:
            self._log_db(category, turbine, title, summary_text, False, "Susturulmuş (UI)")
            return False
        if not is_notification_window():
            self._log_db(category, turbine, title, summary_text, False, "Sessiz saatler (20:00-08:00)")
            return False
        if not self.webhook_url:
            self._log_db(category, turbine, title, summary_text, False, "Webhook URL eksik")
            return False
        try:
            ok = self._send_adaptive_body(card_body)
            self._log_db(category, turbine, title, summary_text, ok, "" if ok else "HTTP Hatası")
            return ok
        except Exception as e:
            self._log_db(category, turbine, title, summary_text, False, f"{type(e).__name__}: {e}")
            return False

    def _build_summary_card(self, snap: Dict[str, Any], title: str) -> List[Dict[str, Any]]:
        f = snap["farm"]
        c = f["counts"]

        def kpi(lbl: str, val: str, col: str = "Default") -> Dict[str, Any]:
            return {
                "type": "Column",
                "width": "stretch",
                "items": [
                    {"type": "TextBlock", "text": lbl, "size": "Small", "isSubtle": True, "spacing": "None"},
                    {"type": "TextBlock", "text": val, "size": "Large", "weight": "Bolder", "color": col, "spacing": "None"},
                ],
            }

        body: List[Dict[str, Any]] = [
            self._banner(title, f"Borusan EnBW • Nordex NC2 • PC25 (0,975 kg/m³) • {snap['timestamp']}", "emphasis"),
            {
                "type": "ColumnSet",
                "spacing": "Medium",
                "separator": True,
                "columns": [
                    kpi("ÜRETİM", f"{f['active_mw']:.2f} MW", "Good"),
                    kpi("POSSIBLE", f"{f['possible_mw']:.2f} MW", "Accent"),
                    kpi("KF / PR", f"%{f['capacity_factor_pct']:.1f} / %{f['perf_ratio_pct']:.0f}", "Default"),
                    kpi("RÜZGAR / T", f"{f['mean_wind_ms']:.1f} m/s • {f['mean_temp_c']:.1f}°C", "Default"),
                ],
            },
            {
                "type": "TextBlock",
                "text": f"Üretim: **{c['producing']}** • Kısıtlı: **{c['derated']}** • Arıza: **{c['fault']}**   |   AIS: **{c['ais_heating']}** Isıtıyor • **{c['ais_error']}** Arıza • **{c['ais_off']}** Off",
                "size": "Small",
                "wrap": True,
                "spacing": "Small",
            },
            {
                "type": "ColumnSet",
                "spacing": "Medium",
                "separator": True,
                "columns": [
                    {"type": "Column", "width": "55px", "items": [{"type": "TextBlock", "text": "WTG", "weight": "Bolder", "size": "Small"}]},
                    {"type": "Column", "width": "105px", "items": [{"type": "TextBlock", "text": "Üretim / Poss", "weight": "Bolder", "size": "Small"}]},
                    {"type": "Column", "width": "65px", "items": [{"type": "TextBlock", "text": "Rüzgar", "weight": "Bolder", "size": "Small"}]},
                    {"type": "Column", "width": "stretch", "items": [{"type": "TextBlock", "text": "Durum", "weight": "Bolder", "size": "Small"}]},
                    {"type": "Column", "width": "115px", "items": [{"type": "TextBlock", "text": "AIS", "weight": "Bolder", "size": "Small"}]},
                ],
            },
        ]

        for t in snap["turbines"]:
            ais_st = t["ais"]["status"]
            ais_col = "Attention" if ais_st == "ERROR" else ("Warning" if ais_st == "OFF" else ("Accent" if ais_st == "HEATING" else "Default"))
            ais_icon = "🔴 " if ais_st == "ERROR" else ("⚪ " if ais_st == "OFF" else ("🔵 " if ais_st == "HEATING" else "🟡 "))
            st_col = "Attention" if t["status"] == "FAULT" else ("Warning" if t["status"] == "DERATED" else "Good")
            st_icon = "🔴 " if t["status"] == "FAULT" else ("🟡 " if t["status"] == "DERATED" else ("🟢 " if t["status"] == "PRODUCING" else "⚪ "))
            alm = f" [{t['alarm_primary']}]" if t.get("alarm_primary") else ""
            body.append(
                {
                    "type": "ColumnSet",
                    "spacing": "Small",
                    "columns": [
                        {"type": "Column", "width": "55px", "items": [{"type": "TextBlock", "text": f"**{t['code'].replace('WTG', 'T')}**", "size": "Small"}]},
                        {"type": "Column", "width": "105px", "items": [{"type": "TextBlock", "text": f"{t['active_power_kw']:.0f} / {t['possible_power_kw']:.0f}", "size": "Small"}]},
                        {"type": "Column", "width": "65px", "items": [{"type": "TextBlock", "text": f"{t['wind_ms']:.1f} m/s", "size": "Small"}]},
                        {"type": "Column", "width": "stretch", "items": [{"type": "TextBlock", "text": f"{st_icon}{t['status_label']}{alm}", "size": "Small", "color": st_col, "weight": "Bolder" if t["status"] == "FAULT" else "Default"}]},
                        {"type": "Column", "width": "125px", "items": [{"type": "TextBlock", "text": f"{ais_icon}{t['ais']['label']}", "size": "Small", "color": ais_col, "weight": "Bolder" if ais_st in ("ERROR", "OFF", "HEATING") else "Default"}]},
                    ],
                }
            )
        return body

    def send_manual_summary(self, snap: Dict[str, Any]) -> bool:
        if not self.webhook_url:
            return False
        title = "PELİT RES — Canlı AIS & Üretim Özeti"
        body = self._build_summary_card(snap, title)
        try:
            ok = self._send_adaptive_body(body)
            self._log_db("OZET_MANUEL", "FARM", title, "14 türbin özet kartı", ok, "")
            return ok
        except Exception as e:
            self._log_db("OZET_MANUEL", "FARM", title, "", False, str(e))
            return False

    def process_snapshot(self, snap: Dict[str, Any]) -> None:
        now_ep = time.time()
        ts = snap["timestamp"]
        in_window = is_notification_window()

        fault_msgs: List[str] = []
        ais_msgs: List[str] = []
        underperf_msgs: List[str] = []

        for t in snap["turbines"]:
            if not t.get("online"):
                continue
            code = t["code"]
            st = t["status"]
            wind = t.get("wind_ms") or 0.0
            pwr = t.get("active_power_kw") or 0.0
            poss = t.get("possible_power_kw") or 0.0
            ais = t.get("ais", {})
            ais_st = ais.get("status", "OTHER")

            # --- 1) TÜRBİN ARIZASI (AIS'ten bağımsız, 15 dk gecikmeli) ---
            if st == "FAULT":
                if code not in self.fault_since:
                    self.fault_since[code] = now_ep
                    self.fault_alerted[code] = False
                elif not self.fault_alerted.get(code) and (now_ep - self.fault_since[code]) >= FAULT_DELAY_SEC:
                    if in_window and self.enabled:
                        mins = int((now_ep - self.fault_since[code]) // 60)
                        alm_c = t.get("alarm_primary") or "ARIZA"
                        alm_t = t.get("alarm_primary_text") or t.get("status_label")
                        fault_msgs.append(
                            f"🛑 **{code}** **{mins} dk**'dır arızada — `{alm_c}` ({alm_t}) | Kayıp Poss: **{poss:.0f} kW** | Rüzgar: {wind:.1f} m/s"
                        )
                        self.fault_alerted[code] = True
            else:
                if code in self.fault_since:
                    if self.fault_alerted.get(code) and in_window and self.enabled:
                        mins = int((now_ep - self.fault_since[code]) // 60)
                        fault_msgs.append(
                            f"✅ **{code}** arızadan döndü (toplam {mins} dk) | Güncel: **{pwr:.0f} kW** | Rüzgar: {wind:.1f} m/s"
                        )
                    self.fault_since.pop(code, None)
                    self.fault_alerted.pop(code, None)

            # --- 2) POSSIBLE POWER >%10 SAPMA UYARISI (Arızasız türbinler) ---
            if st != "FAULT" and poss >= UNDERPERF_MIN_POSS_KW and pwr < poss * (1.0 - UNDERPERF_PCT / 100.0):
                if code not in self.underperf_since:
                    self.underperf_since[code] = now_ep
                else:
                    sustained = (now_ep - self.underperf_since[code]) >= UNDERPERF_SUSTAIN_SEC
                    last_s = self.underperf_last_sent.get(code, 0.0)
                    cooled = (now_ep - last_s) >= UNDERPERF_COOLDOWN_SEC
                    if sustained and cooled and in_window and self.enabled:
                        gap_pct = (poss - pwr) / poss * 100.0
                        der_txt = f" | Kısıt: {t['derate_source']}" if t.get("derate_active") else ""
                        underperf_msgs.append(
                            f"⚠️ **{code}** (%{gap_pct:.1f} sapma) — Rüzgar: **{wind:.1f} m/s** | Üretim: **{pwr:.0f} kW** | Possible: **{poss:.0f} kW**{der_txt}"
                        )
                        self.underperf_last_sent[code] = now_ep
            else:
                self.underperf_since.pop(code, None)

            # --- 3) AIS ANLIK DURUM DEĞİŞİKLİĞİ (Auto -> Off / Arıza) ---
            old_ais = self.prev_ais_status.get(code)
            if old_ais and old_ais != ais_st:
                if ais_st in ("OFF", "ERROR"):
                    f_codes = ", ".join(x["code"] for x in ais.get("faults", []))
                    det = f" [{f_codes}]" if f_codes else ""
                    ais_msgs.append(
                        f"🚨 **{code}** AIS `{old_ais}` → **{ais.get('label')}{det}** | T: {t.get('temp_c', '-')} °C | Rüzgar: {wind:.1f} m/s"
                    )
                elif old_ais in ("OFF", "ERROR"):
                    ais_msgs.append(
                        f"✅ **{code}** AIS düzeldi (`{old_ais}` → **{ais.get('label')}**) | T: {t.get('temp_c', '-')} °C"
                    )
            self.prev_ais_status[code] = ais_st

        # Dispatch rich, colored Adaptive Cards cleanly
        if fault_msgs:
            f_body = [self._banner("PELİT RES — Türbin Arıza Bildirimi (≥15 dk)", f"Otomatik İzleme • {ts}", "attention")]
            for m in fault_msgs:
                f_body.append({"type": "TextBlock", "text": m, "wrap": True, "spacing": "Small", "separator": True})
            self._dispatch_card("TURBIN_ARIZA", "MULTI", "PELİT RES — Türbin Arıza Bildirimi (≥15 dk)", f_body, " | ".join(fault_msgs))
        if underperf_msgs:
            u_body = [self._banner("PELİT RES — Possible Power >%10 Sapma", f"Arızasız Türbin Performans Uyarısı • {ts}", "warning")]
            for m in underperf_msgs:
                u_body.append({"type": "TextBlock", "text": m, "wrap": True, "spacing": "Small", "separator": True})
            self._dispatch_card("POSSIBLE_SAPMA", "MULTI", "PELİT RES — Possible Power >%10 Sapma", u_body, " | ".join(underperf_msgs))
        if ais_msgs:
            a_body = [self._banner("PELİT RES — Anlık AIS Durum Uyarısı", f"Buz Önleme Sistemi Geçişi • {ts}", "accent")]
            for m in ais_msgs:
                a_body.append({"type": "TextBlock", "text": m, "wrap": True, "spacing": "Small", "separator": True})
            self._dispatch_card("AIS_DURUM", "MULTI", "PELİT RES — Anlık AIS Durum Uyarısı", a_body, " | ".join(ais_msgs))

        # --- 4) 60 DK PERİYODİK ÖZET (08:00 - 20:00) ---
        if in_window and self.enabled and (now_ep - self.last_summary_sent) >= SUMMARY_INTERVAL_SEC:
            s_title = "PELİT RES — Saatlik AIS & Üretim Özeti"
            if self._dispatch_card("OZET_60DK", "FARM", s_title, self._build_summary_card(snap, s_title), "14 türbin saatlik özet"):
                self.last_summary_sent = now_ep
