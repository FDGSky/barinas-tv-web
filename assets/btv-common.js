/* Barinas TV — Shared Interactive Behavior (Header Clock, Accessible Drawer, Legal Modals, Ad Form) */
(function () {
  // Configura aquí el correo oficial de Barinas TV para recibir notificaciones automáticas
  // de consultas publicitarias sin servidor (vía FormSubmit.co).
  window.BTV_NOTIFY_EMAIL = window.BTV_NOTIFY_EMAIL || "";
  window.BTV_WHATSAPP = window.BTV_WHATSAPP || "";

  // Live VET Clock (Venezuela — 24h format matching 19:15 VET capsule + smartphone status bar)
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
    const onScroll = () => hdr.classList.toggle("scrolled", window.scrollY > 24);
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

  // Shared Legal Modal (identical on index.html, historia.html, anunciate.html)
  const LEGAL = {
    privacidad: {
      title: "Política de Privacidad",
      body: [
        "Barinas TV (Tu Televisora Regional, Canal 09) utiliza los datos enviados en el formulario comercial exclusivamente para responder cotizaciones publicitarias y coordinar pautas.",
        "Este portal estático no comercializa datos personales con terceros."
      ]
    },
    terminos: {
      title: "Términos de Uso",
      body: [
        "El acceso a la señal regional y a los episodios publicados de Barinas TV es público y gratuito.",
        "Las marcas, programas y logotipos pertenecen a Barinas TV y a sus respectivos titulares."
      ]
    },
    cookies: {
      title: "Política de Cookies",
      body: [
        "Este sitio web NO instala cookies propias de rastreo, analítica ni publicidad al navegar.",
        "Los reproductores externos (YouTube en modo youtube-nocookie.com y el reproductor/muro oficial de TikTok) solo se cargan bajo demanda cuando pulsas reproducir o cambias al muro oficial; en ese momento dichas plataformas aplican sus propias políticas."
      ]
    },
    eliminacion: {
      title: "Eliminación de Datos",
      body: [
        "Para solicitar la eliminación de una consulta comercial enviada, escribe al correo oficial o por mensaje directo a @barinastvoficial en Instagram indicando el nombre de tu empresa y teléfono."
      ]
    },
    derechos: {
      title: "Derechos y Créditos del Contenido",
      body: [
        "Las emisiones, programas y logotipos de Barinas TV pertenecen a la televisora y sus productores asociados. Los logotipos de comercios aliados pertenecen a sus respectivos propietarios."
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

  // Shared Commercial Form (works identically on index.html AND anunciate.html)
  function escapeHtml(str) {
    return str.replace(/[&<>"']/g, m => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[m]));
  }

  const adForm = document.getElementById("btv-ad-form");
  if (adForm) {
    const submitBtn = adForm.querySelector('button[type="submit"]');
    const modeHint = document.getElementById("ad-mode-hint");
    if (window.BTV_NOTIFY_EMAIL) {
      if (submitBtn) submitBtn.textContent = "Enviar consulta al correo oficial →";
      if (modeHint) modeHint.textContent = "Tu consulta llegará directamente como notificación al correo oficial de ventas de Barinas TV.";
    } else if (window.BTV_WHATSAPP) {
      if (submitBtn) submitBtn.textContent = "Enviar consulta por WhatsApp →";
      if (modeHint) modeHint.textContent = "Abre WhatsApp con tu solicitud lista para el equipo de pauta comercial.";
    } else {
      if (submitBtn) submitBtn.textContent = "Preparar consulta para @barinastvoficial →";
      if (modeHint) modeHint.textContent = "Genera y copia tu solicitud estructurada lista para enviar al Instagram oficial @barinastvoficial.";
    }

    adForm.addEventListener("submit", async e => {
      e.preventDefault();
      const st = document.getElementById("btv-ad-status");
      const nameEl = document.getElementById("ad-name");
      const phoneEl = document.getElementById("ad-phone");
      const formatEl = document.getElementById("ad-format");
      const msgEl = document.getElementById("ad-msg");
      const consentEl = document.getElementById("ad-consent");

      [nameEl, phoneEl, msgEl, consentEl].forEach(el => el && el.removeAttribute("aria-invalid"));

      const name = nameEl.value.trim();
      const phone = phoneEl.value.trim();
      const format = formatEl.value;
      const msg = msgEl.value.trim();

      if (!name) {
        nameEl.setAttribute("aria-invalid", "true");
        st.className = "form-status err";
        st.textContent = "Indica el nombre de tu empresa o marca.";
        nameEl.focus();
        return;
      }
      if (!phone) {
        phoneEl.setAttribute("aria-invalid", "true");
        st.className = "form-status err";
        st.textContent = "Indica un teléfono o WhatsApp de contacto.";
        phoneEl.focus();
        return;
      }
      if (!msg) {
        msgEl.setAttribute("aria-invalid", "true");
        st.className = "form-status err";
        st.textContent = "Describe brevemente el objetivo de tu campaña o pauta.";
        msgEl.focus();
        return;
      }
      if (!consentEl.checked) {
        consentEl.setAttribute("aria-invalid", "true");
        st.className = "form-status err";
        st.textContent = "Marca la casilla de aceptación de la Política de Privacidad para continuar.";
        consentEl.focus();
        return;
      }

      const summary = `Hola Barinas TV, solicito información de pauta comercial:\n• Empresa/Marca: ${name}\n• Teléfono/WhatsApp: ${phone}\n• Formato de interés: ${format}\n• Objetivo: ${msg}`;

      if (window.BTV_NOTIFY_EMAIL) {
        if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = "Enviando consulta..."; }
        st.className = "form-status ok";
        st.textContent = "Enviando notificación al correo oficial de Barinas TV...";
        try {
          const res = await fetch(`https://formsubmit.co/ajax/${encodeURIComponent(window.BTV_NOTIFY_EMAIL)}`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "Accept": "application/json" },
            body: JSON.stringify({
              _subject: `Nueva consulta publicitaria Barinas TV — ${name}`,
              _template: "table",
              _captcha: "false",
              Empresa: name,
              Telefono_WhatsApp: phone,
              Formato: format,
              Objetivo: msg
            })
          });
          if (!res.ok) throw new Error("HTTP " + res.status);
          st.className = "form-status ok";
          st.innerHTML = `<strong>¡Consulta enviada al correo oficial!</strong> Recibimos tu solicitud de pauta para <em>${escapeHtml(name)}</em> y te responderemos pronto.`;
          adForm.reset();
        } catch (_) {
          st.className = "form-status ok";
          st.innerHTML = `<strong>No se pudo conectar en este momento. Aquí tienes tu mensaje listo para enviar:</strong><div class="ad-summary-pre">${escapeHtml(summary)}</div>`;
        } finally {
          if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "Enviar consulta al correo oficial →"; }
        }
        return;
      }

      if (window.BTV_WHATSAPP) {
        window.open(`https://wa.me/${window.BTV_WHATSAPP}?text=${encodeURIComponent(summary)}`, "_blank", "noopener,noreferrer");
        st.className = "form-status ok";
        st.textContent = "Abriendo WhatsApp con tu consulta comercial lista para enviar.";
        return;
      }

      if (navigator.clipboard) navigator.clipboard.writeText(summary).catch(() => {});
      st.className = "form-status ok";
      st.innerHTML = `
        <strong>Resumen listo y copiado al portapapeles:</strong>
        <div class="ad-summary-pre">${escapeHtml(summary)}</div>
          <div class="ad-summary-actions">
            <button type="button" id="copy-ad-again" class="btn btn-glass" style="min-height:38px;padding:0 14px;font-size:13px">Copiar de nuevo</button>
            <a href="https://www.instagram.com/barinastvoficial/" target="_blank" rel="noopener noreferrer" class="btn btn-red" style="min-height:38px;padding:0 14px;font-size:13px">Abrir @barinastvoficial ↗</a>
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

  // Expose trap helper for index video modal
  window.btvTrapTab = trapTabKey;
})();
