(function () {
  "use strict";

  const DATA = window.PLOTTER_DATA;
  if (!DATA) return;

  const STORAGE_KEY = "a1_plot_corexy_state_v1";

  const DEFAULT_STATE = {
    theme: "dark",
    checked: {},
    currentSlide: 0,
    notes: {},
    calc: {
      diag1: "728.0",
      diag2: "728.2",
      hzA: "86",
      hzB: "85",
      vrefX: "0.85",
      vrefY: "0.85",
      measX: "100.00",
      measY: "100.00",
    },
  };

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return structuredClone(DEFAULT_STATE);
      const parsed = JSON.parse(raw);
      return {
        theme: parsed.theme === "light" ? "light" : "dark",
        checked: parsed.checked && typeof parsed.checked === "object" ? parsed.checked : {},
        currentSlide: Number.isInteger(parsed.currentSlide) ? Math.max(0, Math.min(DATA.slides.length - 1, parsed.currentSlide)) : 0,
        notes: parsed.notes && typeof parsed.notes === "object" ? parsed.notes : {},
        calc: Object.assign({}, DEFAULT_STATE.calc, parsed.calc || {}),
      };
    } catch (_) {
      return structuredClone(DEFAULT_STATE);
    }
  }

  let state = loadState();

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (_) {
      // Ignore quota / privacy-mode failures cleanly
    }
  }

  function esc(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function toast(msg) {
    let el = document.getElementById("toast");
    if (!el) {
      el = document.createElement("div");
      el.id = "toast";
      el.className = "toast";
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 1900);
  }

  function copyText(text, label) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => toast(label || "Copied to clipboard!"));
    } else {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      ta.remove();
      toast(label || "Copied to clipboard!");
    }
  }

  // Checkbox ID helpers (shared between index.html tables and instructions.html slides!)
  function bomCheckId(partId) { return "buy_" + partId; }
  function stlCheckId(stlId) { return "stl_" + stlId; }

  function slideCheckIds(slide) {
    const ids = [];
    if (slide.bomIds) slide.bomIds.forEach((id) => ids.push(bomCheckId(id)));
    if (slide.stlIds) slide.stlIds.forEach((id) => ids.push(stlCheckId(id)));
    if (slide.items) slide.items.forEach((it) => ids.push(it.id));
    return ids;
  }

  function getGlobalProgress() {
    const allIds = new Set();
    DATA.slides.forEach((sl) => slideCheckIds(sl).forEach((id) => allIds.add(id)));
    let done = 0;
    allIds.forEach((id) => { if (state.checked[id]) done += 1; });
    const total = allIds.size;
    return { done, total, pct: total ? Math.round((done / total) * 100) : 0 };
  }

  function getBomSpendStats() {
    let boughtCore = 0, totalCore = 0, boughtV1 = 0, totalV1 = 0, boughtOpt = 0, totalOpt = 0;
    DATA.bom.forEach((r) => {
      const isChecked = !!state.checked[bomCheckId(r.id)];
      if (r.tag === "CORE_UNCHANGING") {
        totalCore += r.totalPln;
        totalV1 += r.totalPln;
        if (isChecked) { boughtCore += r.totalPln; boughtV1 += r.totalPln; }
      } else if (r.tag === "PRINTED_BAMBU_A1") {
        totalV1 += r.totalPln;
        if (isChecked) boughtV1 += r.totalPln;
      } else {
        totalOpt += r.totalPln;
        if (isChecked) boughtOpt += r.totalPln;
      }
    });
    return { boughtCore, totalCore, boughtV1, totalV1, boughtOpt, totalOpt };
  }

  function applyTheme() {
    document.documentElement.setAttribute("data-theme", state.theme);
    const btn = document.getElementById("theme-toggle");
    if (btn) btn.textContent = state.theme === "dark" ? "Light Mode" : "Dark Mode";
  }

  function updateGlobalNavProgress() {
    const p = getGlobalProgress();
    const label = document.getElementById("nav-progress-text");
    const fill = document.getElementById("nav-progress-fill");
    if (label) label.textContent = `${p.done}/${p.total} (${p.pct}%)`;
    if (fill) fill.style.width = p.pct + "%";
  }

  // Lightbox modal for PNG renders & wiring SVG
  function initLightbox() {
    let box = document.getElementById("lightbox");
    if (!box) {
      box = document.createElement("div");
      box.id = "lightbox";
      box.className = "lightbox";
      box.innerHTML = `<img id="lightbox-img" alt="Zoomed diagram preview">`;
      document.body.appendChild(box);
      box.addEventListener("click", () => box.classList.remove("open"));
      document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") box.classList.remove("open");
      });
    }
    document.addEventListener("click", (e) => {
      const target = e.target;
      if (target && target.matches && target.matches("img[data-zoomable]")) {
        const img = document.getElementById("lightbox-img");
        img.src = target.getAttribute("src");
        img.alt = target.getAttribute("alt") || "Zoomed preview";
        box.classList.add("open");
      }
    });
  }

  function initSharedNav() {
    applyTheme();
    updateGlobalNavProgress();
    const themeBtn = document.getElementById("theme-toggle");
    if (themeBtn) {
      themeBtn.addEventListener("click", () => {
        state.theme = state.theme === "dark" ? "light" : "dark";
        saveState();
        applyTheme();
      });
    }
    initLightbox();
  }

  // =========================================================================
  // INTERACTIVE 3D PROOF-OF-CONCEPT CANVAS VIEWER (index.html hero)
  // =========================================================================
  function initHero3DViewer() {
    const canvas = document.getElementById("hero-cad-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    const vstate = {
      yaw: -0.62,
      pitch: 0.62,
      zoom: 0.62,
      isA2: false,
      isAngled: false,
      animating: true,
      t: 1.1,
      dragging: false,
      lx: 0,
      ly: 0,
      focus: [0, -8, 26],
      mode: "iso",
    };

    const btnA2 = document.getElementById("v3d-cfg");
    const btnAng = document.getElementById("v3d-angle");
    const btnAnim = document.getElementById("v3d-anim");
    const btnIso = document.getElementById("v3d-iso");
    const btnTop = document.getElementById("v3d-top");
    const btnHead = document.getElementById("v3d-head");
    const hudMode = document.getElementById("v3d-hud-mode");
    const hudCoords = document.getElementById("v3d-hud-coords");

    function setMode(m) {
      vstate.mode = m;
      [btnIso, btnTop, btnHead].forEach((b) => b && b.classList.remove("active"));
      if (m === "iso") {
        btnIso && btnIso.classList.add("active");
        vstate.yaw = -0.62; vstate.pitch = 0.62; vstate.zoom = vstate.isA2 ? 0.48 : 0.62;
        vstate.focus = [0, -8, 26];
      } else if (m === "top") {
        btnTop && btnTop.classList.add("active");
        vstate.yaw = 0; vstate.pitch = 1.54; vstate.zoom = vstate.isA2 ? 0.45 : 0.58;
        vstate.focus = [0, 0, 20];
      } else if (m === "head") {
        btnHead && btnHead.classList.add("active");
        vstate.yaw = -0.52; vstate.pitch = 0.44; vstate.zoom = 1.9;
      }
    }

    btnIso && btnIso.addEventListener("click", () => setMode("iso"));
    btnTop && btnTop.addEventListener("click", () => setMode("top"));
    btnHead && btnHead.addEventListener("click", () => setMode("head"));
    btnA2 && btnA2.addEventListener("click", () => {
      vstate.isA2 = !vstate.isA2;
      btnA2.textContent = vstate.isA2 ? "v2: A2 (600×800)" : "v1: A3 (600×500)";
      btnA2.classList.toggle("active", vstate.isA2);
      if (vstate.mode !== "head") setMode(vstate.mode);
    });
    btnAng && btnAng.addEventListener("click", () => {
      vstate.isAngled = !vstate.isAngled;
      btnAng.textContent = vstate.isAngled ? "Pen: 55° Angled" : "Pen: 90° Collet";
      btnAng.classList.toggle("active", vstate.isAngled);
    });
    btnAnim && btnAnim.addEventListener("click", () => {
      vstate.animating = !vstate.animating;
      btnAnim.textContent = vstate.animating ? "Pause" : "Play";
      btnAnim.classList.toggle("active", vstate.animating);
    });

    canvas.addEventListener("pointerdown", (e) => {
      vstate.dragging = true; vstate.lx = e.clientX; vstate.ly = e.clientY;
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove", (e) => {
      if (!vstate.dragging) return;
      vstate.yaw += (e.clientX - vstate.lx) * 0.007;
      vstate.pitch = Math.max(0.08, Math.min(1.55, vstate.pitch + (e.clientY - vstate.ly) * 0.007));
      vstate.lx = e.clientX; vstate.ly = e.clientY;
    });
    canvas.addEventListener("pointerup", () => { vstate.dragging = false; });
    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      vstate.zoom = Math.max(0.32, Math.min(2.8, vstate.zoom * (e.deltaY < 0 ? 1.09 : 0.92)));
    }, { passive: false });

    function headPos() {
      const paperH = vstate.isA2 ? 594 : 297;
      const papCY = vstate.isA2 ? 20 : 10;
      const a = vstate.t * 1.25;
      const rx = 140, ry = vstate.isA2 ? 210 : 102;
      const wx = Math.cos(a) * rx * 0.65 + Math.cos(a * 3.0) * rx * 0.25;
      const wy = Math.sin(a) * ry * 0.65 + Math.sin(a * 2.0) * ry * 0.24 + papCY;
      const zLift = Math.sin(a * 2.0) > 0.84 ? 11 : 0;
      return { wx, wy, zLift, px: 220 + wx, py: paperH * 0.5 + (wy - papCY), papCY };
    }

    function project(x, y, z, w, h) {
      const dx = x - vstate.focus[0], dy = y - vstate.focus[1], dz = z - vstate.focus[2];
      const cy = Math.cos(vstate.yaw), sy = Math.sin(vstate.yaw);
      const x1 = dx * cy - dy * sy, y1 = dx * sy + dy * cy;
      const cp = Math.cos(vstate.pitch), sp = Math.sin(vstate.pitch);
      const y2 = y1 * cp - dz * sp, z2 = y1 * sp + dz * cp;
      const s = vstate.zoom * (1500 / (1500 + y2 * 0.45));
      return { sx: w * 0.5 + x1 * s, sy: h * 0.5 + 10 - z2 * s, depth: y2 };
    }

    function shade(hex, f) {
      const n = parseInt(hex.slice(1), 16);
      const r = Math.min(255, Math.max(0, Math.round(((n >> 16) & 255) * f)));
      const g = Math.min(255, Math.max(0, Math.round(((n >> 8) & 255) * f)));
      const b = Math.min(255, Math.max(0, Math.round((n & 255) * f)));
      return `rgb(${r},${g},${b})`;
    }

    function addBox(polys, cx, cy, cz, sx, sy, sz, color) {
      const nx = Math.max(1, Math.ceil(sx / 70)), ny = Math.max(1, Math.ceil(sy / 70));
      const dx = sx / nx, dy = sy / ny;
      for (let ix = 0; ix < nx; ix++) {
        for (let iy = 0; iy < ny; iy++) {
          const mx = cx - sx / 2 + (ix + 0.5) * dx, my = cy - sy / 2 + (iy + 0.5) * dy;
          const hx = dx / 2, hy = dy / 2, hz = sz / 2;
          const v = [
            [mx-hx,my-hy,cz-hz],[mx+hx,my-hy,cz-hz],[mx+hx,my+hy,cz-hz],[mx-hx,my+hy,cz-hz],
            [mx-hx,my-hy,cz+hz],[mx+hx,my-hy,cz+hz],[mx+hx,my+hy,cz+hz],[mx-hx,my+hy,cz+hz],
          ];
          const faces = [
            [[4,5,6,7], 1.15, true],
            [[0,1,5,4], 0.90, iy === 0],
            [[1,2,6,5], 0.78, ix === nx - 1],
            [[3,0,4,7], 0.96, ix === 0],
            [[2,3,7,6], 0.70, iy === ny - 1],
            [[0,3,2,1], 0.55, true],
          ];
          for (const [idx, sh, show] of faces) {
            if (show) polys.push({ pts: idx.map((i) => v[i]), fill: shade(color, sh) });
          }
        }
      }
    }

    function addCyl(polys, cx, cy, z0, z1, r, color, segs) {
      const top = [], bot = [];
      for (let i = 0; i < segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        bot.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r, z0]);
        top.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r, z1]);
      }
      for (let i = 0; i < segs; i++) {
        const j = (i + 1) % segs;
        polys.push({ pts: [bot[i], bot[j], top[j], top[i]], fill: shade(color, 0.76 + 0.3 * Math.cos((i / segs) * 6.28 + 0.9)) });
      }
      polys.push({ pts: top, fill: shade(color, 1.14) });
    }

    function addSeg(lines, p1, p2, color, lw) {
      const n = Math.max(1, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 65));
      for (let i = 0; i < n; i++) {
        const a = i / n, b = (i + 1) / n;
        lines.push({
          p1: [p1[0] + (p2[0] - p1[0]) * a, p1[1] + (p2[1] - p1[1]) * a, p1[2] + (p2[2] - p1[2]) * a],
          p2: [p1[0] + (p2[0] - p1[0]) * b, p1[1] + (p2[1] - p1[1]) * b, p1[2] + (p2[2] - p1[2]) * b],
          color, lw,
        });
      }
    }

    function drawFrame() {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      const cw = Math.round(rect.width * dpr), ch = Math.round(rect.height * dpr);
      if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
      const w = rect.width, h = rect.height;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);

      const hd = headPos();
      if (vstate.mode === "head") vstate.focus = [hd.wx, hd.wy - 22, 42];
      const frameD = vstate.isA2 ? 800 : 500;
      const frontY = -(frameD / 2 + 10), rearY = frameD / 2 + 10, railX = 280;
      const gy = Math.max(frontY + 62, Math.min(rearY - 62, hd.wy + 47));

      if (hudMode) hudMode.textContent = vstate.isA2 ? "v2 Preview · A2 (600×800 mm)" : "v1 POC · A3 (600×500 mm)";
      if (hudCoords) hudCoords.textContent = `X:${hd.px.toFixed(1)} Y:${hd.py.toFixed(1)} Z:${hd.zLift ? "UP" : "DOWN"}`;

      // Desk + paper pass
      const dw = 760, dd = frameD + 160;
      const deskP = [[-dw/2,-dd/2,0],[dw/2,-dd/2,0],[dw/2,dd/2,0],[-dw/2,dd/2,0]].map((p) => project(p[0],p[1],p[2],w,h));
      ctx.beginPath(); deskP.forEach((q,i) => i ? ctx.lineTo(q.sx,q.sy) : ctx.moveTo(q.sx,q.sy)); ctx.closePath();
      ctx.fillStyle = "#1c2434"; ctx.fill(); ctx.strokeStyle = "rgba(148,163,184,0.2)"; ctx.stroke();

      const pw = 420, pd = vstate.isA2 ? 594 : 297;
      const papP = [[-pw/2,hd.papCY-pd/2,0.4],[pw/2,hd.papCY-pd/2,0.4],[pw/2,hd.papCY+pd/2,0.4],[-pw/2,hd.papCY+pd/2,0.4]].map((p) => project(p[0],p[1],p[2],w,h));
      ctx.beginPath(); papP.forEach((q,i) => i ? ctx.lineTo(q.sx,q.sy) : ctx.moveTo(q.sx,q.sy)); ctx.closePath();
      ctx.fillStyle = "#f8fafc"; ctx.fill(); ctx.strokeStyle = "#94a3b8"; ctx.stroke();

      // Plotted guilloche trace
      ctx.beginPath();
      const rx = 140, ry = vstate.isA2 ? 210 : 102;
      for (let i = 0; i <= 180; i++) {
        const u = (i / 180) * Math.PI * 2;
        const q = project(Math.cos(u)*rx*0.65+Math.cos(u*3)*rx*0.25, Math.sin(u)*ry*0.65+Math.sin(u*2)*ry*0.24+hd.papCY, 0.7, w, h);
        if (i === 0 || Math.sin(u * 2) > 0.84) ctx.moveTo(q.sx, q.sy); else ctx.lineTo(q.sx, q.sy);
      }
      ctx.strokeStyle = "#2563eb"; ctx.lineWidth = 1.3; ctx.stroke();

      const polys = [], lines = [];
      addBox(polys, -railX, 0, 24, 20, frameD, 20, "#94a3b8");
      addBox(polys,  railX, 0, 24, 20, frameD, 20, "#94a3b8");
      addBox(polys, 0, frontY, 24, 580, 20, 20, "#94a3b8");
      addBox(polys, 0, rearY,  24, 580, 20, 20, "#94a3b8");

      [-1, 1].forEach((s) => {
        addBox(polys, s * railX, rearY, 25, 62, 58, 48, "#f97316");
        addBox(polys, s * 258, rearY - 15, 24, 42, 42, 40, "#1e293b");
        addCyl(polys, s * 258, rearY - 15, 58, s === -1 ? 66 : 74, 7.5, "#e2e8f0", 10);
        addBox(polys, s * railX, frontY, 34, 56, 52, 68, "#f97316");
        addCyl(polys, s * 258, frontY + 15, 58, 74, 7.5, "#e2e8f0", 10);
        addBox(polys, s * railX, gy, 38, 46, 74, 20, "#f97316");
      });
      addBox(polys, 0, gy, 46, 590, 20, 20, "#cbd5e1");
      addBox(polys, -95, rearY + 46, 20, 120, 88, 32, "#334155");
      addBox(polys, -95, rearY + 46, 37, 108, 76, 3, "#22c55e");

      // Stacked CoreXY belts at Z=62 (blue) & Z=70 (purple)
      addSeg(lines, [-264, rearY - 15, 62], [-264, frontY + 15, 62], "#38bdf8", 2.0);
      addSeg(lines, [-252, frontY + 15, 62], [-252, gy - 19, 62], "#38bdf8", 2.0);
      addSeg(lines, [-252, gy - 19, 62], [hd.wx - 24, gy - 19, 62], "#38bdf8", 2.2);
      addSeg(lines, [hd.wx + 24, gy - 19, 62], [252, gy - 19, 62], "#38bdf8", 2.2);
      addSeg(lines, [252, gy - 19, 62], [252, rearY - 15, 62], "#38bdf8", 2.0);
      addSeg(lines, [252, rearY - 15, 62], [-258, rearY - 9, 62], "#38bdf8", 1.7);

      addSeg(lines, [264, rearY - 15, 70], [264, frontY + 15, 70], "#c084fc", 2.0);
      addSeg(lines, [252, frontY + 15, 70], [252, gy - 19, 70], "#c084fc", 2.0);
      addSeg(lines, [252, gy - 19, 70], [hd.wx + 24, gy - 19, 70], "#c084fc", 2.2);
      addSeg(lines, [hd.wx - 24, gy - 19, 70], [-252, gy - 19, 70], "#c084fc", 2.2);
      addSeg(lines, [-252, gy - 19, 70], [-252, rearY - 15, 70], "#c084fc", 2.0);
      addSeg(lines, [-252, rearY - 15, 70], [258, rearY - 9, 70], "#c084fc", 1.7);

      // X-carriage + Z-slide + Servo + Pen
      addBox(polys, hd.wx, gy - 14, 46, 56, 20, 32, "#f97316");
      addBox(polys, hd.wx + 26, gy - 26, 48, 13, 22, 22, "#2563eb");
      addCyl(polys, hd.wx - 11, gy - 30, 18, 90, 3.0, "#e2e8f0", 8);
      addCyl(polys, hd.wx + 11, gy - 30, 18, 90, 3.0, "#e2e8f0", 8);
      addBox(polys, hd.wx, gy - 34, 34 + hd.zLift, 36, 18, 30, "#ea580c");
      const tipY = gy - 50;
      if (!vstate.isAngled) {
        addBox(polys, hd.wx, tipY, 32 + hd.zLift, 26, 22, 24, "#f97316");
        addCyl(polys, hd.wx, tipY, 2 + hd.zLift, 112 + hd.zLift, 5.2, "#1e293b", 10);
        addCyl(polys, hd.wx, tipY, 90 + hd.zLift, 114 + hd.zLift, 5.6, "#38bdf8", 10);
      } else {
        for (let s = 0; s < 6; s++) {
          const f = s / 5;
          addBox(polys, hd.wx, tipY + f * 34, 4 + hd.zLift + f * 66, 10, 11, 13, s >= 4 ? "#ec4899" : "#1e293b");
        }
      }

      if (vstate.isA2) {
        ["#06b6d4", "#ec4899", "#eab308", "#10b981"].forEach((pc, idx) => {
          const dx = -105 + idx * 70, dy = frontY + 26;
          addBox(polys, dx, dy - 6, 24, 34, 24, 14, "#f97316");
          addCyl(polys, dx, dy + 4, 26, 40, 10, "#fb923c", 8);
          addCyl(polys, dx, dy + 4, 10, 96, 5.2, pc, 8);
        });
      }

      const draw = [];
      for (const p of polys) {
        const pr = p.pts.map((pt) => project(pt[0], pt[1], pt[2], w, h));
        if (pr.length >= 3) {
          const ux = pr[1].sx - pr[0].sx, uy = pr[1].sy - pr[0].sy;
          const vx = pr[2].sx - pr[0].sx, vy = pr[2].sy - pr[0].sy;
          if (ux * vy - uy * vx >= 0) continue;
        }
        draw.push({ t: "p", pr, fill: p.fill, d: pr.reduce((a, q) => a + q.depth, 0) / pr.length });
      }
      for (const l of lines) {
        const q1 = project(l.p1[0], l.p1[1], l.p1[2], w, h);
        const q2 = project(l.p2[0], l.p2[1], l.p2[2], w, h);
        draw.push({ t: "l", q1, q2, c: l.color, lw: l.lw, d: (q1.depth + q2.depth) * 0.5 - 3 });
      }
      draw.sort((a, b) => b.d - a.d);
      for (const it of draw) {
        if (it.t === "p") {
          ctx.beginPath(); it.pr.forEach((q, i) => i ? ctx.lineTo(q.sx, q.sy) : ctx.moveTo(q.sx, q.sy));
          ctx.closePath(); ctx.fillStyle = it.fill; ctx.fill();
          ctx.strokeStyle = "rgba(15,23,42,0.28)"; ctx.lineWidth = 0.55; ctx.stroke();
        } else {
          ctx.beginPath(); ctx.moveTo(it.q1.sx, it.q1.sy); ctx.lineTo(it.q2.sx, it.q2.sy);
          ctx.strokeStyle = it.c; ctx.lineWidth = it.lw; ctx.stroke();
        }
      }
    }

    function loop() {
      if (vstate.animating) vstate.t += 0.013;
      drawFrame();
      requestAnimationFrame(loop);
    }
    loop();
  }

  // =========================================================================
  // ALL-IN-ONE OVERVIEW PAGE (index.html)
  // =========================================================================
  function initOverviewPage() {
    if (!document.getElementById("overview-root")) return;
    initHero3DViewer();

    // 1. OpenSCAD Render Gallery
    const gal = document.getElementById("gallery-grid");
    if (gal) {
      gal.innerHTML = DATA.gallery.map((g) => `
        <figure class="gallery-item" style="margin:0;">
          <img src="${esc(g.img)}" alt="${esc(g.title)}" data-zoomable loading="lazy">
          <figcaption class="gallery-caption">${esc(g.title)}<span>${esc(g.sub)}</span></figcaption>
        </figure>
      `).join("");
    }

    // 2. Bambu Lab A1 Print Plates Cards
    const plateEl = document.getElementById("plates-grid");
    if (plateEl) {
      plateEl.innerHTML = DATA.plates.map((p) => `
        <div class="card" style="display:flex;flex-direction:column;gap:10px;padding:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
            <span class="badge badge-print">${esc(p.grams)} · ${esc(p.time)}</span>
            <span class="muted" style="font-size:0.75rem;font-family:var(--font-mono);">${p.size_kb} KB</span>
          </div>
          <h3>${esc(p.title)}</h3>
          <p class="muted" style="margin:0;font-size:0.84rem;">${esc(p.desc)}</p>
          <div class="muted" style="font-size:0.76rem;font-family:var(--font-mono);">${p.dx}×${p.dy}×${p.dz} mm · ${p.tris.toLocaleString()} tris · ${p.vol_cm3} cm³</div>
          <div class="btn-row" style="margin-top:auto;">
            <a class="btn btn-primary btn-sm" href="${esc(p.file)}" download>Download Plate STL</a>
          </div>
        </div>
      `).join("");
    }

    // 3. 18 Standalone STLs Table (synced to localStorage)
    const stlBody = document.getElementById("stl-table-body");
    const stlSearch = document.getElementById("stl-search");
    const stlCount = document.getElementById("stl-count");

    function renderStlTable() {
      if (!stlBody) return;
      const q = (stlSearch ? stlSearch.value : "").trim().toLowerCase();
      let done = 0;
      const rows = DATA.stls.filter((s) => {
        if (state.checked[stlCheckId(s.id)]) done += 1;
        return !q || s.filename.toLowerCase().includes(q) || s.desc.toLowerCase().includes(q) || s.plate.toLowerCase().includes(q);
      });
      if (stlCount) stlCount.textContent = `${done}/${DATA.stls.length} printed`;
      stlBody.innerHTML = rows.map((s) => {
        const cid = stlCheckId(s.id);
        const chk = !!state.checked[cid];
        return `
          <tr class="${chk ? "is-done" : ""}">
            <td><input type="checkbox" class="chk" data-check-id="${esc(cid)}" ${chk ? "checked" : ""} aria-label="Mark ${esc(s.filename)} printed"></td>
            <td class="item-title"><strong>${esc(s.filename)}</strong><div class="muted" style="font-size:0.76rem;">${esc(s.desc)}</div></td>
            <td><span class="badge badge-print">${esc(s.plate)}</span></td>
            <td class="num" style="font-family:var(--font-mono);font-size:0.78rem;">${s.dx}×${s.dy}×${s.dz}</td>
            <td class="num" style="font-family:var(--font-mono);font-size:0.78rem;">${s.vol_cm3} cm³</td>
            <td><div class="btn-row"><a class="btn btn-sm" href="${esc(s.file)}" download>STL</a><a class="btn btn-sm" href="${esc(s.scad)}">SCAD</a></div></td>
          </tr>`;
      }).join("");
    }
    stlSearch && stlSearch.addEventListener("input", renderStlTable);

    // 4. Polish BOM Table (filterable, searchable, synced to localStorage)
    const bomBody = document.getElementById("bom-table-body");
    const bomSearch = document.getElementById("bom-search");
    const bomSummary = document.getElementById("bom-summary-bar");
    let bomFilter = "ALL";

    function renderBomTable() {
      if (!bomBody) return;
      const q = (bomSearch ? bomSearch.value : "").trim().toLowerCase();
      const sp = getBomSpendStats();
      if (bomSummary) {
        const coreRem = Math.max(0, sp.totalCore - sp.boughtCore);
        bomSummary.innerHTML = `
          <span><strong>Core Bought:</strong> ${sp.boughtCore.toFixed(2)} / ${sp.totalCore.toFixed(2)} PLN</span>
          <span><strong>Core Remaining:</strong> ${coreRem.toFixed(2)} PLN</span>
          <span><strong>v1 Consumed Total:</strong> ${sp.totalV1.toFixed(2)} PLN <span class="muted">(1 kg spool: ${DATA.meta.totalSpoolPln.toFixed(2)} PLN)</span></span>
          <span><strong>Optional v2:</strong> ${sp.boughtOpt.toFixed(2)} / ${sp.totalOpt.toFixed(2)} PLN</span>
        `;
      }
      const rows = DATA.bom.filter((r) => {
        if (bomFilter !== "ALL" && r.tag !== bomFilter) return false;
        return !q || r.name.toLowerCase().includes(q) || r.spec.toLowerCase().includes(q) || r.query.toLowerCase().includes(q) || r.id.toLowerCase().includes(q);
      });
      bomBody.innerHTML = rows.map((r) => {
        const cid = bomCheckId(r.id);
        const chk = !!state.checked[cid];
        const bCls = r.tag === "CORE_UNCHANGING" ? "badge-core" : r.tag === "PRINTED_BAMBU_A1" ? "badge-print" : "badge-v2";
        const bTxt = r.tag === "CORE_UNCHANGING" ? "CORE" : r.tag === "PRINTED_BAMBU_A1" ? "BAMBU A1" : "V2 OPT";
        return `
          <tr class="${chk ? "is-done" : ""}">
            <td><input type="checkbox" class="chk" data-check-id="${esc(cid)}" ${chk ? "checked" : ""} aria-label="Mark ${esc(r.name)} bought"></td>
            <td style="font-family:var(--font-mono);font-size:0.78rem;">${esc(r.id)}</td>
            <td class="item-title"><strong>${esc(r.name)}</strong><div class="muted" style="font-size:0.76rem;">${esc(r.spec)}</div></td>
            <td><span class="badge ${bCls}">${bTxt}</span></td>
            <td class="num">${r.qty} ${esc(r.unit)}</td>
            <td class="num"><strong>${r.totalPln.toFixed(2)}</strong></td>
            <td><button class="btn btn-sm" type="button" data-copy="${esc(r.query)}" title="Copy Polish search query">Copy PL</button></td>
          </tr>`;
      }).join("");
    }

    bomSearch && bomSearch.addEventListener("input", renderBomTable);
    document.querySelectorAll("[data-bom-filter]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("[data-bom-filter]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        bomFilter = btn.getAttribute("data-bom-filter");
        renderBomTable();
      });
    });

    // 5. Pinout Table
    const pinBody = document.getElementById("pinout-table-body");
    if (pinBody) {
      pinBody.innerHTML = DATA.pinout.map((row) => `
        <tr>
          <td><strong>${esc(row[0])}</strong></td>
          <td><span class="inline-code">${esc(row[1])}</span></td>
          <td>${esc(row[2])}</td>
          <td class="muted">${esc(row[3])}</td>
        </tr>`).join("");
    }

    // 6. Tabbed Firmware & G-Code Viewer
    const fwTabs = document.getElementById("fw-tabs");
    const fwCode = document.getElementById("fw-code");
    const fwDesc = document.getElementById("fw-desc");
    const fwDl = document.getElementById("fw-download");
    const fwCopy = document.getElementById("fw-copy");
    let activeFw = DATA.firmware[0];

    function renderFw() {
      if (!fwTabs || !fwCode) return;
      fwTabs.innerHTML = DATA.firmware.map((f) => `
        <button class="tab-btn ${f.id === activeFw.id ? "active" : ""}" type="button" data-fw-id="${esc(f.id)}">${esc(f.label)}</button>
      `).join("");
      fwCode.textContent = activeFw.content;
      if (fwDesc) fwDesc.textContent = activeFw.desc;
      if (fwDl) fwDl.setAttribute("href", activeFw.file);
    }

    fwTabs && fwTabs.addEventListener("click", (e) => {
      const btn = e.target.closest("[data-fw-id]");
      if (!btn) return;
      const found = DATA.firmware.find((f) => f.id === btn.getAttribute("data-fw-id"));
      if (found) { activeFw = found; renderFw(); }
    });
    fwCopy && fwCopy.addEventListener("click", () => copyText(activeFw.content, `Copied ${activeFw.label}!`));

    // Global delegated events on overview page
    document.getElementById("overview-root").addEventListener("change", (e) => {
      const chk = e.target;
      if (chk && chk.dataset && chk.dataset.checkId) {
        state.checked[chk.dataset.checkId] = chk.checked;
        saveState();
        updateGlobalNavProgress();
        renderStlTable();
        renderBomTable();
      }
    });
    document.getElementById("overview-root").addEventListener("click", (e) => {
      const cbtn = e.target.closest("[data-copy]");
      if (cbtn) copyText(cbtn.getAttribute("data-copy"), "Copied Polish search query!");
    });

    renderStlTable();
    renderBomTable();
    renderFw();
  }

  // =========================================================================
  // INTERACTIVE INSTRUCTION CAROUSEL PAGE (instructions.html)
  // =========================================================================
  function initInstructionsPage() {
    const root = document.getElementById("instructions-root");
    if (!root) return;

    // Allow deep-link URL hash #step-1 .. #step-12
    const hashMatch = /^#step-(\d+)$/.exec(window.location.hash || "");
    if (hashMatch) {
      const idx = parseInt(hashMatch[1], 10) - 1;
      if (idx >= 0 && idx < DATA.slides.length) {
        state.currentSlide = idx;
        saveState();
      }
    }

    const dotsEl = document.getElementById("stepper-dots");
    const stageEl = document.getElementById("carousel-stage");
    const overallFill = document.getElementById("overall-bar-fill");
    const overallText = document.getElementById("overall-progress-text");
    const prevSide = document.getElementById("carousel-prev");
    const nextSide = document.getElementById("carousel-next");

    function renderCalculator(type) {
      if (type === "diagonal") {
        const d1 = parseFloat(state.calc.diag1) || 0;
        const d2 = parseFloat(state.calc.diag2) || 0;
        const diff = Math.abs(d1 - d2);
        const ok = d1 > 0 && d2 > 0 && diff <= 0.5;
        return `
          <div class="calc-box">
            <strong>Interactive Frame Diagonal Squaring Check</strong>
            <div class="calc-row">
              <div class="calc-field"><label for="calc-diag1">Diagonal D1 (mm)</label><input id="calc-diag1" data-calc="diag1" class="calc-input" type="number" step="0.1" value="${esc(state.calc.diag1)}"></div>
              <div class="calc-field"><label for="calc-diag2">Diagonal D2 (mm)</label><input id="calc-diag2" data-calc="diag2" class="calc-input" type="number" step="0.1" value="${esc(state.calc.diag2)}"></div>
            </div>
            <div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">|D1 − D2| = ${diff.toFixed(2)} mm · ${ok ? "PASS — Frame is square (< 0.5 mm)!" : "Adjust corners gently until ≤ 0.5 mm"}</div>
          </div>`;
      }
      if (type === "belt") {
        const a = parseFloat(state.calc.hzA) || 0;
        const b = parseFloat(state.calc.hzB) || 0;
        const diff = Math.abs(a - b);
        const inRange = a >= 75 && a <= 100 && b >= 75 && b <= 100 && diff <= 3;
        return `
          <div class="calc-box">
            <strong>Interactive CoreXY Belt Pluck Frequency Matcher</strong>
            <div class="calc-row">
              <div class="calc-field"><label for="calc-hzA">Belt A Span Pitch (Hz)</label><input id="calc-hzA" data-calc="hzA" class="calc-input" type="number" step="1" value="${esc(state.calc.hzA)}"></div>
              <div class="calc-field"><label for="calc-hzB">Belt B Span Pitch (Hz)</label><input id="calc-hzB" data-calc="hzB" class="calc-input" type="number" step="1" value="${esc(state.calc.hzB)}"></div>
            </div>
            <div class="calc-result" style="color:${inRange ? "var(--success)" : "var(--warning)"};">Δf = ${diff.toFixed(1)} Hz · ${inRange ? "PASS — Tension matched (target 80–90 Hz, Δ ≤ 3 Hz)" : "Match both spans within 3 Hz in 75–100 Hz band"}</div>
          </div>`;
      }
      if (type === "vref") {
        const vx = parseFloat(state.calc.vrefX) || 0;
        const vy = parseFloat(state.calc.vrefY) || 0;
        const ix = (vx * 1.77) / 2.5;
        const iy = (vy * 1.77) / 2.5;
        const ok = vx >= 0.75 && vx <= 0.98 && vy >= 0.75 && vy <= 0.98;
        return `
          <div class="calc-box">
            <strong>TMC2209 Vref → RMS Current Calculator (0.11 Ω Rsense)</strong>
            <div class="calc-row">
              <div class="calc-field"><label for="calc-vrefX">Motor A (X) Vref (V DC)</label><input id="calc-vrefX" data-calc="vrefX" class="calc-input" type="number" step="0.01" value="${esc(state.calc.vrefX)}"></div>
              <div class="calc-field"><label for="calc-vrefY">Motor B (Y) Vref (V DC)</label><input id="calc-vrefY" data-calc="vrefY" class="calc-input" type="number" step="0.01" value="${esc(state.calc.vrefY)}"></div>
            </div>
            <div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">X: ${ix.toFixed(2)} A RMS · Y: ${iy.toFixed(2)} A RMS · ${ok ? "PASS — Safe cool desktop range" : "Target 0.85 V DC (~0.95 A RMS)"}</div>
          </div>`;
      }
      if (type === "steps") {
        const mx = parseFloat(state.calc.measX) || 100;
        const my = parseFloat(state.calc.measY) || 100;
        const sx = (80.0 * 100.0) / mx;
        const sy = (80.0 * 100.0) / my;
        return `
          <div class="calc-box">
            <strong>100 mm Calibration Square → FluidNC steps_per_mm Tuner</strong>
            <div class="calc-row">
              <div class="calc-field"><label for="calc-measX">Measured X Width (mm)</label><input id="calc-measX" data-calc="measX" class="calc-input" type="number" step="0.05" value="${esc(state.calc.measX)}"></div>
              <div class="calc-field"><label for="calc-measY">Measured Y Height (mm)</label><input id="calc-measY" data-calc="measY" class="calc-input" type="number" step="0.05" value="${esc(state.calc.measY)}"></div>
            </div>
            <div class="calc-result" style="color:var(--cyan);">New X steps/mm: ${sx.toFixed(3)} · New Y steps/mm: ${sy.toFixed(3)}</div>
          </div>`;
      }
      return "";
    }

    function renderDots() {
      const p = getGlobalProgress();
      if (overallFill) overallFill.style.width = p.pct + "%";
      if (overallText) overallText.textContent = `${p.done} of ${p.total} tasks completed (${p.pct}%)`;
      updateGlobalNavProgress();

      if (!dotsEl) return;
      dotsEl.innerHTML = DATA.slides.map((sl, idx) => {
        const ids = slideCheckIds(sl);
        const doneCount = ids.filter((id) => state.checked[id]).length;
        const cls = [
          "step-dot",
          idx === state.currentSlide ? "is-current" : "",
          doneCount === ids.length && ids.length > 0 ? "is-done" : doneCount > 0 ? "is-partial" : "",
        ].join(" ");
        const sym = doneCount === ids.length && ids.length > 0 ? "✓" : doneCount > 0 ? "◐" : String(idx + 1);
        return `<button type="button" class="${cls}" data-goto="${idx}" title="Step ${idx + 1}: ${esc(sl.title)} (${doneCount}/${ids.length})"><span>${sym}</span><span class="dot-label">${esc(sl.short)}</span></button>`;
      }).join("");
    }

    function renderChecklist(slide) {
      const parts = [];
      if (slide.items && slide.items.length) {
        slide.items.forEach((it) => {
          const chk = !!state.checked[it.id];
          parts.push(`
            <label class="checklist-item ${chk ? "is-done" : ""}">
              <input type="checkbox" data-check-id="${esc(it.id)}" ${chk ? "checked" : ""}>
              <span class="checklist-text">
                <span class="chk-title">${esc(it.title)}</span>
                <span class="chk-sub">${esc(it.sub)}</span>
              </span>
            </label>`);
        });
      }
      if (slide.bomIds && slide.bomIds.length) {
        const sp = getBomSpendStats();
        parts.push(`<div class="muted" style="font-size:0.78rem;margin:4px 0 2px;"><strong>Polish Shopping Progress:</strong> Core ${sp.boughtCore.toFixed(2)} / ${sp.totalCore.toFixed(2)} PLN · Optional v2 ${sp.boughtOpt.toFixed(2)} / ${sp.totalOpt.toFixed(2)} PLN</div>`);
        slide.bomIds.forEach((bid) => {
          const r = DATA.bom.find((x) => x.id === bid);
          if (!r) return;
          const cid = bomCheckId(r.id);
          const chk = !!state.checked[cid];
          const bCls = r.tag === "CORE_UNCHANGING" ? "badge-core" : r.tag === "PRINTED_BAMBU_A1" ? "badge-print" : "badge-v2";
          const bTxt = r.tag === "CORE_UNCHANGING" ? "CORE" : r.tag === "PRINTED_BAMBU_A1" ? "PETG" : "V2 OPT";
          parts.push(`
            <label class="checklist-item ${chk ? "is-done" : ""}">
              <input type="checkbox" data-check-id="${esc(cid)}" ${chk ? "checked" : ""}>
              <span class="checklist-text">
                <span class="chk-title">${esc(r.id)} · ${esc(r.name)} (${r.qty} ${esc(r.unit)})</span>
                <span class="chk-sub">${esc(r.spec)} · <strong>${r.totalPln.toFixed(2)} PLN</strong></span>
                <span class="chk-meta">
                  <span class="badge ${bCls}">${bTxt}</span>
                  <button class="btn btn-sm" type="button" data-copy-inline="${esc(r.query)}">Copy PL Query</button>
                </span>
              </span>
            </label>`);
        });
      }
      if (slide.stlIds && slide.stlIds.length) {
        parts.push(`<div class="muted" style="font-size:0.78rem;margin:6px 0 2px;"><strong>18 Individual Printable STLs (synced with Overview):</strong></div>`);
        slide.stlIds.forEach((sid) => {
          const s = DATA.stls.find((x) => x.id === sid);
          if (!s) return;
          const cid = stlCheckId(s.id);
          const chk = !!state.checked[cid];
          parts.push(`
            <label class="checklist-item ${chk ? "is-done" : ""}">
              <input type="checkbox" data-check-id="${esc(cid)}" ${chk ? "checked" : ""}>
              <span class="checklist-text">
                <span class="chk-title">${esc(s.filename)}</span>
                <span class="chk-sub">${esc(s.desc)} (${s.dx}×${s.dy}×${s.dz} mm · ${s.vol_cm3} cm³)</span>
                <span class="chk-meta">
                  <span class="badge badge-print">${esc(s.plate)}</span>
                  <a class="btn btn-sm" href="${esc(s.file)}" download onclick="event.stopPropagation()">Download STL</a>
                </span>
              </span>
            </label>`);
        });
      }
      return parts.join("");
    }

    function renderSlide() {
      const idx = state.currentSlide;
      const sl = DATA.slides[idx];
      const ids = slideCheckIds(sl);
      const doneCount = ids.filter((id) => state.checked[id]).length;
      const allDone = ids.length > 0 && doneCount === ids.length;
      const callCls = sl.callout
        ? (sl.callout.type === "danger" ? "callout callout-danger" : sl.callout.type === "warn" ? "callout callout-warn" : "callout")
        : "";

      if (prevSide) prevSide.disabled = idx === 0;
      if (nextSide) nextSide.disabled = idx === DATA.slides.length - 1;
      history.replaceState(null, "", `#step-${idx + 1}`);

      stageEl.innerHTML = `
        <article class="slide-card">
          <div class="slide-meta">
            <div class="btn-row">
              <span class="badge badge-print">Page ${idx + 1} of ${DATA.slides.length}</span>
              <span class="badge badge-core">${esc(sl.phase)}</span>
              <span class="badge" style="background:var(--card-2);color:var(--muted);">${esc(sl.time)}</span>
            </div>
            <div class="btn-row">
              <span class="badge ${allDone ? "badge-ok" : "badge-warn"}">${doneCount} / ${ids.length} checked</span>
              <button type="button" class="btn btn-sm" id="btn-check-slide">${allDone ? "Uncheck Page" : "Check All on Page"}</button>
            </div>
          </div>

          <div>
            <h2>${esc(sl.title)}</h2>
            <p class="lead" style="font-size:0.94rem;">${esc(sl.summary)}</p>
          </div>

          ${sl.callout ? `<div class="${callCls}"><strong>${esc(sl.callout.title)}:</strong> ${esc(sl.callout.text)}</div>` : ""}

          ${(sl.downloads && sl.downloads.length) || sl.copySnippet ? `
            <div class="btn-row">
              ${(sl.downloads || []).map((d) => `<a class="btn btn-sm" href="${esc(d.file)}" download>↓ ${esc(d.label)}</a>`).join("")}
              ${sl.copySnippet ? `<button class="btn btn-primary btn-sm" type="button" data-copy-inline="${esc(sl.copySnippet.text)}">${esc(sl.copySnippet.label)}</button>` : ""}
            </div>` : ""}

          <div class="slide-body-grid">
            <div class="checklist-group">
              ${renderChecklist(sl)}
            </div>
            <div style="display:flex;flex-direction:column;gap:14px;">
              <figure class="slide-visual" style="margin:0;">
                <img src="${esc(sl.image)}" alt="${esc(sl.title)}" data-zoomable>
                <figcaption>${esc(sl.caption)}</figcaption>
              </figure>
              ${sl.calculator ? renderCalculator(sl.calculator) : ""}
              <div>
                <label for="slide-notes" style="display:block;font-size:0.74rem;font-weight:700;color:var(--muted);margin-bottom:4px;">Personal Builder Notes (auto-saved in localStorage)</label>
                <textarea id="slide-notes" class="notes-area" placeholder="Record measurements, tweaks, seller order numbers, or filament batch here...">${esc(state.notes[sl.id] || "")}</textarea>
              </div>
            </div>
          </div>

          <div class="carousel-footer">
            <button type="button" class="btn" id="footer-prev" ${idx === 0 ? "disabled" : ""}>← Previous Step</button>
            <span class="muted" style="font-size:0.8rem;">Tip: use ← / → arrow keys or swipe left/right</span>
            <button type="button" class="btn btn-primary" id="footer-next" ${idx === DATA.slides.length - 1 ? "disabled" : ""}>${idx === DATA.slides.length - 1 ? "Finished!" : "Next Step →"}</button>
          </div>
        </article>`;

      const fp = document.getElementById("footer-prev");
      const fn = document.getElementById("footer-next");
      fp && fp.addEventListener("click", () => goSlide(state.currentSlide - 1));
      fn && fn.addEventListener("click", () => goSlide(state.currentSlide + 1));

      const checkSlideBtn = document.getElementById("btn-check-slide");
      checkSlideBtn && checkSlideBtn.addEventListener("click", () => {
        const targetVal = !allDone;
        ids.forEach((id) => { state.checked[id] = targetVal; });
        saveState();
        renderDots();
        renderSlide();
        toast(targetVal ? "Marked all items on this page done!" : "Cleared checkboxes on this page.");
      });

      const notesEl = document.getElementById("slide-notes");
      notesEl && notesEl.addEventListener("input", () => {
        state.notes[sl.id] = notesEl.value;
        saveState();
      });

      renderDots();
    }

    function goSlide(nextIdx) {
      const clamped = Math.max(0, Math.min(DATA.slides.length - 1, nextIdx));
      if (clamped === state.currentSlide) return;
      state.currentSlide = clamped;
      saveState();
      renderSlide();
      window.scrollTo({ top: Math.max(0, document.querySelector(".stepper-shell").offsetTop - 74), behavior: "smooth" });
    }

    prevSide && prevSide.addEventListener("click", () => goSlide(state.currentSlide - 1));
    nextSide && nextSide.addEventListener("click", () => goSlide(state.currentSlide + 1));

    dotsEl && dotsEl.addEventListener("click", (e) => {
      const b = e.target.closest("[data-goto]");
      if (b) goSlide(parseInt(b.getAttribute("data-goto"), 10));
    });

    stageEl.addEventListener("change", (e) => {
      const el = e.target;
      if (el && el.dataset && el.dataset.checkId) {
        state.checked[el.dataset.checkId] = el.checked;
        saveState();
        renderSlide();
      }
    });

    stageEl.addEventListener("input", (e) => {
      const el = e.target;
      if (el && el.dataset && el.dataset.calc) {
        state.calc[el.dataset.calc] = el.value;
        saveState();
        // Update live result box without losing input focus!
        const box = el.closest(".calc-box");
        const res = box && box.querySelector(".calc-result");
        if (res) {
          const type = DATA.slides[state.currentSlide].calculator;
          const tmp = document.createElement("div");
          tmp.innerHTML = renderCalculator(type);
          const fresh = tmp.querySelector(".calc-result");
          if (fresh) { res.innerHTML = fresh.innerHTML; res.style.color = fresh.style.color; }
        }
      }
    });

    stageEl.addEventListener("click", (e) => {
      const cb = e.target.closest("[data-copy-inline]");
      if (cb) {
        e.preventDefault();
        e.stopPropagation();
        copyText(cb.getAttribute("data-copy-inline"), "Copied to clipboard!");
      }
    });

    // Keyboard Left/Right navigation (skip inside text inputs/textareas)
    document.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "ArrowLeft") goSlide(state.currentSlide - 1);
      if (e.key === "ArrowRight") goSlide(state.currentSlide + 1);
    });

    // Touch swipe left/right
    let touchX = 0, touchY = 0;
    stageEl.addEventListener("touchstart", (e) => {
      touchX = e.changedTouches[0].clientX;
      touchY = e.changedTouches[0].clientY;
    }, { passive: true });
    stageEl.addEventListener("touchend", (e) => {
      const dx = e.changedTouches[0].clientX - touchX;
      const dy = e.changedTouches[0].clientY - touchY;
      if (Math.abs(dx) > 64 && Math.abs(dx) > Math.abs(dy) * 1.4) {
        goSlide(dx < 0 ? state.currentSlide + 1 : state.currentSlide - 1);
      }
    }, { passive: true });

    // Utilities: Next incomplete, Export, Import, Reset
    const btnResume = document.getElementById("btn-next-incomplete");
    btnResume && btnResume.addEventListener("click", () => {
      const target = DATA.slides.findIndex((sl) => slideCheckIds(sl).some((id) => !state.checked[id]));
      if (target >= 0) { goSlide(target); toast(`Jumped to Step ${target + 1}`); }
      else toast("Every single checklist item is complete!");
    });

    const btnExport = document.getElementById("btn-export-progress");
    btnExport && btnExport.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "a1-plot-progress.json"; a.click();
      URL.revokeObjectURL(url);
      toast("Exported progress JSON!");
    });

    const impInput = document.getElementById("input-import-progress");
    const btnImport = document.getElementById("btn-import-progress");
    btnImport && impInput && btnImport.addEventListener("click", () => impInput.click());
    impInput && impInput.addEventListener("change", () => {
      const file = impInput.files && impInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = JSON.parse(String(reader.result));
          localStorage.setItem(STORAGE_KEY, JSON.stringify(parsed));
          state = loadState();
          applyTheme();
          renderSlide();
          toast("Progress imported!");
        } catch (_) {
          toast("Invalid progress JSON file.");
        }
      };
      reader.readAsText(file);
    });

    const btnReset = document.getElementById("btn-reset-progress");
    btnReset && btnReset.addEventListener("click", () => {
      if (!confirm("Reset all ticked checkboxes, calculator entries, and builder notes in localStorage?")) return;
      state = structuredClone(DEFAULT_STATE);
      saveState();
      applyTheme();
      renderSlide();
      toast("Progress reset.");
    });

    renderSlide();
  }

  document.addEventListener("DOMContentLoaded", () => {
    initSharedNav();
    initOverviewPage();
    initInstructionsPage();
  });
})();
