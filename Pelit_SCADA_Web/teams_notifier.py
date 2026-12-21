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

    def _send_card(self, title: str, lines: List[str]) -> bool:
        if not self.webhook_url:
            return False
        card_body = [{"type": "TextBlock", "text": title, "weight": "Bolder", "size": "Medium", "wrap": True}]
        for ln in lines:
            card_body.append({"type": "TextBlock", "text": ln, "wrap": True, "spacing": "Small"})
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
            self.webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        ctx = ssl._create_unverified_context()
        with urllib.request.urlopen(req, context=ctx, timeout=20) as r:
            return r.status in (200, 202)

    def _dispatch(self, category: str, turbine: str, title: str, lines: List[str]) -> bool:
        msg = " | ".join(lines)
        if not self.enabled:
            self._log_db(category, turbine, title, msg, False, "Susturulmuş (UI)")
            return False
        if not is_notification_window():
            self._log_db(category, turbine, title, msg, False, "Sessiz saatler (20:00-08:00)")
            return False
        if not self.webhook_url:
            self._log_db(category, turbine, title, msg, False, "Webhook URL eksik")
            return False
        try:
            ok = self._send_card(title, lines)
            self._log_db(category, turbine, title, msg, ok, "" if ok else "HTTP Hatası")
            return ok
        except Exception as e:
            self._log_db(category, turbine, title, msg, False, f"{type(e).__name__}: {e}")
            return False

    def send_manual_summary(self, snap: Dict[str, Any]) -> bool:
        """Manually triggered summary from UI (ignores quiet hours if explicitly requested)."""
        if not self.webhook_url:
            return False
        lines = self._build_summary_lines(snap)
        title = f"📊 Pelit RES — 14 Türbin Canlı Özet ({snap['timestamp']})"
        try:
            ok = self._send_card(title, lines)
            self._log_db("OZET_MANUEL", "FARM", title, " | ".join(lines[:3]) + " ...", ok, "")
            return ok
        except Exception as e:
            self._log_db("OZET_MANUEL", "FARM", title, "", False, str(e))
            return False

    def _build_summary_lines(self, snap: Dict[str, Any]) -> List[str]:
        f = snap["farm"]
        c = f["counts"]
        lines = [
            f"**Üretim:** {f['active_mw']:.2f} MW | **Possible (PC25):** {f['possible_mw']:.2f} MW | **KF:** %{f['capacity_factor_pct']:.1f} | **PR:** %{f['perf_ratio_pct']:.1f}",
            f"**Ort. Rüzgar:** {f['mean_wind_ms']:.2f} m/s | **Ort. T:** {f['mean_temp_c']:.1f} °C | **ρ:** {f['mean_air_density']:.3f} kg/m³",
            f"**Durum:** {c['producing']} Üretim • {c['derated']} Kısıtlı • {c['fault']} Arıza • AIS: {c['ais_heating']} Isıtıyor / {c['ais_error']} Arıza / {c['ais_off']} Off",
        ]
        for t in snap["turbines"]:
            ais_s = t["ais"]["label"]
            alm = f" [{t['alarm_primary']}]" if t.get("alarm_primary") else ""
            lines.append(
                f"• **{t['code']}**: {t['active_power_kw']:.0f}/{t['possible_power_kw']:.0f} kW | {t['wind_ms']:.1f} m/s | {t['status_label']}{alm} | AIS: {ais_s}"
            )
        return lines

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

        # Dispatch batched cards cleanly
        if fault_msgs:
            self._dispatch("TURBIN_ARIZA", "MULTI", f"🛑 Pelit RES — Türbin Arıza Bildirimi (≥15 dk) • {ts}", fault_msgs)
        if underperf_msgs:
            self._dispatch("POSSIBLE_SAPMA", "MULTI", f"⚠️ Pelit RES — Possible Power >%10 Sapma • {ts}", underperf_msgs)
        if ais_msgs:
            self._dispatch("AIS_DURUM", "MULTI", f"❄️ Pelit RES — Anlık AIS Durum Uyarısı • {ts}", ais_msgs)

        # --- 4) 60 DK PERİYODİK ÖZET (08:00 - 20:00) ---
        if in_window and self.enabled and (now_ep - self.last_summary_sent) >= SUMMARY_INTERVAL_SEC:
            if self._dispatch("OZET_60DK", "FARM", f"📊 Pelit RES — Saatlik AIS & Üretim Özeti ({ts})", self._build_summary_lines(snap)):
                self.last_summary_sent = now_ep
