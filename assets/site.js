(function () {
  var root = document.documentElement;
  root.classList.add('js');
  var LANGS = ['ru', 'uk', 'pl', 'en', 'de', 'fr', 'es', 'it'];

  function save(l) { try { localStorage.setItem('tachox.lang', l); } catch (e) {} }

  // Remember the language the visitor picked.
  document.querySelectorAll('a[data-lang]').forEach(function (a) {
    a.addEventListener('click', function () { save(a.getAttribute('data-lang')); });
  });

  // Close open menus on outside click or Escape.
  function closeDrops(except) {
    document.querySelectorAll('details.drop[open]').forEach(function (d) { if (d !== except) d.removeAttribute('open'); });
  }
  document.addEventListener('click', function (e) {
    var d = e.target.closest && e.target.closest('details.drop');
    closeDrops(d);
    if (d && e.target.closest('.drop-panel a')) d.removeAttribute('open');
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeDrops(null); });

  // Privacy and support: one page, all languages, chosen by ?l=
  var sections = document.querySelectorAll('section.lang');
  if (sections.length) {
    var q = new URLSearchParams(location.search).get('l');
    var stored = null; try { stored = localStorage.getItem('tachox.lang'); } catch (e) {}
    var nav = (navigator.language || 'en').slice(0, 2).toLowerCase();
    var l = LANGS.indexOf(q) >= 0 ? q : LANGS.indexOf(stored) >= 0 ? stored : LANGS.indexOf(nav) >= 0 ? nav : 'en';
    sections.forEach(function (s) { s.classList.toggle('on', s.getAttribute('data-l') === l); });
    root.lang = l;
    var t = document.querySelector('section.lang.on [data-title]');
    if (t) document.title = t.getAttribute('data-title');
    // Header, footer and language links follow the chosen language.
    document.querySelectorAll('[data-i18n-href]').forEach(function (a) {
      a.setAttribute('href', a.getAttribute('data-i18n-href').replace('{l}', l));
    });
    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      var v = el.getAttribute('data-' + l); if (v != null) el.textContent = v;
    });
    document.querySelectorAll('a[data-lang]').forEach(function (a) {
      a.setAttribute('aria-current', a.getAttribute('data-lang') === l ? 'true' : 'false');
    });
    var cur = document.querySelector('[data-current-lang]');
    if (cur) cur.textContent = l === 'uk' ? 'UA' : l.toUpperCase();
  }

  // Tabs (guide: VDO / Stoneridge)
  document.querySelectorAll('.tabs').forEach(function (box) {
    var buttons = box.querySelectorAll('[role="tab"]');
    var panels = box.querySelectorAll('[role="tabpanel"]');
    function pick(i) {
      buttons.forEach(function (b, j) { b.setAttribute('aria-selected', i === j ? 'true' : 'false'); b.tabIndex = i === j ? 0 : -1; });
      panels.forEach(function (p, j) { p.hidden = i !== j; });
    }
    buttons.forEach(function (b, i) {
      b.addEventListener('click', function () { pick(i); });
      b.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
          var n = (i + (e.key === 'ArrowRight' ? 1 : buttons.length - 1)) % buttons.length;
          pick(n); buttons[n].focus();
        }
      });
    });
    pick(0);
  });

  // Guide contents: close the list after a jump on phones.
  document.querySelectorAll('.gtoc a').forEach(function (a) {
    a.addEventListener('click', function () {
      if (window.matchMedia('(max-width: 979px)').matches) a.closest('details').removeAttribute('open');
    });
  });

  // Gentle reveal on scroll.
  if ('IntersectionObserver' in window && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
    }, { rootMargin: '0px 0px -8% 0px' });
    document.querySelectorAll('[data-reveal]').forEach(function (el) { el.classList.add('reveal'); io.observe(el); });
  }
})();
