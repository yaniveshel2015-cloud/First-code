/* צעד צעד — תשתית הממשק: תבניות HTML בטוחות, אייקונים, ניווט, חלוניות והודעות. */
(function (root) {
  'use strict';
  var TZ = root.TZ, D = TZ.data, L = TZ.logic, S = TZ.store;
  var U = {
    tab: 'today', page: null, sheet: null,
    views: {}, pages: {}, sheets: {}, actions: {}, changes: {},
    foodDate: null, metric: null, weekOffset: 0
  };

  /* ---------- HTML בטוח: כל ערך שמוכנס לתבנית עובר escape, אלא אם נעטף ב-raw ---------- */
  function Raw(s) { this.s = s; }
  U.raw = function (s) { return new Raw(String(s)); };
  U.esc = function (s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  function val(v) {
    if (v == null || v === false || v === true) return '';
    if (v instanceof Raw) return v.s;
    if (Array.isArray(v)) return v.map(val).join('');
    return U.esc(v);
  }
  U.html = function (strings) {
    var out = '';
    for (var i = 0; i < strings.length; i++) {
      out += strings[i];
      if (i + 1 < arguments.length) out += val(arguments[i + 1]);
    }
    return new Raw(out);
  };
  var html = U.html;

  /* ---------- אייקונים (קו, 24px) ---------- */
  var ICONS = {
    today: '<rect x="3.5" y="5" width="17" height="15.5" rx="3"/><path d="M3.5 10h17M8 3v4M16 3v4M9 15l2 2 4-4"/>',
    dumbbell: '<path d="M6.5 7v10M3.5 9.5v5M17.5 7v10M20.5 9.5v5M6.5 12h11"/>',
    food: '<path d="M7 3v8M4.5 3v4.5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 3c-2 1.5-3 4-3 8h3M17 3v18"/>',
    chart: '<path d="M4 20V4M4 20h16M7.5 15l3.5-4 3 3 5-6.5"/>',
    week: '<rect x="5" y="4" width="14" height="17" rx="2.5"/><path d="M9 9h6M9 13h6M9 17h3"/>',
    sliders: '<path d="M4 7h9M19 7h1M4 17h1M11 17h9"/><circle cx="16" cy="7" r="2.5"/><circle cx="8" cy="17" r="2.5"/>',
    work: '<rect x="3.5" y="7.5" width="17" height="12" rx="2.5"/><path d="M9 7.5V5h6v2.5M3.5 13h17"/>',
    home: '<path d="M4 11l8-7 8 7M6.5 9.500V20h11V9.500M10 20v-5h4v5"/>',
    check: '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    minus: '<path d="M5 12h14"/>',
    play: '<path d="M8 5l11 7-11 7z" fill="currentColor"/>',
    pause: '<path d="M8.5 5v14M15.5 5v14"/>',
    skip: '<path d="M18 5l-9 7 9 7zM6 5v14"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    fwd: '<path d="M14 6l-6 6 6 6"/>',
    back: '<path d="M10 6l6 6-6 6"/>',
    drop: '<path d="M12 3.5c3.4 4 5.8 7 5.8 10.200a5.8 5.8 0 0 1-11.600 0C6.2 10.500 8.600 7.500 12 3.500z"/>',
    moon: '<path d="M20 14.500A8 8 0 0 1 9.500 4a8 8 0 1 0 10.500 10.500z"/>',
    walk: '<circle cx="13" cy="4.5" r="1.800"/><path d="M12.500 8.500l-3 3 .5 3.500-2 5M12.500 8.500l1.500 4.500 3 2.500V20M12.500 8.500l3.500 2 2.500.500M9.500 11.500L7 13"/>',
    timer: '<circle cx="12" cy="13.5" r="7.500"/><path d="M12 13.500v-4M9.500 2.500h5M12 2.500V6"/>',
    flame: '<path d="M12 3c1 3.500 5 5.500 5 10a5 5 0 0 1-10 0c0-2 1-3.200 2-4.200.300 1.600 1 2.400 1.800 2.700C10.300 9 10.500 5.500 12 3z"/>',
    edit: '<path d="M4 20l1-4L16 5l3 3L8 19l-4 1zM14 7l3 3"/>',
    trash: '<path d="M5 7h14M10 7V4.500h4V7M7 7l1 13h8l1-13M10 11v5M14 11v5"/>',
    swap: '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
    star: '<path d="M12 3.500l2.600 5.400 5.900.800-4.300 4.100 1 5.800L12 16.900l-5.200 2.700 1-5.800-4.300-4.100 5.900-.800z"/>',
    pulse: '<path d="M3 12h4l2-5 4 10 2-5h6"/>',
    video: '<circle cx="12" cy="12" r="9"/><path d="M10 8.500l5.500 3.500-5.500 3.500z"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.500v.500"/>',
    up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
    down: '<path d="M12 5v14M6 13l6 6 6-6"/>',
    sound: '<path d="M4 10v4h3l5 4V6L7 10H4zM16 9a4 4 0 0 1 0 6M18.500 6.500a8 8 0 0 1 0 11"/>',
    mute: '<path d="M4 10v4h3l5 4V6L7 10H4zM16 9.500l5 5M21 9.500l-5 5"/>',
    download: '<path d="M12 4v11M7 11l5 5 5-5M5 20h14"/>',
    upload: '<path d="M12 16V5M7 9l5-5 5 5M5 20h14"/>',
    copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
    heart: '<path d="M12 20s-7-4.400-7-10a4 4 0 0 1 7-2.600A4 4 0 0 1 19 10c0 5.600-7 10-7 10z"/>',
    target: '<circle cx="12" cy="12" r="8.500"/><circle cx="12" cy="12" r="4.500"/><circle cx="12" cy="12" r="1" fill="currentColor"/>',
    bell: '<path d="M6 16.500V11a6 6 0 0 1 12 0v5.500l1.500 2h-15zM10 21a2 2 0 0 0 4 0"/>',
    people: '<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.500"/><path d="M3 19c.500-3.500 3-5 6-5s5.500 1.500 6 5M15.500 14c2.500 0 4.500 1.200 5 4"/>'
  };
  U.icon = function (name, cls) {
    return new Raw('<svg class="ic' + (cls ? ' ' + cls : '') + '" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + (ICONS[name] || '') + '</svg>');
  };

  /* ---------- עזרי DOM ---------- */
  U.$ = function (sel, el) { return (el || document).querySelector(sel); };
  U.$$ = function (sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); };
  U.numVal = function (id) {
    var el = document.getElementById(id);
    if (!el || el.value === '') return null;
    var n = parseFloat(String(el.value).replace(',', '.'));
    return isNaN(n) ? null : n;
  };
  U.strVal = function (id) { var el = document.getElementById(id); return el ? el.value.trim() : ''; };

  /* ---------- רכיבים משותפים ---------- */
  /* שדה מספר עם כפתורי פלוס ומינוס גדולים */
  U.stepper = function (o) {
    return html`<div class="stepper${o.big ? ' stepper-big' : ''}">
      <button type="button" class="step-btn" data-act="step" data-target="${o.id}" data-delta="${-o.step}" aria-label="להפחית ${o.label || ''}">${U.icon('minus')}</button>
      <label class="step-field"><input id="${o.id}" type="number" inputmode="decimal" step="${o.step}" min="${o.min != null ? o.min : 0}" max="${o.max != null ? o.max : 999}"
        value="${o.value != null ? o.value : ''}" placeholder="${o.placeholder || ''}" aria-label="${o.label || ''}"${o.change ? U.raw(' data-change="' + o.change + '"') : ''}${o.data ? U.raw(' ' + o.data) : ''}><span class="step-unit">${o.unit || ''}</span></label>
      <button type="button" class="step-btn" data-act="step" data-target="${o.id}" data-delta="${o.step}" aria-label="להוסיף ${o.label || ''}">${U.icon('plus')}</button>
    </div>`;
  };

  U.chips = function (opts, selected, act, extra) {
    var sel = Array.isArray(selected) ? selected : [selected];
    return html`<div class="chips">${opts.map(function (o) {
      var on = sel.indexOf(o[0]) !== -1;
      return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="${act}" data-v="${o[0]}" aria-pressed="${on ? 'true' : 'false'}"${extra ? U.raw(' ' + extra) : ''}>${o[1]}</button>`;
    })}</div>`;
  };

  U.meter = function (done, total) {
    var pct = total ? Math.min(100, Math.round(done / total * 100)) : 0;
    return html`<div class="meter" role="img" aria-label="${done} מתוך ${total}"><span style="width:${pct}%"></span></div>`;
  };

  /* ---------- רינדור ---------- */
  U.profileClass = function () {
    var p = S.profile(), el = document.documentElement;
    D.COLORS.forEach(function (c) { el.classList.remove('c-' + c.id); });
    el.classList.add('c-' + p.color);
  };

  U.renderTop = function () {
    var cur = S.state.active, list = S.visibleProfiles();
    U.$('#who').innerHTML = (list.length > 1 ? list.map(function (p) {
      return html`<button type="button" class="who-btn${p.id === cur ? ' on' : ''}" role="tab" aria-selected="${p.id === cur ? 'true' : 'false'}" data-act="profile" data-id="${p.id}">${p.name}</button>`;
    }) : [html`<span class="who-solo">${list[0].name}</span>`]).map(val).join('');
    U.$$('#tabs .tab').forEach(function (b) {
      var on = b.dataset.tab === U.tab;
      b.classList.toggle('on', on);
      if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
  };

  U.renderMain = function () {
    var view = U.views[U.tab] || U.views.today;
    U.$('#view').innerHTML = view().s;
    U.$('#view').dataset.tab = U.tab;
  };

  U.renderPage = function (keepScroll) {
    var el = U.$('#page'), top = keepScroll ? el.scrollTop : 0;
    if (!U.page) { el.hidden = true; el.innerHTML = ''; document.body.classList.remove('has-page'); if (TZ.remind) TZ.remind.render(); return; }
    el.hidden = false; document.body.classList.add('has-page');
    el.innerHTML = U.pages[U.page.name](U.page).s;
    el.scrollTop = top;
    if (TZ.remind) TZ.remind.render();
  };

  U.renderSheet = function (keepScroll) {
    var el = U.$('#sheet'), body = U.$('.sheet-body', el), top = keepScroll && body ? body.scrollTop : 0;
    if (!U.sheet) { el.hidden = true; el.innerHTML = ''; return; }
    var inner = U.sheets[U.sheet.name](U.sheet);
    el.hidden = false;
    el.innerHTML = html`<div class="sheet-back" data-act="close-sheet"></div>
      <div class="sheet-box" role="dialog" aria-modal="true" aria-label="${U.sheet.title || ''}" tabindex="-1">${inner}</div>`.s;
    body = U.$('.sheet-body', el);
    if (body) body.scrollTop = top;
    if (!keepScroll) { var box = U.$('.sheet-box', el); if (box) box.focus(); }
  };

  U.refresh = function () {
    var y = root.scrollY;
    U.profileClass(); U.renderTop(); U.renderMain();
    U.renderPage(true); U.renderSheet(true);
    root.scrollTo(0, y);
  };

  U.go = function (tab, opts) {
    if (!U.views[tab]) tab = 'today';
    var changed = tab !== U.tab;
    U.tab = tab;
    if (!(opts && opts.silent)) { try { if (location.hash !== '#' + tab) history.replaceState(null, '', '#' + tab); } catch (e) { /* בסביבה סגורה */ } }
    U.renderTop(); U.renderMain();
    if (changed) root.scrollTo(0, 0);
  };

  U.openSheet = function (name, params) {
    U.sheet = Object.assign({ name: name }, params || {});
    U.renderSheet();
  };
  U.closeSheet = function () { U.sheet = null; U.renderSheet(); };
  U.openPage = function (name, params) {
    U.page = Object.assign({ name: name }, params || {});
    U.sheet = null; U.renderSheet();
    U.renderPage();
  };
  U.closePage = function () { U.page = null; U.renderPage(); U.refresh(); };

  /* תבנית אחידה לחלונית */
  U.sheetFrame = function (title, body, foot) {
    return html`<header class="sheet-head"><h2>${title}</h2>
      <button type="button" class="icon-btn" data-act="close-sheet" aria-label="סגירה">${U.icon('close')}</button></header>
      <div class="sheet-body">${body}</div>${foot ? html`<footer class="sheet-foot">${foot}</footer>` : ''}`;
  };

  /* חלונית אישור (במקום confirm של הדפדפן, שלא עובד בכל סביבה) */
  U.confirm = function (o) { U.openSheet('confirm', o); };
  U.sheets.confirm = function (o) {
    return U.sheetFrame(o.title, html`<p class="lead">${o.text}</p>`,
      html`<button type="button" class="btn ${o.danger ? 'btn-danger' : 'btn-main'}" data-act="${o.act}"${o.data ? U.raw(' ' + o.data) : ''}>${o.yes || 'אישור'}</button>
        <button type="button" class="btn btn-ghost" data-act="close-sheet">${o.no || 'ביטול'}</button>`);
  };

  var toastTimer = null;
  U.toast = function (text, kind) {
    var el = U.$('#toast');
    el.textContent = text;
    el.className = 'toast show' + (kind ? ' toast-' + kind : '');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.className = 'toast'; }, 2600);
  };

  /* ---------- קבצים: הורדה ושיתוף ---------- */
  /* בתצוגה המקדימה של Claude הדף לא מוריד קבצים בעצמו, אלא דרך יכולת ההורדות של הסביבה (אם ניתנה) */
  U.dl = null;
  try {
    if (root.claude && root.claude.use) {
      root.claude.use('downloads').then(function (dl) { U.dl = dl || null; if (dl && S.state) U.refresh(); }, function () { /* לא זמין */ });
    }
  } catch (e) { /* לא זמין */ }
  U.canSave = function () { return !root.claude || !!U.dl; };
  /* מחזיר הבטחה: saved, declined, failed או none */
  U.saveFile = function (name, text, mime) {
    if (root.claude) {
      if (!U.dl) return Promise.resolve('none');
      try {
        return U.dl.save({ filename: name, data: text }).then(function () { return 'saved'; },
          function (e) { return e && e.code === 'declined' ? 'declined' : 'failed'; });
      } catch (e) { return Promise.resolve('failed'); }
    }
    try {
      var url = URL.createObjectURL(new Blob([text], { type: mime })), a = document.createElement('a');
      a.href = url; a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
      return Promise.resolve('saved');
    } catch (e) { return Promise.resolve('failed'); }
  };
  function shareable(name, text, mime) {
    if (root.claude || !navigator.canShare || !root.File) return null;
    var f = new File([text], name, { type: mime });
    return navigator.canShare({ files: [f] }) ? f : null;
  }
  U.canShareFile = function (name, mime) { try { return !!shareable(name, 'x', mime); } catch (e) { return false; } };
  U.shareFile = function (name, text, mime, title) {
    try {
      var f = shareable(name, text, mime);
      if (!f) return Promise.resolve('none');
      return navigator.share({ files: [f], title: title }).then(function () { return 'shared'; },
        function (e) { return e && e.name === 'AbortError' ? 'declined' : 'failed'; });
    } catch (e) { return Promise.resolve('failed'); }
  };

  U.cheer = function () { return D.CHEERS[Math.floor(Math.random() * D.CHEERS.length)]; };

  /* שומר, בודק הישגים חדשים, ומרענן */
  U.commit = function (opts) {
    var p = S.profile(), fresh = L.awardBadges(p, L.today());
    S.save();
    if (!(opts && opts.quiet)) U.refresh();
    if (fresh.length) {
      var b = D.BADGES.filter(function (x) { return x.id === fresh[0]; })[0];
      if (b) setTimeout(function () { U.toast('הישג חדש: ' + b.name, 'gold'); }, opts && opts.delay || 300);
    }
    return fresh;
  };

  /* ---------- אירועים ---------- */
  document.addEventListener('click', function (ev) {
    var el = ev.target.closest('[data-act]');
    if (!el) return;
    var fn = U.actions[el.dataset.act];
    if (!fn) return;
    if (el.tagName === 'A' && el.getAttribute('href')) { fn(el.dataset, el, ev); return; }
    ev.preventDefault();
    TZ.timer.unlock();
    fn(el.dataset, el, ev);
  });
  document.addEventListener('change', function (ev) {
    var el = ev.target.closest('[data-change]');
    if (!el) return;
    var fn = U.changes[el.dataset.change];
    if (fn) fn(el.dataset, el, ev);
  });
  document.addEventListener('submit', function (ev) { ev.preventDefault(); });
  document.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Escape') return;
    if (U.sheet) U.closeSheet();
    else if (U.page && U.page.name !== 'player' && U.page.name !== 'welcome') U.closePage();
  });

  U.actions['close-sheet'] = function () { U.closeSheet(); };
  U.actions['close-page'] = function () { U.closePage(); };
  U.actions.tab = function (d) { U.go(d.tab); };
  U.actions.profile = function (d) {
    if (S.state.active === d.id) return;
    S.state.active = d.id; S.save();
    U.foodDate = null; U.weekOffset = 0;
    U.refresh(); root.scrollTo(0, 0);
  };
  U.actions.step = function (d) {
    var el = document.getElementById(d.target);
    if (!el) return;
    var step = parseFloat(d.delta), cur = parseFloat(el.value);
    if (isNaN(cur)) cur = parseFloat(el.placeholder) || parseFloat(el.min) || 0;
    else cur += step;
    var min = parseFloat(el.min), max = parseFloat(el.max);
    if (!isNaN(min)) cur = Math.max(min, cur);
    if (!isNaN(max)) cur = Math.min(max, cur);
    el.value = Math.round(cur * 100) / 100;
    el.dispatchEvent(new Event('change', { bubbles: true }));
  };

  TZ.ui = U;
})(typeof globalThis !== 'undefined' ? globalThis : this);
