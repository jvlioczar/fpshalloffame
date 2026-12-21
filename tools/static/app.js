// FPS Hall of Fame: theme, game tabs, table search and "show all".
(function () {
  var root = document.documentElement;
  var pt = (root.lang || '').indexOf('pt') === 0;

  // theme
  var tb = document.getElementById('theme');
  function syncTheme() {
    var light = root.dataset.theme === 'light';
    if (!tb) return;
    tb.setAttribute('aria-pressed', light ? 'true' : 'false');
    tb.setAttribute('aria-label', light ? (pt ? 'Ativar modo escuro' : 'Switch to dark mode') : (pt ? 'Ativar modo claro' : 'Switch to light mode'));
  }
  if (tb) {
    tb.addEventListener('click', function () {
      if (root.dataset.theme === 'light') { delete root.dataset.theme; try { localStorage.setItem('fhof-theme', 'dark'); } catch (e) {} }
      else { root.dataset.theme = 'light'; try { localStorage.setItem('fhof-theme', 'light'); } catch (e) {} }
      syncTheme();
    });
    syncTheme();
  }

  // tabs
  var tabs = Array.prototype.slice.call(document.querySelectorAll('.tabs [role="tab"]'));
  function select(id, push) {
    var found = false;
    tabs.forEach(function (t) {
      var on = t.id === 'tab-' + id;
      if (on) found = true;
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      t.tabIndex = on ? 0 : -1;
      var p = document.getElementById(t.getAttribute('aria-controls'));
      if (p) p.hidden = !on;
    });
    if (found && push) history.replaceState(null, '', '#' + id);
    return found;
  }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { select(t.id.slice(4), true); });
    t.addEventListener('keydown', function (e) {
      var d = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (!d) return;
      var n = tabs[(i + d + tabs.length) % tabs.length];
      n.focus(); select(n.id.slice(4), true);
    });
  });
  if (tabs.length) {
    var h = location.hash.slice(1);
    if (!(h && select(h, false))) select(tabs[0].id.slice(4), false);
  }

  // menu groups: open on click, close on outside click or Escape
  var groups = Array.prototype.slice.call(document.querySelectorAll('.ng-btn'));
  function closeAll(except) { groups.forEach(function (b) { if (b !== except) b.setAttribute('aria-expanded', 'false'); }); }
  groups.forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = b.getAttribute('aria-expanded') !== 'true';
      closeAll(b); b.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.ng')) closeAll(); });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var open = document.querySelector('.ng-btn[aria-expanded="true"]');
    closeAll(); if (open) open.focus();
  });

  // show all / less
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-more]');
    if (!b) return;
    var t = document.getElementById(b.dataset.more);
    var open = t.classList.toggle('open');
    b.textContent = open ? b.dataset.less : b.dataset.all;
  });

  // only the biggest championship
  function targetOf(inp) {
    var w = inp.closest('.only-wrap');
    var top = w && w.dataset.only === 'top' && document.getElementById(inp.dataset.filter + '-top');
    return top || document.getElementById(inp.dataset.filter);
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-only]');
    if (!b || b.classList.contains('only-wrap')) return;
    var w = b.closest('.only-wrap');
    if (!w) return;
    w.dataset.only = b.dataset.only;
    w.querySelectorAll('.only-switch button').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
    w.querySelectorAll('input[data-filter]').forEach(function (inp) { if (inp.value) inp.dispatchEvent(new Event('input')); });
  });

  // search
  document.querySelectorAll('input[data-filter]').forEach(function (inp) {
    inp.addEventListener('input', function () {
      var t = targetOf(inp);
      var q = inp.value.trim().toLowerCase();
      if (q) t.classList.add('open');
      t.querySelectorAll('tbody tr').forEach(function (tr) {
        var s = tr.dataset.s || tr.textContent.toLowerCase();
        tr.classList.toggle('hide', !!q && s.indexOf(q) < 0);
      });
      if (!q) {
        var btn = document.querySelector('[data-more="' + t.id + '"]');
        if (btn && btn.textContent === btn.dataset.all) t.classList.remove('open');
      }
    });
  });
})();
