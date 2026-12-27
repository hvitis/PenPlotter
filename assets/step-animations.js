/* ============================================================================
   A1-Plot CoreXY — White Architectural 3D Visualizers & Slow Step Animators
   - initHeroArch3D: Overview hero 3D drafting preview (A3 <-> A2, 90° <-> 55°)
   - initPlate3mfPreview: Interactive Bambu Lab A1 .3mf 2-plate bed inspector
   - initStep3DPlan: Deliberate ~16s slow-motion 3D choreographies for ALL 12
     steps (including detailed step-6 carriage/eccentric/X-bridge assembly &
     realistic step-9 1:1 in-plotter cable routing with dynamic umbilical flex).
   Zero external dependencies — crisp HTML5 Canvas blueprint rendering.
   ============================================================================ */
(function () {
  "use strict";

  const BG = "#f8fafc";
  const GRID = "#e2e8f0";
  const INK = "#1e293b";
  const BLUE = "#2563eb";
  const BLUE_DARK = "#1d4ed8";
  const BLUE_SOFT = "#93c5fd";
  const SLATE = "#cbd5e1";
  const SLATE_DARK = "#64748b";
  const DARK_HW = "#334155";
  const GREEN = "#16a34a";
  const AMBER = "#d97706";
  const RED = "#dc2626";
  const PURPLE = "#6366f1";

  function clamp01(v) { return Math.max(0, Math.min(1, v)); }
  function smooth(t) { t = clamp01(t); return t * t * (3 - 2 * t); }
  function seg(t, a, b) { return smooth((t - a) / Math.max(1e-5, b - a)); }
  function lerp(a, b, f) { return a + (b - a) * f; }

  function shadeHex(hex, f) {
    const n = parseInt(hex.slice(1), 16);
    const r = Math.min(255, Math.max(0, Math.round(((n >> 16) & 255) * f)));
    const g = Math.min(255, Math.max(0, Math.round(((n >> 8) & 255) * f)));
    const b = Math.min(255, Math.max(0, Math.round((n & 255) * f)));
    return `rgb(${r},${g},${b})`;
  }

  function createEngine(canvas, initialCam) {
    const ctx = canvas.getContext("2d");
    const cam = Object.assign({ yaw: -0.62, pitch: 0.62, zoom: 0.65, focus: [0, 0, 24], dragging: false, lx: 0, ly: 0 }, initialCam);

    canvas.addEventListener("pointerdown", (e) => {
      cam.dragging = true; cam.lx = e.clientX; cam.ly = e.clientY;
      canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener("pointermove", (e) => {
      if (!cam.dragging) return;
      cam.yaw += (e.clientX - cam.lx) * 0.007;
      cam.pitch = Math.max(0.08, Math.min(1.55, cam.pitch + (e.clientY - cam.ly) * 0.007));
      cam.lx = e.clientX; cam.ly = e.clientY;
    });
    canvas.addEventListener("pointerup", () => { cam.dragging = false; });
    canvas.addEventListener("wheel", (e) => {
      e.preventDefault();
      cam.zoom = Math.max(0.28, Math.min(4.0, cam.zoom * (e.deltaY < 0 ? 1.1 : 0.91)));
    }, { passive: false });

    function sizeCanvas() {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) return null;
      const cw = Math.round(rect.width * dpr), ch = Math.round(rect.height * dpr);
      if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = BG;
      ctx.fillRect(0, 0, rect.width, rect.height);
      return { w: rect.width, h: rect.height };
    }

    function project(x, y, z, w, h) {
      const dx = x - cam.focus[0], dy = y - cam.focus[1], dz = z - cam.focus[2];
      const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
      const x1 = dx * cy - dy * sy, y1 = dx * sy + dy * cy;
      const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
      const y2 = y1 * cp - dz * sp, z2 = y1 * sp + dz * cp;
      const s = cam.zoom * (1500 / (1500 + y2 * 0.45));
      return { sx: w * 0.5 + x1 * s, sy: h * 0.5 + 8 - z2 * s, depth: y2 };
    }

    function drawDeskGrid(xMin, xMax, yMin, yMax, step, w, h, z = 0) {
      const q = [[xMin,yMin,z],[xMax,yMin,z],[xMax,yMax,z],[xMin,yMax,z]].map((p) => project(p[0],p[1],p[2],w,h));
      ctx.beginPath(); q.forEach((pt, i) => i ? ctx.lineTo(pt.sx, pt.sy) : ctx.moveTo(pt.sx, pt.sy)); ctx.closePath();
      ctx.fillStyle = "#ffffff"; ctx.fill();
      ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 1.0; ctx.stroke();
      ctx.beginPath();
      for (let gx = Math.ceil(xMin / step) * step; gx <= xMax; gx += step) {
        const a = project(gx, yMin, z, w, h), b = project(gx, yMax, z, w, h);
        ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy);
      }
      for (let gy = Math.ceil(yMin / step) * step; gy <= yMax; gy += step) {
        const a = project(xMin, gy, z, w, h), b = project(xMax, gy, z, w, h);
        ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy);
      }
      ctx.strokeStyle = GRID; ctx.lineWidth = 0.7; ctx.stroke();
    }

    function addBox(polys, cx, cy, cz, sx, sy, sz, color, alpha = 1.0, stroke = "rgba(15,23,42,0.32)") {
      const nx = Math.max(1, Math.ceil(sx / 90)), ny = Math.max(1, Math.ceil(sy / 90));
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
            [[4,5,6,7], 1.10, true],
            [[0,1,5,4], 0.96, iy === 0],
            [[1,2,6,5], 0.88, ix === nx - 1],
            [[3,0,4,7], 1.02, ix === 0],
            [[2,3,7,6], 0.83, iy === ny - 1],
            [[0,3,2,1], 0.76, true],
          ];
          for (const [idx, sh, show] of faces) {
            if (show) polys.push({ t: "p", pts: idx.map((i) => v[i]), fill: shadeHex(color, sh), alpha, stroke });
          }
        }
      }
    }

    function addCyl(polys, cx, cy, z0, z1, r, color, segs = 12, alpha = 1.0) {
      const top = [], bot = [];
      for (let i = 0; i < segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        bot.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r, z0]);
        top.push([cx + Math.cos(a) * r, cy + Math.sin(a) * r, z1]);
      }
      for (let i = 0; i < segs; i++) {
        const j = (i + 1) % segs;
        polys.push({ t: "p", pts: [bot[i], bot[j], top[j], top[i]], fill: shadeHex(color, 0.86 + 0.2 * Math.cos((i / segs) * 6.28 + 0.8)), alpha, stroke: "rgba(15,23,42,0.2)" });
      }
      polys.push({ t: "p", pts: top, fill: shadeHex(color, 1.08), alpha, stroke: "rgba(15,23,42,0.28)" });
    }

    function addCylX(polys, x0, x1, cy, cz, r, color, segs = 10, alpha = 1.0) {
      const a0 = [], a1 = [];
      for (let i = 0; i < segs; i++) {
        const a = (i / segs) * Math.PI * 2;
        a0.push([x0, cy + Math.cos(a) * r, cz + Math.sin(a) * r]);
        a1.push([x1, cy + Math.cos(a) * r, cz + Math.sin(a) * r]);
      }
      for (let i = 0; i < segs; i++) {
        const j = (i + 1) % segs;
        polys.push({ t: "p", pts: [a0[i], a0[j], a1[j], a1[i]], fill: shadeHex(color, 0.85 + 0.2 * Math.sin((i / segs) * 6.28)), alpha, stroke: "rgba(15,23,42,0.22)" });
      }
      polys.push({ t: "p", pts: a1, fill: shadeHex(color, 1.08), alpha, stroke: "rgba(15,23,42,0.28)" });
    }

    function addLine(lines, p1, p2, color, lw = 2.0, alpha = 1.0, dash = null) {
      const n = Math.max(1, Math.ceil(Math.hypot(p2[0]-p1[0], p2[1]-p1[1], p2[2]-p1[2]) / 65));
      for (let i = 0; i < n; i++) {
        const a = i / n, b = (i + 1) / n;
        lines.push({
          t: "l",
          p1: [lerp(p1[0],p2[0],a), lerp(p1[1],p2[1],a), lerp(p1[2],p2[2],a)],
          p2: [lerp(p1[0],p2[0],b), lerp(p1[1],p2[1],b), lerp(p1[2],p2[2],b)],
          color, lw, alpha, dash,
        });
      }
    }

    function bezierPt(p0, p1, p2, p3, t) {
      const u = 1 - t;
      return [
        u*u*u*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t*t*t*p3[0],
        u*u*u*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t*t*t*p3[1],
        u*u*u*p0[2] + 3*u*u*t*p1[2] + 3*u*t*t*p2[2] + t*t*t*p3[2],
      ];
    }

    function addWire(lines, p0, p1, p2, p3, color, lw = 2.6, alpha = 1.0, pulsePhase = -1, prog = 1.0, tNow = 0) {
      const segs = 18;
      const maxS = Math.max(0, Math.floor(segs * clamp01(prog)));
      let prev = bezierPt(p0, p1, p2, p3, 0);
      for (let i = 1; i <= maxS; i++) {
        const cur = bezierPt(p0, p1, p2, p3, i / segs);
        lines.push({ t: "w", p1: prev, p2: cur, color, lw, alpha });
        prev = cur;
      }
      if (pulsePhase >= 0 && prog > 0.9 && alpha > 0.5) {
        const tp = ((tNow * 0.45 + pulsePhase) % 1 + 1) % 1;
        lines.push({ t: "d", pt: bezierPt(p0, p1, p2, p3, tp), color, r: lw + 1.5 });
      }
    }

    function flush(polys, lines, labels, w, h) {
      const draw = [];
      for (const p of polys) {
        const pr = p.pts.map((pt) => project(pt[0], pt[1], pt[2], w, h));
        if (pr.length >= 3) {
          const ux = pr[1].sx - pr[0].sx, uy = pr[1].sy - pr[0].sy;
          const vx = pr[2].sx - pr[0].sx, vy = pr[2].sy - pr[0].sy;
          if (ux * vy - uy * vx >= 0) continue;
        }
        draw.push({ t: "p", pr, fill: p.fill, alpha: p.alpha, stroke: p.stroke, d: pr.reduce((a, q) => a + q.depth, 0) / pr.length });
      }
      for (const l of lines) {
        if (l.t === "d") {
          const q = project(l.pt[0], l.pt[1], l.pt[2], w, h);
          draw.push({ t: "d", q, color: l.color, r: l.r, d: q.depth - 10 });
        } else {
          const q1 = project(l.p1[0], l.p1[1], l.p1[2], w, h);
          const q2 = project(l.p2[0], l.p2[1], l.p2[2], w, h);
          draw.push({ t: l.t, q1, q2, color: l.color, lw: l.lw, alpha: l.alpha, dash: l.dash, d: (q1.depth + q2.depth) * 0.5 - 4 });
        }
      }
      draw.sort((a, b) => b.d - a.d);
      for (const it of draw) {
        if (it.t === "p") {
          ctx.save(); ctx.globalAlpha = it.alpha;
          ctx.beginPath(); it.pr.forEach((q, i) => i ? ctx.lineTo(q.sx, q.sy) : ctx.moveTo(q.sx, q.sy));
          ctx.closePath(); ctx.fillStyle = it.fill; ctx.fill();
          ctx.strokeStyle = it.stroke; ctx.lineWidth = 0.6; ctx.stroke();
          ctx.restore();
        } else if (it.t === "w") {
          ctx.save(); ctx.globalAlpha = it.alpha;
          ctx.beginPath(); ctx.moveTo(it.q1.sx, it.q1.sy); ctx.lineTo(it.q2.sx, it.q2.sy);
          ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = it.lw + 2.0; ctx.lineCap = "round"; ctx.stroke();
          ctx.beginPath(); ctx.moveTo(it.q1.sx, it.q1.sy); ctx.lineTo(it.q2.sx, it.q2.sy);
          ctx.strokeStyle = it.color; ctx.lineWidth = it.lw; ctx.lineCap = "round"; ctx.stroke();
          ctx.restore();
        } else if (it.t === "l") {
          ctx.save(); ctx.globalAlpha = it.alpha;
          if (it.dash) ctx.setLineDash(it.dash);
          ctx.beginPath(); ctx.moveTo(it.q1.sx, it.q1.sy); ctx.lineTo(it.q2.sx, it.q2.sy);
          ctx.strokeStyle = it.color; ctx.lineWidth = it.lw; ctx.stroke();
          ctx.restore();
        } else {
          ctx.save();
          ctx.beginPath(); ctx.arc(it.q.sx, it.q.sy, it.r, 0, Math.PI * 2);
          ctx.fillStyle = "#ffffff"; ctx.fill();
          ctx.lineWidth = 1.8; ctx.strokeStyle = it.color; ctx.stroke();
          ctx.restore();
        }
      }
      // Architectural leader-line callouts (clamped inside canvas bounds)
      for (const [pt3, dx, dy, text, col = BLUE_DARK, al = 1.0] of labels) {
        const q = project(pt3[0], pt3[1], pt3[2], w, h);
        ctx.save(); ctx.globalAlpha = al;
        ctx.font = "700 10px ui-monospace, SFMono-Regular, Menlo, monospace";
        const tw = ctx.measureText(text).width + 12;
        const rx = q.sx + dx;
        const ry = Math.max(40, Math.min(h - 28, q.sy + dy));
        const bx = Math.max(8, Math.min(w - tw - 8, dx >= 0 ? rx : rx - tw));
        const ax = dx >= 0 ? bx : bx + tw;
        ctx.beginPath(); ctx.moveTo(q.sx, q.sy); ctx.lineTo(ax, ry);
        ctx.strokeStyle = col; ctx.lineWidth = 0.9; ctx.stroke();
        ctx.beginPath(); ctx.arc(q.sx, q.sy, 2.6, 0, Math.PI * 2);
        ctx.fillStyle = col; ctx.fill();
        ctx.fillStyle = "rgba(255,255,255,0.94)"; ctx.strokeStyle = col; ctx.lineWidth = 0.85;
        ctx.beginPath();
        if (typeof ctx.roundRect === "function") {
          ctx.roundRect(bx, ry - 8.5, tw, 17, 3);
        } else {
          ctx.rect(bx, ry - 8.5, tw, 17);
        }
        ctx.fill(); ctx.stroke();
        ctx.fillStyle = INK; ctx.textBaseline = "middle";
        ctx.fillText(text, bx + 6, ry);
        ctx.restore();
      }
    }

    return { ctx, cam, sizeCanvas, project, drawDeskGrid, addBox, addCyl, addCylX, addLine, addWire, flush };
  }

  // Reusable architectural frame helper (v1 Gantry)
  function drawBaseFrame(eng, polys, isA2, alphaRail = 1.0, alphaCorner = 1.0) {
    const fD = isA2 ? 800 : 500;
    const fY = -(fD / 2 + 10), rY = fD / 2 + 10;
    eng.addBox(polys, -280, 0, 24, 20, fD, 20, SLATE, alphaRail);
    eng.addBox(polys,  280, 0, 24, 20, fD, 20, SLATE, alphaRail);
    eng.addBox(polys, 0, fY, 24, 580, 20, 20, SLATE, alphaRail);
    eng.addBox(polys, 0, rY, 24, 580, 20, 20, SLATE, alphaRail);
    [-1, 1].forEach((s) => {
      eng.addBox(polys, s * 280, rY, 25, 62, 58, 48, BLUE, alphaCorner);
      eng.addBox(polys, s * 280, fY, 34, 56, 52, 68, BLUE, alphaCorner);
    });
    return { fD, fY, rY };
  }

  // Reusable AxiDraw A2 Cantilever base helper (900mm 4040 + pedestals + center foot + 800mm MGN12H)
  function drawAxiDrawBase(eng, polys, alphaBeam = 1.0, alphaPed = 1.0, showRail = true) {
    // 4040 V-Slot rear beam (Y = 290, Z = 6..46, centered at Z = 26)
    eng.addBox(polys, 0, 290, 26, 900, 40, 40, SLATE, alphaBeam);
    if (showRail) {
      eng.addBox(polys, 0, 280, 50, 800, 12, 8, SLATE_DARK, alphaBeam);
    }
    // Left & Right anti-tip motor pedestals + NEMA 17 bays
    [-1, 1].forEach((s) => {
      eng.addBox(polys, s * 432, 294, 6, 62, 146, 12, BLUE, alphaPed);
      eng.addBox(polys, s * 432, 310, 31, 56, 94, 40, BLUE, alphaPed);
      eng.addBox(polys, s * 432, 333, 26, 40, 40, 38, DARK_HW, alphaPed);
      eng.addCyl(polys, s * 432, 333, 46, 67, 7.0, "#e2e8f0", 10, alphaPed);
    });
    // Mid-span center anti-sag foot
    eng.addBox(polys, 0, 292, 5, 44, 136, 10, BLUE, alphaPed);
    eng.addBox(polys, 0, 290, 20, 40, 54, 32, BLUE, alphaPed);
  }

  // Reusable single-plane (Z=60) zero-crossing AxiDraw CoreXY belt renderer
  function drawAxiDrawBelt(eng, lines, hx, armFrontY, armRearY, col = BLUE_DARK, frac = 1.0) {
    const segs = [
      [[hx - 18, armFrontY - 4, 60], [hx - 18, 320, 60]],
      [[hx - 24, 326.5, 60], [-432, 326.5, 60]],
      [[-432, 339.5, 60], [hx - 24, 339.5, 60]],
      [[hx - 18, 346, 60], [hx - 18, armRearY + 18, 60]],
      [[hx - 12, armRearY + 24, 60], [hx + 12, armRearY + 24, 60]],
      [[hx + 18, armRearY + 18, 60], [hx + 18, 346, 60]],
      [[hx + 24, 339.5, 60], [432, 339.5, 60]],
      [[432, 326.5, 60], [hx + 24, 326.5, 60]],
      [[hx + 18, 320, 60], [hx + 18, armFrontY - 4, 60]],
    ];
    const n = Math.floor(segs.length * clamp01(frac));
    for (let i = 0; i < n; i++) {
      eng.addLine(lines, segs[i][0], segs[i][1], col, 2.3);
    }
  }

  // =========================================================================
  // 1B. HERO ARCHITECTURAL 3D PREVIEW — A2-AXIDRAW COREXY CANTILEVER
  // =========================================================================
  function initHeroAxiDrawA2(langGetter, ctrlGetter) {
    const canvas = document.getElementById("hero-cad-canvas");
    if (!canvas) return;
    const eng = createEngine(canvas, { yaw: -0.60, pitch: 0.58, zoom: 0.48, focus: [0, 80, 42] });
    const vs = { isAngled: false, playing: true, t: 0.7, follow: null };

    const bIso = document.getElementById("v3d-iso");
    const bTop = document.getElementById("v3d-top");
    const bCar = document.getElementById("v3d-car");
    const bHead = document.getElementById("v3d-head");
    const bAng = document.getElementById("v3d-angle");
    const bAnim = document.getElementById("v3d-anim");
    const hMode = document.getElementById("v3d-hud-mode");
    const hCoords = document.getElementById("v3d-hud-coords");

    function setView(m) {
      [bIso, bTop, bCar, bHead].forEach((b) => b && b.classList.remove("active"));
      vs.follow = null;
      if (m === "top") { bTop && bTop.classList.add("active"); eng.cam.yaw = 0; eng.cam.pitch = 1.53; eng.cam.zoom = 0.42; eng.cam.focus = [0, 100, 30]; }
      else if (m === "car") { bCar && bCar.classList.add("active"); eng.cam.yaw = -0.52; eng.cam.pitch = 0.48; eng.cam.zoom = 1.35; vs.follow = "car"; }
      else if (m === "head") { bHead && bHead.classList.add("active"); eng.cam.yaw = -0.50; eng.cam.pitch = 0.40; eng.cam.zoom = 1.65; vs.follow = "head"; }
      else { bIso && bIso.classList.add("active"); eng.cam.yaw = -0.60; eng.cam.pitch = 0.58; eng.cam.zoom = 0.48; eng.cam.focus = [0, 80, 42]; }
    }
    bIso && bIso.addEventListener("click", () => setView("iso"));
    bTop && bTop.addEventListener("click", () => setView("top"));
    bCar && bCar.addEventListener("click", () => setView("car"));
    bHead && bHead.addEventListener("click", () => setView("head"));
    bAng && bAng.addEventListener("click", () => {
      vs.isAngled = !vs.isAngled;
      const pl = langGetter() === "pl";
      bAng.textContent = vs.isAngled ? (pl ? "Pisak: 55° skośny" : "Pen: 55° Angled") : (pl ? "Pisak: 90° pion" : "Pen: 90° Collet");
      bAng.classList.toggle("active", vs.isAngled);
    });
    bAnim && bAnim.addEventListener("click", () => {
      vs.playing = !vs.playing;
      const pl = langGetter() === "pl";
      bAnim.textContent = vs.playing ? (pl ? "Pauza" : "Pause") : (pl ? "Start" : "Play");
      bAnim.classList.toggle("active", vs.playing);
    });

    function frame() {
      if (!canvas.isConnected) return;
      const sz = eng.sizeCanvas();
      if (!sz) { requestAnimationFrame(frame); return; }
      if (vs.playing) vs.t += 0.009;
      const a = vs.t * 1.1;
      const wx = Math.cos(a) * 165 + Math.cos(a * 3) * 42;
      const tipY = Math.sin(a) * 115 + Math.sin(a * 2) * 32 - 38;
      const zLift = Math.sin(a * 2) > 0.85 ? 11 : 0;
      const armFrontY = tipY + 28;
      const armRearY = armFrontY + 640;
      const armMidY = (armFrontY + armRearY) / 2;

      if (vs.follow === "car") eng.cam.focus = [wx, 300, 72];
      else if (vs.follow === "head") eng.cam.focus = [wx, tipY + 12, 54];

      if (hMode) hMode.textContent = "A2-AxiDraw CoreXY · 594×420 mm";
      if (hCoords) hCoords.textContent = `X:${(305 + wx).toFixed(1)} Y:${(182 - tipY).toFixed(1)} Z:${zLift ? "UP" : "DOWN"}`;

      eng.drawDeskGrid(-520, 520, -320, 620, 100, sz.w, sz.h, 0);
      const polys = [], lines = [];

      // Unobstructed 3-sided ISO A2 Landscape Paper (594 x 420 mm @ Y = -248..+172)
      eng.addBox(polys, 0, -38, 0.4, 594, 420, 0.6, "#ffffff", 1.0, "#94a3b8");
      for (let i = 1; i <= 180; i++) {
        const u0 = ((i - 1) / 180) * 6.283, u1 = (i / 180) * 6.283;
        if (Math.sin(u1 * 2) > 0.84) continue;
        eng.addLine(lines,
          [Math.cos(u0)*165 + Math.cos(u0*3)*42, Math.sin(u0)*115 + Math.sin(u0*2)*32 - 38, 0.9],
          [Math.cos(u1)*165 + Math.cos(u1*3)*42, Math.sin(u1)*115 + Math.sin(u1*2)*32 - 38, 0.9],
          BLUE_DARK, 1.4);
      }

      drawAxiDrawBase(eng, polys, 1.0, 1.0, true);
      // Rear electronics case (Green MKS DLC32 vs Blue Uno + Red CNC Shield v3 + 5V Buck!)
      const isArd = ctrlGetter && ctrlGetter() === "arduino_cnc_v3";
      eng.addBox(polys, -190, 364, isArd ? 22 : 16, 120, 88, isArd ? 44 : 32, DARK_HW);
      if (isArd) {
        eng.addBox(polys, -210, 364, 46, 68, 53, 4, "#dc2626");
        eng.addBox(polys, -154, 376, 42, 22, 17, 4, GREEN);
      } else {
        eng.addBox(polys, -190, 364, 33, 108, 78, 3, GREEN);
      }
      eng.addBox(polys, -355, 390, 14, 48, 108, 28, DARK_HW);

      // Twin MGN12H X-blocks + Central X-Carriage + 4 turning idlers + Twin MGN12H Y-blocks
      [-52, 52].forEach((sx) => eng.addBox(polys, wx + sx, 280, 54, 44, 27, 10, GREEN));
      eng.addBox(polys, wx, 300, 71, 142, 106, 8, BLUE);
      [-24, 24].forEach((sx) => [320, 346].forEach((iy) => eng.addCyl(polys, wx + sx, iy, 56, 64, 7.5, SLATE, 10)));
      [260, 340].forEach((yy) => eng.addBox(polys, wx, yy, 80, 27, 44, 10, GREEN));

      // Sliding 640 mm 2040 upright cantilever Y-arm + 600 mm MGN12 Y-rail + Rear Tail Cap
      eng.addBox(polys, wx, armMidY, 84, 12, 600, 8, SLATE_DARK);
      eng.addBox(polys, wx, armMidY, 108, 20, 640, 40, "#cbd5e1");
      eng.addBox(polys, wx, armRearY + 8, 90, 38, 16, 70, BLUE);
      [-12, 12].forEach((sx) => eng.addCyl(polys, wx + sx, armRearY + 18, 56, 64, 7.2, SLATE, 10));

      // Single-plane zero-crossing AxiDraw CoreXY belt (Z = 60)
      drawAxiDrawBelt(eng, lines, wx, armFrontY, armRearY, BLUE_DARK, 1.0);

      // Cantilever Nose Z-Head + Shared twin 6mm shafts + MG90S + LM6UU Z-slider + pen!
      eng.addBox(polys, wx, armFrontY - 6, 74, 62, 12, 98, BLUE);
      eng.addBox(polys, wx + 26, armFrontY - 22, 48, 13, 22, 22, "#0284c7");
      eng.addCyl(polys, wx - 11, armFrontY - 20, 12, 90, 3.0, "#e2e8f0", 8);
      eng.addCyl(polys, wx + 11, armFrontY - 20, 12, 90, 3.0, "#e2e8f0", 8);
      eng.addBox(polys, wx, armFrontY - 24, 42 + zLift, 36, 18, 30, "#ea580c");
      if (!vs.isAngled) {
        eng.addBox(polys, wx, tipY, 36 + zLift, 26, 22, 24, BLUE);
        eng.addCyl(polys, wx, tipY, 2 + zLift, 118 + zLift, 5.2, DARK_HW, 10);
      } else {
        for (let s = 0; s < 6; s++) {
          const f = s / 5;
          eng.addBox(polys, wx, tipY + f * 34, 4 + zLift + f * 66, 10, 11, 13, s >= 4 ? BLUE_DARK : DARK_HW);
        }
      }

      eng.flush(polys, lines, [], sz.w, sz.h);
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // =========================================================================
  // 1. HERO ARCHITECTURAL 3D PREVIEW (index.html)
  // =========================================================================
  function initHeroArch3D(langGetter) {
    const canvas = document.getElementById("hero-cad-canvas");
    if (!canvas) return;
    const eng = createEngine(canvas, { yaw: -0.62, pitch: 0.62, zoom: 0.62, focus: [0, 0, 26] });
    const vs = { isA2: false, isAngled: false, playing: true, t: 1.0 };

    const bIso = document.getElementById("v3d-iso");
    const bTop = document.getElementById("v3d-top");
    const bHead = document.getElementById("v3d-head");
    const bCfg = document.getElementById("v3d-cfg");
    const bAng = document.getElementById("v3d-angle");
    const bAnim = document.getElementById("v3d-anim");
    const hMode = document.getElementById("v3d-hud-mode");
    const hCoords = document.getElementById("v3d-hud-coords");

    function setView(m) {
      [bIso, bTop, bHead].forEach((b) => b && b.classList.remove("active"));
      if (m === "top") { bTop && bTop.classList.add("active"); eng.cam.yaw = 0; eng.cam.pitch = 1.53; eng.cam.zoom = vs.isA2 ? 0.45 : 0.58; eng.cam.focus = [0, 0, 20]; }
      else if (m === "head") { bHead && bHead.classList.add("active"); eng.cam.yaw = -0.52; eng.cam.pitch = 0.42; eng.cam.zoom = 1.85; vs.head = true; return; }
      else { bIso && bIso.classList.add("active"); eng.cam.yaw = -0.62; eng.cam.pitch = 0.62; eng.cam.zoom = vs.isA2 ? 0.48 : 0.62; eng.cam.focus = [0, 0, 26]; }
      vs.head = false;
    }
    bIso && bIso.addEventListener("click", () => setView("iso"));
    bTop && bTop.addEventListener("click", () => setView("top"));
    bHead && bHead.addEventListener("click", () => setView("head"));
    bCfg && bCfg.addEventListener("click", () => {
      vs.isA2 = !vs.isA2;
      const pl = langGetter() === "pl";
      bCfg.textContent = vs.isA2 ? (pl ? "v2: A2 (600×800)" : "v2: A2 (600×800)") : (pl ? "v1: A3 (600×500)" : "v1: A3 (600×500)");
      bCfg.classList.toggle("active", vs.isA2);
      if (!vs.head) setView(bTop && bTop.classList.contains("active") ? "top" : "iso");
    });
    bAng && bAng.addEventListener("click", () => {
      vs.isAngled = !vs.isAngled;
      const pl = langGetter() === "pl";
      bAng.textContent = vs.isAngled ? (pl ? "Pisak: 55° skośny" : "Pen: 55° Angled") : (pl ? "Pisak: 90° pion" : "Pen: 90° Collet");
      bAng.classList.toggle("active", vs.isAngled);
    });
    bAnim && bAnim.addEventListener("click", () => {
      vs.playing = !vs.playing;
      const pl = langGetter() === "pl";
      bAnim.textContent = vs.playing ? (pl ? "Pauza" : "Pause") : (pl ? "Start" : "Play");
      bAnim.classList.toggle("active", vs.playing);
    });

    function frame() {
      if (!canvas.isConnected) return;
      const sz = eng.sizeCanvas();
      if (!sz) { requestAnimationFrame(frame); return; }
      if (vs.playing) vs.t += 0.01;
      const fD = vs.isA2 ? 800 : 500;
      const papD = vs.isA2 ? 594 : 297;
      const a = vs.t * 1.15;
      const wx = Math.cos(a) * 90 + Math.cos(a * 3) * 35;
      const wy = Math.sin(a) * (vs.isA2 ? 140 : 68) + Math.sin(a * 2) * 26 + 10;
      const zLift = Math.sin(a * 2) > 0.85 ? 11 : 0;
      if (vs.head) eng.cam.focus = [wx, wy + 18, 42];

      if (hMode) hMode.textContent = vs.isA2 ? "v2 · A2 (600×800 mm)" : "v1 POC · A3 (600×500 mm)";
      if (hCoords) hCoords.textContent = `X:${(220+wx).toFixed(1)} Y:${(papD/2+wy).toFixed(1)} Z:${zLift ? "UP" : "DOWN"}`;

      eng.drawDeskGrid(-380, 380, -(fD/2+90), fD/2+110, 100, sz.w, sz.h, 0);
      const polys = [], lines = [];
      // Paper sheet
      eng.addBox(polys, 0, 10, 0.4, 420, papD, 0.6, "#ffffff", 1.0, "#94a3b8");
      const rx = 130, ry = vs.isA2 ? 205 : 98;
      for (let i = 1; i <= 180; i++) {
        const u0 = ((i - 1) / 180) * 6.283, u1 = (i / 180) * 6.283;
        if (Math.sin(u1 * 2) > 0.84) continue;
        eng.addLine(lines,
          [Math.cos(u0)*rx*0.68+Math.cos(u0*3)*rx*0.24, Math.sin(u0)*ry*0.68+Math.sin(u0*2)*ry*0.22+10, 0.9],
          [Math.cos(u1)*rx*0.68+Math.cos(u1*3)*rx*0.24, Math.sin(u1)*ry*0.68+Math.sin(u1*2)*ry*0.22+10, 0.9],
          BLUE_DARK, 1.35);
      }
      const { fY, rY } = drawBaseFrame(eng, polys, vs.isA2);
      const gy = Math.max(fY + 62, Math.min(rY - 62, wy + 47));
      [-1, 1].forEach((s) => {
        eng.addBox(polys, s * 258, rY - 15, 24, 42, 42, 40, DARK_HW);
        eng.addCyl(polys, s * 258, rY - 15, 58, s === -1 ? 66 : 74, 7.5, "#e2e8f0", 10);
        eng.addCyl(polys, s * 258, fY + 15, 58, 74, 7.5, "#e2e8f0", 10);
        eng.addBox(polys, s * 280, gy, 38, 46, 74, 20, BLUE);
      });
      eng.addBox(polys, 0, gy, 46, 590, 20, 20, "#cbd5e1");
      eng.addBox(polys, -95, rY + 46, 20, 120, 88, 32, DARK_HW);
      eng.addBox(polys, -95, rY + 46, 37, 108, 76, 3, GREEN);

      // CoreXY dual-plane belts
      eng.addLine(lines, [-264, rY-15, 62], [-264, fY+15, 62], BLUE_DARK, 2.0);
      eng.addLine(lines, [-252, fY+15, 62], [-252, gy-19, 62], BLUE_DARK, 2.0);
      eng.addLine(lines, [-252, gy-19, 62], [wx-24, gy-19, 62], BLUE_DARK, 2.2);
      eng.addLine(lines, [wx+24, gy-19, 62], [252, gy-19, 62], BLUE_DARK, 2.2);
      eng.addLine(lines, [252, gy-19, 62], [252, rY-15, 62], BLUE_DARK, 2.0);
      eng.addLine(lines, [252, rY-15, 62], [-258, rY-9, 62], BLUE_DARK, 1.6);

      eng.addLine(lines, [264, rY-15, 70], [264, fY+15, 70], "#4f46e5", 2.0);
      eng.addLine(lines, [252, fY+15, 70], [252, gy-19, 70], "#4f46e5", 2.0);
      eng.addLine(lines, [252, gy-19, 70], [wx+24, gy-19, 70], "#4f46e5", 2.2);
      eng.addLine(lines, [wx-24, gy-19, 70], [-252, gy-19, 70], "#4f46e5", 2.2);
      eng.addLine(lines, [-252, gy-19, 70], [-252, rY-15, 70], "#4f46e5", 2.0);
      eng.addLine(lines, [-252, rY-15, 70], [258, rY-9, 70], "#4f46e5", 1.6);

      // X-carriage + Z-slide + pen
      eng.addBox(polys, wx, gy-14, 46, 56, 20, 32, BLUE);
      eng.addBox(polys, wx+26, gy-26, 48, 13, 22, 22, "#0284c7");
      eng.addCyl(polys, wx-11, gy-30, 18, 90, 3.0, "#e2e8f0", 8);
      eng.addCyl(polys, wx+11, gy-30, 18, 90, 3.0, "#e2e8f0", 8);
      eng.addBox(polys, wx, gy-34, 34+zLift, 36, 18, 30, BLUE_DARK);
      const tipY = gy - 50;
      if (!vs.isAngled) {
        eng.addBox(polys, wx, tipY, 32+zLift, 26, 22, 24, BLUE);
        eng.addCyl(polys, wx, tipY, 2+zLift, 112+zLift, 5.2, DARK_HW, 10);
      } else {
        for (let s = 0; s < 6; s++) {
          const f = s / 5;
          eng.addBox(polys, wx, tipY + f * 34, 4 + zLift + f * 66, 10, 11, 13, s >= 4 ? BLUE_DARK : DARK_HW);
        }
      }
      if (vs.isA2) {
        ["#0284c7", "#1d4ed8", "#334155", "#15803d"].forEach((c, idx) => {
          const dx = -105 + idx * 70, dy = fY + 26;
          eng.addBox(polys, dx, dy-6, 24, 34, 24, 14, BLUE);
          eng.addCyl(polys, dx, dy+4, 26, 40, 10, BLUE_SOFT, 8);
          eng.addCyl(polys, dx, dy+4, 10, 96, 5.2, c, 8);
        });
      }
      eng.flush(polys, lines, [], sz.w, sz.h);
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // =========================================================================
  // 2. INTERACTIVE BAMBU LAB A1 .3MF PLATE SELECTOR & BED PREVIEW
  // =========================================================================
  function initPlate3mfPreview(container, state, DATA, onToggleCheck) {
    if (!container || !DATA.bambu3mf) return;
    const pl = state.lang === "pl";
    const t = DATA.i18n[state.lang];
    const mf = DATA.bambu3mf;
    let activePlateIdx = Math.max(0, Math.min(mf.plates.length - 1, (state.selectedPlate || 1) - 1));
    let viewMode = "top"; // "top" | "iso"
    let hoveredPartName = null;

    function render() {
      const p = mf.plates[activePlateIdx];
      const partsListHtml = p.parts.map((part) => {
        const cid = "stl_" + part.id;
        const done = !!state.checked[cid];
        const desc = pl ? part.desc_pl : part.desc_en;
        return `
          <div class="plate-part-row ${done ? "is-done" : ""} ${hoveredPartName === part.name ? "is-hover" : ""}" data-hover-part="${part.name}">
            <input type="checkbox" class="chk" data-check-id="${cid}" ${done ? "checked" : ""} aria-label="${part.name}">
            <div style="flex:1;min-width:0;">
              <div class="pp-name" style="font-weight:700;font-family:var(--font-mono);font-size:0.78rem;">${part.name}</div>
              <div class="muted" style="font-size:0.75rem;">${desc}</div>
              <div class="muted" style="font-size:0.7rem;font-family:var(--font-mono);">${part.w}×${part.h}×${part.z} mm · @(${part.x0},${part.y0}) · ${part.rot}°</div>
            </div>
            <a class="btn btn-sm" href="${part.file}" download>STL</a>
          </div>`;
      }).join("");

      container.innerHTML = `
        <div class="filter-bar" style="margin-bottom:10px;">
          <div class="btn-row">
            ${mf.plates.map((plObj, idx) => `
              <button type="button" class="plate-tab ${idx === activePlateIdx ? "active" : ""}" data-plate-pick="${idx}">
                ${pl ? `Płyta ${plObj.plate}` : `Plate ${plObj.plate}`} (${plObj.parts_count} ${pl ? "szt." : "pcs"} · ${plObj.est_grams_petg} g)
              </button>`).join("")}
            <button type="button" class="btn btn-sm ${viewMode === "top" ? "active" : ""}" data-pv="top">${t.plateViewTop}</button>
            <button type="button" class="btn btn-sm ${viewMode === "iso" ? "active" : ""}" data-pv="iso">${t.plateViewIso}</button>
          </div>
          <div class="btn-row">
            <a class="btn btn-sm" href="${p.file}" download>↓ ${p.filename}</a>
            ${mf.case_only_3mf ? `<a class="btn btn-sm" href="${mf.case_only_3mf}" download>↓ ${pl ? "Sama obudowa Arduino .3mf" : "Arduino Case Only .3mf"}</a>` : ""}
            <a class="btn btn-primary btn-sm" href="${mf.master_3mf}" download>↓ ${t.plateDlAll}</a>
          </div>
        </div>
        <div class="plate-preview-shell">
          <div style="display:flex;flex-direction:column;gap:8px;">
            <div class="plate-canvas-wrap">
              <canvas id="plate-3mf-canvas"></canvas>
              <div class="viewer-hud">
                <span>${pl ? `Bambu Lab A1 · Płyta ${p.plate} (${p.utilization_pct}% pow.)` : `Bambu Lab A1 · Plate ${p.plate} (${p.utilization_pct}% area)`}</span>
                <span>${p.est_grams_petg} g PETG · ${p.bambu_time || ("~" + p.est_hours + " h")}</span>
              </div>
            </div>
            <div class="muted" style="font-size:0.78rem;">${t.plateTip}</div>
          </div>
          <div style="display:flex;flex-direction:column;gap:8px;">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:0.82rem;">
              <strong>${pl ? `Co leży na Płycie ${p.plate} (${p.parts_count} elementów):` : `Contents of Plate ${p.plate} (${p.parts_count} instances):`}</strong>
              <span class="badge badge-core">${p.size_kb} KB .3mf</span>
            </div>
            <div class="plate-parts-list">${partsListHtml}</div>
          </div>
        </div>`;

      const canvas = container.querySelector("#plate-3mf-canvas");
      if (container._ro) { container._ro.disconnect(); container._ro = null; }
      drawPlateCanvas(canvas, p);
      if (canvas && typeof ResizeObserver === "function") {
        container._ro = new ResizeObserver(() => drawPlateCanvas(canvas, mf.plates[activePlateIdx]));
        container._ro.observe(canvas);
      }

      container.querySelectorAll("[data-plate-pick]").forEach((b) => b.addEventListener("click", () => {
        activePlateIdx = parseInt(b.getAttribute("data-plate-pick"), 10);
        state.selectedPlate = activePlateIdx + 1;
        hoveredPartName = null;
        render();
      }));
      container.querySelectorAll("[data-pv]").forEach((b) => b.addEventListener("click", () => {
        viewMode = b.getAttribute("data-pv");
        render();
      }));
      container.querySelectorAll("[data-hover-part]").forEach((row) => {
        row.addEventListener("mouseenter", () => {
          hoveredPartName = row.getAttribute("data-hover-part");
          container.querySelectorAll("[data-hover-part]").forEach((r) => r.classList.toggle("is-hover", r.getAttribute("data-hover-part") === hoveredPartName));
          drawPlateCanvas(canvas, p);
        });
        row.addEventListener("mouseleave", () => {
          hoveredPartName = null;
          container.querySelectorAll("[data-hover-part]").forEach((r) => r.classList.remove("is-hover"));
          drawPlateCanvas(canvas, p);
        });
      });
      container.querySelectorAll("input[data-check-id]").forEach((chk) => {
        chk.addEventListener("change", (e) => {
          e.stopPropagation();
          onToggleCheck(chk.getAttribute("data-check-id"), chk.checked);
          render();
        });
      });
    }

    function drawPlateCanvas(canvas, p) {
      if (!canvas) return;
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      if (!rect.width || !rect.height) {
        if (canvas.isConnected) requestAnimationFrame(() => drawPlateCanvas(canvas, p));
        return;
      }
      canvas.width = Math.round(rect.width * dpr);
      canvas.height = Math.round(rect.height * dpr);
      const ctx = canvas.getContext("2d");
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const w = rect.width, h = rect.height;
      ctx.fillStyle = "#f8fafc";
      ctx.fillRect(0, 0, w, h);

      if (viewMode === "top") {
        const pad = 34;
        const size = Math.min(w - pad * 2, h - pad * 2 - 12);
        const ox = (w - size) / 2, oy = (h - size) / 2 + 12;
        const sc = size / 256.0;

        // Bed plate rectangle
        ctx.fillStyle = "#ffffff";
        ctx.strokeStyle = "#94a3b8";
        ctx.lineWidth = 1.2;
        ctx.fillRect(ox, oy, size, size);
        ctx.strokeRect(ox, oy, size, size);

        // 16 mm grid
        ctx.beginPath();
        for (let g = 16; g < 256; g += 16) {
          ctx.moveTo(ox + g * sc, oy); ctx.lineTo(ox + g * sc, oy + size);
          ctx.moveTo(ox, oy + g * sc); ctx.lineTo(ox + size, oy + g * sc);
        }
        ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 0.6; ctx.stroke();

        // Front calibration strip exclusion zone (Y=0..16 in Bambu coords = bottom edge)
        ctx.fillStyle = "rgba(217,119,6,0.09)";
        ctx.fillRect(ox, oy + size - 16 * sc, size, 16 * sc);
        ctx.font = "600 9px ui-monospace, monospace";
        ctx.fillStyle = "#b45309";
        ctx.fillText(pl ? "Strefa kalibracji A1 (Y<16)" : "A1 cali strip (Y<16)", ox + 6, oy + size - 4);

        // Hit rectangles
        canvas._rects = [];
        p.parts.forEach((part) => {
          const rx = ox + part.x0 * sc;
          const ry = oy + (256 - (part.y0 + part.h)) * sc;
          const rw = part.w * sc;
          const rh = part.h * sc;
          const isHov = hoveredPartName === part.name;
          const isDone = !!state.checked["stl_" + part.id];

          ctx.fillStyle = isHov ? "#2563eb" : isDone ? "#dcfce7" : "#dbeafe";
          ctx.strokeStyle = isHov ? "#1e3a8a" : isDone ? "#15803d" : "#2563eb";
          ctx.lineWidth = isHov ? 2.0 : 1.1;
          ctx.fillRect(rx, ry, rw, rh);
          ctx.strokeRect(rx, ry, rw, rh);

          // Tiny height label / short name
          if (rw > 34 && rh > 18) {
            ctx.fillStyle = isHov ? "#ffffff" : "#1e3a8a";
            ctx.font = "700 9px ui-monospace, monospace";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            const short = part.name.replace("electronics_case_", "case_").replace("paper_corner_guide_", "guide_").replace("toolhead_pen_", "pen_").replace("v2_pen_", "v2_");
            ctx.fillText(short.slice(0, 13), rx + rw / 2, ry + rh / 2 - (rh > 34 ? 5 : 0));
            if (rh > 34) {
              ctx.font = "600 8px ui-monospace, monospace";
              ctx.fillStyle = isHov ? "#dbeafe" : "#475569";
              ctx.fillText(`Z=${part.z}mm`, rx + rw / 2, ry + rh / 2 + 7);
            }
            ctx.textAlign = "left";
          }
          canvas._rects.push({ x: rx, y: ry, w: rw, h: rh, part });
        });

        // Axis ticks
        ctx.fillStyle = "#64748b";
        ctx.font = "600 9px ui-monospace, monospace";
        ctx.fillText("0", ox - 2, oy + size + 11);
        ctx.fillText("256 mm", ox + size - 36, oy + size + 11);

        canvas.onmousemove = (e) => {
          const br = canvas.getBoundingClientRect();
          const mx = e.clientX - br.left, my = e.clientY - br.top;
          const hit = (canvas._rects || []).find((r) => mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h);
          const next = hit ? hit.part.name : null;
          if (next !== hoveredPartName) {
            hoveredPartName = next;
            container.querySelectorAll("[data-hover-part]").forEach((r) => r.classList.toggle("is-hover", r.getAttribute("data-hover-part") === hoveredPartName));
            drawPlateCanvas(canvas, p);
          }
        };
      } else {
        // 3D Isometric view of the exact packed plate & part heights (drag to orbit, wheel to zoom)!
        canvas.onmousemove = null;
        if (!canvas._isoEng) {
          canvas._isoEng = createEngine(canvas, { yaw: -0.58, pitch: 0.66, zoom: 1.02, focus: [128, 128, 18] });
          canvas.addEventListener("pointermove", () => {
            if (canvas._isoEng && canvas._isoEng.cam.dragging) drawPlateCanvas(canvas, mf.plates[activePlateIdx]);
          });
          canvas.addEventListener("wheel", () => {
            if (canvas._isoEng) drawPlateCanvas(canvas, mf.plates[activePlateIdx]);
          }, { passive: true });
        }
        const eng = canvas._isoEng;
        const sz = eng.sizeCanvas();
        if (!sz) return;
        eng.drawDeskGrid(0, 256, 0, 256, 32, sz.w, sz.h, 0);
        const polys = [], labels = [];
        p.parts.forEach((part) => {
          const isHov = hoveredPartName === part.name;
          const isDone = !!state.checked["stl_" + part.id];
          const col = isHov ? "#1d4ed8" : isDone ? "#16a34a" : "#60a5fa";
          eng.addBox(polys, part.x0 + part.w / 2, part.y0 + part.h / 2, part.z / 2, part.w, part.h, part.z, col, isHov ? 1.0 : 0.88);
          if (isHov) {
            labels.push([[part.x0 + part.w / 2, part.y0 + part.h / 2, part.z + 2], 14, -18, `${part.name} (${part.w}×${part.h}×${part.z}mm)`, BLUE_DARK]);
          }
        });
        eng.flush(polys, [], labels, sz.w, sz.h);
      }
    }

    render();
  }

  // =========================================================================
  // 3. PER-STEP SLOW-MOTION 3D PLAN ANIMATOR (ALL 12 STEPS)
  // =========================================================================
  function initStep3DPlan(slide, state, DATA, onCheckChange) {
    const canvas = document.getElementById("step3d-canvas");
    if (!canvas) return;
    const pl = state.lang === "pl";
    const key = slide.animKey || slide.id;
    const phases = slide.animPhases || [{ en: slide.title, pl: slide.titlePl }];

    const initCam =
      key === "step-6" ? { yaw: -0.58, pitch: 0.56, zoom: 1.05, focus: [-20, -10, 34] } :
      key === "step-8" || key === "ax-step-9" ? { yaw: -0.54, pitch: 0.44, zoom: 2.0, focus: [0, -15, 52] } :
      key === "step-3" || key === "ax-step-3" ? { yaw: -0.34, pitch: 0.72, zoom: 1.32, focus: [-5, 4, 18] } :
      key === "step-9" ? { yaw: -0.55, pitch: 0.58, zoom: 0.68, focus: [-10, 30, 36] } :
      key === "step-4" || key === "ax-step-4" ? { yaw: -0.58, pitch: 0.68, zoom: 0.96, focus: [128, 128, 20] } :
      key === "ax-step-6" ? { yaw: -0.52, pitch: 0.52, zoom: 1.45, focus: [0, 300, 72] } :
      key === "ax-step-10" ? { yaw: -0.58, pitch: 0.56, zoom: 0.50, focus: [0, 210, 62] } :
      key.startsWith("ax-") ? { yaw: -0.58, pitch: 0.58, zoom: 0.48, focus: [0, 90, 44] } :
      { yaw: -0.6, pitch: 0.60, zoom: 0.62, focus: [0, 0, 26] };

    const eng = createEngine(canvas, initCam);

    // Slow deliberate 16-second animation cycle (starts at clean overview pose!)
    let playing = false;
    let t = (key === "step-9" || key === "step-3" || key === "ax-step-3" || key === "ax-step-10") ? 0.99 : 0.08;
    let clock = 0;
    let w3dMode = slide.wiringModeDefault || (key === "step-9" || key === "ax-step-10" ? "frame" : "bench");
    let w3dFilter = "ALL";

    const btnPlay = document.getElementById("s3d-play");
    const btnReplay = document.getElementById("s3d-replay");
    const scrubber = document.getElementById("s3d-scrubber");
    const phaseOut = document.getElementById("s3d-phase-text");
    const pctOut = document.getElementById("s3d-pct");
    const tUi = DATA.i18n[state.lang];

    function syncPlayBtn() {
      if (btnPlay) {
        btnPlay.textContent = playing ? tUi.animPause : tUi.animPlay;
        btnPlay.classList.toggle("active", playing);
      }
    }

    btnPlay && btnPlay.addEventListener("click", () => {
      if (!playing && t >= 0.99) t = 0;
      playing = !playing;
      syncPlayBtn();
    });
    btnReplay && btnReplay.addEventListener("click", () => {
      t = 0; playing = true; syncPlayBtn();
    });
    scrubber && scrubber.addEventListener("input", () => {
      t = parseInt(scrubber.value, 10) / 1000.0;
      playing = false; syncPlayBtn();
    });

    document.querySelectorAll("[data-s3d-cam]").forEach((b) => b.addEventListener("click", () => {
      const m = b.getAttribute("data-s3d-cam");
      if ((key === "step-3" || key === "ax-step-3") && w3dMode === "bench") {
        if (m === "top") { eng.cam.yaw = 0; eng.cam.pitch = 1.54; eng.cam.zoom = 1.25; eng.cam.focus = [-5, 4, 18]; }
        else if (m === "zoom") { eng.cam.yaw = -0.20; eng.cam.pitch = 0.86; eng.cam.zoom = 2.45; eng.cam.focus = [4, 2, 16]; }
        else { eng.cam.yaw = -0.34; eng.cam.pitch = 0.72; eng.cam.zoom = 1.32; eng.cam.focus = [-5, 4, 18]; }
      } else if (m === "top") {
        eng.cam.yaw = 0; eng.cam.pitch = 1.53; eng.cam.zoom = initCam.zoom * 0.92;
      } else if (m === "zoom") {
        eng.cam.zoom = initCam.zoom * 1.55; eng.cam.pitch = 0.45;
      } else {
        Object.assign(eng.cam, initCam);
      }
    }));

    // Wiring mode + harness spotlight pills (present on step-3, step-9, ax-step-3, ax-step-10)
    const panel = document.getElementById("wiring-controls-slot");
    if (panel) {
      panel.querySelectorAll("[data-w3d-mode]").forEach((b) => b.addEventListener("click", () => {
        w3dMode = b.getAttribute("data-w3d-mode");
        panel.querySelectorAll("[data-w3d-mode]").forEach((x) => x.classList.toggle("active", x.getAttribute("data-w3d-mode") === w3dMode));
        if (w3dMode === "frame") {
          if (key.startsWith("ax-")) { eng.cam.yaw = -0.58; eng.cam.pitch = 0.56; eng.cam.zoom = 0.50; eng.cam.focus = [0, 210, 62]; }
          else { eng.cam.yaw = -0.55; eng.cam.pitch = 0.58; eng.cam.zoom = 0.68; eng.cam.focus = [-10, 30, 36]; }
        }
        else { eng.cam.yaw = -0.34; eng.cam.pitch = 0.72; eng.cam.zoom = 1.32; eng.cam.focus = [-5, 4, 18]; }
      }));
      const applyFilter = (fid) => {
        w3dFilter = fid;
        panel.querySelectorAll("[data-w3d-filter]").forEach((x) => x.classList.toggle("active", x.getAttribute("data-w3d-filter") === fid));
        document.querySelectorAll("[data-wire-select]").forEach((tr) => tr.classList.toggle("wire-row-active", tr.getAttribute("data-wire-select") === fid));
        const slot = document.getElementById("w3d-inspector-slot");
        if (slot && window._buildWiringInspector) slot.innerHTML = window._buildWiringInspector(fid);
        slot && slot.querySelectorAll("input[data-check-id]").forEach((chk) => {
          chk.addEventListener("change", () => onCheckChange(chk.getAttribute("data-check-id"), chk.checked));
        });
      };
      panel.querySelectorAll("[data-w3d-filter]").forEach((b) => b.addEventListener("click", () => applyFilter(b.getAttribute("data-w3d-filter"))));
      document.querySelectorAll("[data-wire-select]").forEach((tr) => tr.addEventListener("click", () => applyFilter(tr.getAttribute("data-wire-select"))));
    }

    function hAlpha(gid) {
      if (w3dFilter === "ALL" || gid === "PCB") return 1.0;
      return w3dFilter === gid ? 1.0 : 0.2;
    }

    function drawWorkbenchWiring(polys, lines, labels, animT) {
      const uP = seg(animT, 0.0, 0.2);
      const mP = seg(animT, 0.18, 0.42);
      const sP = seg(animT, 0.40, 0.64);
      const eP = seg(animT, 0.60, 0.82);
      const pP = seg(animT, 0.78, 1.0);

      // MKS DLC32 v2.1 PCB
      [[-51,-41],[51,-41],[51,41],[-51,41]].forEach(([sx,sy]) => eng.addCyl(polys, sx, sy, 0, 8, 3.0, AMBER, 8));
      eng.addBox(polys, 0, 0, 9, 110, 90, 2.2, "#15803d");
      eng.addBox(polys, -33, -20, 12.2, 18, 25, 4.4, SLATE);
      eng.addBox(polys, -52, 24, 15.5, 14, 10, 11, DARK_HW);
      eng.addBox(polys, -53, -22, 13.5, 12, 12, 7, SLATE);

      // Jumpers & TMC2209 drivers descend slowly
      const uA = hAlpha("U1_U2");
      [-22, 4].forEach((ux, i) => {
        const drop = (1 - uP) * 28;
        eng.addBox(polys, ux - 4, 18, 11.4, 3.4, 6.2, 2.6, "#eab308", uA);
        eng.addBox(polys, ux,     18, 11.4, 3.4, 6.2, 2.6, "#eab308", uA);
        eng.addBox(polys, ux, 18, 15.2 + drop, 15.5, 20.5, 2.4, i === 0 ? BLUE_DARK : PURPLE, uA);
        eng.addBox(polys, ux, 20, 21.0 + drop, 9.5, 9.5, 9.0, "#0284c7", uA);
        eng.addCyl(polys, ux, 11, 16.4 + drop, 18.6 + drop, 2.0, "#eab308", 8, uA);
      });
      eng.addBox(polys, 30, 18, 12.0, 15.5, 20.5, 3.6, SLATE_DARK, 0.45);
      labels.push([[30, 18, 16], 18, -14, "Z EMPTY (v3)", SLATE_DARK, uA]);
      labels.push([[-22, 20, 26], -18, -24, "TMC2209 X (0.85V)", BLUE_DARK, uA]);

      // White headers on PCB
      eng.addBox(polys, -22, 41, 13.5, 16, 6.5, 7, "#f1f5f9");
      eng.addBox(polys,   4, 41, 13.5, 16, 6.5, 7, "#f1f5f9");
      eng.addBox(polys,  51, -14, 13.5, 6.5, 14, 7, DARK_HW);
      eng.addBox(polys,  -8, -41, 13.5, 13, 6.5, 7, "#f1f5f9");
      eng.addBox(polys,  18, -41, 13.5, 13, 6.5, 7, "#f1f5f9");

      // W1: 240V Outlet + 12V 5A Brick
      const a1 = hAlpha("W1");
      eng.addBox(polys, -245, 42, 18, 42, 48, 36, "#e2e8f0", a1);
      eng.addBox(polys, -152, 34, 14, 78, 40, 28, DARK_HW, a1);
      eng.addCyl(polys, -125, 46, 28, 30, 2.6, GREEN, 8, a1);
      eng.addBox(polys, -64 - (1 - pP) * 18, 24, 15.5, 12, 8, 8, INK, a1);
      eng.addWire(lines, [-224,48,18], [-208,52,26], [-202,44,26], [-191,40,18], "#b45309", 2.8, a1, 0.0, pP, clock);
      eng.addWire(lines, [-224,36,18], [-208,30,22], [-202,30,22], [-191,28,18], BLUE, 2.8, a1, 0.4, pP, clock);
      eng.addWire(lines, [-113,38,18], [-96,40,26], [-84,30,24], [-70,26,16], RED, 3.0, a1, 0.2, pP, clock);
      eng.addWire(lines, [-113,28,16], [-96,22,20], [-84,20,20], [-70,22,15], DARK_HW, 3.0, a1, 0.7, pP, clock);
      labels.push([[-245, 42, 38], -8, -16, "240V PL CEE 7/16", RED, a1]);
      labels.push([[-152, 34, 30], -10, -20, "12V 5A CE Brick", GREEN, a1]);

      // W2: Host USB
      const a2 = hAlpha("W2");
      eng.addBox(polys, -172, -52, 6, 62, 44, 10, SLATE_DARK, a2);
      eng.addBox(polys, -172, -68, 22, 62, 5, 34, DARK_HW, a2);
      eng.addBox(polys, -172, -65, 22, 54, 2, 26, BLUE_SOFT, a2);
      eng.addWire(lines, [-141,-46,11], [-118,-42,24], [-96,-26,22], [-70,-18,14], RED, 1.8, a2, 0.1, pP, clock);
      eng.addWire(lines, [-141,-50,11], [-118,-46,21], [-96,-30,19], [-70,-21,14], SLATE, 1.8, a2, 0.3, pP, clock);
      eng.addWire(lines, [-141,-54,11], [-118,-50,18], [-96,-34,16], [-70,-23,14], GREEN, 1.8, a2, 0.5, pP, clock);
      eng.addWire(lines, [-141,-58,11], [-118,-54,15], [-96,-38,13], [-70,-26,14], DARK_HW, 1.8, a2, 0.7, pP, clock);
      labels.push([[-172,-52,38], -10, -12, "Host PC (USB)", BLUE_DARK, a2]);

      // W4 & W5: NEMA 17 Motor A & B (4 parallel colored wires each)
      const mCols = [BLUE, RED, GREEN, DARK_HW];
      const a4 = hAlpha("W4");
      eng.addBox(polys, -56, 126, 20, 42, 42, 38, DARK_HW, a4);
      eng.addBox(polys, -56, 126, 39, 42, 42, 4, SLATE, a4);
      eng.addCyl(polys, -56, 126, 41, 56, 7.5, "#e2e8f0", 10, a4);
      for (let i = 0; i < 4; i++) {
        eng.addWire(lines, [-62+i*4,104,14], [-62+i*4,84,34+i*1.5], [-28+i*4,68,34+i*1.5], [-28+i*4,44,15], mCols[i], 2.2, a4, i*0.18, mP, clock);
      }
      labels.push([[-56,126,56], -20, -12, "Motor A (J-X)", BLUE_DARK, a4]);

      const a5 = hAlpha("W5");
      eng.addBox(polys, 56, 126, 20, 42, 42, 38, DARK_HW, a5);
      eng.addBox(polys, 56, 126, 39, 42, 42, 4, SLATE, a5);
      eng.addCyl(polys, 56, 126, 41, 60, 7.5, "#e2e8f0", 10, a5);
      for (let i = 0; i < 4; i++) {
        eng.addWire(lines, [50+i*4,104,14], [50+i*4,84,38+i*1.5], [-2+i*4,68,38+i*1.5], [-2+i*4,44,15], mCols[i], 2.2, a5, i*0.18+0.1, mP, clock);
      }
      labels.push([[56,126,60], 20, -12, "Motor B (J-Y)", PURPLE, a5]);

      // W6: MG90S Servo + 100cm JR Coupler
      const a6 = hAlpha("W6");
      eng.addBox(polys, 178, -18, 12, 24, 14, 24, "#0284c7", a6);
      eng.addCyl(polys, 178, -18, 24, 29, 7, "#eab308", 10, a6);
      eng.addBox(polys, 118, -14, 11, 18, 12, 7.5, DARK_HW, a6);
      const sCols = ["#ea580c", RED, "#78350f"];
      [-10, -14, -18].forEach((yy, i) => {
        eng.addWire(lines, [166,yy,13], [148,yy,22], [134,yy,20], [127,yy,12], sCols[i], 2.3, a6, i*0.25, sP, clock);
        eng.addWire(lines, [109,yy,12], [90,yy,26], [70,yy,24], [54,yy,15], sCols[i], 2.3, a6, i*0.25+0.4, sP, clock);
      });
      labels.push([[178,-18,30], 10, -22, "MG90S Servo", AMBER, a6]);
      labels.push([[118,-14,16], 4, -22, "+100cm JR Ext", AMBER, a6]);

      // W7 & W8: KW11 NC Switches (V pin visibly empty!)
      const a7 = hAlpha("W7");
      eng.addBox(polys, -36, -116, 6, 22, 10, 12, DARK_HW, a7);
      eng.addBox(polys, -36, -110, 8, 2.5, 4, 4, RED, a7);
      eng.addWire(lines, [-42,-108,8], [-42,-80,26], [-18,-68,26], [-12,-44,15], "#94a3b8", 2.2, a7, 0.1, eP, clock);
      eng.addWire(lines, [-30,-108,8], [-30,-76,21], [-8,-64,21], [-4,-44,15], DARK_HW, 2.2, a7, 0.55, eP, clock);
      labels.push([[-36,-116,14], -26, 20, "X-Min (V EMPTY)", SLATE_DARK, a7]);

      const a8 = hAlpha("W8");
      eng.addBox(polys, 44, -116, 6, 22, 10, 12, DARK_HW, a8);
      eng.addBox(polys, 44, -110, 8, 2.5, 4, 4, RED, a8);
      eng.addWire(lines, [38,-108,8], [38,-80,26], [18,-68,26], [14,-44,15], GREEN, 2.2, a8, 0.25, eP, clock);
      eng.addWire(lines, [50,-108,8], [50,-76,21], [24,-64,21], [22,-44,15], DARK_HW, 2.2, a8, 0.72, eP, clock);
      labels.push([[44,-116,14], 14, 22, "Y-Min (V EMPTY)", GREEN, a8]);
    }

    // Realistic 1:1 assembled plotter cable routing (used by step-9 default & step-3 "Real In-Plotter Routing")
    function drawRealInPlotterRouting(polys, lines, labels, animT) {
      const pCase = seg(animT, 0.0, 0.18);
      const pW48 = seg(animT, 0.16, 0.36);
      const pW5 = seg(animT, 0.34, 0.54);
      const pUmb = seg(animT, 0.52, 0.76);
      const pPow = seg(animT, 0.74, 0.90);
      const flex = animT > 0.85 ? Math.sin((animT - 0.85) / 0.15 * Math.PI * 2) : 0;
      const gY = 10 + flex * 110;
      const hX = 35 + Math.cos(clock * 0.9) * (animT > 0.85 ? 115 : 0);

      // Assembled 2020 V-Slot frame & corner blocks (clean translucent slate so real cables pop)
      drawBaseFrame(eng, polys, false, 0.52, 0.68);
      // Moving Y-carriages & 600mm X-bridge
      [-1, 1].forEach((s) => eng.addBox(polys, s * 280, gY, 38, 46, 74, 20, BLUE, 0.62));
      eng.addBox(polys, 0, gY, 46, 590, 20, 20, SLATE, 0.58);
      // V-Slot retention clips on rear 600mm rail
      [-190, -135, 30, 140, 215].forEach((cx) => eng.addBox(polys, cx, 260, 36, 12, 22, 6, DARK_HW, 0.9));

      // Real physical components in true locations
      const cDrop = (1 - pCase) * 35;
      // Rear-rail electronics_case_base + visible green MKS DLC32 PCB + 2x TMC2209 inside
      eng.addBox(polys, -95, 306, 16 + cDrop, 124, 96, 32, "#e2e8f0", 0.95);
      eng.addBox(polys, -95, 306, 32.5 + cDrop, 110, 82, 2.5, "#15803d", 1.0);
      eng.addBox(polys, -116, 316, 38 + cDrop, 14, 18, 8, BLUE, hAlpha("U1_U2"));
      eng.addBox(polys,  -92, 316, 38 + cDrop, 14, 18, 8, PURPLE, hAlpha("U1_U2"));
      // Rear-left & rear-right NEMA 17 motors inside corners
      eng.addBox(polys, -258, 245, 22, 42, 42, 38, DARK_HW, hAlpha("W4"));
      eng.addBox(polys,  258, 245, 22, 42, 42, 38, DARK_HW, hAlpha("W5"));
      // Y-Min switch mounted on rear-left corner inboard ear
      eng.addBox(polys, -270, 214, 30, 20, 10, 12, GREEN, hAlpha("W8"));
      // X-Min switch mounted on LEFT Y-CARRIAGE moving in Y!
      eng.addBox(polys, -264, gY - 22, 48, 20, 10, 12, "#f8fafc", hAlpha("W7"));
      // Strain-relief zip-tie post on left Y-carriage
      eng.addBox(polys, -266, gY + 12, 60, 14, 14, 24, BLUE_DARK, 0.95);
      // X-carriage + MG90S servo moving in X & Y
      eng.addBox(polys, hX, gY - 14, 46, 56, 20, 32, BLUE, 0.85);
      eng.addBox(polys, hX + 26, gY - 26, 48, 13, 22, 22, "#0284c7", hAlpha("W6"));
      // Sealed 12V 5A brick sitting on desk beside rear-left corner
      eng.addBox(polys, -345, 195, 14, 48, 108, 28, DARK_HW, hAlpha("W1"));
      eng.addCyl(polys, -330, 226, 28, 30, 2.5, GREEN, 8, hAlpha("W1"));

      // W4: 4-wire Motor A tucked inside rear-left 2020 V-Slot groove
      const a4 = hAlpha("W4");
      eng.addWire(lines, [-240,252,32], [-195,260,36], [-152,260,36], [-126,274,34], BLUE, 2.4, a4, 0.1, pW48, clock);
      eng.addWire(lines, [-240,248,30], [-195,256,34], [-152,256,34], [-122,274,32], RED, 2.0, a4, 0.4, pW48, clock);
      // W8: Stationary Y-Min inside left-rear groove
      const a8 = hAlpha("W8");
      eng.addWire(lines, [-260,214,34], [-225,252,38], [-165,254,38], [-108,274,34], GREEN, 2.3, a8, 0.25, pW48, clock);
      // W5: 4-wire Motor B tucked inside rear 600mm V-Slot channel under clips
      const a5 = hAlpha("W5");
      eng.addWire(lines, [242,252,32], [115,260,37], [5,260,37], [-76,274,34], PURPLE, 2.5, a5, 0.2, pW5, clock);
      eng.addWire(lines, [242,248,30], [115,256,34], [5,256,34], [-72,274,32], GREEN, 2.0, a5, 0.55, pW5, clock);
      // W6 + W7: Real dual-arch dynamic overhead umbilical flexing smoothly!
      const arch1Z = 108 + (250 - gY) * 0.12;
      const arch2Z = 88 + (240 - hX) * 0.08;
      const a7 = hAlpha("W7");
      eng.addWire(lines, [-118,272,34], [-285,250,64], [-302,(250+gY)/2,arch1Z], [-266,gY+12,68], "#94a3b8", 2.5, a7, 0.15, pUmb, clock);
      eng.addWire(lines, [-266,gY+12,68], [-266,gY-8,58], [-264,gY-16,54], [-264,gY-22,50], "#94a3b8", 2.1, a7, 0.6, pUmb, clock);
      const a6 = hAlpha("W6");
      eng.addWire(lines, [-106,272,35], [-288,252,68], [-305,(250+gY)/2,arch1Z+10], [-266,gY+12,72], "#ea580c", 2.8, a6, 0.0, pUmb, clock);
      eng.addWire(lines, [-266,gY+12,72], [(-266+hX)*0.5, gY-12, arch2Z+16], [(-266+hX)*0.2+hX*0.8, gY-24, arch2Z], [hX+26,gY-26,58], "#ea580c", 2.8, a6, 0.5, pUmb, clock);
      // W1: 12V Brick -> Rear Case; W2: USB exit right
      const a1 = hAlpha("W1");
      eng.addWire(lines, [-321,226,18], [-270,275,26], [-212,296,26], [-157,300,26], RED, 2.8, a1, 0.2, pPow, clock);
      eng.addWire(lines, [-321,218,16], [-270,267,20], [-212,288,20], [-157,292,22], DARK_HW, 2.8, a1, 0.65, pPow, clock);
      const a2 = hAlpha("W2");
      eng.addWire(lines, [-33,306,22], [18,325,22], [66,350,16], [116,360,10], BLUE, 2.3, a2, 0.3, pPow, clock);

      // Labels on real assembled locations
      labels.push([[-95,306,40], 18, -22, pl ? "Obudowa MKS DLC32 (tylna szyna)" : "MKS DLC32 Case (Rear Rail)", GREEN, 1.0]);
      labels.push([[-288,(250+gY)/2,arch1Z+10], -18, -18, pl ? "Elastyczny łuk W6+W7" : "Flexing Umbilical (W6+W7)", AMBER, Math.max(a6, a7)]);
      labels.push([[-266,gY+12,72], -26, 22, pl ? "Opaska na lewym wózku Y" : "Left Y-Carriage Tie Post", BLUE_DARK, Math.max(a6, a7)]);
      labels.push([[hX+26,gY-26,58], 20, -18, "MG90S (W6: 125cm A3)", "#ea580c", a6]);
      labels.push([[120,260,37], 12, -18, pl ? "Kabel silnika B w rowku 2020 (W5)" : "W5 Motor B in Rear V-Slot", PURPLE, a5]);
      labels.push([[-345,195,30], -20, -18, "12V 5A Brick (W1)", RED, a1]);
    }

    function drawArduinoCncWorkbench(polys, lines, labels, animT) {
      const uP = seg(animT, 0.0, 0.22);
      const mP = seg(animT, 0.20, 0.44);
      const sP = seg(animT, 0.42, 0.66);
      const eP = seg(animT, 0.62, 0.82);
      const pP = seg(animT, 0.78, 1.0);

      // Blue Arduino Uno R3 underneath + Red Moduł Shield CNC V3 stacked on top!
      eng.addBox(polys, 0, 0, 5, 92, 68, 2.4, "#0284c7");
      eng.addBox(polys, -48, 14, 10, 14, 13, 10, SLATE); // USB-B
      eng.addBox(polys, 0, 0, 16, 92, 68, 2.6, "#dc2626"); // Red CNC Shield v3
      eng.addBox(polys, -42, -16, 22, 12, 14, 11, BLUE); // Blue 12-36V terminal!

      // Gold M0+M1 jumpers + 2x TMC2209 drivers descend into X & Y slots
      const uA = hAlpha("U1_U2");
      [-14, 14].forEach((ux, i) => {
        const drop = (1 - uP) * 28;
        eng.addBox(polys, ux - 4, 10, 18.5, 3.4, 6.2, 2.6, "#eab308", uA);
        eng.addBox(polys, ux,     10, 18.5, 3.4, 6.2, 2.6, "#eab308", uA);
        eng.addBox(polys, ux, 10, 22.5 + drop, 16, 21, 2.6, i === 0 ? BLUE_DARK : PURPLE, uA);
        eng.addBox(polys, ux, 12, 28.5 + drop, 9.5, 9.5, 9.0, "#0284c7", uA);
      });
      labels.push([[-14, 12, 34], -26, -24, "CNC Shield v3 (M0+M1 ON)", RED, uA]);

      // Right-edge white/black pin header bank (X-, Y-, Z+ [D11 PWM!])
      eng.addBox(polys, 43, 0, 21, 7, 46, 8, "#f1f5f9");

      // W1: 240V PL Brick + ARD-04 DC Barrel Screw Adapter + Green MP1584EN 5V Buck!
      const a1 = hAlpha("W1");
      eng.addBox(polys, -238, 42, 16, 40, 46, 32, "#e2e8f0", a1);
      eng.addBox(polys, -158, 36, 14, 72, 38, 28, DARK_HW, a1);
      eng.addBox(polys, -104, -16, 11, 28, 15, 13, DARK_HW, a1); // ARD-04 DC adapter
      eng.addBox(polys, -104, -56, 8, 28, 20, 6, GREEN, a1); // MP1584EN 5V Buck!
      eng.addWire(lines, [-218,44,16], [-198,42,24], [-194,40,22], [-194,38,16], "#b45309", 2.6, a1, 0.0, pP, clock);
      eng.addWire(lines, [-122,36,16], [-116,12,22], [-110,-6,20], [-104,-10,14], RED, 2.8, a1, 0.2, pP, clock);
      eng.addWire(lines, [-90,-12,14], [-72,-14,24], [-60,-14,26], [-48,-14,24], RED, 2.8, a1, 0.4, pP, clock);
      eng.addWire(lines, [-90,-20,12], [-72,-20,18], [-60,-20,20], [-48,-20,22], DARK_HW, 2.8, a1, 0.7, pP, clock);
      eng.addWire(lines, [-104,-24,12], [-104,-34,18], [-104,-42,16], [-104,-46,11], RED, 2.3, a1, 0.5, pP, clock);
      labels.push([[-158,36,30], -12, -22, "CE 12V 5A -> ARD-04", RED, a1]);
      labels.push([[-104,-56,14], -26, 20, "MP1584EN Buck (5.00V!)", GREEN, a1]);

      // W2: Host PC / Raspberry Pi USB-B -> Arduino Uno
      const a2 = hAlpha("W2");
      eng.addBox(polys, -172, 98, 6, 58, 38, 10, SLATE_DARK, a2);
      eng.addWire(lines, [-143,98,10], [-110,72,24], [-80,38,20], [-54,14,12], BLUE, 2.5, a2, 0.2, pP, clock);
      labels.push([[-172,98,18], -16, -16, "PC / Pi USB-B", BLUE_DARK, a2]);

      // W4 & W5: NEMA 17 Motor A & B
      const mCols = [BLUE, RED, GREEN, DARK_HW];
      const a4 = hAlpha("W4");
      eng.addBox(polys, -56, 126, 20, 42, 42, 38, DARK_HW, a4);
      for (let i = 0; i < 4; i++) eng.addWire(lines, [-62+i*4,104,14], [-52+i*4,74,38], [-20+i*4,50,36], [-20+i*4,30,22], mCols[i], 2.1, a4, i*0.2, mP, clock);
      labels.push([[-56,126,42], -18, -12, "Motor A (Shield X)", BLUE_DARK, a4]);

      const a5 = hAlpha("W5");
      eng.addBox(polys, 56, 126, 20, 42, 42, 38, DARK_HW, a5);
      for (let i = 0; i < 4; i++) eng.addWire(lines, [50+i*4,104,14], [42+i*4,74,40], [8+i*4,50,38], [8+i*4,30,22], mCols[i], 2.1, a5, i*0.2+0.1, mP, clock);
      labels.push([[56,126,42], 18, -12, "Motor B (Shield Y)", PURPLE, a5]);

      // W6: MG90S Servo -> Orange PWM to Shield Z+ (D11!), Red/Brown to MP1584EN 5.00V Buck!
      const a6 = hAlpha("W6");
      eng.addBox(polys, 174, -18, 12, 24, 14, 24, "#0284c7", a6);
      eng.addCyl(polys, 174, -18, 24, 29, 7, "#eab308", 10, a6);
      eng.addWire(lines, [162,-14,14], [122,-10,32], [82,-4,30], [47,6,22], "#ea580c", 2.8, a6, 0.1, sP, clock);
      eng.addWire(lines, [162,-18,13], [80,-76,20], [-20,-78,18], [-90,-52,11], RED, 2.5, a6, 0.45, sP, clock);
      eng.addWire(lines, [162,-22,12], [80,-82,16], [-20,-84,14], [-90,-60,11], "#78350f", 2.5, a6, 0.75, sP, clock);
      labels.push([[174,-18,30], 10, -22, "MG90S (Orange -> Z+/D11!)", AMBER, a6]);

      // W7 & W8: KW11 NC Switches -> X- (D9) & Y- (D10)
      const a7 = hAlpha("W7");
      eng.addBox(polys, 126, -98, 6, 22, 10, 12, DARK_HW, a7);
      eng.addWire(lines, [120,-90,8], [98,-60,26], [70,-28,26], [47,-8,22], "#94a3b8", 2.2, a7, 0.2, eP, clock);
      eng.addWire(lines, [132,-90,8], [108,-60,20], [74,-30,20], [47,-12,20], DARK_HW, 2.0, a7, 0.6, eP, clock);
      labels.push([[126,-98,14], 12, 18, "X-Min -> X- (D9)", SLATE_DARK, a7]);

      const a8 = hAlpha("W8");
      eng.addBox(polys, 44, -118, 6, 22, 10, 12, DARK_HW, a8);
      eng.addWire(lines, [38,-110,8], [46,-74,26], [48,-42,26], [47,-18,22], GREEN, 2.2, a8, 0.3, eP, clock);
      eng.addWire(lines, [50,-110,8], [56,-74,20], [54,-44,20], [47,-22,20], DARK_HW, 2.0, a8, 0.7, eP, clock);
      labels.push([[44,-118,14], -18, 22, "Y-Min -> Y- (D10)", GREEN, a8]);
    }

    // Realistic 1:1 assembled AxiDraw A2 Cantilever cable routing (ax-step-10 & ax-step-3 frame view)
    function drawAxiDrawInPlotterRouting(polys, lines, labels, animT) {
      const isArd = state.controller === "arduino_cnc_v3";
      const pCase = seg(animT, 0.0, 0.18);
      const pW47 = seg(animT, 0.16, 0.36);
      const pW5 = seg(animT, 0.34, 0.54);
      const pUmb = seg(animT, 0.52, 0.78);
      const pPow = seg(animT, 0.76, 0.92);
      const flex = animT > 0.85 ? Math.sin((animT - 0.85) / 0.15 * Math.PI * 2) : 0;
      const hx = 60 + flex * 145;
      const ext = 220 + Math.cos(clock * 0.9) * (animT > 0.85 ? 110 : 0);
      const armFrontY = 210 - ext, armRearY = armFrontY + 640, armMidY = (armFrontY + armRearY) / 2;

      drawAxiDrawBase(eng, polys, 0.52, 0.68, true);
      // Central carriage + sliding 2040 arm
      eng.addBox(polys, hx, 300, 71, 142, 106, 8, BLUE, 0.65);
      eng.addBox(polys, hx, armMidY, 108, 20, 640, 40, SLATE, 0.55);
      eng.addBox(polys, hx, armFrontY - 6, 74, 58, 12, 92, BLUE, 0.75);
      eng.addBox(polys, hx + 26, armFrontY - 22, 48, 13, 22, 22, "#0284c7", hAlpha("W6"));
      // Rear case (MKS DLC32 vs Arduino Uno + Red CNC Shield v3 + Green 5V Buck!)
      const cDrop = (1 - pCase) * 35;
      eng.addBox(polys, -190, 364, (isArd ? 22 : 16) + cDrop, 122, 88, isArd ? 44 : 32, "#e2e8f0", 0.95);
      if (isArd) {
        eng.addBox(polys, -210, 364, 34 + cDrop, 68, 53, 3, "#0284c7", 1.0);
        eng.addBox(polys, -210, 364, 44 + cDrop, 68, 53, 3, "#dc2626", 1.0);
        eng.addBox(polys, -154, 376, 36 + cDrop, 22, 17, 4, GREEN, hAlpha("W1"));
        eng.addBox(polys, -218, 374, 50 + cDrop, 14, 18, 8, BLUE, hAlpha("U1_U2"));
        eng.addBox(polys, -196, 374, 50 + cDrop, 14, 18, 8, PURPLE, hAlpha("U1_U2"));
      } else {
        eng.addBox(polys, -190, 364, 32.5 + cDrop, 110, 82, 2.5, "#15803d", 1.0);
        eng.addBox(polys, -212, 372, 38 + cDrop, 14, 18, 8, BLUE, hAlpha("U1_U2"));
        eng.addBox(polys, -188, 372, 38 + cDrop, 14, 18, 8, PURPLE, hAlpha("U1_U2"));
      }
      eng.addBox(polys, -355, 390, 14, 48, 108, 28, DARK_HW, hAlpha("W1"));
      eng.addCyl(polys, -340, 420, 28, 30, 2.5, GREEN, 8, hAlpha("W1"));
      // X-Min stationary on Left Pedestal + Y-Min moving on Central X-Carriage
      eng.addBox(polys, -406, 262, 34, 18, 10, 12, "#f8fafc", hAlpha("W7"));
      eng.addBox(polys, hx - 28, 248, 74, 18, 10, 12, GREEN, hAlpha("W8"));

      // W4 (Motor A) + W7 (X-Min) tucked stationary inside rear 4040 groove!
      const a4 = hAlpha("W4");
      eng.addWire(lines, [-412,333,24], [-345,314,26], [-270,314,26], [-220,330,30], BLUE, 2.5, a4, 0.1, pW47, clock);
      const a7 = hAlpha("W7");
      eng.addWire(lines, [-406,262,34], [-370,312,32], [-280,312,32], [-210,330,30], "#94a3b8", 2.2, a7, 0.35, pW47, clock);
      // W5 (Motor B) runs stationary through Center Foot trough along 900mm 4040!
      const a5 = hAlpha("W5");
      eng.addWire(lines, [412,333,24], [190,322,26], [0,334,24], [-152,330,30], PURPLE, 2.5, a5, 0.2, pW5, clock);
      // W8 (Y-Min on Central X-Carriage) + W6 (175cm MG90S servo umbilical along 2040 top slot -> tail loop -> carriage -> case!)
      const a8 = hAlpha("W8");
      eng.addWire(lines, [-168,334,34], [(-168+hx)*0.5, 360, 124], [hx-46, 320, 110], [hx-28, 248, 76], GREEN, 2.3, a8, 0.2, pUmb, clock);
      const a6 = hAlpha("W6");
      eng.addWire(lines, [-178,334,34], [(-178+hx)*0.5, 370, 138], [hx-38, 330, 126], [hx-22, 310, 118], "#ea580c", 2.8, a6, 0.0, pUmb, clock);
      eng.addWire(lines, [hx-22, 310, 118], [hx-18, (310+armRearY)*0.5, 162], [hx, armRearY+10, 152], [hx, armRearY, 130], "#ea580c", 2.8, a6, 0.35, pUmb, clock);
      eng.addWire(lines, [hx, armRearY, 130], [hx, armMidY, 130], [hx, armFrontY+40, 130], [hx+26, armFrontY-22, 60], "#ea580c", 2.8, a6, 0.7, pUmb, clock);
      // W1 & W2
      const a1 = hAlpha("W1");
      eng.addWire(lines, [-332,390,18], [-290,382,24], [-265,372,24], [-252,364,22], RED, 2.8, a1, 0.2, pPow, clock);
      const a2 = hAlpha("W2");
      eng.addWire(lines, [-128,364,22], [-80,390,20], [-40,425,14], [10,445,10], BLUE, 2.3, a2, 0.3, pPow, clock);

      labels.push([[-190,364,isArd ? 52 : 42], -18, -22, isArd ? (pl ? "Arduino Uno + Shield CNC V3 + Buck 5V" : "Arduino Uno + CNC Shield v3 + 5V Buck") : (pl ? "Obudowa MKS DLC32 (za 4040)" : "MKS DLC32 Case (Behind 4040)"), isArd ? RED : GREEN, 1.0]);
      labels.push([[hx, armMidY, 132], 18, -20, isArd ? (pl ? "W6 -> Z+/D11 + Buck 5V (175 cm)" : "W6 -> Z+/D11 + 5V Buck (175 cm)") : (pl ? "W6 w górnym rowku 2040 (175 cm)" : "W6 in Top 2040 V-Slot (175 cm)"), "#ea580c", a6]);
      labels.push([[180, 322, 28], 16, -18, pl ? "W5 w rowku 4040 + stopa środ." : "W5 in 4040 Slot + Center Foot", PURPLE, a5]);
      labels.push([[-406, 262, 42], -20, 18, isArd ? "X-Min (D9)" : "X-Min (W7)", SLATE_DARK, a7]);
    }

    function drawFrame() {
      if (!canvas.isConnected) return;
      const sz = eng.sizeCanvas();
      if (!sz) { requestAnimationFrame(drawFrame); return; }
      clock += 0.016;
      if (playing) {
        t += 0.00105; // Deliberate slow ~16-second cycle!
        if (t >= 1.0) { t = 1.0; playing = false; syncPlayBtn(); }
        if (scrubber) scrubber.value = String(Math.round(t * 1000));
      }
      if (pctOut) pctOut.textContent = `${Math.round(t * 100)}%`;
      const pIdx = Math.min(phases.length - 1, Math.floor(t * phases.length));
      if (phaseOut) phaseOut.textContent = pl ? phases[pIdx].pl : phases[pIdx].en;

      const polys = [], lines = [], labels = [];

      if (key === "step-1") {
        eng.drawDeskGrid(-380, 380, -340, 360, 100, sz.w, sz.h);
        const fDrop = (1 - seg(t, 0.0, 0.35)) * 70;
        const brkSlide = seg(t, 0.32, 0.65);
        const papSlide = seg(t, 0.62, 1.0);
        // Safe desk zone highlight
        eng.addLine(lines, [-350,-325,1], [350,-325,1], BLUE, 1.6, 0.7, [6,4]);
        eng.addLine(lines, [350,-325,1], [350,325,1], BLUE, 1.6, 0.7, [6,4]);
        eng.addLine(lines, [350,325,1], [-350,325,1], BLUE, 1.6, 0.7, [6,4]);
        eng.addLine(lines, [-350,325,1], [-350,-325,1], BLUE, 1.6, 0.7, [6,4]);
        drawBaseFrame(eng, polys, false, 0.9, 0.95);
        polys.forEach((p) => p.pts.forEach((pt) => { pt[2] += fDrop; }));
        eng.addBox(polys, lerp(-420, -340, brkSlide), 180, 14, 48, 108, 28, DARK_HW);
        eng.addCyl(polys, lerp(-420, -328, brkSlide), 210, 28, 30, 2.5, GREEN, 8);
        eng.addBox(polys, 0, lerp(-320, 10, papSlide), 0.6, 420, 297, 0.6, "#dbeafe", 1.0, BLUE);
        labels.push([[0, -260, 14], -20, 26, pl ? "Szczelina 14 mm pod szyną" : "14 mm Front Paper Slot", BLUE_DARK]);
        labels.push([[-340, 180, 30], -18, -22, "CE 240V → 12V 5A", GREEN]);
      } else if (key === "step-2") {
        eng.drawDeskGrid(-380, 380, -320, 320, 80, sz.w, sz.h);
        const f = seg(t, 0.12, 0.92);
        // 3x 600mm rails + 2x 500mm rails glide from kit rows into exact frame positions!
        eng.addBox(polys, 0, lerp(-160, -260, f), lerp(10, 24, f), 580, 20, 20, SLATE);
        eng.addBox(polys, 0, lerp(-90, 260, f), lerp(10, 24, f), 580, 20, 20, SLATE);
        eng.addBox(polys, 0, lerp(-20, 0, f), lerp(10, 46, f), 580, 20, 20, BLUE_SOFT);
        eng.addBox(polys, lerp(-240, -280, f), lerp(95, 0, f), lerp(10, 24, f), 20, 500, 20, SLATE);
        eng.addBox(polys, lerp(240, 280, f), lerp(95, 0, f), lerp(10, 24, f), 20, 500, 20, SLATE);
        // 9x POM V-wheels row
        for (let i = 0; i < 9; i++) {
          eng.addCyl(polys, lerp(-160 + i * 40, -240 + (i % 3) * 240, f), lerp(180, -100 + Math.floor(i / 3) * 100, f), 0, 10, 11.5, i % 3 === 0 ? BLUE_DARK : DARK_HW, 12);
        }
        labels.push([[0, lerp(-20,0,f), lerp(20,56,f)], 14, -22, "3× 600 mm + 2× 500 mm (2020 V-Slot)", BLUE_DARK]);
      } else if (key === "step-3") {
        if (w3dMode === "bench") {
          eng.drawDeskGrid(-290, 240, -160, 180, 40, sz.w, sz.h);
          drawWorkbenchWiring(polys, lines, labels, t);
        } else {
          eng.drawDeskGrid(-410, 350, -320, 370, 100, sz.w, sz.h);
          drawRealInPlotterRouting(polys, lines, labels, t);
        }
      } else if (key === "step-4") {
        const mf = DATA.bambu3mf;
        const p = mf.plates[(state.selectedPlate || 1) - 1] || mf.plates[0];
        const drop = (1 - seg(t, 0.0, 0.28)) * 55;
        const sweep = seg(t, 0.25, 0.85);
        eng.drawDeskGrid(0, 256, 0, 256, 32, sz.w, sz.h, 0);
        p.parts.forEach((part) => {
          const curZ = Math.max(0.4, part.z * sweep);
          eng.addBox(polys, part.x0 + part.w/2, part.y0 + part.h/2, curZ/2 + drop, part.w, part.h, curZ, BLUE, 0.88);
        });
        // Sweeping blue Z-layer plane
        const layerZ = sweep * p.bbox.max_z;
        if (t > 0.25 && t < 0.86) {
          eng.addBox(polys, 128, 128, layerZ, 252, 252, 0.8, "#0284c7", 0.16, "#0284c7");
        }
        labels.push([[128, 128, Math.max(12, layerZ)], 22, -20, `Bambu A1 · Z=${layerZ.toFixed(1)} mm (${pl ? "0 podpór" : "0 supports"})`, BLUE_DARK]);
      } else if (key === "step-5") {
        eng.drawDeskGrid(-380, 380, -330, 330, 100, sz.w, sz.h);
        const pads = seg(t, 0.0, 0.22);
        const rails = seg(t, 0.20, 0.52);
        const sq = seg(t, 0.50, 0.78);
        const sw = seg(t, 0.76, 1.0);
        [-1, 1].forEach((s) => {
          eng.addBox(polys, s*280, -260, 34, 56, 52, 68, BLUE);
          eng.addBox(polys, s*280,  260, 25, 62, 58, 48, BLUE);
          if (pads > 0.05) {
            eng.addBox(polys, s*280, -260, 1.5 - (1-pads)*18, 46, 42, 3, DARK_HW);
            eng.addBox(polys, s*280,  260, 1.5 - (1-pads)*18, 52, 48, 3, DARK_HW);
          }
        });
        const rOff = (1 - rails) * 90;
        const skew = (1 - sq) * 18;
        eng.addBox(polys, -280 - rOff, 0, 24, 20, 500, 20, SLATE);
        eng.addBox(polys,  280 + rOff, 0, 24, 20, 500, 20, SLATE);
        eng.addBox(polys, skew, -260 - rOff, 24, 580, 20, 20, SLATE);
        eng.addBox(polys, -skew, 260 + rOff, 24, 580, 20, 20, SLATE);
        if (sq > 0.05) {
          eng.addLine(lines, [-268+skew,-248,26], [268-skew,248,26], sq > 0.85 ? GREEN : AMBER, 2.2, 1.0, [7,4]);
          eng.addLine(lines, [268+skew,-248,26], [-268-skew,248,26], sq > 0.85 ? GREEN : AMBER, 2.2, 1.0, [7,4]);
          labels.push([[0,0,28], 18, -22, `|D1 − D2| = ${((1-sq)*11.4+0.2).toFixed(1)} mm`, sq > 0.85 ? GREEN : AMBER]);
        }
        if (sw > 0.05) {
          eng.addBox(polys, -270, 214, 30 + (1-sw)*25, 22, 12, 14, GREEN);
          labels.push([[-270,214,38], -22, -18, "KW11 Y-Min", GREEN]);
        }
      } else if (key === "step-6") {
        // DETAILED 5-PHASE CARRIAGES, ECCENTRICS, IDLERS & 600mm X-BRIDGE ANIMATION!
        eng.drawDeskGrid(-360, 360, -280, 280, 80, sz.w, sz.h);
        const pFix = seg(t, 0.0, 0.22);
        const pEcc = seg(t, 0.20, 0.42);
        const pSlide = seg(t, 0.40, 0.62);
        const pBridge = seg(t, 0.60, 0.80);
        const pTune = seg(t, 0.80, 1.0);

        drawBaseFrame(eng, polys, false, 0.72, 0.75);
        const carY = lerp(-340, 0, pSlide) + (pTune > 0.2 ? Math.sin((pTune - 0.2) * 6.28 * 1.5) * 95 : 0);

        [-1, 1].forEach((s) => {
          const cx = s * 280;
          // Y-carriage plate
          eng.addBox(polys, cx, carY, 38, 52, 76, 14, BLUE);
          // 2x outer fixed POM V-wheels descending into position
          [-26, 26].forEach((wy) => {
            const wDrop = (1 - pFix) * 45;
            eng.addCyl(polys, cx + s * 20, carY + wy, 19 + wDrop, 29 + wDrop, 11.8, DARK_HW, 12);
            eng.addCyl(polys, cx + s * 20, carY + wy, 29 + wDrop, 35 + wDrop, 4.2, SLATE, 8);
          });
          // 1x inner eccentric V-wheel + hex eccentric spacer
          const eDrop = (1 - pEcc) * 55;
          const eccAngle = pTune * Math.PI * 1.2;
          const eccShift = Math.sin(eccAngle) * 1.4;
          eng.addCyl(polys, cx - s * (20 - eccShift), carY, 19 + eDrop, 29 + eDrop, 11.8, pTune > 0 ? BLUE_DARK : DARK_HW, 12);
          eng.addCyl(polys, cx - s * 20, carY, 29 + eDrop, 35 + eDrop, 6.2, "#eab308", 6);
          // Stacked GT2 turning idlers
          [-19, 19].forEach((iy) => {
            eng.addCyl(polys, cx - s * 28, carY + iy, 56 + eDrop, 72 + eDrop, 7.5, SLATE, 10);
          });
        });

        // 600 mm moving X-bridge lowers cleanly into both saddles (2 mm gap above Y-rail tops!)
        const bDrop = (1 - pBridge) * 95;
        eng.addBox(polys, 0, carY, 46 + bDrop, 590, 20, 20, pBridge > 0.1 ? "#cbd5e1" : BLUE_SOFT);

        // Callouts matching active phase
        if (t < 0.24) labels.push([[280 + 20, carY - 26, 35], 16, -24, pl ? "2× kółka stałe + tuleja 6 mm" : "2× Fixed V-Wheels + 6 mm Spacer", BLUE_DARK]);
        else if (t < 0.44) labels.push([[-260, carY, 36], -24, -28, pl ? "Tuleja mimośrodowa (otwór 7,2 mm)" : "Hex Eccentric Spacer (7.2 mm bore)", AMBER]);
        else if (t < 0.64) labels.push([[-280, carY, 46], -22, -24, pl ? "Wsuwanie na szyny 500 mm" : "Slide Onto 500 mm Y-Rails", BLUE_DARK]);
        else if (t < 0.82) labels.push([[0, carY, 56 + bDrop], 14, -24, pl ? "Mostek X 600 mm (2 mm nad Y)" : "600 mm X-Bridge (2 mm clear)", BLUE_DARK]);
        else labels.push([[-260, carY, 36], -24, -28, pl ? "Klucz 10 mm → zero luzu + test" : "10 mm Wrench → Zero Play + Glide", GREEN]);
      } else if (key === "step-7") {
        eng.drawDeskGrid(-360, 360, -310, 310, 100, sz.w, sz.h);
        const pM = seg(t, 0.0, 0.22);
        const pP = seg(t, 0.20, 0.40);
        const pA = seg(t, 0.38, 0.66);
        const pB = seg(t, 0.64, 0.88);
        const pTune = seg(t, 0.86, 1.0);
        const { fY, rY } = drawBaseFrame(eng, polys, false, 0.65, 0.8);
        const gy = -10;
        [-1, 1].forEach((s) => {
          eng.addBox(polys, s * 280, gy, 38, 46, 74, 20, BLUE);
          const mDrop = (1 - pM) * 60;
          eng.addBox(polys, s * 258, rY - 15, 24 - mDrop, 42, 42, 40, DARK_HW);
          const puDrop = (1 - pP) * 40;
          eng.addCyl(polys, s * 258, rY - 15, 58 + puDrop, (s === -1 ? 66 : 74) + puDrop, 7.5, s === -1 ? BLUE : PURPLE, 10);
          eng.addCyl(polys, s * 258, fY + 15, 58, 74, 7.5, SLATE, 10);
        });
        eng.addBox(polys, 0, gy, 46, 590, 20, 20, SLATE);
        eng.addBox(polys, 0, gy - 14, 46, 56, 20, 32, BLUE);
        const pluck = pTune > 0 ? Math.sin(clock * 28) * 3.5 * pTune : 0;
        // Progressive Belt A (lower Z=62) & Belt B (upper Z=70)
        const aPts = [[-264,rY-15,62],[-264,fY+15,62],[-252,gy-19,62],[-24,gy-19,62],[24,gy-19,62],[252,gy-19,62],[252,rY-15,62],[-258,rY-9,62]];
        const bPts = [[264,rY-15,70],[264,fY+15,70],[252,gy-19,70],[24,gy-19,70],[-24,gy-19,70],[-252,gy-19,70],[-252,rY-15,70],[258,rY-9,70]];
        const drawPath = (pts, frac, col, vib) => {
          const cnt = Math.floor((pts.length - 1) * clamp01(frac));
          for (let i = 0; i < cnt; i++) {
            const p0 = pts[i], p1 = pts[i+1];
            eng.addLine(lines, [p0[0]+(i===0?vib:0), p0[1], p0[2]], [p1[0]+(i===0?vib:0), p1[1], p1[2]], col, 2.6);
          }
        };
        drawPath(aPts, pA, BLUE_DARK, pluck);
        drawPath(bPts, pB, "#4f46e5", -pluck);
        labels.push([[-258, rY-15, 70], -18, -22, "Belt A · Z=62 mm", BLUE_DARK]);
        labels.push([[258, rY-15, 78], 14, -22, "Belt B · Z=70 mm (+2mm gap)", "#4f46e5"]);
      } else if (key === "step-8") {
        eng.drawDeskGrid(-120, 120, -100, 100, 25, sz.w, sz.h, 0);
        const pCar = seg(t, 0.0, 0.2);
        const pLm = seg(t, 0.18, 0.36);
        const pRod = seg(t, 0.34, 0.56);
        const pDrop = t > 0.52 && t < 0.72 ? Math.sin((t - 0.52) / 0.2 * Math.PI) * 14 : 0;
        const pCol = seg(t, 0.68, 0.86);
        const pSrv = seg(t, 0.84, 1.0);
        // X-bridge section
        eng.addBox(polys, 0, 16, 46, 220, 20, 20, SLATE, 0.7);
        eng.addBox(polys, 0, 2 - (1-pCar)*30, 46, 62, 14, 34, BLUE);
        // Twin 6x80mm shafts drop through clamps
        [-11, 11].forEach((sx) => {
          eng.addCyl(polys, sx, -14, 12 + (1-pRod)*55, 86 + (1-pRod)*55, 3.0, "#cbd5e1", 10);
          eng.addCyl(polys, sx, -14, 24 + pDrop + (1-pLm)*30, 44 + pDrop + (1-pLm)*30, 6.0, SLATE_DARK, 10);
        });
        // Z-slider block
        eng.addBox(polys, 0, -18, 34 + pDrop, 38, 16, 30, BLUE_DARK);
        // Magnetic 90° V-prism pen collet slides onto dovetail
        const colOff = (1 - pCol) * 42;
        eng.addBox(polys, 0, -34 - colOff, 32 + pDrop, 28, 22, 24, BLUE);
        eng.addCyl(polys, 0, -34 - colOff, 6 + pDrop, 102 + pDrop, 5.2, DARK_HW, 10);
        // MG90S servo mounts (cam stays off!)
        eng.addBox(polys, 34 + (1-pSrv)*30, -12, 48, 13, 23, 23, "#0284c7");
        labels.push([[0, -18, 46 + pDrop], -22, -22, pl ? "Suwak LM6UU (swobodny spadek)" : "LM6UU Gravity-Float Slide", BLUE_DARK]);
        labels.push([[34, -12, 60], 18, -18, pl ? "MG90S (bez krzywki!)" : "MG90S (Cam OFF!)", "#0284c7"]);
      } else if (key === "step-9") {
        if (w3dMode === "bench") {
          eng.drawDeskGrid(-290, 240, -160, 180, 40, sz.w, sz.h);
          drawWorkbenchWiring(polys, lines, labels, t);
        } else {
          eng.drawDeskGrid(-410, 350, -320, 370, 100, sz.w, sz.h);
          drawRealInPlotterRouting(polys, lines, labels, t);
        }
      } else if (key === "step-10") {
        eng.drawDeskGrid(-360, 360, -310, 310, 100, sz.w, sz.h);
        const pCam = seg(t, 0.0, 0.25);
        const pLift = seg(t, 0.25, 0.50);
        const pJog = seg(t, 0.50, 0.78);
        const pHome = seg(t, 0.78, 1.0);
        drawBaseFrame(eng, polys, false, 0.75, 0.85);
        const hx = lerp(0, Math.sin(pJog * 6.28) * 120, pJog > 0 && pJog < 1 ? 1 : 0) * (1 - pHome) + (-220) * pHome;
        const hy = lerp(0, Math.cos(pJog * 6.28) * 80, pJog > 0 && pJog < 1 ? 1 : 0) * (1 - pHome) + 210 * pHome;
        const zL = pLift * 12 * (1 - pHome * 0.2);
        eng.addBox(polys, 0, hy, 46, 590, 20, 20, SLATE);
        eng.addBox(polys, hx, hy - 16, 48, 56, 20, 34, BLUE);
        eng.addBox(polys, hx + 28, hy - 22, 48, 13, 22, 22, "#0284c7");
        eng.addBox(polys, hx + 18 - (1-pCam)*20, hy - 28, 42 + zL * 0.4, 16, 6, 8, "#eab308");
        eng.addCyl(polys, hx, hy - 36, 4 + zL, 108 + zL, 5.2, DARK_HW, 10);
        labels.push([[hx + 28, hy - 22, 62], 18, -18, pHome > 0.3 ? "$H → (0,0) OK" : (pLift > 0.2 ? "G0 Z10 (+11mm)" : "G0 Z0 (2mm gap)"), BLUE_DARK]);
      } else if (key === "step-11") {
        eng.drawDeskGrid(-360, 360, -300, 300, 100, sz.w, sz.h);
        drawBaseFrame(eng, polys, false, 0.72, 0.8);
        eng.addBox(polys, 0, 10, 0.4, 420, 297, 0.6, "#ffffff", 1.0, "#94a3b8");
        // Benchtop pen_height_jig next to paper
        eng.addBox(polys, 210, -140, 8, 64, 54, 16, BLUE_SOFT);
        const sq = seg(t, 0.28, 0.72);
        const circ = seg(t, 0.70, 1.0);
        const path = [[-50,-50],[50,-50],[50,50],[-50,50],[-50,-50],[50,50],[-50,-50]];
        const segN = Math.floor(sq * (path.length - 1));
        for (let i = 0; i < segN; i++) {
          eng.addLine(lines, [path[i][0],path[i][1]+10,1], [path[i+1][0],path[i+1][1]+10,1], BLUE_DARK, 2.0);
        }
        for (let i = 1; i <= Math.floor(circ * 48); i++) {
          const u0 = (i-1)/48*6.283, u1 = i/48*6.283;
          eng.addLine(lines, [Math.cos(u0)*25, Math.sin(u0)*25+10, 1], [Math.cos(u1)*25, Math.sin(u1)*25+10, 1], GREEN, 1.8);
        }
        const tip = t < 0.28 ? [210, -140, 18] : (sq < 1 ? [path[segN][0], path[segN][1]+10, 1] : [Math.cos(circ*6.283)*25, Math.sin(circ*6.283)*25+10, 1]);
        eng.addBox(polys, 0, tip[1] + 24, 46, 590, 20, 20, SLATE, 0.55);
        eng.addBox(polys, tip[0], tip[1] + 10, 46, 48, 20, 30, BLUE);
        eng.addCyl(polys, tip[0], tip[1], tip[2], tip[2] + 95, 5.2, DARK_HW, 10);
        labels.push([[210,-140,18], -16, -24, "pen_height_jig (14.0 mm)", BLUE_DARK]);
        labels.push([[50,60,2], 18, -18, "100.00 × 100.00 mm (141.42 diag)", GREEN]);
      } else if (key === "step-12") {
        // step-12: v1 A3 -> v2 A2 Y-rail extension + 4-pen passive dock + M6 swap!
        eng.drawDeskGrid(-380, 380, -490, 490, 100, sz.w, sz.h);
        const grow = seg(t, 0.0, 0.30);
        const docks = seg(t, 0.28, 0.52);
        const swap = seg(t, 0.50, 0.85);
        const fD = lerp(500, 800, grow);
        const fY = -(fD/2+10), rY = fD/2+10;
        eng.addBox(polys, 0, 10, 0.4, 420, lerp(297, 594, grow), 0.6, "#eff6ff", 1.0, BLUE);
        drawBaseFrame(eng, polys, grow > 0.5 ? true : false, 0.85, 0.9);
        // 4 passive dock slots clipped onto front 600mm rail
        if (docks > 0.05) {
          ["#0284c7", "#1d4ed8", "#15803d", "#334155"].forEach((pc, idx) => {
            const dx = -105 + idx * 70, dy = fY + 26;
            eng.addBox(polys, dx, dy-6, 24 - (1-docks)*28, 34, 24, 14, BLUE);
            eng.addCyl(polys, dx, dy+4, 26 - (1-docks)*28, 40 - (1-docks)*28, 10, BLUE_SOFT, 8);
            if (!(idx === 1 && swap > 0.45)) {
              eng.addCyl(polys, dx, dy+4, 10 - (1-docks)*28, 96 - (1-docks)*28, 5.2, pc, 8);
            }
          });
        }
        const hx = swap < 0.45 ? lerp(-105, -35, swap / 0.45) : lerp(-35, 30, (swap - 0.45) / 0.4);
        const gy = swap < 0.45 ? fY + 80 : lerp(fY + 80, 0, (swap - 0.45) / 0.4);
        eng.addBox(polys, 0, gy, 46, 590, 20, 20, SLATE, 0.72);
        eng.addBox(polys, hx, gy - 14, 46, 52, 20, 32, BLUE);
        eng.addCyl(polys, hx, gy - 32, 12, 102, 5.2, swap > 0.45 ? "#1d4ed8" : DARK_HW, 10);
        labels.push([[0, rY, 26], 16, -18, `Y-rails: ${Math.round(fD)} mm (${grow > 0.5 ? "A2" : "A3"})`, BLUE_DARK]);
        labels.push([[0, fY + 30, 96], 16, 24, pl ? "Dok 4 pisaków M6 (0 silników)" : "4-Pen M6 Dock (0 extra motors)", GREEN]);
      } else if (key === "ax-step-1") {
        eng.drawDeskGrid(-520, 520, -320, 620, 100, sz.w, sz.h);
        const drop = (1 - seg(t, 0.0, 0.35)) * 70;
        const brk = seg(t, 0.32, 0.66);
        const pap = seg(t, 0.62, 1.0);
        drawAxiDrawBase(eng, polys, 0.9, 0.95, true);
        polys.forEach((p) => p.pts.forEach((pt) => { pt[2] += drop; }));
        eng.addBox(polys, lerp(-520, -355, brk), 390, 14, 48, 108, 28, DARK_HW);
        eng.addBox(polys, 0, lerp(-360, -38, pap), 0.6, 594, 420, 0.6, "#dbeafe", 1.0, BLUE);
        eng.addLine(lines, [-297, 360, 2], [297, 360, 2], AMBER, 1.8, 0.9, [6, 4]);
        labels.push([[0, -38, 4], 16, 22, pl ? "Otwarte z 3 stron pole A2 (594×420 mm)" : "Open 3-Sided A2 Zone (594×420 mm)", BLUE_DARK]);
        labels.push([[0, 520, 10], 12, -18, pl ? "Zapas +450 mm za belką na ramię" : "+450 mm Rear Clearance for Retracted Arm", AMBER]);
      } else if (key === "ax-step-2") {
        eng.drawDeskGrid(-520, 520, -280, 480, 100, sz.w, sz.h);
        const f = seg(t, 0.12, 0.92);
        eng.addBox(polys, 0, lerp(-80, 290, f), lerp(20, 26, f), 900, 40, 40, SLATE);
        eng.addBox(polys, 0, lerp(-10, 280, f), lerp(4, 50, f), 800, 12, 8, SLATE_DARK);
        eng.addBox(polys, 0, lerp(110, 200, f), lerp(20, 108, f), 20, 640, 40, BLUE_SOFT);
        eng.addBox(polys, 0, lerp(110, 200, f), lerp(4, 84, f), 12, 600, 8, GREEN);
        labels.push([[0, lerp(-80,290,f), 58], 18, -22, "4040 (900mm) + MGN12H (800mm) + 2040 (640mm) + MGN12H (600mm)", BLUE_DARK]);
      } else if (key === "ax-step-3") {
        if (w3dMode === "bench") {
          eng.drawDeskGrid(-290, 240, -160, 180, 40, sz.w, sz.h);
          if (state.controller === "arduino_cnc_v3") drawArduinoCncWorkbench(polys, lines, labels, t);
          else drawWorkbenchWiring(polys, lines, labels, t);
        } else {
          eng.drawDeskGrid(-520, 520, -320, 620, 100, sz.w, sz.h);
          drawAxiDrawInPlotterRouting(polys, lines, labels, t);
        }
      } else if (key === "ax-step-4") {
        const mf = DATA.bambu3mf;
        const p = mf.plates[(state.selectedPlate || 1) - 1] || mf.plates[0];
        const drop = (1 - seg(t, 0.0, 0.28)) * 55;
        const sweep = seg(t, 0.25, 0.85);
        eng.drawDeskGrid(0, 256, 0, 256, 32, sz.w, sz.h, 0);
        p.parts.forEach((part) => {
          const curZ = Math.max(0.4, part.z * sweep);
          eng.addBox(polys, part.x0 + part.w/2, part.y0 + part.h/2, curZ/2 + drop, part.w, part.h, curZ, BLUE, 0.88);
        });
        const layerZ = sweep * p.bbox.max_z;
        if (t > 0.25 && t < 0.86) eng.addBox(polys, 128, 128, layerZ, 252, 252, 0.8, "#0284c7", 0.16, "#0284c7");
        labels.push([[128, 128, Math.max(12, layerZ)], 22, -20, `Bambu A1 · Plate ${p.plate}/3 · Z=${layerZ.toFixed(1)} mm`, BLUE_DARK]);
      } else if (key === "ax-step-5") {
        eng.drawDeskGrid(-520, 520, -120, 520, 100, sz.w, sz.h);
        const pCenter = seg(t, 0.0, 0.25);
        const pPeds = seg(t, 0.22, 0.52);
        const pRail = seg(t, 0.50, 0.80);
        const pSw = seg(t, 0.78, 1.0);
        eng.addBox(polys, 0, 290, 26, 900, 40, 40, SLATE);
        eng.addBox(polys, 0, 292, 5 - (1 - pCenter) * 40, 44, 136, 10, BLUE);
        eng.addBox(polys, 0, 290, 20 - (1 - pCenter) * 40, 40, 54, 32, BLUE);
        [-1, 1].forEach((s) => {
          const off = (1 - pPeds) * 110;
          eng.addBox(polys, s * (432 + off), 294, 6, 62, 146, 12, BLUE);
          eng.addBox(polys, s * (432 + off), 310, 31, 56, 94, 40, BLUE);
        });
        const rDrop = (1 - pRail) * 65;
        eng.addBox(polys, 0, 280, 50 + rDrop, 800, 12, 8, SLATE_DARK);
        [-52, 52].forEach((sx) => eng.addBox(polys, sx, 280, 54 + rDrop, 44, 27, 10, GREEN));
        if (pSw > 0.05) eng.addBox(polys, -406, 262, 34 + (1 - pSw) * 28, 18, 10, 12, GREEN);
        labels.push([[0, 280, 58 + rDrop], 16, -24, pl ? "Szyna MGN12H 800 mm w przednim rowku 4040" : "800 mm MGN12H Rail in Top-Front 4040 Slot", GREEN]);
        labels.push([[0, 224, 12], -18, 22, pl ? "Środkowa stopa (max rozpiętość 450 mm!)" : "Center Foot (Cuts Span to 450 mm!)", BLUE_DARK]);
      } else if (key === "ax-step-6") {
        eng.drawDeskGrid(-180, 180, 140, 460, 40, sz.w, sz.h);
        const pIdl = seg(t, 0.0, 0.28);
        const pYblk = seg(t, 0.25, 0.55);
        const pSeat = seg(t, 0.52, 0.80);
        const pSlide = t > 0.80 ? Math.sin((t - 0.80) / 0.20 * Math.PI * 2) * 55 : 0;
        eng.addBox(polys, 0, 290, 26, 360, 40, 40, SLATE, 0.72);
        eng.addBox(polys, 0, 280, 50, 360, 12, 8, SLATE_DARK);
        [-52, 52].forEach((sx) => eng.addBox(polys, pSlide + sx, 280, 54, 44, 27, 10, GREEN));
        const sDrop = (1 - pSeat) * 55;
        eng.addBox(polys, pSlide, 300, 71 + sDrop, 142, 106, 8, BLUE);
        [-24, 24].forEach((sx) => [320, 346].forEach((iy) => {
          eng.addCyl(polys, pSlide + sx, iy, 56 + sDrop - (1 - pIdl) * 22, 64 + sDrop - (1 - pIdl) * 22, 7.5, AMBER, 10);
        }));
        [260, 340].forEach((yy) => eng.addBox(polys, pSlide, yy, 80 + sDrop + (1 - pYblk) * 32, 27, 44, 10, GREEN));
        labels.push([[pSlide, 300, 86 + sDrop], 18, -22, pl ? "2× MGN12H Y (rozstaw 80 mm) + 4 rolki gładkie" : "2× MGN12H Y-Blocks (80 mm pitch) + 4 Smooth Idlers", BLUE_DARK]);
      } else if (key === "ax-step-7") {
        eng.drawDeskGrid(-480, 480, -300, 660, 100, sz.w, sz.h);
        const pRail = seg(t, 0.0, 0.25);
        const pSlide = seg(t, 0.25, 0.62);
        const pCaps = seg(t, 0.60, 0.85);
        const pTest = t > 0.85 ? Math.sin((t - 0.85) / 0.15 * Math.PI * 2) * 140 : 0;
        drawAxiDrawBase(eng, polys, 0.72, 0.78, true);
        eng.addBox(polys, 0, 300, 71, 142, 106, 8, BLUE);
        [260, 340].forEach((yy) => eng.addBox(polys, 0, yy, 80, 27, 44, 10, GREEN));
        const armFrontY = lerp(340, -10, pSlide) + pTest;
        const armRearY = armFrontY + 640, armMidY = (armFrontY + armRearY) / 2;
        eng.addBox(polys, 0, armMidY, 108, 20, 640, 40, "#cbd5e1");
        eng.addBox(polys, 0, armMidY, 84 - (1 - pRail) * 24, 12, 600, 8, GREEN);
        const cOff = (1 - pCaps) * 75;
        eng.addBox(polys, 0, armFrontY - 6 - cOff, 74, 62, 12, 98, BLUE);
        eng.addBox(polys, 0, armRearY + 8 + cOff, 90, 38, 16, 70, BLUE);
        labels.push([[0, armMidY, 130], 18, -18, pl ? "Ramię 2040 pionowo (640 mm) + MGN12H 600 mm" : "640 mm Upright 2040 Y-Arm + 600 mm MGN12H", BLUE_DARK]);
      } else if (key === "ax-step-8") {
        eng.drawDeskGrid(-520, 520, -240, 620, 100, sz.w, sz.h);
        const pMot = seg(t, 0.0, 0.24);
        const pBelt = seg(t, 0.22, 0.82);
        const pTune = seg(t, 0.80, 1.0);
        drawAxiDrawBase(eng, polys, 0.65, 0.82, true);
        const hx = 40, armFrontY = -10, armRearY = 630;
        eng.addBox(polys, hx, 300, 71, 142, 106, 8, BLUE, 0.72);
        eng.addBox(polys, hx, 310, 108, 20, 640, 40, SLATE, 0.55);
        eng.addBox(polys, hx, armFrontY - 6, 74, 58, 12, 92, BLUE, 0.8);
        eng.addBox(polys, hx, armRearY + 8, 90, 38, 16, 70, BLUE, 0.8);
        [-1, 1].forEach((s) => eng.addCyl(polys, s * 432, 333, 54 + (1 - pMot) * 35, 66 + (1 - pMot) * 35, 8.0, AMBER, 10));
        drawAxiDrawBelt(eng, lines, hx, armFrontY, armRearY, pTune > 0.3 ? GREEN : BLUE_DARK, pBelt);
        labels.push([[0, 333, 70], 14, -22, pl ? "Jeden poziom paska Z=60 mm · 0 krzyżowania!" : "Single-Plane Z=60 mm CoreXY Belt · 0 Crossings!", BLUE_DARK]);
      } else if (key === "ax-step-9") {
        eng.drawDeskGrid(-120, 120, -100, 100, 25, sz.w, sz.h, 0);
        const pLm = seg(t, 0.0, 0.26);
        const pRod = seg(t, 0.24, 0.52);
        const pDrop = t > 0.50 && t < 0.70 ? Math.sin((t - 0.50) / 0.2 * Math.PI) * 14 : 0;
        const pCol = seg(t, 0.66, 0.86);
        const pSrv = seg(t, 0.84, 1.0);
        eng.addBox(polys, 0, 36, 108, 20, 60, 40, SLATE, 0.75);
        eng.addBox(polys, 0, 2, 74, 62, 12, 98, BLUE);
        [-11, 11].forEach((sx) => {
          eng.addCyl(polys, sx, -14, 12 + (1 - pRod) * 55, 88 + (1 - pRod) * 55, 3.0, "#cbd5e1", 10);
          eng.addCyl(polys, sx, -14, 30 + pDrop + (1 - pLm) * 30, 50 + pDrop + (1 - pLm) * 30, 6.0, SLATE_DARK, 10);
        });
        eng.addBox(polys, 0, -18, 42 + pDrop, 38, 16, 30, "#ea580c");
        const colOff = (1 - pCol) * 42;
        eng.addBox(polys, 0, -34 - colOff, 36 + pDrop, 28, 22, 24, BLUE);
        eng.addCyl(polys, 0, -34 - colOff, 6 + pDrop, 110 + pDrop, 5.2, DARK_HW, 10);
        eng.addBox(polys, 34 + (1 - pSrv) * 30, -16, 48, 13, 23, 23, "#0284c7");
        labels.push([[0, -18, 56 + pDrop], -24, -22, pl ? "Ten sam suwak LM6UU i uchwyty co w v1!" : "100% Shared LM6UU Z-Slider & Magnetic Holders!", "#ea580c"]);
      } else if (key === "ax-step-10") {
        if (w3dMode === "bench") {
          eng.drawDeskGrid(-290, 240, -160, 180, 40, sz.w, sz.h);
          if (state.controller === "arduino_cnc_v3") drawArduinoCncWorkbench(polys, lines, labels, t);
          else drawWorkbenchWiring(polys, lines, labels, t);
        } else {
          eng.drawDeskGrid(-520, 520, -320, 620, 100, sz.w, sz.h);
          drawAxiDrawInPlotterRouting(polys, lines, labels, t);
        }
      } else if (key === "ax-step-11") {
        eng.drawDeskGrid(-520, 520, -320, 620, 100, sz.w, sz.h);
        const pCam = seg(t, 0.0, 0.25);
        const pLift = seg(t, 0.25, 0.50);
        const pJog = seg(t, 0.50, 0.78);
        const pHome = seg(t, 0.78, 1.0);
        drawAxiDrawBase(eng, polys, 0.75, 0.85, true);
        eng.addBox(polys, 0, -38, 0.4, 594, 420, 0.6, "#ffffff", 1.0, "#94a3b8");
        const hx = lerp(0, Math.sin(pJog * 6.28) * 200, pJog > 0 && pJog < 1 ? 1 : 0) * (1 - pHome) + (-305) * pHome;
        const ext = lerp(180, 220 + Math.cos(pJog * 6.28) * 140, pJog > 0 && pJog < 1 ? 1 : 0) * (1 - pHome);
        const zL = pLift * 12;
        const af = 210 - ext, ar = af + 640;
        eng.addBox(polys, hx, 300, 71, 142, 106, 8, BLUE);
        eng.addBox(polys, hx, (af + ar) / 2, 108, 20, 640, 40, SLATE);
        eng.addBox(polys, hx, af - 6, 74, 58, 12, 92, BLUE);
        eng.addBox(polys, hx + 18 - (1 - pCam) * 18, af - 24, 42 + zL * 0.4, 16, 6, 8, "#eab308");
        eng.addCyl(polys, hx, af - 28, 4 + zL, 110 + zL, 5.2, DARK_HW, 10);
        labels.push([[hx, af - 28, 90], 18, -20, pHome > 0.3 ? "$H → (0,0) Retracted OK" : (pLift > 0.2 ? "G0 Z10 (+11mm)" : "G0 Z0 (2mm gap)"), BLUE_DARK]);
      } else if (key === "ax-step-12") {
        eng.drawDeskGrid(-520, 520, -320, 620, 100, sz.w, sz.h);
        drawAxiDrawBase(eng, polys, 0.72, 0.82, true);
        eng.addBox(polys, 0, -38, 0.4, 594, 420, 0.6, "#ffffff", 1.0, "#94a3b8");
        const sq = seg(t, 0.15, 0.58);
        const reach = seg(t, 0.56, 1.0);
        // Near-beam repeatability target (Y=70 -> world Y=+112) & Full-reach A2 target (Y=370 -> world Y=-188)!
        for (let i = 1; i <= Math.floor(sq * 48); i++) {
          const u0 = (i-1)/48*6.283, u1 = i/48*6.283;
          eng.addLine(lines, [Math.cos(u0)*30, Math.sin(u0)*30 + 112, 1], [Math.cos(u1)*30, Math.sin(u1)*30 + 112, 1], BLUE_DARK, 1.9);
        }
        for (let i = 1; i <= Math.floor(reach * 48); i++) {
          const u0 = (i-1)/48*6.283, u1 = i/48*6.283;
          eng.addLine(lines, [Math.cos(u0)*30, Math.sin(u0)*30 - 188, 1], [Math.cos(u1)*30, Math.sin(u1)*30 - 188, 1], GREEN, 2.0);
        }
        const curY = t < 0.56 ? 112 + Math.sin(sq * 6.283) * 30 : -188 + Math.sin(reach * 6.283) * 30;
        const curX = t < 0.56 ? Math.cos(sq * 6.283) * 30 : Math.cos(reach * 6.283) * 30;
        const af = curY + 28, ar = af + 640;
        eng.addBox(polys, curX, 300, 71, 142, 106, 8, BLUE);
        eng.addBox(polys, curX, (af + ar) / 2, 108, 20, 640, 40, SLATE, 0.72);
        eng.addBox(polys, curX, af - 6, 74, 54, 12, 88, BLUE);
        eng.addCyl(polys, curX, curY, 1, 110, 5.2, DARK_HW, 10);
        labels.push([[30, 112, 4], 18, -16, pl ? "Test przy belce (Y=70)" : "Near-Beam Target (Y=70)", BLUE_DARK]);
        labels.push([[30, -188, 4], 18, 18, pl ? "Test pełnego wysięgu A2 (Y=370)" : "Full A2 Overhang Target (Y=370)", GREEN]);
      }

      eng.flush(polys, lines, labels, sz.w, sz.h);
      requestAnimationFrame(drawFrame);
    }
    requestAnimationFrame(drawFrame);
  }

  window.PlotterVisuals = { initHeroArch3D, initHeroAxiDrawA2, initPlate3mfPreview, initStep3DPlan };
})();
