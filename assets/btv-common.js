/* Antonio Barinas TV — Shared Interactive Behavior (VET Clock, Accessible Drawer, Legal Modals, Pauta Form, Cookies) */
(function () {
  // Configura aquí el WhatsApp o correo comercial de José Antonio Meza ("Antonio Barinas TV")
  // Ejemplo WhatsApp: "584140000000" (solo dígitos con código de país). Si está vacío, prepara y copia el mensaje para @antoniomezabarinastv.
  window.BTV_NOTIFY_EMAIL = window.BTV_NOTIFY_EMAIL || "";
  window.BTV_WHATSAPP = window.BTV_WHATSAPP || "";
  const ANTONIO_IG_HANDLE = "@antoniomezabarinastv";
  const ANTONIO_IG_URL = "https://www.instagram.com/antoniomezabarinastv/";

  // Live VET Clock (Venezuela — 24h format matching navbar capsule + smartphone status bar)
  function tickClock() {
    const els = document.querySelectorAll("[data-vet-clock]");
    const hmEls = document.querySelectorAll("[data-vet-hm]");
    if (!els.length && !hmEls.length) return;
    let hm = "19:15";
    let txt = "BARINAS VET";
    try {
      hm = new Intl.DateTimeFormat("es-VE", {
        timeZone: "America/Caracas",
        hour: "2-digit",
        minute: "2-digit",
        hour12: false
      }).format(new Date());
      txt = `${hm} VET`;
    } catch (_) {}
    els.forEach(el => { el.textContent = txt; });
    hmEls.forEach(el => { el.textContent = hm; });
  }
  tickClock();
  setInterval(tickClock, 15000);

  const hdr = document.getElementById("btv-header");
  if (hdr) {
    const onScroll = () => hdr.classList.toggle("scrolled", window.scrollY > 16);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
  }

  // Focus trap helper for dialogs
  function getFocusable(root) {
    return Array.from(root.querySelectorAll(
      'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )).filter(el => el.offsetParent !== null);
  }

  function trapTabKey(e, container) {
    if (e.key !== "Tab") return;
    const items = getFocusable(container);
    if (!items.length) return;
    const first = items[0];
    const last = items[items.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first.focus();
    }
  }

  // Accessible Mobile Drawer
  const menuOpen = document.getElementById("menu-open");
  const menuClose = document.getElementById("menu-close");
  const drawer = document.getElementById("btv-drawer");
  const backdrop = document.getElementById("drawer-backdrop");

  function setDrawer(open) {
    if (!drawer) return;
    drawer.classList.toggle("open", open);
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (backdrop) backdrop.classList.toggle("open", open);
    if (menuOpen) menuOpen.setAttribute("aria-expanded", open ? "true" : "false");
    document.body.classList.toggle("modal-open", open);
    if (open) {
      const target = menuClose || getFocusable(drawer)[0];
      if (target) setTimeout(() => target.focus(), 40);
    } else if (menuOpen) {
      menuOpen.focus();
    }
  }
  window.btvSetDrawer = setDrawer;

  if (menuOpen) menuOpen.addEventListener("click", () => setDrawer(true));
  if (menuClose) menuClose.addEventListener("click", () => setDrawer(false));
  if (backdrop) backdrop.addEventListener("click", () => setDrawer(false));
  if (drawer) {
    drawer.querySelectorAll("a").forEach(a => a.addEventListener("click", () => setDrawer(false)));
    drawer.addEventListener("keydown", e => {
      if (e.key === "Escape") setDrawer(false);
      else trapTabKey(e, drawer);
    });
  }

  // Shared Legal Modal (Antonio Barinas TV)
  const LEGAL = {
    privacidad: {
      title: "Política de Privacidad",
      body: [
        "Antonio Barinas TV (José Antonio Meza · @antoniomezabarinastv) utiliza los datos ingresados en el formulario de cotización exclusivamente para preparar tu propuesta de pauta comercial y coordinar grabaciones o menciones.",
        "Este portal estático no almacena bases de datos de clientes ni comparte información personal con terceros."
      ]
    },
    terminos: {
      title: "Términos de Uso y Pautas",
      body: [
        "Las cotizaciones generadas en este portal son referenciales y quedan sujetas a disponibilidad de agenda en Barinas y confirmación directa por el canal oficial @antoniomezabarinastv.",
        "Los videos, marcas comerciales y logotipos mostrados en el portafolio pertenecen a sus respectivos comercios y titulares."
      ]
    },
    cookies: {
      title: "Política de Cookies",
      body: [
        "Antonio Barinas TV utiliza únicamente una cookie propia funcional (btv_cookie_consent) para recordar tu elección sobre el aviso de cookies y preferencias locales de navegación.",
        "Los reproductores externos de TikTok solo se cargan bajo demanda cuando pulsas reproducir o cambias al Muro Oficial."
      ]
    },
    eliminacion: {
      title: "Eliminación de Datos",
      body: [
        "Si deseas retirar una marca del portafolio o eliminar una consulta enviada, escribe por mensaje directo a @antoniomezabarinastv en Instagram indicando el nombre de tu comercio."
      ]
    },
    derechos: {
      title: "Derechos y Créditos",
      body: [
        "Contenido audiovisual, presentaciones comerciales y entrevistas realizadas por José Antonio Meza (Antonio Barinas TV). Los logotipos y nombres comerciales pertenecen a cada negocio aliado."
      ]
    }
  };

  const legalModal = document.getElementById("legal-modal");
  const legalTitle = document.getElementById("legal-title");
  const legalBody = document.getElementById("legal-body");
  const legalClose = document.getElementById("legal-close");
  let lastLegalTrigger = null;

  function openLegal(key, trigger) {
    const data = LEGAL[key];
    if (!data || !legalModal) return;
    lastLegalTrigger = trigger || document.activeElement;
    legalTitle.textContent = data.title;
    legalBody.innerHTML = data.body.map(p => `<p>${p}</p>`).join("");
    legalModal.classList.add("open");
    legalModal.setAttribute("aria-hidden", "false");
    document.body.classList.add("modal-open");
    setTimeout(() => legalClose && legalClose.focus(), 30);
  }
  function closeLegal() {
    if (!legalModal || !legalModal.classList.contains("open")) return;
    legalModal.classList.remove("open");
    legalModal.setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
    if (lastLegalTrigger && typeof lastLegalTrigger.focus === "function") lastLegalTrigger.focus();
  }
  window.btvOpenLegal = openLegal;
  window.btvCloseLegal = closeLegal;

  document.querySelectorAll("[data-legal]").forEach(btn => {
    btn.addEventListener("click", () => openLegal(btn.dataset.legal, btn));
  });
  if (legalClose) legalClose.addEventListener("click", closeLegal);
  if (legalModal) {
    legalModal.addEventListener("click", e => { if (e.target === legalModal) closeLegal(); });
    legalModal.addEventListener("keydown", e => {
      if (e.key === "Escape") closeLegal();
      else trapTabKey(e, legalModal);
    });
  }

  document.addEventListener("keydown", e => {
    if (e.key === "Escape") {
      if (drawer && drawer.classList.contains("open")) setDrawer(false);
      if (legalModal && legalModal.classList.contains("open")) closeLegal();
    }
  });

  // Reserve bold width on tabs so selecting an active pill causes 0px layout shift
  function initZeroShiftTabs(root) {
    (root || document).querySelectorAll(".filter-pill, .tt-mode-tab").forEach(el => {
      if (!el.dataset.text) el.dataset.text = (el.textContent || "").trim();
    });
  }
  initZeroShiftTabs(document);
  window.btvInitZeroShiftTabs = initZeroShiftTabs;

  // Format card -> preselect exact option in commercial form and scroll smoothly
  document.querySelectorAll("[data-select-format]").forEach(btn => {
    btn.addEventListener("click", () => {
      const targetFormat = btn.dataset.selectFormat || "";
      const selectEl = document.getElementById("ad-format");
      const targetSec = document.getElementById("cotizar") || document.getElementById("anunciate");
      if (selectEl && targetFormat) {
        const match = Array.from(selectEl.options).find(opt => opt.value === targetFormat);
        if (match) {
          selectEl.value = targetFormat;
          selectEl.classList.add("is-picked");
          setTimeout(() => selectEl.classList.remove("is-picked"), 1600);
        }
      }
      if (targetSec) {
        targetSec.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      const nameInput = document.getElementById("ad-name");
      if (nameInput) setTimeout(() => nameInput.focus({ preventScroll: true }), 420);
    });
  });

  // Shared Commercial Pauta Form (works identically on index.html AND anunciate.html)
  function escapeHtml(str) {
    return str.replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[m]));
  }

  const SUCCESS_TICK_SVG = `<svg class="btv-check-svg" viewBox="0 0 24 24" aria-hidden="true"><circle class="btv-check-circle" cx="12" cy="12" r="10"/><path class="btv-check-tick" d="M7.5 12.5l3 3 6-6.5"/></svg>`;

  const adForm = document.getElementById("btv-ad-form");
  if (adForm) {
    const submitBtn = adForm.querySelector('button[type="submit"]');
    const modeHint = document.getElementById("ad-mode-hint");
    if (window.BTV_WHATSAPP) {
      if (submitBtn) submitBtn.textContent = "Enviar cotización por WhatsApp →";
      if (modeHint) modeHint.textContent = "Abre WhatsApp con tu solicitud lista para coordinar directamente con Antonio Barinas TV.";
    } else if (window.BTV_NOTIFY_EMAIL) {
      if (submitBtn) submitBtn.textContent = "Enviar cotización al correo comercial →";
      if (modeHint) modeHint.textContent = "Tu solicitud llegará directamente al correo de pautas de Antonio Barinas TV.";
    } else {
      if (submitBtn) submitBtn.textContent = `Preparar cotización para ${ANTONIO_IG_HANDLE} →`;
      if (modeHint) modeHint.textContent = `Genera y copia tu solicitud lista para enviarla por mensaje directo a ${ANTONIO_IG_HANDLE} en Instagram.`;
    }

    function ensureFieldErr(el) {
      const box = el.closest(".field") || el.closest(".consent-box");
      if (!box) return null;
      let errEl = box.querySelector(".field-err");
      if (!errEl) {
        errEl = document.createElement("span");
        errEl.className = "field-err";
        errEl.id = (el.id || "field") + "-err";
        errEl.setAttribute("role", "alert");
        box.appendChild(errEl);
      }
      return errEl;
    }

    function setFieldError(el, msg) {
      const errEl = ensureFieldErr(el);
      if (msg) {
        el.setAttribute("aria-invalid", "true");
        if (errEl) {
          errEl.textContent = msg;
          el.setAttribute("aria-describedby", errEl.id);
        }
      } else {
        el.removeAttribute("aria-invalid");
        el.removeAttribute("aria-describedby");
        if (errEl) errEl.textContent = "";
      }
    }

    ["ad-name", "ad-phone", "ad-msg", "ad-consent"].forEach(id => {
      const el = document.getElementById(id);
      if (!el) return;
      const evt = el.type === "checkbox" ? "change" : "input";
      el.addEventListener(evt, () => {
        if (el.getAttribute("aria-invalid") === "true") setFieldError(el, "");
      });
    });

    adForm.addEventListener("submit", async e => {
      e.preventDefault();
      const st = document.getElementById("btv-ad-status");
      const nameEl = document.getElementById("ad-name");
      const phoneEl = document.getElementById("ad-phone");
      const zoneEl = document.getElementById("ad-zone");
      const formatEl = document.getElementById("ad-format");
      const msgEl = document.getElementById("ad-msg");
      const consentEl = document.getElementById("ad-consent");

      [nameEl, phoneEl, msgEl, consentEl].forEach(el => el && setFieldError(el, ""));
      st.className = "form-status";
      st.textContent = "";

      const name = nameEl.value.trim();
      const phone = phoneEl.value.trim();
      const zone = zoneEl ? zoneEl.value.trim() : "";
      const format = formatEl.value;
      const msg = msgEl.value.trim();
      const phoneDigits = phone.replace(/\D/g, "");

      let firstInvalid = null;
      if (!name) {
        setFieldError(nameEl, "Escribe el nombre de tu negocio, marca o emprendimiento.");
        firstInvalid = firstInvalid || nameEl;
      }
      if (!phone || phoneDigits.length < 7) {
        setFieldError(phoneEl, "Indica un teléfono o WhatsApp válido (ej. 0414-0000000).");
        firstInvalid = firstInvalid || phoneEl;
      }
      if (!msg || msg.length < 8) {
        setFieldError(msgEl, "Cuéntanos brevemente qué producto, promoción o evento deseas pautar.");
        firstInvalid = firstInvalid || msgEl;
      }
      if (!consentEl.checked) {
        setFieldError(consentEl, "Marca la casilla para autorizar la gestión de esta cotización.");
        firstInvalid = firstInvalid || consentEl;
      }

      if (firstInvalid) {
        st.className = "form-status err";
        st.textContent = "Revisa los campos marcados arriba antes de enviar.";
        firstInvalid.focus();
        return;
      }

      const zoneLine = zone ? `\n• Zona en Barinas: ${zone}` : "";
      const summary = `Hola Antonio Barinas TV, quiero cotizar una pauta comercial:\n• Negocio/Marca: ${name}\n• Teléfono/WhatsApp: ${phone}${zoneLine}\n• Formato de interés: ${format}\n• Objetivo: ${msg}`;

      if (window.BTV_WHATSAPP) {
        window.open(`https://wa.me/${window.BTV_WHATSAPP}?text=${encodeURIComponent(summary)}`, "_blank", "noopener,noreferrer");
        st.className = "form-status ok";
        st.innerHTML = `<div class="btv-success-head">${SUCCESS_TICK_SVG}<strong>Abriendo WhatsApp con tu cotización lista para Antonio.</strong></div>`;
        return;
      }

      if (window.BTV_NOTIFY_EMAIL) {
        if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = "Enviando cotización…"; }
        st.className = "form-status ok";
        st.textContent = "Enviando solicitud al correo comercial de Antonio Barinas TV…";
        try {
          const res = await fetch(`https://formsubmit.co/ajax/${encodeURIComponent(window.BTV_NOTIFY_EMAIL)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "Accept": "application/json" },
            body: JSON.stringify({
              _subject: `Nueva cotización de pauta — Antonio Barinas TV (${name})`,
              _template: "table",
              _captcha: "false",
              Negocio: name,
              Telefono_WhatsApp: phone,
              Zona: zone || "Barinas",
              Formato: format,
              Objetivo: msg
            })
          });
          if (!res.ok) throw new Error("HTTP " + res.status);
          st.className = "form-status ok";
          st.innerHTML = `<div class="btv-success-head">${SUCCESS_TICK_SVG}<strong>¡Cotización enviada!</strong></div>Recibimos la solicitud de pauta para <em>${escapeHtml(name)}</em>.`;
          adForm.reset();
        } catch (_) {
          st.className = "form-status ok";
          st.innerHTML = `<strong>No se pudo conectar en este momento. Aquí tienes tu mensaje listo para enviar:</strong><div class="ad-summary-pre">${escapeHtml(summary)}</div>`;
        } finally {
          if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "Enviar cotización al correo comercial →"; }
        }
        return;
      }

      if (navigator.clipboard) navigator.clipboard.writeText(summary).catch(() => {});
      st.className = "form-status ok";
      st.innerHTML = `
        <div class="btv-success-head">${SUCCESS_TICK_SVG}<strong>Cotización lista y copiada al portapapeles</strong></div>
        <div class="ad-summary-pre">${escapeHtml(summary)}</div>
        <div class="ad-summary-actions">
          <button type="button" id="copy-ad-again" class="btn btn-glass" style="min-height:44px;padding:0 16px;font-size:13px">Copiar de nuevo</button>
          <a href="${ANTONIO_IG_URL}" target="_blank" rel="noopener noreferrer" class="btn btn-red" style="min-height:44px;padding:0 16px;font-size:13px">Abrir ${ANTONIO_IG_HANDLE} ↗</a>
        </div>
      `;
      const copyBtn = document.getElementById("copy-ad-again");
      if (copyBtn) {
        copyBtn.addEventListener("click", () => {
          if (navigator.clipboard) {
            navigator.clipboard.writeText(summary).then(() => { copyBtn.textContent = "✓ Copiado"; }).catch(() => {});
          }
        });
      }
    });
  }

  window.btvTrapTab = trapTabKey;

  // ===== FIRST-PARTY FUNCTIONAL COOKIES =====
  function setCookie(name, value, days) {
    const maxAge = (days || 180) * 86400;
    document.cookie = `${encodeURIComponent(name)}=${encodeURIComponent(value)}; Max-Age=${maxAge}; Path=/; SameSite=Lax`;
  }
  function getCookie(name) {
    const prefix = encodeURIComponent(name) + "=";
    const found = document.cookie.split(";").map(s => s.trim()).find(s => s.startsWith(prefix));
    return found ? decodeURIComponent(found.slice(prefix.length)) : "";
  }
  window.btvCookies = {
    get: getCookie,
    setPref: (name, value) => {
      if (getCookie("btv_cookie_consent") === "essential") return;
      setCookie(name, value, 180);
    },
    setEssential: (name, value) => setCookie(name, value, 180)
  };

  function initCookieBanner() {
    if (getCookie("btv_cookie_consent")) return;
    const bar = document.createElement("aside");
    bar.className = "btv-cookie-bar";
    bar.setAttribute("role", "region");
    bar.setAttribute("aria-label", "Preferencias de cookies");
    bar.innerHTML = `
      <strong>Cookies de preferencias</strong>
      <p>Usamos cookies propias mínimas para recordar tus ajustes en Antonio Barinas TV.</p>
      <div class="btv-cookie-actions">
        <button type="button" class="btv-cookie-accept" data-ck="all">Aceptar</button>
        <button type="button" class="btv-cookie-ess" data-ck="essential">Solo esenciales</button>
        <button type="button" class="btv-cookie-policy" data-legal="cookies">Política</button>
      </div>
    `;
    bar.querySelectorAll("[data-ck]").forEach(btn => {
      btn.addEventListener("click", () => {
        setCookie("btv_cookie_consent", btn.dataset.ck, 180);
        bar.hidden = true;
      });
    });
    const polBtn = bar.querySelector("[data-legal='cookies']");
    if (polBtn) {
      polBtn.addEventListener("click", () => {
        const trigger = document.querySelector(".footer-cookie-btn");
        if (trigger) trigger.click();
      });
    }
    document.body.appendChild(bar);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initCookieBanner);
  else initCookieBanner();

  // ===== SPECULAR POINTER TRACKING =====
  function initBtvMicroMotion() {
    const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (!reduceMotion && window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches) {
      document.querySelectorAll(".glass-panel, .partner-card, .btv-kpi-card, .format-card").forEach(card => {
        card.addEventListener("pointermove", e => {
          const rect = card.getBoundingClientRect();
          card.style.setProperty("--mx", `${(e.clientX - rect.left).toFixed(1)}px`);
          card.style.setProperty("--my", `${(e.clientY - rect.top).toFixed(1)}px`);
        }, { passive: true });
      });
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initBtvMicroMotion);
  else initBtvMicroMotion();
})();
