// Full text search (swift-docc-render has none), the filter and the appearance switch of the technologies page.
(function () {
  var KEY = 'developer.setting.preferredColorScheme'; // the key swift-docc-render uses
  function scheme() { try { return JSON.parse(localStorage.getItem(KEY)) || 'auto'; } catch (e) { return localStorage.getItem(KEY) || 'auto'; } }
  function apply() {
    var s = scheme(), root = document.documentElement;
    if (s === 'auto') root.removeAttribute('data-scheme'); else root.setAttribute('data-scheme', s);
    document.querySelectorAll('[data-scheme]').forEach(function (b) {
      if (b.tagName === 'BUTTON') b.setAttribute('aria-pressed', String(b.dataset.scheme === s));
    });
  }
  if (document.body.classList.contains('pear-page')) {
    apply();
    document.querySelectorAll('button[data-scheme]').forEach(function (b) {
      b.addEventListener('click', function () { localStorage.setItem(KEY, JSON.stringify(b.dataset.scheme)); apply(); });
    });
  }

  // the word "Documentation" of swift-docc-render leads to the technologies page
  document.addEventListener('click', function (e) {
    var title = e.target.closest && e.target.closest('div.nav-title');
    if (title) { e.preventDefault(); e.stopPropagation(); location.href = '/documentation/'; }
  }, true);

  // the sidebar of /documentation/: filter (shortcut "/") and show or hide
  var filter = document.getElementById('filter'), toggle = document.getElementById('toggle');
  if (filter) filter.addEventListener('input', function () {
    var q = filter.value.trim().toLowerCase(), any = false;
    document.querySelectorAll('.side li').forEach(function (li) {
      li.hidden = li.textContent.toLowerCase().indexOf(q) < 0; any = any || !li.hidden;
    });
    document.getElementById('none').hidden = any;
  });
  if (toggle) toggle.addEventListener('click', function () {
    document.body.classList.toggle(window.innerWidth > 900 ? 'closed' : 'opened');
  });

  var box = document.createElement('div'), index = null, hits = [], on = 0;
  box.className = 'pear-search'; box.hidden = true;
  box.innerHTML = '<div class="pear-panel" role="dialog" aria-label="Search"><input type="search" placeholder="Search the documentation" autocomplete="off"><ul class="pear-results"></ul></div>';
  document.body.appendChild(box);
  var input = box.querySelector('input'), list = box.querySelector('ul');
  function esc(s) { return s.replace(/[&<>"]/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; }); }
  function mark(s, words) {
    var out = esc(s);
    if (words.length) out = out.replace(new RegExp('(' + words.map(function (w) { return esc(w).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'gi'), '<mark>$1</mark>');
    return out;
  }
  function search() {
    var words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    on = 0;
    hits = !index || !words.length ? [] : index.map(function (d) {
      var title = (d.t + ' ' + d.a).toLowerCase(), text = d.x.toLowerCase(), score = 0;
      for (var i = 0; i < words.length; i++) {
        var n = text.split(words[i]).length - 1, t = title.indexOf(words[i]) >= 0;
        if (!n && !t) return null;
        score += (t ? 100 : 0) + Math.min(n, 20);
      }
      return { d: d, s: score };
    }).filter(Boolean).sort(function (a, b) { return b.s - a.s; }).slice(0, 30);
    list.innerHTML = hits.map(function (h, i) {
      var at = Math.max(0, h.d.x.toLowerCase().indexOf(words[0]) - 60);
      return '<li><a href="' + h.d.u + '"' + (i ? '' : ' class="on"') + '><strong>' + mark(h.d.t, words) + '</strong><small>' + esc(h.d.a) + '</small><small>' + (at ? '…' : '') + mark(h.d.x.slice(at, at + 160), words) + '</small></a></li>';
    }).join('') || (words.length && index ? '<li><a>No results</a></li>' : '');
  }
  function open() {
    box.hidden = false; input.focus(); input.select();
    if (!index) fetch('/pearos/search.json').then(function (r) { return r.json(); }).then(function (j) { index = j; search(); });
  }
  // the search button is in the top bar, which swift-docc-render keeps in a shadow tree
  document.addEventListener('click', function (e) {
    if (e.composedPath().some(function (n) { return n.hasAttribute && n.hasAttribute('data-pear-search'); })) open();
  });
  input.addEventListener('input', search);
  box.addEventListener('click', function (e) { if (e.target === box) box.hidden = true; });
  document.addEventListener('keydown', function (e) {
    var typing = /INPUT|TEXTAREA/.test(document.activeElement.tagName);
    if (e.key === '/' && !typing && filter) { e.preventDefault(); filter.focus(); return; }
    // on the pages of swift-docc-render "/" is its own sidebar filter
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') { e.preventDefault(); e.stopPropagation(); open(); return; }
    if (box.hidden) return;
    var links = list.querySelectorAll('a[href]');
    if (e.key === 'Escape') box.hidden = true;
    else if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && links.length) {
      e.preventDefault(); links[on].classList.remove('on');
      on = (on + (e.key === 'ArrowDown' ? 1 : links.length - 1)) % links.length;
      links[on].classList.add('on'); links[on].scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter' && links[on]) links[on].click();
  }, true);
})();
