(() => {
  let latestSnap = null;
  let historyPoints = [];
  let overviewFilter = "ALL";
  let aisFilter = "ALL";
  let historyMinutes = 60;
  let paused = false;
  let activeDrawerCode = null;
  let ws = null;

  const $ = (id) => document.getElementById(id);

  function fmt(v, dec = 1) {
    if (v === null || v === undefined || Number.isNaN(Number(v))) return "-";
    return Number(v).toLocaleString("tr-TR", { minimumFractionDigits: dec, maximumFractionDigits: dec });
  }

  function esc(s) {
    return String(s ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
  }

  function setLiveState(mode, text) {
    const el = $("liveBadge");
    el.className = "live-pill" + (mode === "live" ? "" : " " + mode);
    $("liveStateText").textContent = text;
  }

  // --- WEBSOCKET + FALLBACK ---
  function connectWS() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${proto}//${location.host}/ws/live`);
    ws.onopen = () => setLiveState("live", "CANLI AKIŞ");
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === "snapshot" && !paused) {
          applySnapshot(msg.data);
          fetchHistory();
        }
      } catch (_) {}
    };
    ws.onclose = () => {
      setLiveState("stale", "YENİDEN BAĞLANIYOR");
      setTimeout(connectWS, 3000);
    };
    ws.onerror = () => setLiveState("error", "BAĞLANTI HATASI");
  }

  async function fetchSnapshot() {
    try {
      const r = await fetch("/api/snapshot");
      const j = await r.json();
      if (j.ok && j.data) {
        applySnapshot(j.data);
        if (!paused) setLiveState("live", "CANLI AKIŞ");
      } else {
        setLiveState("error", "SCADA ERİŞİM HATASI");
      }
    } catch (_) {
      setLiveState("error", "SUNUCU ÇEVRİMDIŞI");
    }
  }

  async function fetchHistory() {
    try {
      const r = await fetch(`/api/history?minutes=${historyMinutes}`);
      const j = await r.json();
      if (j.ok) {
        historyPoints = j.points || [];
        drawTrendChart();
      }
    } catch (_) {}
  }

  function applySnapshot(snap) {
    latestSnap = snap;
    const f = snap.farm;
    const c = f.counts;

    $("oemVersion").textContent = `${f.oem} • 14 × N163/5.90 MW (${fmt(f.rated_mw, 2)} MW) • PC25 (0,975 kg/m³) • Salt Okunur`;
    $("lastUpdated").textContent = snap.timestamp;
    $("pollDuration").textContent = `${fmt(snap.poll_duration_s, 1)} s`;

    // KPIs
    $("kpiActiveMw").textContent = fmt(f.active_mw, 2);
    $("kpiProdShare").textContent = `${fmt(f.capacity_factor_pct, 1)} %`;
    $("kpiReactive").textContent = fmt(f.reactive_mvar, 2);

    $("kpiPossibleMw").textContent = fmt(f.possible_mw, 2);
    $("kpiPerfRatio").textContent = `PR ${fmt(f.perf_ratio_pct, 1)} %`;
    $("kpiWind").textContent = fmt(f.mean_wind_ms, 2);
    $("kpiRho").textContent = fmt(f.mean_air_density, 3);

    $("kpiCf").textContent = fmt(f.capacity_factor_pct, 1);
    $("kpiAvail").textContent = `Eriş.: ${f.summary_avail}`;
    $("kpiTotalMwh").textContent = f.summary_total_mwh;
    $("kpiTemp").textContent = fmt(f.mean_temp_c, 1);

    const totalLoss = (f.derate_loss_mw || 0) + (f.fault_loss_mw || 0);
    $("kpiLossMw").textContent = fmt(totalLoss, 2);
    $("kpiDerateMw").textContent = fmt(f.derate_loss_mw, 2);
    $("kpiFaultMw").textContent = fmt(f.fault_loss_mw, 2);
    $("kpiDerateCnt").textContent = `${c.derated} Kısıtlı`;

    $("kpiOnline").textContent = `${c.online}/${c.total} Online`;
    $("cntProd").textContent = c.producing;
    $("cntDerate").textContent = c.derated;
    $("cntFault").textContent = c.fault;
    $("cntIdle").textContent = c.low_wind;

    $("kpiAisHeat").textContent = fmt(f.ais_heat_kw, 0);
    $("kpiIceCnt").textContent = `${c.ice_detected} Buz`;
    $("cntAisHeat").textContent = c.ais_heating;
    $("cntAisErr").textContent = c.ais_error;
    $("cntAisOff").textContent = c.ais_off;

    // Tab badges
    const aisIssues = c.ais_error + c.ais_off;
    $("tabBadgeAis").textContent = aisIssues;
    $("tabBadgeAis").style.display = aisIssues > 0 ? "inline-flex" : "none";
    if ($("tabBadgeDerate")) { $("tabBadgeDerate").textContent = c.derated; $("tabBadgeDerate").style.display = c.derated > 0 ? "inline-flex" : "none"; }
    if ($("tabBadgeAlarms")) { $("tabBadgeAlarms").textContent = snap.alarms.length; $("tabBadgeAlarms").style.display = snap.alarms.length > 0 ? "inline-flex" : "none"; }

    renderTurbineGrid();
    renderAisTable();
    renderDerateTable();
    renderHealthAndAlarms();
    drawPowerCurve();
    renderSiteMap();
    if (activeDrawerCode) openDrawer(activeDrawerCode);
  }

  function rotorSvg(rpm, status) {
    const color =
      status === "PRODUCING" ? "#22c55e" :
      status === "DERATED" ? "#f59e0b" :
      status === "FAULT" ? "#ef4444" : "#64748b";
    const spin = rpm > 0.3;
    const dur = spin ? Math.max(1.2, 60 / Math.max(rpm, 2)).toFixed(2) : 0;
    return `
      <svg class="rotor-svg" viewBox="0 0 40 40" aria-hidden="true">
        <line x1="20" y1="18" x2="20" y2="38" stroke="#475569" stroke-width="2.6" stroke-linecap="round"/>
        <line x1="14" y1="38" x2="26" y2="38" stroke="#475569" stroke-width="2" stroke-linecap="round"/>
        <g class="rotor-blades ${spin ? "spinning" : ""}" style="--spin-dur:${dur}s">
          <path d="M20 18 L18.5 4 L20 2.5 L21.5 4 Z" fill="${color}"/>
          <path d="M20 18 L32.5 23.5 L33.2 25.4 L31.2 25.8 Z" fill="${color}"/>
          <path d="M20 18 L8.8 25.8 L6.8 25.4 L7.5 23.5 Z" fill="${color}"/>
          <circle cx="20" cy="18" r="2.6" fill="#f8fafc"/>
        </g>
      </svg>`;
  }

  function renderTurbineGrid() {
    if (!latestSnap) return;
    const list = latestSnap.turbines.filter((t) => {
      if (overviewFilter === "ALL") return true;
      if (overviewFilter === "AIS_ISSUE") return t.ais.status === "ERROR" || t.ais.status === "OFF";
      return t.status === overviewFilter;
    });

    $("turbineGrid").innerHTML = list
      .map((t) => {
        const pct = Math.min(100, Math.max(0, (t.active_power_kw / 5900) * 100));
        const fillCol =
          t.status === "PRODUCING" ? "#22c55e" :
          t.status === "DERATED" ? "#f59e0b" :
          t.status === "FAULT" ? "#ef4444" : "#64748b";
        const rightTag = t.alarm_primary
          ? `<span class="alm-tag" title="${esc(t.alarm_primary_text)}">${esc(t.alarm_primary)}</span>`
          : t.derate_active
          ? `<span class="derate-tag">Lim ${Math.round(t.derate_limit_kw)} kW</span>`
          : `<span class="muted mono">${fmt(t.rotor_rpm, 1)} rpm</span>`;

        return `
          <button type="button" class="t-card st-${t.status}" data-code="${t.code}">
            <div class="t-head">
              <span class="t-name">${t.code}</span>
              <span class="t-badge b-${t.status}">${esc(t.status_label)}</span>
            </div>
            <div class="t-mid">
              ${rotorSvg(t.rotor_rpm || 0, t.status)}
              <div class="t-power-box">
                <div class="t-kw mono">${fmt(t.active_power_kw, 0)} <small>kW</small></div>
                <div class="t-poss mono">Poss: ${fmt(t.possible_power_kw, 0)} kW</div>
              </div>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct.toFixed(1)}%;background:${fillCol}"></div></div>
            <div class="t-metrics mono">
              <div><span>Rüzgar</span><strong>${fmt(t.wind_ms, 1)}</strong></div>
              <div><span>Sıc.</span><strong>${fmt(t.temp_c, 1)}°</strong></div>
              <div><span>Pitch</span><strong>${fmt(t.pitch_deg, 1)}°</strong></div>
            </div>
            <div class="t-foot">
              <span class="ais-tag ais-${t.ais.status}">AIS: ${esc(t.ais.label)}</span>
              ${rightTag}
            </div>
          </button>`;
      })
      .join("");

    $("turbineGrid").querySelectorAll(".t-card").forEach((el) => {
      el.addEventListener("click", () => openDrawer(el.dataset.code));
    });
  }

  function renderAisTable() {
    if (!latestSnap) return;
    const rows = latestSnap.turbines.filter((t) => {
      if (aisFilter === "ALL") return true;
      if (aisFilter === "ICE") return t.ais.ice_detected;
      return t.ais.status === aisFilter;
    });

    $("aisTableBody").innerHTML = rows
      .map((t) => {
        const a = t.ais;
        const bar = (val, ref) => {
          const p = Math.min(100, (val / Math.max(ref, 1)) * 100);
          return `<div class="curr-item mono"><span>${fmt(val, 1)}A</span><div class="bar-track"><div class="bar-fill" style="width:${p.toFixed(0)}%;background:#38bdf8"></div></div></div>`;
        };
        const faultStr = a.faults.length
          ? a.faults.map((x) => `<span class="kpi-pill pill-red">${esc(x.code)}: ${esc(x.name)}</span>`).join(" ")
          : `<span class="muted">Yok</span>`;
        const iceCell = a.ice_detected
          ? `<span class="kpi-pill pill-cyan">BUZ (%${fmt(a.ice_level_pct, 1)})</span>`
          : `<span class="mono muted">%${fmt(a.ice_level_pct, 1)}</span>`;

        return `
          <tr class="clickable-row" data-code="${t.code}">
            <td><strong>${t.code}</strong></td>
            <td><span class="ais-tag ais-${a.status}">${esc(a.label)}</span></td>
            <td class="mono">${esc(a.mode)} / ${esc(a.system_state)}</td>
            <td class="num"><strong>${fmt(a.heat_kw, 1)}</strong></td>
            <td><div class="curr-bars">${bar(a.i1_a, a.ref1_a)}${bar(a.i2_a, a.ref2_a)}${bar(a.i3_a, a.ref3_a)}</div></td>
            <td class="num">${iceCell}</td>
            <td class="num">${a.nacelle_timer_s} / ${a.wtg_timer_s}</td>
            <td class="num">${fmt(t.temp_c, 1)} °C / ${fmt(t.wind_ms, 1)} m/s</td>
            <td>${faultStr}</td>
          </tr>`;
      })
      .join("");

    $("aisTableBody").querySelectorAll("tr").forEach((tr) => {
      tr.addEventListener("click", () => openDrawer(tr.dataset.code));
    });
  }

  function renderDerateTable() {
    if (!latestSnap) return;
    $("derateTableBody").innerHTML = latestSnap.turbines
      .map((t) => {
        const pill = t.derate_active
          ? `<span class="kpi-pill pill-amber">${esc(t.derate_source)}</span>`
          : `<span class="muted">Kısıt Yok</span>`;
        const lossStyle = t.derate_loss_kw > 50 ? 'style="color:#fcd34d;font-weight:700"' : "";
        return `
          <tr class="clickable-row" data-code="${t.code}">
            <td><strong>${t.code}</strong></td>
            <td><span class="t-badge b-${t.status}">${esc(t.status_label)}</span></td>
            <td>${pill}</td>
            <td class="num">${fmt(t.derate_nominal_kw, 0)}</td>
            <td class="num"><strong>${fmt(t.derate_limit_kw, 0)}</strong></td>
            <td class="num">${fmt(t.derate_cwe_kw, 0)}</td>
            <td class="num">${fmt(t.derate_olm_kw, 0)}</td>
            <td class="num">${fmt(t.active_power_kw, 0)}</td>
            <td class="num">${fmt(t.possible_power_kw, 0)}</td>
            <td class="num" ${lossStyle}>${fmt(t.derate_loss_kw, 0)} kW</td>
          </tr>`;
      })
      .join("");

    $("derateTableBody").querySelectorAll("tr").forEach((tr) => {
      tr.addEventListener("click", () => openDrawer(tr.dataset.code));
    });
  }

  function renderHealthAndAlarms() {
    if (!latestSnap) return;
    $("alarmTableBody").innerHTML = latestSnap.alarms.length
      ? latestSnap.alarms
          .map((a) => {
            const pCls = a.severity === "CRITICAL" ? "pill-red" : "pill-amber";
            return `
              <tr class="clickable-row" data-code="${a.turbine}">
                <td><strong>${a.turbine}</strong></td>
                <td><span class="kpi-pill ${pCls}">${a.severity === "CRITICAL" ? "KRİTİK" : "UYARI"}</span></td>
                <td><span class="kpi-pill pill-neutral">${esc(a.category)}</span></td>
                <td class="mono"><strong>${esc(a.code)}</strong></td>
                <td>${esc(a.message)}</td>
              </tr>`;
          })
          .join("")
      : `<tr><td colspan="5" class="muted" style="text-align:center;padding:18px">Aktif alarm veya uyarı yok.</td></tr>`;

    $("alarmTableBody").querySelectorAll("tr[data-code]").forEach((tr) => {
      tr.addEventListener("click", () => openDrawer(tr.dataset.code));
    });

    $("healthTableBody").innerHTML = latestSnap.turbines
      .map((t) => {
        const th = t.thermal || {};
        const yawBad = t.yaw_error_deg !== null && Math.abs(t.yaw_error_deg) > 10 && t.status !== "FAULT";
        const genHot = th.gen_winding_c > 85;
        const gbxHot = th.gbx_oil_c > 68;
        return `
          <tr class="clickable-row" data-code="${t.code}">
            <td><strong>${t.code}</strong></td>
            <td class="num" ${genHot ? 'style="color:#fca5a5;font-weight:700"' : ""}>${fmt(th.gen_winding_c, 1)}</td>
            <td class="num" ${gbxHot ? 'style="color:#fcd34d;font-weight:700"' : ""}>${fmt(th.gbx_oil_c, 1)}</td>
            <td class="num">${fmt(th.main_bearing_c, 1)}</td>
            <td class="num">${fmt(th.nacelle_c, 1)}</td>
            <td class="num">${fmt(th.vib_ss, 2)} / ${fmt(th.vib_fa, 2)}</td>
            <td class="num" ${yawBad ? 'style="color:#fcd34d;font-weight:700"' : ""}>${t.yaw_error_deg !== null ? fmt(t.yaw_error_deg, 1) + "°" : "-"}</td>
          </tr>`;
      })
      .join("");

    $("healthTableBody").querySelectorAll("tr[data-code]").forEach((tr) => {
      tr.addEventListener("click", () => openDrawer(tr.dataset.code));
    });
  }

  // --- CANVAS 1: ROLLING POWER STREAM ---
  function drawTrendChart() {
    const canvas = $("trendCanvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const W = canvas.width, H = canvas.height;
    ctx.clearRect(0, 0, W, H);
    const pad = { l: 52, r: 24, t: 18, b: 28 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;

    // Grid
    ctx.strokeStyle = "rgba(148,163,184,0.14)";
    ctx.fillStyle = "#94a3b8";
    ctx.font = "11px Consolas, monospace";
    const maxY = Math.max(20, ...historyPoints.map((p) => Math.max(p.active_mw || 0, p.possible_mw || 0, 10))) * 1.15;

    for (let i = 0; i <= 4; i++) {
      const y = pad.t + (ph * i) / 4;
      const val = maxY * (1 - i / 4);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText(val.toFixed(1) + " MW", 4, y + 4);
    }

    if (historyPoints.length < 2) {
      ctx.fillStyle = "#94a3b8";
      ctx.font = "13px Segoe UI, sans-serif";
      ctx.fillText("Canlı stream verisi biriktiriliyor (2. taramadan itibaren grafik çizilir)...", pad.l + 20, pad.t + ph / 2);
      return;
    }

    const xOf = (i) => pad.l + (pw * i) / (historyPoints.length - 1);
    const yOf = (v) => pad.t + ph * (1 - Math.max(0, v || 0) / maxY);

    // Possible Power (blue dashed)
    ctx.save();
    ctx.strokeStyle = "#60a5fa"; ctx.lineWidth = 2; ctx.setLineDash([6, 4]);
    ctx.beginPath();
    historyPoints.forEach((p, i) => (i === 0 ? ctx.moveTo(xOf(i), yOf(p.possible_mw)) : ctx.lineTo(xOf(i), yOf(p.possible_mw))));
    ctx.stroke();
    ctx.restore();

    // Active Power (emerald filled area)
    ctx.beginPath();
    historyPoints.forEach((p, i) => (i === 0 ? ctx.moveTo(xOf(i), yOf(p.active_mw)) : ctx.lineTo(xOf(i), yOf(p.active_mw))));
    ctx.lineTo(xOf(historyPoints.length - 1), pad.t + ph);
    ctx.lineTo(xOf(0), pad.t + ph);
    ctx.closePath();
    const grad = ctx.createLinearGradient(0, pad.t, 0, pad.t + ph);
    grad.addColorStop(0, "rgba(34,197,94,0.34)");
    grad.addColorStop(1, "rgba(34,197,94,0.02)");
    ctx.fillStyle = grad;
    ctx.fill();

    ctx.strokeStyle = "#22c55e"; ctx.lineWidth = 2.4;
    ctx.beginPath();
    historyPoints.forEach((p, i) => (i === 0 ? ctx.moveTo(xOf(i), yOf(p.active_mw)) : ctx.lineTo(xOf(i), yOf(p.active_mw))));
    ctx.stroke();

    // Time labels
    ctx.fillStyle = "#94a3b8";
    ctx.font = "11px Consolas, monospace";
    const idxs = [0, Math.floor(historyPoints.length / 2), historyPoints.length - 1];
    idxs.forEach((i) => {
      const label = (historyPoints[i].ts || "").slice(11, 16);
      ctx.fillText(label, Math.min(W - 44, Math.max(pad.l, xOf(i) - 16)), H - 8);
    });
  }

  // --- CANVAS 2: LIVE POWER CURVE ---
  function drawPowerCurve() {
    const canvas = $("curveCanvas");
    if (!canvas || !latestSnap) return;
    const ctx = canvas.getContext("2d");
    const W = canvas.width, H = canvas.height;
    ctx.clearRect(0, 0, W, H);
    const pad = { l: 64, r: 28, t: 20, b: 38 };
    const pw = W - pad.l - pad.r, ph = H - pad.t - pad.b;

    const maxW = 18, maxP = 6500;
    const xOf = (w) => pad.l + (Math.min(maxW, Math.max(0, w)) / maxW) * pw;
    const yOf = (p) => pad.t + (1 - Math.min(maxP, Math.max(0, p)) / maxP) * ph;

    // Grid
    ctx.strokeStyle = "rgba(148,163,184,0.14)";
    ctx.fillStyle = "#94a3b8";
    ctx.font = "11px Consolas, monospace";
    for (let p = 0; p <= 6000; p += 1000) {
      const y = yOf(p);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(W - pad.r, y); ctx.stroke();
      ctx.fillText(p + " kW", 6, y + 4);
    }
    for (let w = 0; w <= maxW; w += 2) {
      const x = xOf(w);
      ctx.beginPath(); ctx.moveTo(x, pad.t); ctx.lineTo(x, pad.t + ph); ctx.stroke();
      ctx.fillText(w + " m/s", x - 14, H - 12);
    }

    // Reference curve adjusted from PC25 official ref_air_density (0.975 kg/m3)
    const rho = latestSnap.farm.mean_air_density || 0.975;
    const refRho = latestSnap.ref_air_density || 0.975;
    const factor = Math.pow(refRho / rho, 1 / 3);
    const curve = latestSnap.reference_curve || [];
    ctx.save();
    ctx.strokeStyle = "#60a5fa"; ctx.lineWidth = 2.5; ctx.setLineDash([7, 4]);
    ctx.beginPath();
    let started = false;
    curve.forEach(([v, p]) => {
      const vx = v * factor;
      if (v <= 24.5 && vx <= maxW) {
        if (!started) { ctx.moveTo(xOf(vx), yOf(p)); started = true; }
        else { ctx.lineTo(xOf(vx), yOf(p)); }
      }
    });
    ctx.stroke();
    ctx.restore();

    // Plot all 14 turbines
    latestSnap.turbines.forEach((t) => {
      const x = xOf(t.wind_ms || 0);
      const y = yOf(t.active_power_kw || 0);
      const col =
        t.ais.status === "HEATING" ? "#38bdf8" :
        t.status === "FAULT" ? "#ef4444" :
        t.status === "DERATED" ? "#f59e0b" : "#22c55e";
      ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2);
      ctx.fillStyle = col; ctx.fill();
      ctx.strokeStyle = "#0b1220"; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = "#f8fafc"; ctx.font = "bold 11px Segoe UI, sans-serif";
      ctx.fillText(t.code.replace("WTG", "T"), x + 9, y + 4);
    });
  }

  // --- TURBINE DETAIL DRAWER ---
  function openDrawer(code) {
    if (!latestSnap) return;
    const t = latestSnap.turbines.find((x) => x.code === code);
    if (!t) return;
    activeDrawerCode = code;
    $("drawerTitle").textContent = `${t.code} — ${t.status_label}`;
    $("drawerSub").textContent = `${t.label} (${t.rfc}) • Güncelleme: ${latestSnap.timestamp}`;

    const a = t.ais;
    const th = t.thermal || {};
    const faultsHtml = a.faults.length
      ? a.faults.map((f) => `<div class="kpi-pill pill-red" style="margin:3px 0">${esc(f.code)}: ${esc(f.name)}</div>`).join("")
      : `<span class="muted">Aktif AIS arızası yok</span>`;

    $("drawerBody").innerHTML = `
      <div class="d-section">
        <h4>Üretim, Rüzgar &amp; Aerodinamik</h4>
        <div class="d-grid">
          <div class="d-kv"><span>Aktif Güç</span><strong>${fmt(t.active_power_kw, 1)} kW</strong></div>
          <div class="d-kv"><span>Possible Power</span><strong>${fmt(t.possible_power_kw, 1)} kW</strong></div>
          <div class="d-kv"><span>Kapasite Faktörü</span><strong>${fmt(t.capacity_factor_pct, 1)} %</strong></div>
          <div class="d-kv"><span>Reaktif / Cosφ</span><strong>${fmt(t.reactive_power_kvar, 0)} / ${fmt(t.power_factor, 2)}</strong></div>
          <div class="d-kv"><span>Rüzgar Hızı</span><strong>${fmt(t.wind_ms, 2)} m/s</strong></div>
          <div class="d-kv"><span>Hava Yoğunluğu</span><strong>${fmt(t.air_density, 3)} kg/m³</strong></div>
          <div class="d-kv"><span>Rotor Devri</span><strong>${fmt(t.rotor_rpm, 2)} rpm</strong></div>
          <div class="d-kv"><span>Pitch Açısı</span><strong>${fmt(t.pitch_deg, 2)}°</strong></div>
          <div class="d-kv"><span>Rüzgar / Nasel Yön</span><strong>${fmt(t.wind_dir_deg, 0)}° / ${fmt(t.nacelle_pos_deg, 0)}°</strong></div>
          <div class="d-kv"><span>Yaw Sapması</span><strong>${t.yaw_error_deg !== null ? fmt(t.yaw_error_deg, 1) + "°" : "-"}</strong></div>
          <div class="d-kv"><span>Hub / Rotor / PC</span><strong>${fmt(t.hub_height_m || 108, 0)}m / ${fmt(t.rotor_diameter_m || 163, 0)}m / PC25</strong></div>
          <div class="d-kv"><span>Rakım / Teorik Cp</span><strong>${t.altitude_m ? fmt(t.altitude_m, 0) + " m" : "-"} / ${t.cp_ref ? fmt(t.cp_ref, 3) : "-"}</strong></div>
          <div class="d-kv"><span>Possible Sapma</span><strong>${t.deviation_pct !== null && t.deviation_pct !== undefined ? fmt(t.deviation_pct, 1) + " %" : "-"}</strong></div>
          <div class="d-kv"><span>Koordinat</span><strong>${t.lat ? fmt(t.lat, 4) + ", " + fmt(t.lon, 4) : "-"}</strong></div>
        </div>
      </div>

      <div class="d-section">
        <h4>Derate &amp; Güç Kısıtları</h4>
        <div class="d-grid">
          <div class="d-kv"><span>Kısıt Kaynağı</span><strong>${esc(t.derate_source)}</strong></div>
          <div class="d-kv"><span>Aktif Limit (ANA114)</span><strong>${fmt(t.derate_limit_kw, 0)} kW</strong></div>
          <div class="d-kv"><span>CWE Limit (ANA359)</span><strong>${fmt(t.derate_cwe_kw, 0)} kW</strong></div>
          <div class="d-kv"><span>OLM Limit (ANA381)</span><strong>${fmt(t.derate_olm_kw, 0)} kW</strong></div>
          <div class="d-kv"><span>Nominal (ANA350)</span><strong>${fmt(t.derate_nominal_kw, 0)} kW</strong></div>
          <div class="d-kv"><span>Kısıt Kaybı</span><strong>${fmt(t.derate_loss_kw, 0)} kW</strong></div>
        </div>
      </div>

      <div class="d-section">
        <h4>AIS Buz Önleme Sistemi</h4>
        <div class="d-grid">
          <div class="d-kv"><span>Durum / Mod</span><strong>${esc(a.label)} (${esc(a.mode)})</strong></div>
          <div class="d-kv"><span>Sistem Durumu</span><strong>${esc(a.system_state)}</strong></div>
          <div class="d-kv"><span>Isıtma Gücü</span><strong>${fmt(a.heat_kw, 1)} kW</strong></div>
          <div class="d-kv"><span>Labkotec Buz</span><strong>%${fmt(a.ice_level_pct, 1)}</strong></div>
          <div class="d-kv"><span>Kanat 1 Akım/Ref</span><strong>${fmt(a.i1_a, 1)} / ${fmt(a.ref1_a, 1)} A</strong></div>
          <div class="d-kv"><span>Kanat 2 Akım/Ref</span><strong>${fmt(a.i2_a, 1)} / ${fmt(a.ref2_a, 1)} A</strong></div>
          <div class="d-kv"><span>Kanat 3 Akım/Ref</span><strong>${fmt(a.i3_a, 1)} / ${fmt(a.ref3_a, 1)} A</strong></div>
          <div class="d-kv"><span>Buz Sayaç (Nac/WTG)</span><strong>${a.nacelle_timer_s}s / ${a.wtg_timer_s}s</strong></div>
        </div>
        <div style="margin-top:8px">${faultsHtml}</div>
      </div>

      <div class="d-section">
        <h4>Aktarma Organı &amp; Alarmlar</h4>
        <div class="d-grid">
          <div class="d-kv"><span>Jeneratör Sargı</span><strong>${fmt(th.gen_winding_c, 1)} °C</strong></div>
          <div class="d-kv"><span>Dişli Kutusu Yağ</span><strong>${fmt(th.gbx_oil_c, 1)} °C</strong></div>
          <div class="d-kv"><span>Ana Rulman</span><strong>${fmt(th.main_bearing_c, 1)} °C</strong></div>
          <div class="d-kv"><span>Nasel / Dış Hava</span><strong>${fmt(th.nacelle_c, 1)} / ${fmt(t.temp_c, 1)} °C</strong></div>
          <div class="d-kv"><span>Titreşim (SS/FA)</span><strong>${fmt(th.vib_ss, 2)} / ${fmt(th.vib_fa, 2)}</strong></div>
          <div class="d-kv"><span>Ana Alarm</span><strong>${esc(t.alarm_primary || "Yok")}</strong></div>
        </div>
        ${t.alarm_primary_text ? `<div class="kpi-pill pill-red" style="margin-top:8px">${esc(t.alarm_primary)}: ${esc(t.alarm_primary_text)}</div>` : ""}
        ${t.alarm_warning_text ? `<div class="kpi-pill pill-amber" style="margin-top:6px">${esc(t.alarm_warning)}: ${esc(t.alarm_warning_text)}</div>` : ""}
      </div>
    `;

    $("drawerBackdrop").classList.add("open");
    $("turbineDrawer").classList.add("open");
  }

  function closeDrawer() {
    activeDrawerCode = null;
    $("drawerBackdrop").classList.remove("open");
    $("turbineDrawer").classList.remove("open");
  }

  // --- OFFLINE GPS SITE MAP (SVG) ---
  function renderSiteMap() {
    const svg = $("siteMapSvg");
    if (!svg || !latestSnap) return;
    const pts = latestSnap.turbines.filter((t) => t.lat && t.lon);
    if (!pts.length) {
      svg.innerHTML = `<text x="550" y="270" text-anchor="middle" fill="#94a3b8" font-size="14">Koordinat verisi bulunamadı.</text>`;
      return;
    }
    const lats = pts.map((t) => t.lat);
    const lons = pts.map((t) => t.lon);
    const minLat = Math.min(...lats), maxLat = Math.max(...lats);
    const minLon = Math.min(...lons), maxLon = Math.max(...lons);
    const spanLat = Math.max(0.005, maxLat - minLat);
    const spanLon = Math.max(0.005, maxLon - minLon);
    const padX = 110, padY = 75, W = 1100, H = 540;

    const projX = (lon) => padX + ((lon - minLon) / spanLon) * (W - 2 * padX);
    const projY = (lat) => H - padY - ((lat - minLat) / spanLat) * (H - 2 * padY);

    let grid = "";
    for (let x = 100; x < W; x += 150) grid += `<line x1="${x}" y1="0" x2="${x}" y2="${H}" stroke="rgba(148,163,184,0.07)"/>`;
    for (let y = 90; y < H; y += 120) grid += `<line x1="0" y1="${y}" x2="${W}" y2="${y}" stroke="rgba(148,163,184,0.07)"/>`;

    // Compass rose
    const compass = `
      <g transform="translate(1035, 55)">
        <circle r="24" fill="rgba(18,28,47,0.9)" stroke="#354c75"/>
        <polygon points="0,-16 5,0 0,-3 -5,0" fill="#e30613"/>
        <polygon points="0,16 5,0 0,3 -5,0" fill="#64748b"/>
        <text x="0" y="-27" text-anchor="middle" fill="#cbd5e1" font-size="11" font-weight="700">K</text>
      </g>`;

    const sorted = [...pts].sort((a, b) => projX(a.lon) - projX(b.lon));
    const nodes = sorted
      .map((t, idx) => {
        const cx = projX(t.lon), cy = projY(t.lat);
        const above = idx % 2 === 1;
        const ly = above ? cy - 52 : cy + 18;
        const col = t.status === "PRODUCING" ? "#22c55e" : t.status === "DERATED" ? "#f59e0b" : t.status === "FAULT" ? "#ef4444" : "#64748b";
        const aisRing = t.ais.status === "HEATING" ? `<circle cx="${cx}" cy="${cy}" r="20" fill="none" stroke="#38bdf8" stroke-width="3" stroke-dasharray="5 3"/>` : "";
        const wdir = t.wind_dir_deg ?? 0;
        const rad = ((wdir - 90) * Math.PI) / 180;
        const ax = cx + Math.cos(rad) * 26, ay = cy + Math.sin(rad) * 26;
        return `
          <g class="map-node" data-code="${t.code}" style="cursor:pointer">
            ${aisRing}
            <line x1="${cx}" y1="${cy}" x2="${ax.toFixed(1)}" y2="${ay.toFixed(1)}" stroke="#93c5fd" stroke-width="2" stroke-linecap="round"/>
            <circle cx="${cx}" cy="${cy}" r="13" fill="${col}" stroke="#0b1220" stroke-width="2.5"/>
            <text x="${cx}" y="${cy + 4}" text-anchor="middle" fill="#0b1220" font-size="10" font-weight="800">${t.code.replace("WTG", "T")}</text>
            <rect x="${cx - 44}" y="${ly}" width="88" height="28" rx="5" fill="rgba(11,18,32,0.9)" stroke="#253656"/>
            <text x="${cx}" y="${ly + 12}" text-anchor="middle" fill="#f8fafc" font-size="9.5" font-weight="700">${fmt(t.active_power_kw, 0)} kW • ${fmt(t.wind_ms, 1)} m/s</text>
            <text x="${cx}" y="${ly + 23}" text-anchor="middle" fill="#94a3b8" font-size="9">${fmt(t.temp_c, 1)}°C • ${fmt(t.altitude_m, 0)}m</text>
          </g>`;
      })
      .join("");

    svg.innerHTML = grid + compass + nodes;
    svg.querySelectorAll(".map-node").forEach((g) => g.addEventListener("click", () => openDrawer(g.dataset.code)));
  }

  // --- TEAMS STATUS & LOGS ---
  async function fetchTeamsStatus() {
    try {
      const r = await fetch("/api/teams/status");
      const j = await r.json();
      if (!j.ok) return;
      const winTxt = j.in_window_08_20 ? "🟢 Aktif Pencere (08:00–20:00)" : "🌙 Sessiz Saatler (20:00–08:00 — mesaj gitmez)";
      const pend = Object.entries(j.pending_fault_timers || {}).map(([k, s]) => `${k}: ${Math.floor(s / 60)}dk`).join(", ");
      $("teamsStatusText").textContent = `${j.enabled ? "Motor AÇIK" : "Motor SUSTURULMUŞ"} • ${winTxt}${pend ? " • Bekleyen Arıza Sayacı: " + pend : ""}`;
      $("btnTeamsToggle").textContent = j.enabled ? "Bildirimleri Sustur" : "Bildirimleri Aç";
      $("teamsLogBody").innerHTML = (j.logs || []).length
        ? j.logs
            .map((l) => {
              const badge = l.sent_ok
                ? `<span class="kpi-pill pill-emerald">GÖNDERİLDİ</span>`
                : `<span class="kpi-pill pill-amber">${esc(l.suppressed_reason || "GÖNDERİLMEDİ")}</span>`;
              return `<tr><td class="mono">${esc(l.ts)}</td><td>${esc(l.category)}</td><td>${badge}</td><td><strong>${esc(l.title)}</strong><div class="muted" style="font-size:11px">${esc((l.message || "").slice(0, 160))}</div></td></tr>`;
            })
            .join("")
        : `<tr><td colspan="4" class="muted" style="text-align:center;padding:12px">Henüz Teams bildirim kaydı yok.</td></tr>`;
    } catch (_) {}
  }

  // --- EVENTS ---
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".nav-tab").forEach((b) => { b.classList.remove("active"); b.setAttribute("aria-selected", "false"); });
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active"); btn.setAttribute("aria-selected", "true");
      $(`panel-${btn.dataset.tab}`).classList.add("active");
      if (btn.dataset.tab === "curve") drawPowerCurve();
      if (btn.dataset.tab === "map") renderSiteMap();
      if (btn.dataset.tab === "health") fetchTeamsStatus();
      if (btn.dataset.tab === "overview") drawTrendChart();
    });
  });

  $("btnTeamsToggle")?.addEventListener("click", async () => {
    await fetch("/api/teams/toggle", { method: "POST" });
    fetchTeamsStatus();
  });
  $("btnTeamsSummary")?.addEventListener("click", async () => {
    const b = $("btnTeamsSummary");
    b.disabled = true;
    try {
      const r = await fetch("/api/teams/send_summary", { method: "POST" });
      const j = await r.json();
      b.textContent = j.ok ? "Gönderildi ✓" : "Hata";
      setTimeout(() => { b.textContent = "Şimdi Özet Gönder"; b.disabled = false; }, 2000);
      fetchTeamsStatus();
    } catch (_) {
      b.disabled = false;
    }
  });

  $("overviewFilters").addEventListener("click", (e) => {
    const b = e.target.closest(".chip"); if (!b) return;
    $("overviewFilters").querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    b.classList.add("active"); overviewFilter = b.dataset.filter;
    renderTurbineGrid();
  });

  $("aisFilters").addEventListener("click", (e) => {
    const b = e.target.closest(".chip"); if (!b) return;
    $("aisFilters").querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    b.classList.add("active"); aisFilter = b.dataset.ais;
    renderAisTable();
  });

  $("historyRange").addEventListener("click", (e) => {
    const b = e.target.closest(".chip"); if (!b) return;
    $("historyRange").querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    b.classList.add("active"); historyMinutes = Number(b.dataset.min);
    fetchHistory();
  });

  $("btnPause").addEventListener("click", () => {
    paused = !paused;
    $("btnPauseText").textContent = paused ? "Devam Et" : "Duraklat";
    setLiveState(paused ? "stale" : "live", paused ? "DURAKLATILDI" : "CANLI AKIŞ");
  });

  $("btnRefresh").addEventListener("click", async () => {
    $("btnRefresh").disabled = true;
    try {
      const r = await fetch("/api/refresh", { method: "POST" });
      const j = await r.json();
      if (j.ok && j.data) { applySnapshot(j.data); fetchHistory(); }
    } finally {
      $("btnRefresh").disabled = false;
    }
  });

  $("drawerClose").addEventListener("click", closeDrawer);
  $("drawerBackdrop").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeDrawer(); });

  // Init
  fetchSnapshot();
  fetchHistory();
  connectWS();
})();
