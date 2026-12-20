(function () {
  async function initMarquees() {
    const containers = document.querySelectorAll('[data-allies-marquee]');
    if (!containers.length) return;
    let items = [];
    try {
      const res = await fetch('./assets/data/aliados.json', { signal: AbortSignal.timeout(9000) });
      if (!res.ok) return;
      const data = await res.json();
      items = (data.aliados || []).filter(a => a && (a.marquee === true || (a.marquee === undefined && a.activo === true)) && a.logo && a.enlace);
    } catch (_) {
      return;
    }
    if (!items.length) {
      containers.forEach(sec => { sec.hidden = true; });
      return;
    }

    // Ensure enough items per half-track so wide viewports never show a gap
    let base = items.slice();
    while (base.length < 8) base = base.concat(items);

    const buildList = (dup) => {
      const ul = document.createElement('ul');
      ul.className = dup ? 'mq-list mq-dup' : 'mq-list';
      if (dup) ul.setAttribute('aria-hidden', 'true');
      else ul.setAttribute('aria-label', 'Marcas y aliados activos');

      base.forEach(a => {
        const li = document.createElement('li');
        li.className = 'mq-item';
        const link = document.createElement('a');
        link.className = 'mq-link';
        link.href = a.enlace;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        if (dup) {
          link.tabIndex = -1;
        } else {
          link.setAttribute('aria-label', `${a.nombre}${a.rubro ? ' — ' + a.rubro : ''} (abre en nueva pestaña)`);
        }

        const img = document.createElement('img');
        img.className = 'mq-logo';
        img.src = a.logo;
        const dh = 44;
        const dw = (a.logoWidth && a.logoHeight) ? Math.round(a.logoWidth * dh / a.logoHeight) : 120;
        img.width = dw;
        img.height = dh;
        img.loading = 'lazy';
        img.decoding = 'async';
        img.alt = dup ? '' : `Logo oficial de ${a.nombre}`;
        link.appendChild(img);

        if (!dup) {
          const sr = document.createElement('span');
          sr.className = 'mq-sr';
          sr.textContent = a.nombre;
          link.appendChild(sr);
        }
        li.appendChild(link);
        ul.appendChild(li);
      });
      return ul;
    };

    containers.forEach(sec => {
      const track = sec.querySelector('.marquee-track');
      if (!track) return;
      track.replaceChildren(buildList(false), buildList(true));
      sec.hidden = false;
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMarquees);
  } else {
    initMarquees();
  }
})();
