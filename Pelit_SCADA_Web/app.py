"""
Pelit RES — Borusan EnBW Enerji Canlı Web SCADA (FastAPI + SQLite Stream + WebSocket)
%100 Salt Okunur (Read-Only) — Hiçbir türbin/AIS kontrol komutu göndermez.
"""
import asyncio
import csv
import io
import json
import os
import sqlite3
import time
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from nc2_client import NC2Client, load_env, load_kks_dictionary
from teams_notifier import TeamsNotifier, is_notification_window

APP_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(APP_DIR)
STATIC_DIR = os.path.join(APP_DIR, "static")
DB_PATH = os.path.join(APP_DIR, "pelit_stream.db")
POLL_INTERVAL_SEC = int(os.environ.get("SCADA_POLL_SEC", "15"))

ENV = load_env([os.path.join(APP_DIR, ".env"), os.path.join(PARENT_DIR, ".env")])
KKS_DICT = load_kks_dictionary(
    [
        os.path.join(APP_DIR, "description.xml"),
        os.path.join(PARENT_DIR, "scada_tam_analiz", "resmi_xml", "description.xml"),
    ]
)

client = NC2Client(ENV, KKS_DICT)
notifier = TeamsNotifier(ENV.get("TEAMS_WEBHOOK_URL", ""), DB_PATH)
latest_snapshot: Optional[Dict[str, Any]] = None
last_error: Optional[str] = None
ws_clients: Set[WebSocket] = set()
poll_lock = asyncio.Lock()


def init_db() -> None:
    con = sqlite3.connect(DB_PATH)
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS farm_stream (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ts TEXT NOT NULL,
            epoch REAL NOT NULL,
            active_mw REAL,
            possible_mw REAL,
            derate_loss_mw REAL,
            fault_loss_mw REAL,
            ais_heat_kw REAL,
            mean_wind_ms REAL,
            mean_temp_c REAL,
            capacity_factor_pct REAL,
            producing_cnt INTEGER,
            derated_cnt INTEGER,
            fault_cnt INTEGER,
            ais_error_cnt INTEGER,
            ais_off_cnt INTEGER
        )
        """
    )
    con.execute("CREATE INDEX IF NOT EXISTS idx_farm_epoch ON farm_stream(epoch)")
    con.commit()
    con.close()


def save_stream_point(snap: Dict[str, Any]) -> None:
    f = snap["farm"]
    c = f["counts"]
    con = sqlite3.connect(DB_PATH)
    con.execute(
        """
        INSERT INTO farm_stream (
            ts, epoch, active_mw, possible_mw, derate_loss_mw, fault_loss_mw,
            ais_heat_kw, mean_wind_ms, mean_temp_c, capacity_factor_pct,
            producing_cnt, derated_cnt, fault_cnt, ais_error_cnt, ais_off_cnt
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            snap["timestamp"],
            time.time(),
            f["active_mw"],
            f["possible_mw"],
            f["derate_loss_mw"],
            f["fault_loss_mw"],
            f["ais_heat_kw"],
            f["mean_wind_ms"],
            f["mean_temp_c"],
            f["capacity_factor_pct"],
            c["producing"],
            c["derated"],
            c["fault"],
            c["ais_error"],
            c["ais_off"],
        ),
    )
    # Retain last 7 days of stream points (~40k rows max)
    cutoff = time.time() - (7 * 86400)
    con.execute("DELETE FROM farm_stream WHERE epoch < ?", (cutoff,))
    con.commit()
    con.close()


async def broadcast_snapshot(snap: Dict[str, Any]) -> None:
    if not ws_clients:
        return
    payload = json.dumps({"type": "snapshot", "data": snap}, ensure_ascii=False)
    dead: List[WebSocket] = []
    for ws in list(ws_clients):
        try:
            await ws.send_text(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        ws_clients.discard(ws)


async def do_poll() -> Optional[Dict[str, Any]]:
    global latest_snapshot, last_error
    async with poll_lock:
        try:
            snap = await asyncio.to_thread(client.poll_all_turbines)
            latest_snapshot = snap
            last_error = None
            await asyncio.to_thread(save_stream_point, snap)
            await asyncio.to_thread(notifier.process_snapshot, snap)
            await broadcast_snapshot(snap)
            return snap
        except Exception as e:
            last_error = f"{type(e).__name__}: {e}"
            return latest_snapshot


async def poller_loop() -> None:
    while True:
        await do_poll()
        await asyncio.sleep(POLL_INTERVAL_SEC)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    task = asyncio.create_task(poller_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Pelit RES — Borusan EnBW Canlı SCADA", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/snapshot")
async def api_snapshot():
    if latest_snapshot is None:
        await do_poll()
    if latest_snapshot is None:
        return JSONResponse({"ok": False, "error": last_error or "Henüz veri yok"}, status_code=503)
    return {"ok": True, "poll_interval_sec": POLL_INTERVAL_SEC, "error": last_error, "data": latest_snapshot}


@app.post("/api/refresh")
async def api_refresh():
    snap = await do_poll()
    return {"ok": snap is not None, "error": last_error, "data": snap}


@app.get("/api/history")
async def api_history(minutes: int = 180):
    minutes = max(5, min(minutes, 10080))
    cutoff = time.time() - minutes * 60
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        """
        SELECT ts, epoch, active_mw, possible_mw, derate_loss_mw, fault_loss_mw,
               ais_heat_kw, mean_wind_ms, mean_temp_c, capacity_factor_pct
        FROM farm_stream
        WHERE epoch >= ?
        ORDER BY epoch ASC
        """,
        (cutoff,),
    ).fetchall()
    con.close()
    return {"ok": True, "points": [dict(r) for r in rows]}


