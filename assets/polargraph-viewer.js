/* ============================================================================
   Polargraph A2 — Interactive Blueprint Canvas & Physics Telemetry Preview
   Zero external dependencies. Shows wall board, 40x40 PVC counterweight lanes,
   coaxial 6808 ZZ gondola with two pens, non-cardinal PTFE feet, flush surround, and live
   white-ink technical lettering preview with real-time belt tension & torque.
   ============================================================================ */
(function () {
  "use strict";

  window.initPolargraph = function initPolargraph(geom) {
    const canvas = document.getElementById("hero-cad-canvas");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");

    const G = Object.assign({
      panelW: 1080, panelH: 890, span: 1000, drop: 300, axisY: 45,
      sheetW: 594, sheetH: 420, surroundW: 754, surroundH: 580,
      pitchR: 40 / (2 * Math.PI), homeTail: 425, gondolaR: 58,
      gondolaKg: 0.375, cwKg: 0.135, leanDeg: 8, motorTorqueNcm: 36.0,
      ptfe: [[16, -43], [32, 40], [-32, 40]],
    }, geom || {});

    const sheetX0 = (G.panelW - G.sheetW) / 2; // 243
    const sheetY0 = G.axisY + G.drop;           // 345
    const motorL = { x: (G.panelW - G.span) / 2, y: G.axisY };
    const motorR = { x: (G.panelW + G.span) / 2, y: G.axisY };

    function beltSpan(inward, down) {
      const dist = Math.hypot(inward, down);
      const ang = Math.atan2(down, inward) + Math.asin(G.pitchR / dist);
      const len = Math.sqrt(dist * dist - G.pitchR * G.pitchR) + G.pitchR * (Math.PI / 2 + ang);
      return { len, ang };
    }
    const homeL = beltSpan(G.span / 2, G.drop + G.sheetH / 2).len;

    function kinematics(px, py) {
      const inset = (G.span - G.sheetW) / 2;
      const L = beltSpan(inset + px, G.drop + py);
      const R = beltSpan(inset + G.sheetW - px, G.drop + py);
      const dL = L.len - homeL;
      const dR = R.len - homeL;
      const wDown = G.gondolaKg * 9.81 * Math.cos(G.leanDeg * Math.PI / 180);
      const fCw = G.cwKg * 9.81 * Math.cos(G.leanDeg * Math.PI / 180);
      const denom = Math.sin(L.ang + R.ang);
      const tL = wDown * Math.cos(R.ang) / denom;
      const tR = wDown * Math.cos(L.ang) / denom;
      const netT = Math.max(Math.abs(tL - fCw), Math.abs(tR - fCw)) + 0.35; // +0.35 N pen drag
      const torqueNcm = netT * G.pitchR * 0.1; // N * mm -> 0.1 N*cm
      return {
        bx: sheetX0 + px, by: sheetY0 + py,
        dL, dR, angL: L.ang, angR: R.ang,
        tailL: G.homeTail - dL, tailR: G.homeTail - dR,
        tL, tR, torqueNcm, minDeg: Math.min(L.ang, R.ang) * 180 / Math.PI,
      };
    }

    // Build a smooth technical blueprint path across the A2 sheet (white ink strokes).
    const waypoints = [];
    function addRect(x, y, w, h) {
      waypoints.push([x, y, false], [x + w, y, true], [x + w, y + h, true], [x, y + h, true], [x, y, true]);
    }
    // Outer A2 edge frame
    addRect(4, 4, 586, 412);
    // 5 blueprint coupon boxes + lamp circles
    [[14, 14], [472, 14], [242, 176], [14, 336], [472, 336]].forEach(([cx, cy]) => {
      addRect(cx, cy, 108, 68);
      for (let i = 0; i <= 24; i++) {
        const a = (i / 24) * Math.PI * 2;
        waypoints.push([cx + 22 + Math.cos(a) * 12, cy + 46 + Math.sin(a) * 12, i > 0]);
      }
      // 45-deg hatch lines
      for (let h = 0; h < 5; h++) {
        waypoints.push([cx + 44 + h * 4, cy + 36, false], [cx + 50 + h * 4, cy + 58, true]);
      }
    });
    // Title block bottom centre
    addRect(154, 384, 286, 26);
    waypoints.push([297, 210, false]);

    let playing = true;
    let showFeet = true;
    let segIdx = 0;
    let segT = 0;
    let pen = { x: 297, y: 210, down: false };
    let trail = [];
    let dragging = false;

    const btnPlay = document.getElementById("pg-play");
    const btnFeet = document.getElementById("pg-feet");
    const btnReset = document.getElementById("pg-reset");
    const hudCoords = document.getElementById("v3d-hud-coords");
    const hudMode = document.getElementById("v3d-hud-mode");

    btnPlay?.addEventListener("click", () => {
      playing = !playing;
      btnPlay.classList.toggle("active", playing);
      btnPlay.textContent = playing ? "Pause" : "Play";
    });
    btnFeet?.addEventListener("click", () => {
      showFeet = !showFeet;
      btnFeet.classList.toggle("active", showFeet);
    });
    btnReset?.addEventListener("click", () => {
      segIdx = 0; segT = 0; trail = []; playing = true;
      if (btnPlay) { btnPlay.classList.add("active"); btnPlay.textContent = "Pause"; }
    });
    document.querySelectorAll("[data-pg-jump]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const [x, y] = btn.getAttribute("data-pg-jump").split(",").map(Number);
        playing = false;
        if (btnPlay) { btnPlay.classList.remove("active"); btnPlay.textContent = "Play"; }
        pen = { x, y, down: true };
      });
    });

    function toBoard(evt) {
      const rect = canvas.getBoundingClientRect();
      const pad = 28;
      const scale = Math.min((rect.width - pad * 2) / G.panelW, (rect.height - pad * 2) / G.panelH);
      const ox = (rect.width - G.panelW * scale) / 2;
      const oy = (rect.height - G.panelH * scale) / 2;
      const bx = (evt.clientX - rect.left - ox) / scale;
      const by = (evt.clientY - rect.top - oy) / scale;
      return {
        x: Math.max(-8, Math.min(G.sheetW + 8, bx - sheetX0)),
        y: Math.max(-8, Math.min(G.sheetH + 8, by - sheetY0)),
      };
    }
    canvas.addEventListener("pointerdown", (e) => {
      dragging = true; playing = false;
      if (btnPlay) { btnPlay.classList.remove("active"); btnPlay.textContent = "Play"; }
      const p = toBoard(e);
      pen = { x: p.x, y: p.y, down: true };
    });
    window.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      const p = toBoard(e);
      pen = { x: p.x, y: p.y, down: true };
    });
    window.addEventListener("pointerup", () => { dragging = false; });

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = canvas.clientWidth || 540;
      const h = canvas.clientHeight || 390;
      if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
        canvas.width = Math.round(w * dpr);
        canvas.height = Math.round(h * dpr);
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      return { w, h };
    }

    let lastTs = performance.now();
    function frame(ts) {
      const dt = Math.min(0.05, (ts - lastTs) / 1000);
      lastTs = ts;

      if (playing && waypoints.length > 1) {
        const a = waypoints[segIdx];
        const b = waypoints[(segIdx + 1) % waypoints.length];
        const dist = Math.max(1, Math.hypot(b[0] - a[0], b[1] - a[1]));
        const speed = b[2] ? 140 : 320; // accelerated visual preview
        segT += (speed * dt) / dist;
        if (segT >= 1) {
          if (b[2]) trail.push([a[0], a[1], b[0], b[1]]);
          segIdx = (segIdx + 1) % waypoints.length;
          if (segIdx === 0) trail = [];
          segT = 0;
        }
        const curA = waypoints[segIdx];
        const curB = waypoints[(segIdx + 1) % waypoints.length];
        pen = {
          x: curA[0] + (curB[0] - curA[0]) * segT,
          y: curA[1] + (curB[1] - curA[1]) * segT,
          down: curB[2],
        };
      }

      const { w, h } = resize();
      ctx.clearRect(0, 0, w, h);
      ctx.fillStyle = "#efe8dc";
      ctx.fillRect(0, 0, w, h);

      const pad = 40;
      const scale = Math.min((w - pad * 2) / G.panelW, (h - pad * 2) / G.panelH);
      const ox = (w - G.panelW * scale) / 2;
      const oy = (h - G.panelH * scale) / 2;
      const sx = (bx) => ox + bx * scale;
      const sy = (by) => oy + by * scale;

      // Decorative frame (looks only, same sizes as rig.TRIM): 60 mm slats, 6 mm open gap, slot for USB and 12 V
      const gap = 6, fo = gap + 60;
      ctx.fillStyle = "#a87744";
      ctx.strokeStyle = "#6d4423";
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.rect(sx(-fo), sy(-fo), (G.panelW + fo * 2) * scale, (G.panelH + fo * 2) * scale);
      ctx.moveTo(sx(-gap), sy(-gap));
      ctx.lineTo(sx(563), sy(-gap)); ctx.lineTo(sx(563), sy(-gap - 12));
      ctx.lineTo(sx(622), sy(-gap - 12)); ctx.lineTo(sx(622), sy(-gap));
      ctx.lineTo(sx(G.panelW + gap), sy(-gap)); ctx.lineTo(sx(G.panelW + gap), sy(G.panelH + gap));
      ctx.lineTo(sx(-gap), sy(G.panelH + gap)); ctx.closePath();
      ctx.fill("evenodd");
      ctx.stroke();

      // Backing birch plywood panel (1080 x 890)
      ctx.fillStyle = "#d9ba8e";
      ctx.strokeStyle = "#8f6538";
      ctx.lineWidth = 1.4;
      ctx.fillRect(sx(0), sy(0), G.panelW * scale, G.panelH * scale);
      ctx.strokeRect(sx(0), sy(0), G.panelW * scale, G.panelH * scale);

      // Flush warm linen surround (754 x 580)
      const surX = (G.panelW - G.surroundW) / 2;
      const surY = sheetY0 - (G.surroundH - G.sheetH) / 2;
      ctx.fillStyle = "#ebe3d4";
      ctx.strokeStyle = "#c2b096";
      ctx.setLineDash([4, 4]);
      ctx.fillRect(sx(surX), sy(surY), G.surroundW * scale, G.surroundH * scale);
      ctx.strokeRect(sx(surX), sy(surY), G.surroundW * scale, G.surroundH * scale);
      ctx.setLineDash([]);

      // Warm cotton gallery A2 sheet (594 x 420)
      ctx.fillStyle = "#fcf8f0";
      ctx.fillRect(sx(sheetX0), sy(sheetY0), G.sheetW * scale, G.sheetH * scale);

      // Centre indexing crosshair on A2
      ctx.strokeStyle = "rgba(91,73,56,0.22)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(sx(sheetX0 + 282), sy(sheetY0 + 210)); ctx.lineTo(sx(sheetX0 + 312), sy(sheetY0 + 210));
      ctx.moveTo(sx(sheetX0 + 297), sy(sheetY0 + 195)); ctx.lineTo(sx(sheetX0 + 297), sy(sheetY0 + 225));
      ctx.stroke();

      // Charcoal-ink plotted trail
      ctx.strokeStyle = "#241c15";
      ctx.lineWidth = 1.35;
      ctx.beginPath();
      for (const [x1, y1, x2, y2] of trail) {
        ctx.moveTo(sx(sheetX0 + x1), sy(sheetY0 + y1));
        ctx.lineTo(sx(sheetX0 + x2), sy(sheetY0 + y2));
      }
      if (playing && pen.down) {
        const a = waypoints[segIdx];
        ctx.moveTo(sx(sheetX0 + a[0]), sy(sheetY0 + a[1]));
        ctx.lineTo(sx(sheetX0 + pen.x), sy(sheetY0 + pen.y));
      }
      ctx.stroke();

      const k = kinematics(pen.x, pen.y);

      // Warm wood-toned counterweight channels + sliding sleds
      [
        { x: motorL.x - G.pitchR - 5, tail: k.tailL },
        { x: motorR.x + G.pitchR + 5, tail: k.tailR },
      ].forEach((lane) => {
        ctx.fillStyle = "rgba(168, 141, 110, 0.52)";
        ctx.strokeStyle = "#7a6147";
        ctx.lineWidth = 1;
        ctx.fillRect(sx(lane.x - 20), sy(86), 40 * scale, 800 * scale);
        ctx.strokeRect(sx(lane.x - 20), sy(86), 40 * scale, 800 * scale);
        // Vertical belt tail inside channel
        ctx.strokeStyle = "#241c15";
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(sx(lane.x), sy(G.axisY));
        ctx.lineTo(sx(lane.x), sy(G.axisY + lane.tail));
        ctx.stroke();
        // Taupe-bronze counterweight sled
        ctx.fillStyle = "#8c6239";
        ctx.fillRect(sx(lane.x - 15), sy(G.axisY + lane.tail - 8), 30 * scale, 46 * scale);
      });

      // Two dark cork catch strips either side of the dock
      ctx.fillStyle = "#3a2d22";
      ctx.fillRect(sx(90), sy(866), 360 * scale, 12 * scale);
      ctx.fillRect(sx(630), sy(866), 360 * scale, 12 * scale);

      // Electronics tray at the upper right and the servo-lead mast at the upper left
      ctx.fillStyle = "#5f4c3a";
      ctx.fillRect(sx(660), sy(20), 160 * scale, 90 * scale);
      ctx.fillRect(sx(106), sy(41), 60 * scale, 16 * scale);

      // Motors & GT2 20T pulleys
      [motorL, motorR].forEach((m) => {
        ctx.fillStyle = "#9c8469";
        ctx.fillRect(sx(m.x - 21), sy(m.y - 21), 42 * scale, 42 * scale);
        ctx.fillStyle = "#241c15";
        ctx.beginPath();
        ctx.arc(sx(m.x), sy(m.y), 11 * scale, 0, Math.PI * 2);
        ctx.fill();
      });

      // Departing tangent GT2 belts from pulleys to coaxial pen centre
      ctx.strokeStyle = "#241c15";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(sx(motorL.x + G.pitchR * Math.sin(k.angL)), sy(motorL.y - G.pitchR * Math.cos(k.angL)));
      ctx.lineTo(sx(k.bx), sy(k.by));
      ctx.moveTo(sx(motorR.x - G.pitchR * Math.sin(k.angR)), sy(motorR.y - G.pitchR * Math.cos(k.angR)));
      ctx.lineTo(sx(k.bx), sy(k.by));
      ctx.stroke();

      // Coaxial gondola disk (Ø116 mm)
      ctx.fillStyle = "rgba(156, 132, 105, 0.34)";
      ctx.strokeStyle = "#6d4423";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(sx(k.bx), sy(k.by), G.gondolaR * scale, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      // Rotating coaxial swivel arms (walnut left, honey brass right)
      ctx.lineWidth = 4;
      ctx.strokeStyle = "#5f4c3a";
      ctx.beginPath();
      ctx.moveTo(sx(k.bx), sy(k.by));
      ctx.lineTo(sx(k.bx - 46 * Math.cos(k.angL)), sy(k.by - 46 * Math.sin(k.angL)));
      ctx.stroke();
      ctx.strokeStyle = "#b8884e";
      ctx.beginPath();
      ctx.moveTo(sx(k.bx), sy(k.by));
      ctx.lineTo(sx(k.bx + 46 * Math.cos(k.angR)), sy(k.by - 46 * Math.sin(k.angR)));
      ctx.stroke();

      // Non-cardinal PTFE feet (verify all 3 stay on flush surround & miss X=0 / Y=0)
      if (showFeet) {
        ctx.fillStyle = "#faf6ef";
        ctx.strokeStyle = "#5b4938";
        ctx.lineWidth = 1;
        for (const [fx, fy] of G.ptfe) {
          ctx.beginPath();
          ctx.arc(sx(k.bx + fx), sy(k.by + fy), 5 * scale, 0, Math.PI * 2);
          ctx.fill();
          ctx.stroke();
        }
      }

      // Two pens leaning out to the left and right, tips on the pivot axis
      ctx.lineWidth = 5;
      ctx.lineCap = "round";
      for (const [side, colour] of [[-1, "#241c15"], [1, "#a65f30"]]) {
        ctx.strokeStyle = colour;
        ctx.beginPath();
        ctx.moveTo(sx(k.bx + side * 9), sy(k.by));
        ctx.lineTo(sx(k.bx + side * 38), sy(k.by));
        ctx.stroke();
      }
      ctx.lineCap = "butt";

      // Pen tip dot
      ctx.fillStyle = pen.down ? "#241c15" : "#c79964";
      ctx.strokeStyle = "#faf6ef";
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      ctx.arc(sx(k.bx), sy(k.by), 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();

      if (hudMode) {
        hudMode.textContent = `A2 Wall Polargraph · α_min ${k.minDeg.toFixed(1)}° · τ ${k.torqueNcm.toFixed(2)}/${G.motorTorqueNcm} N·cm`;
      }
      if (hudCoords) {
        hudCoords.textContent = `X:${pen.x.toFixed(1)} Y:${pen.y.toFixed(1)} | ΔL:${k.dL.toFixed(1)} ΔR:${k.dR.toFixed(1)} mm`;
      }

      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  };
})();
