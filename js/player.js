/* צעד צעד — נגן האימון (צעד אחרי צעד, עם טיימרים) וטיימרים חופשיים להליכה. */
(function (root) {
  'use strict';
  var TZ = root.TZ, D = TZ.data, L = TZ.logic, S = TZ.store, U = TZ.ui, T = TZ.timer;
  var html = U.html, icon = U.icon;
  var R = 118, C = Math.round(2 * Math.PI * R * 10) / 10, lastWhole = -1;

  function ring(t, label, cls) {
    var left = T.left(t), off = C * (1 - (t.dur ? left / t.dur : 0));
    return html`<div class="ring${cls ? ' ' + cls : ''}">
      <svg viewBox="0 0 260 260" aria-hidden="true">
        <circle class="ring-bg" cx="130" cy="130" r="${R}"/>
        <circle class="ring-fg" data-ring cx="130" cy="130" r="${R}" stroke-dasharray="${C}" stroke-dashoffset="${Math.round(off * 10) / 10}" transform="rotate(-90 130 130)"/>
      </svg>
      <div class="ring-in"><b class="digits" data-digits role="timer">${L.fmtClock(Math.ceil(left))}</b><span data-ring-label>${label}</span></div>
    </div>`;
  }
  function paint(t) {
    var left = T.left(t), d = U.$('#page [data-digits]'), r = U.$('#page [data-ring]');
    if (d) d.textContent = L.fmtClock(Math.ceil(left));
    if (r) r.setAttribute('stroke-dashoffset', Math.round(C * (1 - (t.dur ? left / t.dur : 0)) * 10) / 10);
  }
  function countdownBeeps(left) {
    var whole = Math.ceil(left);
    if (whole !== lastWhole) { if (whole >= 1 && whole <= 3) T.soundTick(); lastWhole = whole; }
  }

  /* ================= אימון כוח ================= */
  function newSession(p) {
    var key = L.nextKey(p), list = L.sessionList(p.plan, key);
    return {
      key: key, startedAt: Date.now(), endedAt: null, phase: 'warmup', i: 0, s: 0,
      timer: T.idle(D.WARMUP.sec), timed: null, final: false, feel: null,
      items: list.map(function (id) {
        var t = L.target(p, id), sets = [];
        for (var k = 0; k < t.sets; k++) sets.push({ w: t.w, r: t.reps, s: t.sec, done: false });
        return { ex: id, feel: null, note: t.note, track: t.track, repMin: t.repMin, repMax: t.repMax, maxW: t.maxW, sets: sets };
      })
    };
  }

  function rerender() { S.save(); U.renderPage(); }

  function afterSet(p) {
    var s = p.session, it = s.items[s.i];
    s.final = s.s >= it.sets.length - 1 && s.i >= s.items.length - 1;
    s.phase = 'rest'; s.timed = null;
    s.timer = s.final ? null : T.start(p.plan.restSec);
    lastWhole = -1;
  }
  function advance(p) {
    var s = p.session, it = s.items[s.i];
    s.timed = null; s.timer = null;
    if (s.phase === 'rest' && s.s < it.sets.length - 1) { s.s++; s.phase = 'set'; }
    else if (s.i < s.items.length - 1) { s.i++; s.s = 0; s.phase = 'set'; }
    else { s.phase = 'cooldown'; s.timer = T.idle(D.COOLDOWN.sec); }
    lastWhole = -1;
  }

  U.actions['workout-start'] = function () {
    var p = S.profile();
    if (p.session && Date.now() - p.session.startedAt > 12 * 3600 * 1000) p.session = null;
    if (!p.session) p.session = newSession(p);
    S.save(); T.keepAwake(true);
    U.openPage('player');
  };

  function setsLine(it, cur, phase) {
    return html`<ol class="setdots" aria-label="סטים">${it.sets.map(function (st, k) {
      return html`<li class="${st.done ? 'done' : ''}${k === cur && phase === 'set' ? ' now' : ''}">${st.done ? icon('check') : k + 1}</li>`;
    })}</ol>`;
  }

  U.pages.player = function () {
    var p = S.profile(), s = p.session;
    if (!s) return html`<div class="pl"><p class="empty">אין אימון פעיל.</p><button type="button" class="btn btn-main" data-act="close-page">חזרה</button></div>`;
    var total = 0, done = 0;
    s.items.forEach(function (it) { total += it.sets.length; done += it.sets.filter(function (x) { return x.done; }).length; });
    var it = s.items[s.i], ex = L.ex(p, it.ex) || { name: it.ex, cues: [] }, st = it.sets[s.s];
    var body, foot;

    if (s.phase === 'warmup' || s.phase === 'cooldown') {
      var def = s.phase === 'warmup' ? D.WARMUP : D.COOLDOWN, over = T.left(s.timer) <= 0, running = !T.paused(s.timer);
      body = html`<p class="eyebrow">${s.phase === 'warmup' ? 'לפני שמתחילים' : 'כמעט סיימנו'}</p>
        <h1 class="pl-name">${def.title}</h1>
        ${ring(s.timer, over ? 'הזמן נגמר' : running ? 'רץ' : 'מוכן')}
        <ul class="ticks">${def.lines.map(function (l) { return html`<li>${l}</li>`; })}</ul>`;
      foot = html`${over ? '' : html`<button type="button" class="btn btn-ghost btn-xl" data-act="pl-timer-toggle">${icon(running ? 'pause' : 'play')}<span>${running ? 'השהיה' : 'להפעיל טיימר'}</span></button>`}
        <button type="button" class="btn btn-main btn-xl" data-act="${s.phase === 'warmup' ? 'pl-warm-done' : 'pl-finish'}">${s.phase === 'warmup' ? 'סיימתי חימום, מתחילים' : 'סיום האימון'}</button>`;
    } else if (s.phase === 'set') {
      var timed = it.track === 't' || it.track === 'wt', hasW = it.track === 'wr' || it.track === 'wt';
      var reps = it.repMin === it.repMax ? it.repMax : it.repMin + '–' + it.repMax;
      body = html`<p class="eyebrow">תרגיל ${s.i + 1} מתוך ${s.items.length} · ${ex.group || ''}</p>
        <h1 class="pl-name">${ex.name}</h1>
        ${setsLine(it, s.s, 'set')}
        <p class="pl-setno">סט ${s.s + 1} מתוך ${it.sets.length}</p>
        ${s.timed ? ring(s.timed, 'מחזיקים', 'ring-go') : html`<div class="pl-target"><b>${timed ? st.s : reps}</b><span>${timed ? 'שניות' : 'חזרות' + (ex.side ? ' לכל צד' : '')}</span></div>`}
        ${hasW && !s.timed ? html`<div class="field field-center"><span>${it.track === 'wt' || /זוג/.test(ex.equip || '') ? 'משקל בכל יד' : 'משקל'}</span>
          ${U.stepper({ id: 'pl-w', value: st.w, step: ex.step || 1, min: 0, max: it.maxW || 200, unit: 'ק״ג', label: 'משקל', change: 'pl-w', big: true })}</div>` : ''}
        ${it.note && s.s === 0 && !s.timed ? html`<p class="notice">${icon('info')}<span>${it.note}</span></p>` : ''}
        ${s.timed ? '' : html`<details class="more"${s.s === 0 ? U.raw(' open') : ''}><summary>איך עושים את התרגיל</summary>${U.exHowTo(p, it.ex)}</details>`}`;
      foot = timed ?
        (s.timed ? html`<button type="button" class="btn btn-main btn-xl" data-act="pl-timed-stop">${icon('check')}<span>סיימתי</span></button>` :
          html`<button type="button" class="btn btn-main btn-xl" data-act="pl-timed-start">${icon('play')}<span>להתחיל ${st.s} שניות</span></button>
            <button type="button" class="btn btn-ghost" data-act="pl-set-done">סיימתי בלי טיימר</button>`) :
        html`<button type="button" class="btn btn-main btn-xl" data-act="pl-set-done">${icon('check')}<span>סיימתי את הסט</span></button>`;
      foot = html`${foot}<div class="pl-links">
        ${s.i > 0 || s.s > 0 ? html`<button type="button" class="link" data-act="pl-back">חזרה לסט הקודם</button>` : html`<span></span>`}
        <button type="button" class="link" data-act="pl-skip-ex">לדלג על התרגיל</button></div>`;
    } else if (s.phase === 'rest') {
      var lastSet = s.s >= it.sets.length - 1, next = lastSet ? s.items[s.i + 1] : it;
      var nextEx = next ? (L.ex(p, next.ex) || { name: next.ex }) : null;
      var isReps = it.track === 'wr' || it.track === 'r';
      body = html`<p class="eyebrow">${s.final ? 'התרגיל האחרון הושלם' : 'מנוחה'}</p>
        ${s.final ? html`<h1 class="pl-name">כל התרגילים מאחוריך</h1>` : ring(s.timer, 'נושמים')}
        ${st.done && isReps ? html`<div class="field field-center"><span>כמה חזרות יצאו בסט?</span>
          ${U.stepper({ id: 'pl-r', value: st.r, step: 1, min: 0, max: 50, unit: 'חזרות', label: 'חזרות', change: 'pl-r', big: true })}</div>` : ''}
        ${lastSet ? html`<div class="field field-center"><span>איך היה התרגיל?</span>
          <div class="chips chips-feel">${[['easy', 'קל'], ['right', 'בדיוק'], ['hard', 'קשה']].map(function (f) {
            return html`<button type="button" class="chip${it.feel === f[0] ? ' on' : ''}" data-act="pl-feel" data-v="${f[0]}" aria-pressed="${it.feel === f[0] ? 'true' : 'false'}">${f[1]}</button>`;
          })}</div></div>` : ''}
        ${nextEx ? html`<p class="pl-next">הבא: <b>${lastSet ? nextEx.name : 'סט ' + (s.s + 2) + ' מתוך ' + it.sets.length}</b></p>` : ''}`;
      foot = s.final ? html`<button type="button" class="btn btn-main btn-xl" data-act="pl-rest-skip">לשחרור ולמתיחות</button>` :
        html`<div class="row row-2"><button type="button" class="btn btn-ghost btn-xl" data-act="pl-rest-add">${icon('plus')}<span>30 שניות</span></button>
          <button type="button" class="btn btn-main btn-xl" data-act="pl-rest-skip">${icon('skip')}<span>ממשיכים</span></button></div>`;
    } else {
      var dur = Math.round(((s.endedAt || Date.now()) - s.startedAt) / 60000), vol = 0;
      s.items.forEach(function (x) { if (x.track === 'wr') x.sets.forEach(function (q) { if (q.done) vol += (q.w || 0) * (q.r || 0); }); });
      var n = p.workouts.length + 1;
      body = html`<div class="pl-finish">
        <p class="eyebrow">אימון מספר ${n}</p>
        <h1 class="pl-win">עשית את זה, ${p.name}!</h1>
        <div class="hero-foot hero-foot-plain">
          <div class="hero-num"><b>${dur}</b><span>דקות</span></div>
          <div class="hero-num"><b>${done}</b><span>סטים</span></div>
          ${vol ? html`<div class="hero-num"><b>${Math.round(vol)}</b><span>ק״ג הורמו</span></div>` : ''}
        </div>
        <p class="lead">${n === 1 ? 'האימון הראשון הוא הקשה ביותר, והוא כבר מאחוריך.' : 'עוד אימון נכנס ליומן. השרירים נבנים עכשיו, במנוחה.'} בשעה הקרובה: ארוחה עם חלבון וכוס מים.</p>
        <div class="field field-center"><span>איך היה האימון בסך הכול?</span>
          <div class="chips chips-feel">${[['easy', 'קל'], ['right', 'בדיוק'], ['hard', 'קשה']].map(function (f) {
            return html`<button type="button" class="chip${s.feel === f[0] ? ' on' : ''}" data-act="pl-feel-all" data-v="${f[0]}" aria-pressed="${s.feel === f[0] ? 'true' : 'false'}">${f[1]}</button>`;
          })}</div></div>
      </div>`;
      foot = html`<button type="button" class="btn btn-main btn-xl" data-act="pl-save">${icon('check')}<span>לשמור את האימון</span></button>`;
    }

    return html`<div class="pl pl-${s.phase}">
      <header class="pl-head">
        <button type="button" class="icon-btn" data-act="pl-exit" aria-label="יציאה מהאימון">${icon('close')}</button>
        <div class="pl-title"><b>אימון כוח ${s.key}</b>${U.meter(done, total)}</div>
        <button type="button" class="icon-btn" data-act="sound-toggle" aria-label="${S.state.sound ? 'להשתיק צלילים' : 'להפעיל צלילים'}">${icon(S.state.sound ? 'sound' : 'mute')}</button>
      </header>
      <div class="pl-body">${body}</div>
      <footer class="pl-foot">${foot}</footer>
    </div>`;
  };

  U.actions['sound-toggle'] = function () { S.state.sound = !S.state.sound; S.save(); if (S.state.sound) T.soundTick(); U.renderPage(true); };

  U.actions['pl-timer-toggle'] = function () {
    var s = S.profile().session;
    if (!s || !s.timer) return;
    if (T.paused(s.timer)) T.resume(s.timer); else T.pause(s.timer);
    lastWhole = -1; rerender();
  };
  U.actions['pl-warm-done'] = function () {
    var s = S.profile().session;
    s.phase = 'set'; s.i = 0; s.s = 0; s.timer = null; s.timed = null;
    rerender();
  };
  U.changes['pl-w'] = function (d, el) {
    var s = S.profile().session, v = parseFloat(el.value);
    if (!s || isNaN(v)) return;
    var it = s.items[s.i];
    for (var k = s.s; k < it.sets.length; k++) it.sets[k].w = Math.max(0, v);
    S.save();
  };
  U.changes['pl-r'] = function (d, el) {
    var s = S.profile().session, v = parseInt(el.value, 10);
    if (!s || isNaN(v)) return;
    s.items[s.i].sets[s.s].r = Math.max(0, v);
    S.save();
  };
  U.actions['pl-set-done'] = function () {
    var p = S.profile(), s = p.session;
    s.items[s.i].sets[s.s].done = true;
    afterSet(p); rerender();
  };
  U.actions['pl-timed-start'] = function () {
    var s = S.profile().session;
    s.timed = T.start(s.items[s.i].sets[s.s].s);
    lastWhole = -1; T.soundGo(); rerender();
  };
  U.actions['pl-timed-stop'] = function () {
    var p = S.profile(), s = p.session, st = s.items[s.i].sets[s.s];
    if (s.timed) st.s = Math.max(1, Math.round(s.timed.dur - T.left(s.timed)));
    st.done = true;
    afterSet(p); rerender();
  };
  U.actions['pl-rest-add'] = function () {
    var s = S.profile().session;
    if (s.timer) { T.add(s.timer, 30); S.save(); paint(s.timer); }
  };
  U.actions['pl-rest-skip'] = function () { var p = S.profile(); advance(p); rerender(); };
  U.actions['pl-feel'] = function (d) {
    var s = S.profile().session, it = s.items[s.i];
    it.feel = it.feel === d.v ? null : d.v;
    S.save(); U.renderPage(true);
  };
  U.actions['pl-feel-all'] = function (d) {
    var s = S.profile().session;
    s.feel = s.feel === d.v ? null : d.v;
    S.save(); U.renderPage(true);
  };
  U.actions['pl-skip-ex'] = function () {
    var p = S.profile(), s = p.session;
    s.timed = null; s.timer = null;
    if (s.i < s.items.length - 1) { s.i++; s.s = 0; s.phase = 'set'; }
    else { s.phase = 'cooldown'; s.timer = T.idle(D.COOLDOWN.sec); }
    rerender();
  };
  U.actions['pl-back'] = function () {
    var s = S.profile().session;
    s.timed = null; s.timer = null;
    if (s.s > 0) s.s--;
    else if (s.i > 0) { s.i--; s.s = s.items[s.i].sets.length - 1; }
    s.items[s.i].sets[s.s].done = false; s.phase = 'set';
    rerender();
  };
  U.actions['pl-finish'] = function () {
    var s = S.profile().session;
    s.phase = 'done'; s.timer = null; s.timed = null; s.endedAt = Date.now();
    U.sheet = null; U.renderSheet();
    T.soundDone(); rerender();
  };
  U.actions['pl-exit'] = function () {
    var s = S.profile().session;
    if (!s) { U.closePage(); return; }
    U.openSheet('plexit', { title: 'יציאה מהאימון' });
  };
  U.sheets.plexit = function () {
    var s = S.profile().session, any = s && s.items.some(function (it) { return it.sets.some(function (x) { return x.done; }); });
    return U.sheetFrame('לעצור את האימון?', html`<p class="lead">${any ? 'מה שכבר עשית נחשב. אפשר לשמור אותו, או לחזור ולהמשיך אחר כך.' : 'עוד לא נרשם אף סט.'}</p>`,
      html`<button type="button" class="btn btn-main" data-act="close-sheet">להמשיך באימון</button>
        <button type="button" class="btn btn-ghost" data-act="pl-later">לצאת ולהמשיך אחר כך</button>
        ${any ? html`<button type="button" class="btn btn-ghost" data-act="pl-finish">לסיים ולשמור מה שעשיתי</button>` : ''}
        <button type="button" class="btn btn-danger" data-act="pl-discard">לבטל את האימון</button>`);
  };
  U.actions['pl-later'] = function () { U.sheet = null; U.renderSheet(); T.keepAwake(false); U.closePage(); };
  U.actions['pl-discard'] = function () {
    S.profile().session = null; S.save();
    U.sheet = null; U.renderSheet(); T.keepAwake(false); U.closePage();
  };
  U.actions['pl-save'] = function () {
    var p = S.profile(), s = p.session;
    p.workouts.push({
      id: 'w' + Date.now().toString(36), date: L.today(), key: s.key,
      durSec: Math.round(((s.endedAt || Date.now()) - s.startedAt) / 1000), feel: s.feel,
      items: s.items.map(function (it) {
        return { ex: it.ex, feel: it.feel, sets: it.sets.map(function (x) { return { w: x.w, r: x.r, s: x.s, done: !!x.done }; }) };
      })
    });
    p.session = null;
    T.keepAwake(false);
    U.page = null; U.renderPage();
    U.toast('האימון נשמר. ' + U.cheer(), 'good');
    U.commit({ delay: 2800 });
    U.go('today');
  };

  function tickPlayer() {
    var p = S.profile(), s = p.session;
    if (!s) return;
    var t = s.phase === 'set' ? s.timed : s.timer;
    if (!t || T.paused(t)) return;
    var left = T.left(t);
    paint(t); countdownBeeps(left);
    if (left > 0) return;
    if (s.phase === 'rest') { T.soundGo(); advance(p); rerender(); }
    else if (s.phase === 'set') { s.items[s.i].sets[s.s].done = true; T.soundDone(); afterSet(p); rerender(); }
    else { t.left = 0; T.soundDone(); rerender(); }
  }

  /* ================= טיימרים חופשיים והליכה ================= */
  var PRESETS = [30, 60, 90, 120, 180, 300, 600];

  function buildIntervals(pg) {
    var seq = [];
    for (var i = 0; i < pg.rounds; i++) {
      seq.push({ label: 'קצב רגיל', sec: pg.slow * 60, fast: false });
      seq.push({ label: 'קצב מהיר', sec: pg.fast * 60, fast: true });
    }
    return seq;
  }
  function elapsedSec(pg) {
    var sum = 0;
    for (var i = 0; i < pg.idx; i++) sum += pg.seq[i].sec;
    if (pg.done) return pg.seq.reduce(function (a, b) { return a + b.sec; }, 0);
    return sum + Math.max(0, pg.seq[pg.idx].sec - T.left(pg.timer));
  }
  function openTimers(mode) {
    var pg = { mode: mode, idx: 0, done: false, started: false, slow: 3, fast: 1, rounds: 5 };
    if (mode === 'walk') pg.seq = [{ label: 'הליכה', sec: L.dayPlan(S.profile(), L.today()).cardioMin * 60 }];
    else if (mode === 'interval') pg.seq = buildIntervals(pg);
    else pg.seq = [{ label: 'ספירה לאחור', sec: 60 }];
    pg.timer = T.idle(pg.seq[0].sec);
    T.keepAwake(true);
    U.openPage('timers', pg);
  }
  U.actions['timers-open'] = function (d) { openTimers(d.mode || 'count'); };
  U.actions['walk-timer'] = function () { openTimers('walk'); };

  U.pages.timers = function (pg) {
    var cur = pg.seq[pg.idx], running = !T.paused(pg.timer), mins = Math.max(1, Math.round(elapsedSec(pg) / 60));
    var title = pg.mode === 'walk' ? 'הליכה' : pg.mode === 'interval' ? 'הליכת אינטרוולים' : 'ספירה לאחור';
    var label = pg.done ? 'סיימנו' : pg.mode === 'interval' ? cur.label : running ? 'רץ' : pg.started ? 'בהשהיה' : 'מוכן';
    return html`<div class="pl pl-timers${cur.fast && !pg.done ? ' is-fast' : ''}">
      <header class="pl-head">
        <button type="button" class="icon-btn" data-act="timers-close" aria-label="סגירה">${icon('close')}</button>
        <div class="pl-title"><b>${title}</b></div>
        <button type="button" class="icon-btn" data-act="sound-toggle" aria-label="${S.state.sound ? 'להשתיק צלילים' : 'להפעיל צלילים'}">${icon(S.state.sound ? 'sound' : 'mute')}</button>
      </header>
      <div class="pl-body">
        ${pg.mode === 'interval' ? html`<p class="eyebrow">${pg.done ? 'כל הסבבים הושלמו' : 'סבב ' + (Math.floor(pg.idx / 2) + 1) + ' מתוך ' + pg.rounds}</p>` :
          pg.mode === 'walk' ? html`<p class="eyebrow">קצב שאפשר לדבר בו בלי להתנשף</p>` : html`<p class="eyebrow">בוחרים זמן ולוחצים על הפעלה</p>`}
        ${ring(pg.timer, label, cur.fast && !pg.done ? 'ring-go' : '')}
        ${pg.mode === 'count' && !pg.started ? html`<div class="chips chips-center">${PRESETS.map(function (sec) {
          return html`<button type="button" class="chip${cur.sec === sec ? ' on' : ''}" data-act="timers-preset" data-sec="${sec}">${L.fmtClock(sec)}</button>`;
        })}</div>` : ''}
        ${pg.mode === 'interval' && !pg.started ? html`<div class="grid3">
          <div class="field field-center"><span>רגיל (דקות)</span>${U.stepper({ id: 'iv-slow', value: pg.slow, step: 1, min: 1, max: 20, label: 'דקות בקצב רגיל', change: 'iv' })}</div>
          <div class="field field-center"><span>מהיר (דקות)</span>${U.stepper({ id: 'iv-fast', value: pg.fast, step: 1, min: 1, max: 10, label: 'דקות בקצב מהיר', change: 'iv' })}</div>
          <div class="field field-center"><span>סבבים</span>${U.stepper({ id: 'iv-rounds', value: pg.rounds, step: 1, min: 1, max: 15, label: 'סבבים', change: 'iv' })}</div>
        </div><p class="muted center">בקצב המהיר הנשימה מואצת, אבל עדיין אפשר לומר משפט שלם.</p>` : ''}
        ${pg.done && pg.mode !== 'count' ? html`<p class="lead center">${mins} דקות של תנועה. ${U.cheer()}</p>` : ''}
      </div>
      <footer class="pl-foot">
        ${pg.done ? '' : html`<button type="button" class="btn btn-main btn-xl" data-act="timers-toggle">${icon(running ? 'pause' : 'play')}<span>${running ? 'השהיה' : pg.started ? 'להמשיך' : 'הפעלה'}</span></button>`}
        ${pg.mode !== 'count' && (pg.started || pg.done) ? html`<button type="button" class="btn ${pg.done ? 'btn-main' : 'btn-ghost'} btn-xl" data-act="timers-log">${icon('check')}<span>${pg.done ? 'לרשום הליכה של ' + mins + ' דקות' : 'סיימתי, לרשום ' + mins + ' דקות'}</span></button>` : ''}
        ${pg.started || pg.done ? html`<button type="button" class="btn btn-ghost" data-act="timers-reset">איפוס</button>` : ''}
      </footer>
    </div>`;
  };

  U.actions['timers-close'] = function () { T.keepAwake(false); U.closePage(); };
  U.actions['timers-preset'] = function (d) {
    var pg = U.page;
    pg.seq = [{ label: 'ספירה לאחור', sec: +d.sec }]; pg.idx = 0; pg.timer = T.idle(+d.sec);
    U.renderPage(true);
  };
  U.changes.iv = function () {
    var pg = U.page;
    pg.slow = U.numVal('iv-slow') || pg.slow; pg.fast = U.numVal('iv-fast') || pg.fast; pg.rounds = U.numVal('iv-rounds') || pg.rounds;
    pg.seq = buildIntervals(pg); pg.idx = 0; pg.timer = T.idle(pg.seq[0].sec);
    paint(pg.timer);
  };
  U.actions['timers-toggle'] = function () {
    var pg = U.page;
    if (T.paused(pg.timer)) { T.resume(pg.timer); if (!pg.started) T.soundGo(); pg.started = true; }
    else T.pause(pg.timer);
    lastWhole = -1; U.renderPage(true);
  };
  U.actions['timers-reset'] = function () {
    var pg = U.page;
    pg.idx = 0; pg.done = false; pg.started = false; pg.timer = T.idle(pg.seq[0].sec);
    U.renderPage(true);
  };
  U.actions['timers-log'] = function () {
    var pg = U.page, mins = Math.max(1, Math.round(elapsedSec(pg) / 60)), day = S.day(L.today());
    day.walk = { min: (day.walk ? day.walk.min : 0) + mins, kind: day.walk ? day.walk.kind : 'treadmill' };
    T.keepAwake(false);
    U.page = null; U.renderPage();
    U.toast(L.cnt(mins, 'דקת הליכה אחת נרשמה', 'דקות הליכה נרשמו') + '. ' + U.cheer(), 'good');
    U.commit({ delay: 2800 });
  };

  function tickTimers() {
    var pg = U.page;
    if (!pg.timer || T.paused(pg.timer) || pg.done) return;
    var left = T.left(pg.timer);
    paint(pg.timer); countdownBeeps(left);
    if (left > 0) return;
    if (pg.idx < pg.seq.length - 1) {
      pg.idx++; pg.timer = T.start(pg.seq[pg.idx].sec); lastWhole = -1;
      T.soundGo(); U.renderPage(true);
    } else {
      pg.done = true; pg.timer.left = 0;
      T.soundDone(); U.renderPage(true);
    }
  }

  U.tick = function () {
    if (!U.page) return;
    if (U.page.name === 'player') tickPlayer();
    else if (U.page.name === 'timers') tickTimers();
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