@app.get("/api/turbine/{code}")
async def api_turbine(code: str):
    if not latest_snapshot:
        return JSONResponse({"ok": False, "error": "Veri hazır değil"}, status_code=503)
    for t in latest_snapshot["turbines"]:
        if t["code"].upper() == code.upper():
            return {"ok": True, "timestamp": latest_snapshot["timestamp"], "turbine": t}
    return JSONResponse({"ok": False, "error": "Türbin bulunamadı"}, status_code=404)


@app.get("/api/export/snapshot.csv")
async def api_export_csv():
    if not latest_snapshot:
        return JSONResponse({"ok": False, "error": "Veri hazır değil"}, status_code=503)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(
        [
            "Timestamp",
            "Turbine",
            "Status",
            "ActivePower_kW",
            "PossiblePower_kW",
            "CapacityFactor_%",
            "WindSpeed_ms",
            "Temp_C",
            "AirDensity_kgm3",
            "Rotor_RPM",
            "Pitch_deg",
            "YawError_deg",
            "DerateActive",
            "DerateSource",
            "DerateLimit_kW",
            "DerateLoss_kW",
            "AIS_Status",
            "AIS_Mode",
            "AIS_Heat_kW",
            "AIS_I1_A",
            "AIS_I2_A",
            "AIS_I3_A",
            "IceLevel_%",
            "PrimaryAlarm",
            "PrimaryAlarmText",
            "AIS_Faults",
        ]
    )
    ts = latest_snapshot["timestamp"]
    for t in latest_snapshot["turbines"]:
        ais = t.get("ais", {})
        af = "; ".join(f"{x['code']}: {x['name']}" for x in ais.get("faults", []))
        w.writerow(
            [
                ts,
                t["code"],
                t["status_label"],
                t.get("active_power_kw"),
                t.get("possible_power_kw"),
                t.get("capacity_factor_pct"),
                t.get("wind_ms"),
                t.get("temp_c"),
                t.get("air_density"),
                t.get("rotor_rpm"),
                t.get("pitch_deg"),
                t.get("yaw_error_deg"),
                t.get("derate_active"),
                t.get("derate_source"),
                t.get("derate_limit_kw"),
                t.get("derate_loss_kw"),
                ais.get("label"),
                ais.get("mode"),
                ais.get("heat_kw"),
                ais.get("i1_a"),
                ais.get("i2_a"),
                ais.get("i3_a"),
                ais.get("ice_level_pct"),
                t.get("alarm_primary") or "",
                t.get("alarm_primary_text") or "",
                af,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter(["\ufeff" + buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=pelit_scada_snapshot.csv"},
    )


@app.get("/api/teams/status")
async def api_teams_status():
    return {
        "ok": True,
        "enabled": notifier.enabled,
        "webhook_configured": bool(notifier.webhook_url),
        "in_window_08_20": is_notification_window(),
        "pending_fault_timers": {k: int(time.time() - v) for k, v in notifier.fault_since.items()},
        "logs": notifier.get_recent_logs(25),
    }


@app.post("/api/teams/toggle")
async def api_teams_toggle():
    notifier.enabled = not notifier.enabled
    return {"ok": True, "enabled": notifier.enabled}


@app.post("/api/teams/send_summary")
async def api_teams_send_summary():
    if not latest_snapshot:
        return JSONResponse({"ok": False, "error": "Veri henüz hazır değil"}, status_code=503)
    ok = await asyncio.to_thread(notifier.send_manual_summary, latest_snapshot)
    return {"ok": ok}


@app.websocket("/ws/live")
async def ws_live(websocket: WebSocket):
    await websocket.accept()
    ws_clients.add(websocket)
    try:
        if latest_snapshot:
            await websocket.send_text(json.dumps({"type": "snapshot", "data": latest_snapshot}, ensure_ascii=False))
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text('{"type":"pong"}')
    except WebSocketDisconnect:
        ws_clients.discard(websocket)
    except Exception:
        ws_clients.discard(websocket)
