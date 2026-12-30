/* ============================================================================
   Polargraph A2 — Landing Page Interactions (B7, B9, B10, B11)
   Mobile full height panel, IntersectionObserver scroll reveals, word by word
   tagline reveal, hero/build video controls, and client side form validation.
   ============================================================================ */
(function () {
  "use strict";

  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const isPl = () => document.documentElement.lang === "pl";

  /* --------------------------------------------------------------------------
     1. Mobile full height menu panel (B7)
     -------------------------------------------------------------------------- */
  function initMobileMenu() {
    const toggle = document.getElementById("mobile-menu-toggle");
    const panel = document.getElementById("mobile-menu-panel");
    if (!toggle || !panel) return;

    function setOpen(open) {
      toggle.setAttribute("aria-expanded", String(open));
      panel.setAttribute("aria-hidden", String(!open));
      panel.classList.toggle("is-open", open);
      document.body.style.overflow = open ? "hidden" : "";
    }

    toggle.addEventListener("click", () => {
      setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });

    panel.addEventListener("click", (e) => {
      if (e.target.closest("a")) setOpen(false);
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && panel.classList.contains("is-open")) {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  /* --------------------------------------------------------------------------
     2. Hero showcase video + bilingual build film
     -------------------------------------------------------------------------- */
  function initVideos() {
    const heroVid = document.getElementById("hero-video");
    const heroBtn = document.getElementById("hero-video-toggle");

    function updateHeroBtnLabel() {
      if (!heroVid || !heroBtn) return;
      const paused = heroVid.paused;
      heroBtn.textContent = paused
        ? (isPl() ? "Odtwórz" : "Play")
        : (isPl() ? "Pauza" : "Pause");
      heroBtn.setAttribute(
        "aria-label",
        paused
          ? (isPl() ? "Odtwórz wideo prezentacyjne" : "Play showcase video")
          : (isPl() ? "Zatrzymaj wideo prezentacyjne" : "Pause showcase video")
      );
    }

    if (heroVid && heroBtn) {
      if (reducedMotion) {
        heroVid.removeAttribute("autoplay");
        heroVid.pause();
      }
      updateHeroBtnLabel();
      heroBtn.addEventListener("click", () => {
        if (heroVid.paused) {
          heroVid.play().catch(() => {});
        } else {
          heroVid.pause();
        }
        updateHeroBtnLabel();
      });
      heroVid.addEventListener("play", updateHeroBtnLabel);
      heroVid.addEventListener("pause", updateHeroBtnLabel);
    }

    const film = document.getElementById("build-film");
    function pickFilm() {
      if (!film) return;
      const pl = isPl();
      const base = "docs/images/polargraph_a2/build_" + (pl ? "pl" : "en");
      if (film.dataset.base === base) return;
      film.dataset.base = base;
      film.poster = "docs/images/polargraph_a2/wall.jpg";
      film.src = base + ".mp4";
    }
    pickFilm();

    new MutationObserver(() => {
      pickFilm();
      updateHeroBtnLabel();
    }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  }

  /* --------------------------------------------------------------------------
     3. Section Scroll Reveals via IntersectionObserver (B7: reveal once)
     -------------------------------------------------------------------------- */
  function initScrollReveals() {
    const items = Array.from(document.querySelectorAll(".reveal"));
    if (!items.length) return;

    if (reducedMotion || typeof IntersectionObserver === "undefined") {
      items.forEach((el) => el.classList.add("is-visible"));
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -40px 0px" }
    );

    items.forEach((el) => observer.observe(el));
  }

  /* --------------------------------------------------------------------------
     4. Mandatory Tagline Reveal (B11: word by word on scroll, rAF throttled)
     -------------------------------------------------------------------------- */
  function initTaglineReveal() {
    const section = document.getElementById("tagline-reveal");
    const target = document.getElementById("tagline-text");
    if (!section || !target) return;

    let words = [];
    let active = false;
    let rafId = 0;

    function tokenize() {
      const raw = (target.textContent || "").trim().replace(/\s+/g, " ");
      if (!raw) return;
      const parts = raw.split(" ");
      target.textContent = "";
      words = parts.map((word, idx) => {
        const span = document.createElement("span");
        span.className = reducedMotion ? "tagline-word is-lit" : "tagline-word";
        span.textContent = idx < parts.length - 1 ? word + " " : word;
        target.appendChild(span);
        return span;
      });
      if (!reducedMotion) updateWords();
    }

    function updateWords() {
      rafId = 0;
      if (!words.length) return;
      const rect = section.getBoundingClientRect();
      const vh = window.innerHeight || 800;
      // Trigger band spans from 82% down the viewport to 28% down the viewport
      const startY = vh * 0.82;
      const endY = vh * 0.28;
      const rawProgress = (startY - rect.top) / Math.max(1, startY - endY);
      const progress = Math.max(0, Math.min(1, rawProgress));
      const litCount = Math.round(progress * words.length);
      for (let i = 0; i < words.length; i++) {
        words[i].classList.toggle("is-lit", i < litCount);
      }
    }

    function onScroll() {
      if (!active || rafId) return;
      rafId = window.requestAnimationFrame(updateWords);
    }

    tokenize();

    if (!reducedMotion && typeof IntersectionObserver !== "undefined") {
      const io = new IntersectionObserver(
        (entries) => {
          active = entries[0] && entries[0].isIntersecting;
          if (active) {
            if (!rafId) rafId = window.requestAnimationFrame(updateWords);
          }
        },
        { rootMargin: "120px 0px 120px 0px" }
      );
      io.observe(section);
      window.addEventListener("scroll", onScroll, { passive: true });
      window.addEventListener("resize", onScroll, { passive: true });
    }

    // Re-tokenize cleanly whenever app.js replaces #tagline-text content on language switch
    new MutationObserver(() => {
      if (!target.querySelector(".tagline-word")) {
        tokenize();
      }
    }).observe(target, { childList: true });
  }

  /* --------------------------------------------------------------------------
     5. Client side Form Validation (B9 Error states + B10 Validation)
     -------------------------------------------------------------------------- */
  function initBuildPrepForm() {
    const form = document.getElementById("build-prep-form");
    if (!form) return;

    const nameInput = document.getElementById("builder-name");
    const emailInput = document.getElementById("builder-email");
    const nameErr = document.getElementById("builder-name-error");
    const emailErr = document.getElementById("builder-email-error");
    const statusEl = document.getElementById("build-prep-status");
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    function clearFieldError(input, errEl) {
      input.classList.remove("is-error");
      input.removeAttribute("aria-invalid");
      if (errEl) errEl.textContent = "";
    }

    function setFieldError(input, errEl, msg) {
      input.classList.add("is-error");
      input.setAttribute("aria-invalid", "true");
      if (errEl) errEl.textContent = msg;
    }

    nameInput?.addEventListener("input", () => clearFieldError(nameInput, nameErr));
    emailInput?.addEventListener("input", () => clearFieldError(emailInput, emailErr));

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      const pl = isPl();
      let valid = true;

      const nameVal = (nameInput.value || "").trim();
      const emailVal = (emailInput.value || "").trim();

      if (nameVal.length < 2) {
        setFieldError(
          nameInput,
          nameErr,
          pl ? "Podaj swoje imię (minimum 2 znaki)." : "Enter your name using at least 2 characters."
        );
        valid = false;
      } else {
        clearFieldError(nameInput, nameErr);
      }

      if (!emailPattern.test(emailVal)) {
        setFieldError(
          emailInput,
          emailErr,
          pl ? "Podaj poprawny adres email, np. anna@studio.pl." : "Enter a valid email address such as anna@studio.pl."
        );
        valid = false;
      } else {
        clearFieldError(emailInput, emailErr);
      }

      if (!valid) {
        statusEl.style.display = "block";
        statusEl.className = "form-status caption-2 is-err";
        statusEl.textContent = pl
          ? "Popraw zaznaczone pola przed pobraniem pliku."
          : "Fix the highlighted fields before downloading your summary.";
        if (nameInput.classList.contains("is-error")) nameInput.focus();
        else emailInput.focus();
        return;
      }

      const stored = localStorage.getItem("polargraph_a2_state_v1");
      const summary = {
        project: "Polargraph A2",
        builderName: nameVal,
        builderEmail: emailVal,
        exportedAt: new Date().toISOString(),
        partsTotalPln: 510.70,
        platesCount: 2,
        filamentGrams: 327.49,
        savedProgress: stored ? JSON.parse(stored) : null,
      };

      const blob = new Blob([JSON.stringify(summary, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "polargraph-a2-build-summary.json";
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);

      statusEl.style.display = "block";
      statusEl.className = "form-status caption-2 is-ok";
      statusEl.textContent = pl
        ? `Pobrano podsumowanie budowy dla: ${nameVal}.`
        : `Build summary downloaded for ${nameVal}.`;
    });
  }

  document.addEventListener("DOMContentLoaded", () => {
    initMobileMenu();
    initVideos();
    initScrollReveals();
    initTaglineReveal();
    initBuildPrepForm();
  });
})();
