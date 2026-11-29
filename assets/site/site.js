// Small progressive enhancements. Every page works without this file,
// including the enquiry form, which posts to the server and gets redirected either way.
(() => {
  const root = document.documentElement;

  // Theme toggle: system by default, remembered per browser when chosen.
  const toggle = document.querySelector('.theme-toggle');
  if (toggle) {
    toggle.addEventListener('click', () => {
      const dark = root.dataset.theme === 'dark';
      root.dataset.theme = dark ? 'light' : 'dark';
      try { localStorage.setItem('theme', root.dataset.theme); } catch (e) {}
    });
  }

  // Header hairline once the page scrolls.
  const header = document.querySelector('.site-header');
  const onScroll = () => header && header.classList.toggle('scrolled', scrollY > 8);
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  // Mobile menu.
  const menuBtn = document.querySelector('.menu-btn');
  const nav = document.querySelector('.nav');
  if (menuBtn && nav) {
    const close = () => { nav.classList.remove('open'); menuBtn.setAttribute('aria-expanded', 'false'); menuBtn.querySelector('path')?.setAttribute('d', 'M4 8h16M4 16h16'); };
    menuBtn.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', String(open));
      const icon = menuBtn.querySelector('path');
      if (icon) icon.setAttribute('d', open ? 'M6 6l12 12M18 6L6 18' : 'M4 8h16M4 16h16');
    });
    nav.addEventListener('click', (e) => { if (e.target.closest('a')) close(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && nav.classList.contains('open')) { close(); menuBtn.focus(); } });
  }

  // Stagger: siblings that reveal together arrive one after another (60 ms apart, capped).
  document.querySelectorAll('.reveal').forEach((el) => {
    const peers = [...el.parentElement.children].filter((c) => c.classList.contains('reveal'));
    const i = peers.indexOf(el);
    if (i > 0) el.style.setProperty('--stagger', `${Math.min(i, 6) * 60}ms`);
  });

  // Reveal on scroll.
  const items = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -6% 0px', threshold: 0.04 });
    items.forEach((el) => io.observe(el));
  } else {
    items.forEach((el) => el.classList.add('in'));
  }

  // Track-record numbers count up once when they scroll into view (format is kept: "1,370", "7 · 20", "9+").
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const counters = document.querySelectorAll('.proof-n');
  if (!calm && counters.length && 'IntersectionObserver' in window) {
    const run = (el) => {
      const text = el.textContent;
      const nums = [...text.matchAll(/\d[\d,]*/g)].map((m) => ({ s: m[0], v: +m[0].replace(/,/g, '') }));
      if (!nums.length) return;
      const t0 = performance.now(), dur = 1100;
      const fmt = (n, like) => (like.includes(',') ? n.toLocaleString('en-US') : String(n));
      const step = (t) => {
        const k = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - k, 3);
        let i = 0;
        el.textContent = text.replace(/\d[\d,]*/g, () => { const n = nums[i++]; return fmt(Math.round(n.v * e), n.s); });
        if (k < 1) requestAnimationFrame(step); else el.textContent = text;
      };
      requestAnimationFrame(step);
    };
    const co = new IntersectionObserver((entries) => {
      entries.forEach((en) => { if (en.isIntersecting) { run(en.target); co.unobserve(en.target); } });
    }, { threshold: 0.6 });
    counters.forEach((el) => { el.style.fontVariantNumeric = 'tabular-nums'; co.observe(el); });
  }

  // Category filters (writing).
  const chips = document.querySelectorAll('.chip[data-filter]');
  chips.forEach((chip) => chip.addEventListener('click', () => {
    const f = chip.dataset.filter;
    chips.forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
    document.querySelectorAll('[data-tags]').forEach((el) => {
      el.hidden = f !== 'all' && !el.dataset.tags.split('|').includes(f);
    });
  }));

  // Lightbox for case-study images.
  const dialog = document.querySelector('.lightbox');
  if (dialog && dialog.showModal) {
    const img = dialog.querySelector('img');
    const cap = dialog.querySelector('p');
    document.addEventListener('click', (e) => {
      const frame = e.target.closest('[data-zoom]');
      if (!frame) return;
      img.src = frame.dataset.zoom;
      img.alt = frame.querySelector('img')?.alt || '';
      cap.textContent = frame.closest('figure')?.querySelector('figcaption')?.textContent || '';
      dialog.showModal();
    });
    dialog.addEventListener('click', (e) => { if (e.target === dialog || e.target.closest('button')) dialog.close(); });
  }

  // Journal videos: load YouTube only when someone presses play (no third-party requests before that).
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[data-yt]');
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    const f = document.createElement('iframe');
    f.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(a.dataset.yt)}?autoplay=1&rel=0`;
    f.title = a.getAttribute('aria-label') || 'Video';
    f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture';
    f.allowFullscreen = true;
    a.replaceWith(f);
  });

  // ---------------------------------------------------------------- enquiry form
  const form = document.querySelector('form[data-enquiry]');
  if (!form) return;
  const box = document.querySelector('.form-errors');
  const params = new URLSearchParams(location.search);
  const LABELS = {
    name: 'Please enter your name.',
    email: 'Please enter a valid email address.',
    website: 'The website should be a full address starting with http:// or https://.',
    description: 'Please describe the project in at least 20 characters.',
    choice: 'One of the options was not recognised. Please choose again.',
    rate: 'Too many submissions from this connection. Please try again in a few minutes, or email me.',
    server: "The brief couldn't be sent just now. Please try again, or email me directly.",
  };

  // Pre-select the project type from ?type= (links from service pages and the discovery-call button).
  const type = params.get('type');
  const sel = form.querySelector('#project-type');
  if (type && sel) {
    const svc = [...form.querySelectorAll('input[name="services"]')].find((c) => c.value === type);
    if (svc) { svc.checked = true; const more = svc.closest('details'); if (more) more.open = true; }
    const opt = [...sel.options].find((o) => o.value === type);
    if (opt) sel.value = type;
  }
  document.querySelectorAll('[data-preselect]').forEach((a) => a.addEventListener('click', () => {
    const opt = sel && [...sel.options].find((o) => o.value === a.dataset.preselect);
    if (opt) sel.value = opt.value;
  }));

  const started = form.querySelector('input[name="started"]');
  if (started) started.value = String(Date.now());

  const clear = () => {
    form.querySelectorAll('[aria-invalid]').forEach((el) => el.removeAttribute('aria-invalid'));
    form.querySelectorAll('.field-error').forEach((el) => el.remove());
    box.hidden = true; box.innerHTML = '';
  };
  const show = (codes) => {
    clear();
    const list = [];
    codes.forEach((code) => {
      const msg = LABELS[code] || LABELS.server;
      list.push(msg);
      const input = form.querySelector(`[name="${code}"]`);
      if (input) {
        const more = input.closest('details');
        if (more) more.open = true;
        input.setAttribute('aria-invalid', 'true');
        const p = document.createElement('span');
        p.className = 'field-error'; p.id = `err-${code}`; p.textContent = msg;
        input.setAttribute('aria-describedby', p.id);
        input.insertAdjacentElement('afterend', p);
      }
    });
    box.innerHTML = '<strong>Please check the form.</strong><ul>' + [...new Set(list)].map((m) => `<li>${m}</li>`).join('') + '</ul>';
    box.hidden = false; box.focus();
  };

  // Errors handed back by the server when JavaScript was off (?e=email,name).
  if (params.get('e')) show(params.get('e').split(',').filter(Boolean));

  const check = () => {
    const errs = [];
    const v = (n) => (form.elements[n]?.value || '').trim();
    if (!v('name')) errs.push('name');
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v('email'))) errs.push('email');
    if (v('website') && !/^https?:\/\/\S+\.\S+/.test(v('website'))) errs.push('website');
    if (v('description').length < 20) errs.push('description');
    return errs;
  };

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const errs = check();
    if (errs.length) { show(errs); return; }
    const btn = form.querySelector('button[type="submit"]');
    btn.disabled = true;
    try {
      const res = await fetch(form.action, {
        method: 'POST',
        headers: { Accept: 'application/json', 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams(new FormData(form)).toString(),
      });
      const data = await res.json().catch(() => ({}));
      if (res.ok && data.ok) { location.assign('/thanks.html'); return; }
      show(data.errors && data.errors.length ? data.errors : ['server']);
    } catch (err) {
      show(['server']);
    } finally {
      btn.disabled = false;
    }
  });
})();
