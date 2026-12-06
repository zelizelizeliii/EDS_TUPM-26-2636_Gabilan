/* Animated window-feature chart for the dashboard (plain canvas, no external libraries). */
(function () {
  "use strict";
  const canvas = document.getElementById("anim-canvas");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  const machineSel = document.getElementById("anim-machine");
  const metricSel = document.getElementById("anim-metric");
  const playBtn = document.getElementById("anim-play");
  const pos = document.getElementById("anim-pos");
  const note = document.getElementById("anim-note");
  const COLORS = { normal: "#2E7D5B", abnormal: "#C0392B" };
  let data = {}, frame = 0, timer = null;

  function nFrames() {
    const n = (data.normal && data.normal.time_s.length) || 0;
    const a = (data.abnormal && data.abnormal.time_s.length) || 0;
    return Math.max(n, a);
  }

  function draw() {
    const W = canvas.width, H = canvas.height, pad = { l: 64, r: 16, t: 16, b: 36 };
    ctx.clearRect(0, 0, W, H);
    const metric = metricSel.value;
    const conds = Object.keys(data);
    if (!conds.length) { note.textContent = "No window data yet. Run python main.py."; return; }
    let tmax = 0, vmin = Infinity, vmax = -Infinity;
    conds.forEach(c => {
      tmax = Math.max(tmax, ...data[c].time_s);
      vmin = Math.min(vmin, ...data[c][metric]);
      vmax = Math.max(vmax, ...data[c][metric]);
    });
    const span = (vmax - vmin) || 1; vmin -= span * 0.08; vmax += span * 0.08;
    const X = t => pad.l + (t / tmax) * (W - pad.l - pad.r);
    const Y = v => H - pad.b - ((v - vmin) / (vmax - vmin)) * (H - pad.t - pad.b);

    ctx.strokeStyle = "#999"; ctx.fillStyle = "#44443B"; ctx.font = "12px sans-serif"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(pad.l, pad.t); ctx.lineTo(pad.l, H - pad.b); ctx.lineTo(W - pad.r, H - pad.b); ctx.stroke();
    for (let i = 0; i <= 4; i++) {
      const v = vmin + (i / 4) * (vmax - vmin);
      ctx.fillText(Math.abs(v) < 10 ? v.toFixed(3) : v.toFixed(0), 6, Y(v) + 4);
      ctx.strokeStyle = "#eee"; ctx.beginPath(); ctx.moveTo(pad.l, Y(v)); ctx.lineTo(W - pad.r, Y(v)); ctx.stroke();
    }
    ctx.fillStyle = "#44443B";
    ctx.fillText("time (s)", W / 2 - 20, H - 8);

    conds.forEach((c, k) => {
      const d = data[c], upto = Math.min(frame, d.time_s.length - 1);
      ctx.strokeStyle = COLORS[c] || "#333"; ctx.lineWidth = 2; ctx.beginPath();
      for (let i = 0; i <= upto; i++) {
        const x = X(d.time_s[i]), y = Y(d[metric][i]);
        i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.fillStyle = COLORS[c] || "#333";
      ctx.fillRect(W - 120, 14 + k * 18, 12, 12);
      ctx.fillText(c, W - 102, 24 + k * 18);
    });
  }

  function setFrame(i) {
    frame = i;
    const n = Math.max(nFrames() - 1, 1);
    pos.value = Math.round((frame / n) * 100);
    draw();
  }

  function stop() { clearInterval(timer); timer = null; playBtn.textContent = "Play"; }

  function play() {
    if (timer) { stop(); return; }
    if (frame >= nFrames() - 1) setFrame(0);
    playBtn.textContent = "Pause";
    timer = setInterval(() => {
      if (frame >= nFrames() - 1) { stop(); return; }
      setFrame(frame + 1);
    }, 90);
  }

  async function load() {
    stop();
    try {
      const r = await fetch("/api/window-features?machine_type=" + encodeURIComponent(machineSel.value),
                            { credentials: "same-origin" });
      data = r.ok ? await r.json() : {};
    } catch (e) { data = {}; }
    note.textContent = Object.keys(data).length
      ? "Green = normal clip, red = abnormal clip. Each point is one 250 ms window."
      : "No window data available for this machine.";
    setFrame(nFrames() - 1);
  }

  playBtn.addEventListener("click", play);
  pos.addEventListener("input", () => { stop(); setFrame(Math.round((pos.value / 100) * (nFrames() - 1))); });
  machineSel.addEventListener("change", load);
  metricSel.addEventListener("change", draw);
  load();
})();
