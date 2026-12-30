/* ============================================================================
   A1-Plot CoreXY — Main Interactive Application (Bilingual EN/PL + localStorage)
   ============================================================================ */
(function () {
  "use strict";

  const DATA = window.PLOTTER_DATA;
  if (!DATA) return;
  const polargraph = DATA.meta?.variant === "polargraph_a2";

  const STORAGE_KEY = (DATA.meta && DATA.meta.storageKey) || "a1_plot_corexy_state_v2";
  const LANG_KEY = "penplotter_lang_pref";
  const cloneState = typeof structuredClone === "function"
    ? (x) => structuredClone(x)
    : (x) => JSON.parse(JSON.stringify(x));
  const BASE_SLIDES = cloneState(DATA.slides || []);

  function detectDefaultController() {
    if (!DATA.controllers) return "dlc32";
    const qp = new URLSearchParams(window.location.search).get("ctrl");
    if (qp && DATA.controllers[qp]) return qp;
    return (DATA.meta && DATA.meta.defaultController) || Object.keys(DATA.controllers)[0];
  }

  function detectDefaultLang() {
    const qp = new URLSearchParams(window.location.search).get("lang");
    if (qp === "pl" || qp === "en") return qp;
    try {
      const shared = localStorage.getItem(LANG_KEY);
      if (shared === "pl" || shared === "en") return shared;
      const legacy = JSON.parse(localStorage.getItem("a1_plot_corexy_state_v1") || "{}");
      if (legacy.lang === "pl" || legacy.lang === "en") return legacy.lang;
    } catch (_) {}
    return (navigator.language || "").toLowerCase().startsWith("pl") ? "pl" : "en";
  }

  const DEFAULT_STATE = {
    lang: detectDefaultLang(),
    controller: detectDefaultController(),
    checked: {},
    currentSlide: 0,
    selectedPlate: 1,
    notes: {},
    calc: {
      diag1: "728.0",
      diag2: "728.2",
      railL: "28.0",
      railR: "28.1",
      hzA: "86",
      hzB: "85",
      vrefX: polargraph ? "1.05" : "0.85",
      vrefY: polargraph ? "1.05" : "0.85",
      measX: "100.00",
      measY: "100.00",
    },
  };

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY) || (STORAGE_KEY === "a1_plot_corexy_state_v2" ? localStorage.getItem("a1_plot_corexy_state_v1") : null);
      if (!raw) return cloneState(DEFAULT_STATE);
      const parsed = JSON.parse(raw);
      const qp = new URLSearchParams(window.location.search).get("lang");
      const maxPlate = (DATA.bambu3mf && DATA.bambu3mf.plates && DATA.bambu3mf.plates.length) || 2;
      const sharedLang = localStorage.getItem(LANG_KEY);
      const resolvedLang = (qp === "pl" || qp === "en")
        ? qp
        : (sharedLang === "pl" || sharedLang === "en")
          ? sharedLang
          : (parsed.lang === "pl" || parsed.lang === "en" ? parsed.lang : DEFAULT_STATE.lang);
      const sp = Number.isInteger(parsed.selectedPlate) ? Math.max(1, Math.min(maxPlate, parsed.selectedPlate)) : 1;
      const qpCtrl = new URLSearchParams(window.location.search).get("ctrl");
      const ctrl = (DATA.controllers && qpCtrl && DATA.controllers[qpCtrl])
        ? qpCtrl
        : (DATA.controllers && parsed.controller && DATA.controllers[parsed.controller])
          ? parsed.controller
          : DEFAULT_STATE.controller;
      return {
        lang: resolvedLang,
        controller: ctrl,
        checked: parsed.checked && typeof parsed.checked === "object" ? parsed.checked : {},
        currentSlide: Number.isInteger(parsed.currentSlide) ? Math.max(0, Math.min(DATA.slides.length - 1, parsed.currentSlide)) : 0,
        selectedPlate: sp,
        notes: parsed.notes && typeof parsed.notes === "object" ? parsed.notes : {},
        calc: Object.assign({}, DEFAULT_STATE.calc, parsed.calc || {}),
      };
    } catch (_) {
      return cloneState(DEFAULT_STATE);
    }
  }

  let state = loadState();

  function applyControllerProfile() {
    if (!DATA.controllers) return;
    const prof = DATA.controllers[state.controller] || DATA.controllers[DATA.meta.defaultController] || DATA.controllers.dlc32;
    if (!prof) return;
    DATA.bom = prof.bom;
    DATA.stls = prof.stls;
    DATA.bambu3mf = prof.bambu3mf;
    DATA.pinout = prof.pinout;
    DATA.firmware = prof.firmware;
    DATA.wiringHarnesses = prof.wiringHarnesses;
    Object.assign(DATA.meta, prof.meta || {});
    DATA.activeController = prof;
    const ov = prof.slideOverrides || {};
    DATA.slides = BASE_SLIDES.map((sl) => ov[sl.id] ? Object.assign({}, sl, ov[sl.id]) : sl);
  }
  applyControllerProfile();

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
      localStorage.setItem(LANG_KEY, state.lang);
    } catch (_) {}
  }

  function esc(str) {
    return String(str).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function tr(key) { return (DATA.i18n[state.lang] && DATA.i18n[state.lang][key]) || DATA.i18n.en[key] || key; }
  function isPl() { return state.lang === "pl"; }

  function toast(msg) {
    let el = document.getElementById("toast");
    if (!el) { el = document.createElement("div"); el.id = "toast"; el.className = "toast"; document.body.appendChild(el); }
    el.textContent = msg;
    el.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(() => el.classList.remove("show"), 1900);
  }

  function copyText(text, label) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => toast(label || (isPl() ? "Skopiowano!" : "Copied!")));
    } else {
      const ta = document.createElement("textarea");
      ta.value = text; document.body.appendChild(ta); ta.select();
      document.execCommand("copy"); ta.remove();
      toast(label || (isPl() ? "Skopiowano!" : "Copied!"));
    }
  }

  function bomCheckId(partId) { return "buy_" + partId; }
  function stlCheckId(stlId) { return "stl_" + stlId; }

  function slideCheckIds(slide) {
    const ids = [];
    if (slide.bomIds) slide.bomIds.forEach((id) => ids.push(bomCheckId(id)));
    if (slide.stlIds) slide.stlIds.forEach((id) => ids.push(stlCheckId(id)));
    if (slide.items) slide.items.forEach((it) => ids.push(it.id));
    if ((slide.id === "step-3" || slide.id === "ax-step-3") && DATA.wiringHarnesses) DATA.wiringHarnesses.forEach((h) => ids.push(h.checkId));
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

  function getBomStats() {
    let bc = 0, tc = 0, tv1 = 0, bo = 0, to = 0;
    DATA.bom.forEach((r) => {
      const chk = !!state.checked[bomCheckId(r.id)];
      if (r.tag === "CORE_UNCHANGING") { tc += r.totalPln; tv1 += r.totalPln; if (chk) bc += r.totalPln; }
      else if (r.tag === "PRINTED_BAMBU_A1") { tv1 += r.totalPln; }
      else { to += r.totalPln; if (chk) bo += r.totalPln; }
    });
    return { bc, tc, tv1, bo, to };
  }

  function applyI18nStatic() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = tr(el.getAttribute("data-i18n"));
    });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      el.setAttribute("placeholder", tr(el.getAttribute("data-i18n-ph")));
    });
    document.querySelectorAll("[data-lang]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-lang") === state.lang);
    });
    const hp = document.getElementById("hero-print-stat");
    if (hp && DATA.meta.totalSlicedGrams) {
      const pc = (DATA.bambu3mf && DATA.bambu3mf.plates && DATA.bambu3mf.plates.length) || 2;
      hp.textContent = isPl()
        ? `${pc} ${pc === 1 ? "płyta" : "płyty"} · ${Math.round(DATA.meta.totalSlicedGrams)} g`
        : `${pc} ${pc === 1 ? "plate" : "plates"} · ${Math.round(DATA.meta.totalSlicedGrams)} g`;
    }
    const hc = document.getElementById("hero-core-stat");
    if (hc && DATA.meta.totalCorePln) {
      hc.textContent = `${DATA.meta.totalCorePln.toFixed(2)} PLN`;
    }
    document.querySelectorAll("[data-ctrl-pick]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-ctrl-pick") === state.controller);
    });
    if (DATA.activeController) {
      const ac = DATA.activeController;
      const pl = isPl();
      const csvDl = document.getElementById("bom-csv-dl");
      if (csvDl && ac.bomCsv) { csvDl.setAttribute("href", ac.bomCsv); csvDl.textContent = `↓ ${ac.bomCsv.split("/").pop()}`; }
      const mdLk = document.getElementById("bom-md-link");
      if (mdLk && ac.bomMd) { mdLk.setAttribute("href", ac.bomMd); mdLk.textContent = ac.bomMd.split("/").pop(); }
      const bAll = document.getElementById("bom-filter-all");
      if (bAll) bAll.textContent = pl ? `Wszystkie (${DATA.bom.length})` : `All (${DATA.bom.length})`;
      const eKick = document.getElementById("elec-kicker");
      if (eKick && ac.elecKicker) eKick.textContent = pl ? (ac.elecKickerPl || ac.elecKicker) : ac.elecKicker;
      const eSvg = document.getElementById("elec-svg-dl");
      if (eSvg && ac.schematicSvg) eSvg.setAttribute("href", ac.schematicSvg);
      const ePin = document.getElementById("elec-pinout-link");
      if (ePin && ac.pinoutMd) { ePin.setAttribute("href", ac.pinoutMd); ePin.textContent = ac.pinoutMdLabel || ac.pinoutMd.split("/").pop(); }
      const eImg = document.getElementById("elec-schematic-img");
      if (eImg && ac.schematicSvg) eImg.setAttribute("src", ac.schematicSvg);
      const fwB = document.getElementById("fw-badge");
      if (fwB && ac.fwBadge) fwB.textContent = ac.fwBadge;
      const f3mf = document.getElementById("footer-complete-3mf");
      if (f3mf && DATA.bambu3mf && DATA.bambu3mf.master_3mf) f3mf.setAttribute("href", DATA.bambu3mf.master_3mf);
    }
  }

  function updateNavProgress() {
    const p = getGlobalProgress();
    const t = document.getElementById("nav-progress-text");
    const f = document.getElementById("nav-progress-fill");
    if (t) t.textContent = `${p.done}/${p.total} (${p.pct}%)`;
    if (f) f.style.width = p.pct + "%";
  }

  function initLightbox() {
    if (document.getElementById("lightbox")) return;
    const box = document.createElement("div");
    box.id = "lightbox"; box.className = "lightbox";
    box.innerHTML = `<img id="lightbox-img" alt="Zoom">`;
    document.body.appendChild(box);
    box.addEventListener("click", () => box.classList.remove("open"));
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") box.classList.remove("open"); });
    document.addEventListener("click", (e) => {
      if (e.target && e.target.matches && e.target.matches("img[data-zoomable]")) {
        document.getElementById("lightbox-img").src = e.target.getAttribute("src");
        box.classList.add("open");
      }
    });
  }

  // Reusable bilingual v2 comparison, unchanged core, delta changes & what's new
  function buildV2SectionHtml() {
    const v2 = DATA.v2Upgrade;
    const pl = isPl();
    const badges = v2.badges || ["0 PLN wasted", "+70.80 PLN", "NEW"];
    return `
      <div class="table-wrap" style="margin-bottom:22px;">
        <table>
          <thead>
            <tr>
              <th>${tr("colFeat")}</th>
              <th>${tr("colV1")}</th>
              <th>${tr("colV2")}</th>
            </tr>
          </thead>
          <tbody>
            ${v2.comparison.map((r) => `
              <tr>
                <td><strong>${esc(pl ? r.featurePl : r.feature)}</strong></td>
                <td class="muted">${esc(pl ? r.v1Pl : r.v1)}</td>
                <td><strong style="color:var(--accent);">${esc(pl ? r.v2Pl : r.v2)}</strong></td>
              </tr>`).join("")}
          </tbody>
        </table>
      </div>
      <div class="grid-3">
        <div class="arch-block">
          <span class="badge badge-ok" style="margin-bottom:8px;">${esc(badges[0])}</span>
          <h3>${tr("v2UnchangedTitle")}</h3>
          <ul class="file-group-list">
            ${(pl ? v2.unchanged.pl : v2.unchanged.en).map((s) => `<li><span>✓ ${esc(s)}</span></li>`).join("")}
          </ul>
        </div>
        <div class="arch-block">
          <span class="badge badge-core" style="margin-bottom:8px;">${esc(badges[1])}</span>
          <h3>${tr("v2ChangedTitle")}</h3>
          <ul class="file-group-list">
            ${v2.changed.map((c) => `<li><div><strong>${esc(c.code)} · ${esc(pl ? c.titlePl : c.title)}</strong><div class="muted" style="font-size:0.78rem;margin-top:2px;">${esc(pl ? c.descPl : c.desc)}</div></div></li>`).join("")}
          </ul>
        </div>
        <div class="arch-block">
          <span class="badge badge-v2" style="margin-bottom:8px;">${esc(badges[2])}</span>
          <h3>${tr("v2NewTitle")}</h3>
          <ul class="file-group-list">
            ${(pl ? v2.whatsNew.pl : v2.whatsNew.en).map((s) => `<li><span>▸ ${esc(s)}</span></li>`).join("")}
          </ul>
        </div>
      </div>`;
  }

  let overviewRerender = null;
  let instructionsRerender = null;

  function initOverviewPage() {
    const root = document.getElementById("overview-root");
    if (!root) return;
    if (polargraph) {
      if (typeof window.initPolargraph === "function") window.initPolargraph(DATA.geometry);
    } else if (DATA.meta && DATA.meta.variant === "axidraw_a2" && window.PlotterVisuals.initHeroAxiDrawA2) {
      window.PlotterVisuals.initHeroAxiDrawA2(() => state.lang, () => state.controller);
    } else {
      window.PlotterVisuals.initHeroArch3D(() => state.lang);
    }

    let bomFilter = "ALL";
    let activeFw = DATA.firmware[0];

    function renderAll() {
      const pl = isPl();
      if (!DATA.firmware.some((f) => f.id === activeFw.id)) {
        activeFw = DATA.firmware[0];
      }

      // Gallery
      const gal = document.getElementById("gallery-grid");
      if (gal) {
        gal.setAttribute("aria-busy", "false");
        gal.innerHTML = DATA.gallery.map((g) => `
          <figure class="gallery-item">
            <img src="${esc(g.img)}" alt="${esc(pl ? g.titlePl : g.title)}" data-zoomable loading="lazy">
            <figcaption class="gallery-caption">${esc(pl ? g.titlePl : g.title)}<span>${esc(pl ? g.subPl : g.sub)}</span></figcaption>
          </figure>`).join("");
      }

      // Interactive 3MF 2-plate preview
      const pWrap = document.getElementById("overview-3mf-preview");
      if (pWrap) {
        window.PlotterVisuals.initPlate3mfPreview(pWrap, state, DATA, (cid, val) => {
          state.checked[cid] = val;
          saveState();
          updateNavProgress();
          renderStls();
          if (instructionsRerender) instructionsRerender();
        });
      }

      // STLs table
      const stlBody = document.getElementById("stl-table-body");
      const stlSearch = document.getElementById("stl-search");
      const stlCount = document.getElementById("stl-count");
      function renderStls() {
        if (!stlBody) return;
        const q = (stlSearch ? stlSearch.value : "").trim().toLowerCase();
        let done = 0;
        const rows = DATA.stls.filter((s) => {
          if (state.checked[stlCheckId(s.id)]) done += 1;
          const d = pl ? s.descPl : s.desc;
          return !q || s.filename.toLowerCase().includes(q) || d.toLowerCase().includes(q) || s.plate.toLowerCase().includes(q);
        });
        if (stlCount) stlCount.textContent = `${done}/${DATA.stls.length} ${pl ? "wydrukowane" : "printed"}`;
        if (!rows.length) {
          stlBody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><p class="body-5">${pl ? "Brak pasujących plików STL." : "No matching STL files found."}</p><button class="btn btn-sm" type="button" data-clear-search="stl-search">${pl ? "Wyczyść wyszukiwanie" : "Clear search"}</button></div></td></tr>`;
          return;
        }
        stlBody.innerHTML = rows.map((s) => {
          const cid = stlCheckId(s.id), chk = !!state.checked[cid];
          return `
            <tr class="${chk ? "is-done" : ""}">
              <td><input type="checkbox" class="chk" data-check-id="${esc(cid)}" ${chk ? "checked" : ""}></td>
              <td class="item-title"><strong>${esc(s.filename)}</strong><div class="muted" style="font-size:0.76rem;">${esc(pl ? s.descPl : s.desc)}</div></td>
              <td><span class="badge badge-print">${esc(pl ? s.plate.replace("Plate", "Płyta") : s.plate)}</span></td>
              <td class="num" style="font-family:var(--font-mono);font-size:0.76rem;">${s.dx}×${s.dy}×${s.dz}</td>
              <td class="num" style="font-family:var(--font-mono);font-size:0.76rem;">${s.vol_cm3} cm³</td>
              <td><div class="btn-row"><a class="btn btn-sm" href="${esc(s.file)}" download>STL</a><a class="btn btn-sm" href="${esc(s.scad)}">SCAD</a></div></td>
            </tr>`;
        }).join("");
      }

      // BOM table
      const bomBody = document.getElementById("bom-table-body");
      const bomSearch = document.getElementById("bom-search");
      const bomSummary = document.getElementById("bom-summary-bar");
      function renderBom() {
        if (!bomBody) return;
        const q = (bomSearch ? bomSearch.value : "").trim().toLowerCase();
        const sp = getBomStats();
        if (bomSummary) {
          if (polargraph) {
            const bought = DATA.bom.reduce((sum, r) => sum + (state.checked[bomCheckId(r.id)] ? r.totalPln : 0), 0);
            bomSummary.innerHTML = pl
              ? `<span><strong>Nowy komplet PL:</strong> ${sp.tv1.toFixed(2)} zł</span><span><strong>Kupione:</strong> ${bought.toFixed(2)} zł</span><span><strong>Pozostało:</strong> ${Math.max(0, sp.tv1 - bought).toFixed(2)} zł</span>`
              : `<span><strong>Full new PL build:</strong> ${sp.tv1.toFixed(2)} PLN</span><span><strong>Bought:</strong> ${bought.toFixed(2)} PLN</span><span><strong>Remaining:</strong> ${Math.max(0, sp.tv1 - bought).toFixed(2)} PLN</span>`;
          } else bomSummary.innerHTML = pl
            ? `<span><strong>Kupiony rdzeń:</strong> ${sp.bc.toFixed(2)} / ${sp.tc.toFixed(2)} zł</span><span><strong>Zostało:</strong> ${Math.max(0, sp.tc - sp.bc).toFixed(2)} zł</span><span><strong>Koszt v1 (zużycie):</strong> ${sp.tv1.toFixed(2)} zł <span class="muted">(szpula 1 kg: ${DATA.meta.totalSpoolPln.toFixed(2)} zł)</span></span><span><strong>Opcja v2:</strong> ${sp.bo.toFixed(2)} / ${sp.to.toFixed(2)} zł</span>`
            : `<span><strong>Core Bought:</strong> ${sp.bc.toFixed(2)} / ${sp.tc.toFixed(2)} PLN</span><span><strong>Remaining:</strong> ${Math.max(0, sp.tc - sp.bc).toFixed(2)} PLN</span><span><strong>v1 Consumed:</strong> ${sp.tv1.toFixed(2)} PLN <span class="muted">(1 kg spool: ${DATA.meta.totalSpoolPln.toFixed(2)} PLN)</span></span><span><strong>Optional v2:</strong> ${sp.bo.toFixed(2)} / ${sp.to.toFixed(2)} PLN</span>`;
        }
        const rows = DATA.bom.filter((r) => {
          if (bomFilter !== "ALL" && r.tag !== bomFilter) return false;
          const nm = (pl ? r.namePl : r.name).toLowerCase();
          return !q || nm.includes(q) || r.query.toLowerCase().includes(q) || r.id.toLowerCase().includes(q);
        });
        if (!rows.length) {
          bomBody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><p class="body-5">${pl ? "Brak pasujących pozycji na liście zakupów." : "No matching parts found in the list."}</p><button class="btn btn-sm" type="button" data-clear-search="bom-search">${pl ? "Wyczyść filtr" : "Clear search"}</button></div></td></tr>`;
          return;
        }
        bomBody.innerHTML = rows.map((r) => {
          const cid = bomCheckId(r.id), chk = !!state.checked[cid];
          const bCls = r.tag === "CORE_UNCHANGING" ? "badge-core" : r.tag === "PRINTED_BAMBU_A1" ? "badge-print" : "badge-v2";
          const bTxt = r.groupLabel ? (pl ? r.groupLabel.pl : r.groupLabel.en) :
            r.tag === "CORE_UNCHANGING" ? "CORE" : r.tag === "PRINTED_BAMBU_A1" ? "PETG" : "V2 OPT";
          return `
            <tr class="${chk ? "is-done" : ""}">
              <td><input type="checkbox" class="chk" data-check-id="${esc(cid)}" ${chk ? "checked" : ""}></td>
              <td style="font-family:var(--font-mono);font-size:0.77rem;">${esc(r.id)}</td>
              <td class="item-title"><strong>${esc(pl ? r.namePl : r.name)}</strong><div class="muted" style="font-size:0.76rem;">${esc(pl ? r.specPl : r.spec)}</div><div class="chk-goal">${esc(tr("itemGoalPrefix"))} ${esc(pl ? r.goalPl : r.goal)}</div></td>
              <td><span class="badge ${bCls}">${bTxt}</span></td>
              <td class="num">${r.qty} ${esc(r.unit)}</td>
              <td class="num"><strong>${r.totalPln.toFixed(2)}</strong></td>
              <td><button class="btn btn-sm" type="button" data-copy="${esc(r.query)}">${tr("copyPlBtn")}</button></td>
            </tr>`;
        }).join("");
      }

      // Pinout
      const pinBody = document.getElementById("pinout-table-body");
      if (pinBody) {
        pinBody.innerHTML = DATA.pinout.map((r) => `
          <tr>
            <td><strong>${esc(pl ? r[4] : r[0])}</strong></td>
            <td><span class="inline-code">${esc(r[1])}</span></td>
            <td>${esc(r[2])}</td>
            <td class="muted">${esc(pl ? r[5] : r[3])}</td>
          </tr>`).join("");
      }

      // Firmware tabs
      const fwTabs = document.getElementById("fw-tabs");
      const fwCode = document.getElementById("fw-code");
      const fwDesc = document.getElementById("fw-desc");
      const fwDl = document.getElementById("fw-download");
      if (fwTabs && fwCode) {
        fwTabs.innerHTML = DATA.firmware.map((f) => `<button class="tab-btn ${f.id === activeFw.id ? "active" : ""}" type="button" data-fw-id="${esc(f.id)}">${esc(f.label)}</button>`).join("");
        fwCode.textContent = activeFw.content;
        if (fwDesc) fwDesc.textContent = pl ? activeFw.descPl : activeFw.desc;
        if (fwDl) fwDl.setAttribute("href", activeFw.file);
      }

      // v2 section
      const v2El = document.getElementById("overview-v2-section");
      if (v2El) v2El.innerHTML = buildV2SectionHtml();

      renderStls();
      renderBom();
    }

    overviewRerender = renderAll;

    root.addEventListener("change", (e) => {
      if (e.target && e.target.dataset && e.target.dataset.checkId && !e.target.closest("#overview-3mf-preview")) {
        state.checked[e.target.dataset.checkId] = e.target.checked;
        saveState(); updateNavProgress(); renderAll();
        if (instructionsRerender) instructionsRerender();
      }
    });
    root.addEventListener("input", (e) => {
      if (e.target && (e.target.id === "stl-search" || e.target.id === "bom-search")) renderAll();
    });
    root.addEventListener("click", (e) => {
      const bf = e.target.closest("[data-bom-filter]");
      if (bf) {
        root.querySelectorAll("[data-bom-filter]").forEach((x) => x.classList.remove("active"));
        bf.classList.add("active"); bomFilter = bf.getAttribute("data-bom-filter"); renderAll(); return;
      }
      const ft = e.target.closest("[data-fw-id]");
      if (ft) { const found = DATA.firmware.find((f) => f.id === ft.getAttribute("data-fw-id")); if (found) { activeFw = found; renderAll(); } return; }
      const cp = e.target.closest("[data-copy]");
      if (cp) { copyText(cp.getAttribute("data-copy"), isPl() ? "Skopiowano frazę PL." : "Copied Polish query."); return; }
      const clr = e.target.closest("[data-clear-search]");
      if (clr) {
        const inp = document.getElementById(clr.getAttribute("data-clear-search"));
        if (inp) { inp.value = ""; inp.focus(); }
        if (clr.getAttribute("data-clear-search") === "bom-search") {
          bomFilter = "ALL";
          root.querySelectorAll("[data-bom-filter]").forEach((x) => x.classList.toggle("active", x.getAttribute("data-bom-filter") === "ALL"));
        }
        renderAll();
        return;
      }
      if (e.target.id === "fw-copy") copyText(activeFw.content, `Copied ${activeFw.label}`);
    });

    renderAll();
  }

  function initInstructionsPage() {
    const root = document.getElementById("instructions-root");
    if (!root) return;

    const hm = /^#step-(\d+)$/.exec(window.location.hash || "");
    if (hm) {
      const i = parseInt(hm[1], 10) - 1;
      if (i >= 0 && i < DATA.slides.length) { state.currentSlide = i; saveState(); }
    }

    const dotsEl = document.getElementById("stepper-dots");
    const stageEl = document.getElementById("carousel-stage");
    const overallFill = document.getElementById("overall-bar-fill");
    const overallText = document.getElementById("overall-progress-text");
    const prevSide = document.getElementById("carousel-prev");
    const nextSide = document.getElementById("carousel-next");

    window._buildWiringInspector = function (fid) {
      const pl = isPl();
      const harnesses = DATA.wiringHarnesses || [];
      const hText = DATA.activeController && DATA.activeController.id === "arduino_cnc_v3"
        ? (pl ? "Arduino Uno + Shield CNC V3 (8 wiązek + Buck 5V + Z+/D11 PWM)" : "Arduino Uno + CNC Shield v3 (8 Harnesses + 5V Buck + Z+/D11 PWM)")
        : (pl ? "Wszystkie 8 wiązek (19 przewodów roboczych + 4 USB + 2× TMC2209)" : "All 8 Harnesses (19 motion/power/sensor wires + 4 USB + 2× TMC2209)");
      if (fid === "ALL") {
        const dc = harnesses.filter((h) => state.checked[h.checkId]).length;
        return `
          <div class="wiring-inspector">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
              <strong>${hText}</strong>
              <span class="badge badge-core">${dc}/${harnesses.length} ${pl ? "sprawdzone" : "checked"}</span>
            </div>
            <div class="muted" style="font-size:0.8rem;">${pl ? "Kliknij pigułkę wiązki lub wiersz w tabeli, aby podświetlić jej dokładny przebieg 3D." : "Click any harness pill or table row to isolate its exact 3D route and pinout."}</div>
          </div>`;
      }
      const h = harnesses.find((x) => x.id === fid);
      if (!h) return "";
      const done = !!state.checked[h.checkId];
      return `
        <div class="wiring-inspector" style="border-left:3px solid var(--accent);">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;">
            <strong style="color:var(--accent);">${esc(pl ? h.titlePl : h.title)}</strong>
            <label style="display:inline-flex;align-items:center;gap:6px;font-size:0.79rem;font-weight:700;cursor:pointer;">
              <input type="checkbox" class="chk" data-check-id="${esc(h.checkId)}" ${done ? "checked" : ""}> ${pl ? (done ? "Sprawdzone" : "Oznacz jako sprawdzone") : (done ? "Verified" : "Mark Verified")}
            </label>
          </div>
          <div class="wiring-inspector-grid">
            <div><span class="muted">${pl ? "Wtyki:" : "Connectors:"}</span> <strong>${esc(pl ? h.connectorSpecPl : h.connectorSpec)}</strong></div>
            <div><span class="muted">${pl ? "Długość:" : "Length:"}</span> A3: <strong>${esc(h.lengthA3)}</strong> · A2: <strong>${esc(h.lengthA2)}</strong></div>
            <div><span class="muted">${pl ? "Przebieg 3D:" : "3D Route:"}</span> ${esc(pl ? h.route3dDescPl : h.route3dDesc)}</div>
            <div><span class="muted">${pl ? "Zakup:" : "Shopping:"}</span> ${esc(pl ? h.shoppingNotePl : h.shoppingNote)}</div>
          </div>
          <div class="callout callout-warn" style="padding:7px 11px;font-size:0.79rem;"><strong>${pl ? "Uwaga:" : "Tip:"}</strong> ${esc(pl ? h.safetyTipPl : h.safetyTip)}</div>
          <div class="wire-chip-row">
            ${h.wires.map((w) => `<span class="wire-chip"><span class="wire-swatch" style="background:${esc(w.colorHex)}"></span><strong>${esc(w.code)}</strong> ${esc(pl ? w.colorNamePl : w.colorName)}: ${esc(w.fromPin)} → ${esc(w.toPin)}</span>`).join("")}
          </div>
        </div>`;
    };

    function renderCalc(type) {
      const pl = isPl();
      if (type === "diagonal") {
        const d1 = parseFloat(state.calc.diag1) || 0, d2 = parseFloat(state.calc.diag2) || 0, df = Math.abs(d1 - d2);
        const ok = d1 > 0 && d2 > 0 && df <= 0.5;
        return `<div class="calc-box"><strong>${pl ? "Kalkulator przekątnych ramy" : "Frame Diagonal Squaring Check"}</strong><div class="calc-row"><div class="calc-field"><label>D1 (mm)</label><input data-calc="diag1" class="calc-input" type="number" step="0.1" value="${esc(state.calc.diag1)}"></div><div class="calc-field"><label>D2 (mm)</label><input data-calc="diag2" class="calc-input" type="number" step="0.1" value="${esc(state.calc.diag2)}"></div></div><div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">|D1 − D2| = ${df.toFixed(2)} mm · ${ok ? (pl ? "OK — rama ma kąt prosty!" : "PASS — Square!") : (pl ? "Doreguluj do ≤ 0,5 mm" : "Adjust to ≤ 0.5 mm")}</div></div>`;
      }
      if (type === "rail") {
        const rl = parseFloat(state.calc.railL) || 0, rr = parseFloat(state.calc.railR) || 0, df = Math.abs(rl - rr);
        const ok = rl > 0 && rr > 0 && df <= 0.3;
        return `<div class="calc-box"><strong>${pl ? "Równoległość szyny MGN12 i poziomu ramienia" : "MGN12 Rail & Arm Level Check"}</strong><div class="calc-row"><div class="calc-field"><label>${pl ? "Lewa strona / Y=0 (mm)" : "Left / Retracted (mm)"}</label><input data-calc="railL" class="calc-input" type="number" step="0.1" value="${esc(state.calc.railL)}"></div><div class="calc-field"><label>${pl ? "Prawa strona / Y=440 (mm)" : "Right / Extended (mm)"}</label><input data-calc="railR" class="calc-input" type="number" step="0.1" value="${esc(state.calc.railR)}"></div></div><div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">|ΔH| = ${df.toFixed(2)} mm · ${ok ? (pl ? "OK — szyna prosta i bez opadu!" : "PASS — Level & Rigid!") : (pl ? "Sprawdź śruby M3 szyny (≤ 0,3 mm)" : "Re-seat M3 rail screws (≤ 0.3 mm)")}</div></div>`;
      }
      if (type === "belt") {
        const a = parseFloat(state.calc.hzA) || 0, b = parseFloat(state.calc.hzB) || 0, df = Math.abs(a - b);
        const ok = a >= 75 && a <= 100 && b >= 75 && b <= 100 && df <= 3;
        return `<div class="calc-box"><strong>${pl ? "Porównanie dźwięku pasków (Hz)" : "CoreXY Belt Pluck Hz Matcher"}</strong><div class="calc-row"><div class="calc-field"><label>Belt A (Hz)</label><input data-calc="hzA" class="calc-input" type="number" step="1" value="${esc(state.calc.hzA)}"></div><div class="calc-field"><label>Belt B (Hz)</label><input data-calc="hzB" class="calc-input" type="number" step="1" value="${esc(state.calc.hzB)}"></div></div><div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">Δf = ${df.toFixed(1)} Hz · ${ok ? (pl ? "OK — równy naciąg!" : "PASS — Matched!") : (pl ? "Celuj w 80–90 Hz (Δ ≤ 3 Hz)" : "Target 80–90 Hz, Δ ≤ 3 Hz")}</div></div>`;
      }
      if (type === "vref") {
        const vx = parseFloat(state.calc.vrefX) || 0, vy = parseFloat(state.calc.vrefY) || 0;
        const ix = vx * 1.77 / 2.5, iy = vy * 1.77 / 2.5;
        const ok = vx >= 0.75 && vx <= 0.98 && vy >= 0.75 && vy <= 0.98;
        return `<div class="calc-box"><strong>${pl ? "Kalkulator prądu TMC2209 (Vref)" : "TMC2209 Vref → RMS Current"}</strong><div class="calc-row"><div class="calc-field"><label>Vref X (V)</label><input data-calc="vrefX" class="calc-input" type="number" step="0.01" value="${esc(state.calc.vrefX)}"></div><div class="calc-field"><label>Vref Y (V)</label><input data-calc="vrefY" class="calc-input" type="number" step="0.01" value="${esc(state.calc.vrefY)}"></div></div><div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">X: ${ix.toFixed(2)} A · Y: ${iy.toFixed(2)} A · ${ok ? "PASS" : (pl ? "Celuj w 0,85 V" : "Target 0.85 V")}</div></div>`;
      }
      if (type === "vref_btt") {
        // BTT TMC2209 v1.3: 0.11 ohm sense resistors, I_rms = 0.325 / (0.11 + 0.02) / sqrt(2) * Vref / 2.5
        const vx = parseFloat(state.calc.vrefX) || 1.05, vy = parseFloat(state.calc.vrefY) || 1.05;
        const amps = (v) => 0.325 / 0.13 / Math.SQRT2 * v / 2.5, ok = [vx, vy].every((v) => v >= 0.9 && v <= 1.15);
        return `<div class="calc-box"><strong>${pl ? "Prąd silnika z Vref (BTT TMC2209 v1.3)" : "Motor current from Vref (BTT TMC2209 v1.3)"}</strong><div class="calc-row"><div class="calc-field"><label>Vref X (V)</label><input data-calc="vrefX" class="calc-input" type="number" step="0.01" value="${esc(state.calc.vrefX)}"></div><div class="calc-field"><label>Vref Y (V)</label><input data-calc="vrefY" class="calc-input" type="number" step="0.01" value="${esc(state.calc.vrefY)}"></div></div><div class="calc-result" style="color:${ok ? "var(--success)" : "var(--warning)"};">X: ${amps(vx).toFixed(2)} A · Y: ${amps(vy).toFixed(2)} A · ${ok ? "OK" : (pl ? "Ustaw ok. 1,05 V (0,75 A)" : "Set about 1.05 V (0.75 A)")}</div></div>`;
      }
      if (type === "steps") {
        const mx = parseFloat(state.calc.measX) || 100, my = parseFloat(state.calc.measY) || 100;
        return `<div class="calc-box"><strong>${pl ? "Kalibracja steps_per_mm z kwadratu 100 mm" : "100 mm Square → steps_per_mm"}</strong><div class="calc-row"><div class="calc-field"><label>X (mm)</label><input data-calc="measX" class="calc-input" type="number" step="0.05" value="${esc(state.calc.measX)}"></div><div class="calc-field"><label>Y (mm)</label><input data-calc="measY" class="calc-input" type="number" step="0.05" value="${esc(state.calc.measY)}"></div></div><div class="calc-result" style="color:var(--accent);">X: ${(8000 / mx).toFixed(3)} · Y: ${(8000 / my).toFixed(3)} steps/mm</div></div>`;
      }
      return "";
    }

    function renderDots() {
      const p = getGlobalProgress();
      const pl = isPl();
      if (overallFill) overallFill.style.width = p.pct + "%";
      if (overallText) overallText.textContent = pl ? `${p.done} z ${p.total} zadań gotowe (${p.pct}%)` : `${p.done} of ${p.total} tasks completed (${p.pct}%)`;
      updateNavProgress();
      if (!dotsEl) return;
      dotsEl.innerHTML = DATA.slides.map((sl, idx) => {
        const ids = slideCheckIds(sl);
        const dc = ids.filter((id) => state.checked[id]).length;
        const cls = ["step-dot", idx === state.currentSlide ? "is-current" : "", dc === ids.length && ids.length ? "is-done" : dc ? "is-partial" : ""].join(" ");
        return `<button type="button" class="${cls}" data-goto="${idx}"><span>${dc === ids.length && ids.length ? "✓" : dc ? "◐" : idx + 1}</span><span class="dot-label">${esc(pl ? sl.shortPl : sl.short)}</span></button>`;
      }).join("");
    }

    function renderChecklist(sl) {
      const pl = isPl();
      const out = [];
      (sl.items || []).forEach((it) => {
        const chk = !!state.checked[it.id];
        out.push(`<label class="checklist-item ${chk ? "is-done" : ""}"><input type="checkbox" data-check-id="${esc(it.id)}" ${chk ? "checked" : ""}><span class="checklist-text"><span class="chk-title">${esc(pl ? it.titlePl : it.title)}</span><span class="chk-sub">${esc(pl ? it.subPl : it.sub)}</span><span class="chk-goal">${tr("itemGoalPrefix")} ${esc(pl ? it.goalPl : it.goal)}</span></span></label>`);
      });
      if (sl.bomIds) {
        const sp = getBomStats();
        out.push(`<div class="muted" style="font-size:0.78rem;padding:8px 4px;"><strong>${pl ? "Postęp zakupów:" : "Shopping progress:"}</strong> ${sp.bc.toFixed(2)} / ${sp.tc.toFixed(2)} PLN</div>`);
        sl.bomIds.forEach((bid) => {
          const r = DATA.bom.find((x) => x.id === bid);
          if (!r) return;
          const cid = bomCheckId(r.id), chk = !!state.checked[cid];
          out.push(`<label class="checklist-item ${chk ? "is-done" : ""}"><input type="checkbox" data-check-id="${esc(cid)}" ${chk ? "checked" : ""}><span class="checklist-text"><span class="chk-title">${esc(r.id)} · ${esc(pl ? r.namePl : r.name)} (${r.qty} ${esc(r.unit)})</span><span class="chk-sub">${esc(pl ? r.specPl : r.spec)} · <strong>${r.totalPln.toFixed(2)} PLN</strong></span><span class="chk-goal">${tr("itemGoalPrefix")} ${esc(pl ? r.goalPl : r.goal)}</span><span class="chk-meta"><button class="btn btn-sm" type="button" data-copy-inline="${esc(r.query)}">${tr("copyPlBtn")}</button></span></span></label>`);
        });
      }
      if (sl.stlIds) {
        sl.stlIds.forEach((sid) => {
          const s = DATA.stls.find((x) => x.id === sid);
          if (!s) return;
          const cid = stlCheckId(s.id), chk = !!state.checked[cid];
          out.push(`<label class="checklist-item ${chk ? "is-done" : ""}"><input type="checkbox" data-check-id="${esc(cid)}" ${chk ? "checked" : ""}><span class="checklist-text"><span class="chk-title">${esc(s.filename)}</span><span class="chk-sub">${esc(pl ? s.descPl : s.desc)} (${esc(pl ? s.plate.replace("Plate", "Płyta") : s.plate)})</span><span class="chk-meta"><a class="btn btn-sm" href="${esc(s.file)}" download onclick="event.stopPropagation()">STL</a></span></span></label>`);
        });
      }
      return out.join("");
    }

    function renderWiringExtras(sl) {
      const pl = isPl();
      const harnesses = DATA.wiringHarnesses || [];
      const defMode = sl.wiringModeDefault || (sl.id === "step-9" || sl.id === "ax-step-10" ? "frame" : "bench");
      const rowsHtml = harnesses.map((h) => h.wires.map((w) => {
        const chk = !!state.checked[h.checkId];
        return `<tr class="wire-row-clickable ${chk ? "is-done" : ""}" data-wire-select="${esc(h.id)}"><td style="font-family:var(--font-mono);font-size:0.75rem;"><strong>${esc(w.code)}</strong></td><td style="white-space:nowrap;"><span class="wire-swatch" style="background:${esc(w.colorHex)};margin-right:5px;"></span>${esc(pl ? w.colorNamePl : w.colorName)}</td><td style="font-size:0.75rem;font-family:var(--font-mono);">${esc(w.gauge)}</td><td style="font-size:0.78rem;">${esc(pl ? w.signalPl : w.signal)}</td><td style="font-size:0.76rem;">${esc(w.fromPin)}</td><td style="font-size:0.76rem;"><strong>${esc(w.toPin)}</strong></td><td style="text-align:center;" onclick="event.stopPropagation()"><input type="checkbox" class="chk" data-check-id="${esc(h.checkId)}" ${chk ? "checked" : ""}></td></tr>`;
      }).join("")).join("");

      return `
        <div id="wiring-controls-slot" style="display:flex;flex-direction:column;gap:8px;">
          <div class="btn-row">
            <button type="button" class="btn btn-sm ${defMode === "bench" ? "active" : ""}" data-w3d-mode="bench">${tr("animModeBench")}</button>
            <button type="button" class="btn btn-sm ${defMode === "frame" ? "active" : ""}" data-w3d-mode="frame">${tr("animModeFrame")}</button>
          </div>
          <div class="harness-pills">
            <button type="button" class="harness-pill active" data-w3d-filter="ALL">${tr("allHarnesses")}</button>
            ${harnesses.map((h) => `<button type="button" class="harness-pill ${state.checked[h.checkId] ? "is-done" : ""}" data-w3d-filter="${esc(h.id)}">${state.checked[h.checkId] ? "✓ " : ""}${esc(pl ? h.shortLabelPl : h.shortLabel)}</button>`).join("")}
          </div>
        </div>
        <div id="w3d-inspector-slot">${window._buildWiringInspector("ALL")}</div>
        <details class="wire-schedule-details" open>
          <summary>${tr("fullWireTitle")}</summary>
          <div class="table-wrap"><table><thead><tr><th>Wire</th><th>${pl ? "Kolor" : "Color"}</th><th>AWG</th><th>${pl ? "Sygnał" : "Signal"}</th><th>${pl ? "Z" : "From"}</th><th>MKS DLC32</th><th style="text-align:center;">✓</th></tr></thead><tbody>${rowsHtml}</tbody></table></div>
        </details>`;
    }

    function renderSlide() {
      const idx = state.currentSlide, sl = DATA.slides[idx], pl = isPl();
      const ids = slideCheckIds(sl);
      const dc = ids.filter((id) => state.checked[id]).length;
      const allDone = ids.length > 0 && dc === ids.length;
      const callCls = sl.callout ? (sl.callout.type === "danger" ? "callout callout-danger" : sl.callout.type === "warn" ? "callout callout-warn" : "callout") : "";
      if (prevSide) prevSide.disabled = idx === 0;
      if (nextSide) nextSide.disabled = idx === DATA.slides.length - 1;
      history.replaceState(null, "", `#step-${idx + 1}`);

      stageEl.innerHTML = `
        <article class="slide-card">
          <div class="slide-meta">
            <div class="btn-row">
              <span class="badge badge-core">${pl ? `Strona ${idx + 1} / ${DATA.slides.length}` : `Page ${idx + 1} of ${DATA.slides.length}`}</span>
              <span class="badge badge-print">${esc(pl ? sl.phasePl : sl.phase)}</span>
              <span class="badge badge-print">${esc(pl ? sl.timePl : sl.time)}</span>
            </div>
            <div class="btn-row">
              <span class="badge ${allDone ? "badge-ok" : "badge-warn"}">${dc} / ${ids.length}</span>
              <button type="button" class="btn btn-sm" id="btn-check-slide">${allDone ? tr("uncheckAll") : tr("checkAll")}</button>
            </div>
          </div>

          <div>
            <h2>${esc(pl ? sl.titlePl : sl.title)}</h2>
            <p class="lead" style="font-size:0.93rem;">${esc(pl ? sl.summaryPl : sl.summary)}</p>
          </div>

          <div class="goal-banner"><strong>${tr("goalLabel")}</strong> ${esc(pl ? sl.stepGoalPl : sl.stepGoal)}</div>

          ${sl.callout ? `<div class="${callCls}"><strong>${esc(pl ? sl.callout.titlePl : sl.callout.title)}:</strong> ${esc(pl ? sl.callout.textPl : sl.callout.text)}</div>` : ""}

          ${sl.diagramOnly ? "" : `
          <section class="step3d-panel" aria-label="3D step animation">
            <div class="step3d-controls">
              <div class="btn-row">
                <button type="button" class="btn btn-primary btn-sm" id="s3d-play">${tr("animPlay")}</button>
                <button type="button" class="btn btn-sm" id="s3d-replay">${tr("animReplay")}</button>
              </div>
              <div class="btn-row">
                <button type="button" class="btn btn-sm" data-s3d-cam="iso">${tr("animView3d")}</button>
                <button type="button" class="btn btn-sm" data-s3d-cam="top">${tr("animViewTop")}</button>
                <button type="button" class="btn btn-sm" data-s3d-cam="zoom">${tr("animViewZoom")}</button>
              </div>
            </div>
            <div class="step3d-canvas-wrap">
              <canvas id="step3d-canvas"></canvas>
              <div class="viewer-hud">
                <span>${esc(pl ? sl.phasePl : sl.phase)} · 3D Plan</span>
                <span>Drag · Scroll</span>
              </div>
            </div>
            <div class="step3d-scrubber">
              <input type="range" id="s3d-scrubber" min="0" max="1000" value="${(sl.id === "step-9" || sl.id === "step-3" || sl.id === "ax-step-3" || sl.id === "ax-step-10") ? 990 : 80}" aria-label="Animation progress">
              <span id="s3d-pct" style="font-family:var(--font-mono);font-weight:700;min-width:38px;text-align:right;">8%</span>
            </div>
            <div class="step3d-phase-text" id="s3d-phase-text"></div>
          </section>`}

          ${sl.wiring3d ? renderWiringExtras(sl) : ""}
          ${sl.plate3mf ? `<div id="step4-3mf-preview"></div>` : ""}
          ${sl.v2Section ? `<div>${buildV2SectionHtml()}</div>` : ""}

          ${(sl.downloads && sl.downloads.length) || sl.copySnippet ? `
            <div class="btn-row">
              ${(sl.downloads || []).map((d) => `<a class="btn btn-sm" href="${esc(d.file)}"${/\.html/.test(d.file) ? ">" : " download>↓ "}${esc(d.label)}</a>`).join("")}
              ${sl.copySnippet ? `<button class="btn btn-primary btn-sm" type="button" data-copy-inline="${esc(sl.copySnippet.text)}">${esc(pl && sl.copySnippet.labelPl ? sl.copySnippet.labelPl : sl.copySnippet.label)}</button>` : ""}
            </div>` : ""}

          <div class="slide-body-grid">
            <div class="checklist-group">${renderChecklist(sl)}</div>
            <div style="display:flex;flex-direction:column;gap:14px;">
              <figure class="slide-visual">
                <img src="${esc(sl.image)}" alt="${esc(pl ? sl.titlePl : sl.title)}" data-zoomable>
                <figcaption>${esc(pl ? sl.captionPl : sl.caption)}</figcaption>
              </figure>
              ${sl.calculator ? renderCalc(sl.calculator) : ""}
              <div>
                <label for="slide-notes" style="display:block;font-size:0.73rem;font-weight:700;color:var(--subtle);margin-bottom:4px;">${tr("notesLabel")}</label>
                <textarea id="slide-notes" class="notes-area" placeholder="${esc(tr("notesPlaceholder"))}">${esc(state.notes[sl.id] || "")}</textarea>
              </div>
            </div>
          </div>

          <div class="carousel-footer">
            <button type="button" class="btn" id="footer-prev" ${idx === 0 ? "disabled" : ""}>${tr("prevStep")}</button>
            <span class="muted" style="font-size:0.78rem;">← / →</span>
            <button type="button" class="btn btn-primary" id="footer-next" ${idx === DATA.slides.length - 1 ? "disabled" : ""}>${idx === DATA.slides.length - 1 ? tr("finished") : tr("nextStep")}</button>
          </div>
        </article>`;

      document.getElementById("footer-prev")?.addEventListener("click", () => goSlide(state.currentSlide - 1));
      document.getElementById("footer-next")?.addEventListener("click", () => goSlide(state.currentSlide + 1));
      document.getElementById("btn-check-slide")?.addEventListener("click", () => {
        const val = !allDone;
        ids.forEach((id) => { state.checked[id] = val; });
        saveState(); renderSlide();
      });
      const notes = document.getElementById("slide-notes");
      notes && notes.addEventListener("input", () => { state.notes[sl.id] = notes.value; saveState(); });

      renderDots();

      if (sl.plate3mf) {
        window.PlotterVisuals.initPlate3mfPreview(document.getElementById("step4-3mf-preview"), state, DATA, (cid, val) => {
          state.checked[cid] = val; saveState(); renderDots();
          if (overviewRerender) overviewRerender();
        });
      }
      if (!sl.diagramOnly) window.PlotterVisuals.initStep3DPlan(sl, state, DATA, (cid, val) => {
        state.checked[cid] = val; saveState(); renderDots();
        if (overviewRerender) overviewRerender();
      });
    }

    instructionsRerender = renderSlide;

    function goSlide(n) {
      const c = Math.max(0, Math.min(DATA.slides.length - 1, n));
      if (c === state.currentSlide) return;
      state.currentSlide = c; saveState(); renderSlide();
      window.scrollTo({ top: Math.max(0, document.querySelector(".stepper-shell").offsetTop - 72), behavior: "smooth" });
    }

    prevSide?.addEventListener("click", () => goSlide(state.currentSlide - 1));
    nextSide?.addEventListener("click", () => goSlide(state.currentSlide + 1));
    dotsEl?.addEventListener("click", (e) => {
      const b = e.target.closest("[data-goto]");
      if (b) goSlide(parseInt(b.getAttribute("data-goto"), 10));
    });
    stageEl.addEventListener("change", (e) => {
      const el = e.target;
      if (el && el.dataset && el.dataset.checkId && !el.closest("#step4-3mf-preview")) {
        const cid = el.dataset.checkId;
        state.checked[cid] = el.checked; saveState();
        if (el.closest("#w3d-inspector-slot") || el.closest(".wire-schedule-details")) {
          // Keep the 3D orbit view & active harness filter intact while syncing checkboxes/pills/progress.
          stageEl.querySelectorAll(`input[data-check-id="${cid}"]`).forEach((x) => { x.checked = el.checked; });
          const h = (DATA.wiringHarnesses || []).find((x) => x.checkId === cid);
          if (h) {
            stageEl.querySelectorAll(`[data-wire-select="${h.id}"]`).forEach((tr) => tr.classList.toggle("is-done", el.checked));
            stageEl.querySelectorAll(`[data-w3d-filter="${h.id}"]`).forEach((pill) => {
              pill.classList.toggle("is-done", el.checked);
              pill.textContent = (el.checked ? "✓ " : "") + (isPl() ? h.shortLabelPl : h.shortLabel);
            });
          }
          renderDots();
          if (overviewRerender) overviewRerender();
        } else {
          renderSlide();
          if (overviewRerender) overviewRerender();
        }
      }
    });
    stageEl.addEventListener("input", (e) => {
      const el = e.target;
      if (el && el.dataset && el.dataset.calc) {
        state.calc[el.dataset.calc] = el.value; saveState();
        const box = el.closest(".calc-box");
        const res = box && box.querySelector(".calc-result");
        if (res) {
          const tmp = document.createElement("div");
          tmp.innerHTML = renderCalc(DATA.slides[state.currentSlide].calculator);
          const f = tmp.querySelector(".calc-result");
          if (f) { res.innerHTML = f.innerHTML; res.style.color = f.style.color; }
        }
      }
    });
    stageEl.addEventListener("click", (e) => {
      const cb = e.target.closest("[data-copy-inline]");
      if (cb) { e.preventDefault(); e.stopPropagation(); copyText(cb.getAttribute("data-copy-inline")); }
    });
    document.addEventListener("keydown", (e) => {
      const tag = (e.target && e.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "ArrowLeft") goSlide(state.currentSlide - 1);
      if (e.key === "ArrowRight") goSlide(state.currentSlide + 1);
    });
    window.addEventListener("hashchange", () => {
      const m = /^#step-(\d+)$/.exec(window.location.hash || "");
      if (m) {
        const n = parseInt(m[1], 10) - 1;
        if (n >= 0 && n < DATA.slides.length && n !== state.currentSlide) {
          goSlide(n);
        }
      }
    });
    document.getElementById("btn-next-incomplete")?.addEventListener("click", () => {
      const target = DATA.slides.findIndex((sl) => slideCheckIds(sl).some((id) => !state.checked[id]));
      if (target >= 0) goSlide(target);
      else toast(isPl() ? "Wszystko ukończone!" : "All items complete!");
    });
    document.getElementById("btn-export-progress")?.addEventListener("click", () => {
      const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
      const u = URL.createObjectURL(blob), a = document.createElement("a");
      a.href = u;
      a.download = polargraph ? "polargraph-a2-progress.json" :
        DATA.meta?.variant === "axidraw_a2" ? "axidraw-a2-progress.json" : "a1-plot-progress.json";
      a.click(); URL.revokeObjectURL(u);
    });
    const imp = document.getElementById("input-import-progress");
    document.getElementById("btn-import-progress")?.addEventListener("click", () => imp && imp.click());
    imp?.addEventListener("change", () => {
      const f = imp.files && imp.files[0]; if (!f) return;
      const rd = new FileReader();
      rd.onload = () => {
        try {
          localStorage.setItem(STORAGE_KEY, String(rd.result));
          state = loadState(); applyI18nStatic(); renderSlide(); toast("Imported!");
        } catch (_) { toast("Invalid JSON"); }
      };
      rd.readAsText(f);
    });
    document.getElementById("btn-reset-progress")?.addEventListener("click", () => {
      if (!confirm(isPl() ? "Zresetować wszystkie zaznaczenia i notatki?" : "Reset all checkboxes, calculators, and notes?")) return;
      const langKeep = state.lang;
      state = cloneState(DEFAULT_STATE); state.lang = langKeep;
      saveState(); renderSlide();
    });

    renderSlide();
  }

  document.addEventListener("DOMContentLoaded", () => {
    applyI18nStatic();
    updateNavProgress();
    initLightbox();
    document.querySelectorAll("[data-lang]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = btn.getAttribute("data-lang");
        if (next === state.lang) return;
        state.lang = next;
        saveState();
        applyI18nStatic();
        if (overviewRerender) overviewRerender();
        if (instructionsRerender) instructionsRerender();
      });
    });
    document.querySelectorAll("[data-ctrl-pick]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const next = btn.getAttribute("data-ctrl-pick");
        if (!DATA.controllers || !DATA.controllers[next] || next === state.controller) return;
        state.controller = next;
        applyControllerProfile();
        saveState();
        applyI18nStatic();
        updateNavProgress();
        if (overviewRerender) overviewRerender();
        if (instructionsRerender) instructionsRerender();
        toast(isPl() ? `Przełączono sterownik: ${DATA.activeController.labelPl}` : `Switched controller: ${DATA.activeController.label}`);
      });
    });
    initOverviewPage();
    initInstructionsPage();
  });
})();
