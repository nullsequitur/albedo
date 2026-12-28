(function (global) {
  'use strict';

  function injectWordmarks() {
    document.querySelectorAll('[data-albedo-wordmark]').forEach(function (el) {
      el.innerHTML =
        '<span class="wm">' +
          '<img class="wm-img wm-dark" src="./wordmark-dark.svg" alt="" decoding="async" />' +
          '<img class="wm-img wm-light" src="./wordmark-light.svg" alt="" decoding="async" />' +
        '</span>';
    });
  }

  function loadManifest() {
    return fetch('./dist/manifest.json', { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('Failed to load manifest: ' + r.status);
        return r.json();
      });
  }

  function albedoFlavorToCompareTheme(fl) {
    var n = fl.neutrals;
    var a = fl.accents;
    return {
      group: 'Albedo',
      name: 'Albedo · ' + fl.label,
      mode: fl.mode,
      repo: 'https://github.com/nullsequitur/albedo',
      repoLabel: 'nullsequitur/albedo',
      bg0: n.bg0,
      bg1: n.bg1,
      base: n.base,
      surface0: n.surface0,
      border: n.surface2,
      ln: n.overlay1,
      lnActive: a.indigo,
      comment: n.overlay2,
      subtext: n.subtext0,
      text: n.text,
      keyword: a.amethyst,
      decorator: a.violet,
      fn: a.gold,
      prop: a.sapphire,
      op: n.subtext0,
      type: a.teal,
      string: a.sage,
      number: a.amber,
      escape: a.copper,
      builtin: a.rose,
      error: a.crimson,
      param: a.maroon,
      cursor: a.rose,
      accent: a.amethyst,
      ansi: fl.ansi || null
    };
  }

  function srgbToLin(v) {
    var c = v / 255;
    return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  }

  function relLum(hx) {
    var h = (hx || '').replace('#', '');
    if (h.length !== 6) return 0;
    var r = srgbToLin(parseInt(h.slice(0, 2), 16));
    var g = srgbToLin(parseInt(h.slice(2, 4), 16));
    var b = srgbToLin(parseInt(h.slice(4, 6), 16));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }

  function wcagRatio(fg, bg) {
    var l1 = relLum(fg);
    var l2 = relLum(bg);
    return ((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)).toFixed(1);
  }

  function initThemeDropdown(opts) {
    var dd = document.getElementById('dd');
    var btn = document.getElementById('dd-btn');
    var dot = document.getElementById('dd-dot');
    var menu = document.getElementById('dd-menu');
    if (!dd || !btn || !dot || !menu) return { render: function () {} };

    function setOpen(open) {
      dd.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
    }

    function render() {
      var flavors = opts.getFlavors();
      if (!flavors || !flavors.length) return;
      var activeIdx = opts.getActiveIdx();
      var active = flavors[activeIdx] || flavors[0];

      btn.setAttribute('aria-label', 'Theme: ' + active.label);
      dot.style.background = active.swatch.base;
      dot.style.boxShadow = 'inset 0 0 0 2.5px ' + active.swatch.accent;

      menu.innerHTML = flavors.map(function (fl, i) {
        var isActive = i === activeIdx;
        return '<button type="button" role="menuitemradio" aria-checked="' + isActive + '" class="theme-opt ' + (isActive ? 'active' : '') + '" data-flavor-idx="' + i + '">' +
          '<span style="display:flex; align-items:center; gap:0.5rem;">' +
            '<span class="dot dot-sm" style="background:' + fl.swatch.base + '; box-shadow:inset 0 0 0 2px ' + fl.swatch.accent + ';"></span>' +
            '<span>' + fl.label + '</span>' +
          '</span>' +
          '<span class="theme-opt-mode">' + fl.mode + (isActive ? '<span aria-hidden="true"> ✓</span>' : '') + '</span>' +
        '</button>';
      }).join('');
    }

    menu.addEventListener('click', function (e) {
      var opt = e.target.closest('[data-flavor-idx]');
      if (!opt) return;
      var fromKeyboard = e.detail === 0;
      setOpen(false);
      opts.onSelect(Number(opt.getAttribute('data-flavor-idx')));
      if (fromKeyboard) btn.focus();
    });

    dd.addEventListener('mouseenter', function () {
      if (window.matchMedia('(hover: hover)').matches) btn.setAttribute('aria-expanded', 'true');
    });
    dd.addEventListener('mouseleave', function () {
      if (window.matchMedia('(hover: hover)').matches && !dd.classList.contains('open')) {
        btn.setAttribute('aria-expanded', 'false');
      }
    });
    dd.addEventListener('focusout', function (e) {
      if (!dd.contains(e.relatedTarget)) {
        setOpen(false);
      }
    });

    btn.addEventListener('click', function (e) {
      var flavors = opts.getFlavors();
      if (!flavors || !flavors.length) return;
      var fromPointer = e.detail > 0;
      if (fromPointer && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
        opts.onSelect((opts.getActiveIdx() + 1) % flavors.length);
      } else {
        e.stopPropagation();
        var nextOpen = !dd.classList.contains('open');
        setOpen(nextOpen);
        if (nextOpen && !fromPointer) {
          var items = Array.from(menu.querySelectorAll('[role="menuitemradio"]'));
          var activeItem = items[opts.getActiveIdx()] || items[0];
          if (activeItem) activeItem.focus();
        }
      }
    });

    dd.addEventListener('keydown', function (e) {
      var items = Array.from(menu.querySelectorAll('[role="menuitemradio"]'));
      if (!items.length) return;
      var cur = items.indexOf(document.activeElement);
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        setOpen(true);
        items[(cur + 1) % items.length].focus();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        setOpen(true);
        items[cur < 0 ? items.length - 1 : (cur - 1 + items.length) % items.length].focus();
      } else if (e.key === 'Home') {
        e.preventDefault();
        setOpen(true);
        items[0].focus();
      } else if (e.key === 'End') {
        e.preventDefault();
        setOpen(true);
        items[items.length - 1].focus();
      } else if (e.key === 'Escape') {
        e.preventDefault();
        setOpen(false);
        btn.focus();
      }
    });

    document.addEventListener('click', function (e) {
      if (!dd.contains(e.target)) setOpen(false);
    });

    return { render: render, setOpen: setOpen };
  }

  global.AlbedoShared = {
    injectWordmarks: injectWordmarks,
    loadManifest: loadManifest,
    albedoFlavorToCompareTheme: albedoFlavorToCompareTheme,
    wcagRatio: wcagRatio,
    initThemeDropdown: initThemeDropdown
  };
})(window);
