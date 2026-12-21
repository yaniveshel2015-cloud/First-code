/* צעד צעד — הפעלה: טעינת הנתונים, ניווט, שעון הטיימרים ועבודה לא מקוונת. */
(function (root) {
  'use strict';
  var TZ = root.TZ, L = TZ.logic, S = TZ.store, U = TZ.ui, T = TZ.timer;
  var TABS = [
    ['today', 'היום', 'today'], ['workout', 'אימונים', 'dumbbell'], ['food', 'תזונה', 'food'],
    ['metrics', 'מדדים', 'chart'], ['week', 'סיכום', 'week']
  ];
  var lastDay = null;

  function start(saved) {
    S.load(saved && saved.state);
    lastDay = L.today();

    U.$('#tabs').innerHTML = '<div class="tabs-in">' + TABS.map(function (t) {
      return U.html`<button type="button" class="tab" data-act="tab" data-tab="${t[0]}">${U.icon(t[2])}<span>${t[1]}</span></button>`.s;
    }).join('') + '</div>';
    U.$('#settings-btn').innerHTML = U.icon('sliders').s;

    var h = (root.location.hash || '').slice(1);
    if (U.views[h]) U.tab = h;
    U.refresh();
    if (!S.state.welcomed) U.openPage('welcome', { who: 'both' });

    root.addEventListener('hashchange', function () {
      var t = (root.location.hash || '').slice(1);
      if (U.views[t] && t !== U.tab) U.go(t, { silent: true });
    });
    root.setInterval(function () { if (U.tick) U.tick(); }, 200);

    /* יום חדש: מרעננים את המסך כדי שהמשימות יתאפסו */
    function dayCheck() {
      if (L.today() !== lastDay) { lastDay = L.today(); U.foodDate = null; U.weekOffset = 0; U.refresh(); }
    }
    root.setInterval(dayCheck, 60000);
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) { S.flush(); return; }
      dayCheck();
      if (U.page && (U.page.name === 'player' || U.page.name === 'timers')) T.keepAwake(true);
    });
    root.addEventListener('pagehide', S.flush);
    TZ.remind.start();

    /* עבודה גם בלי אינטרנט, כשהאפליקציה מותקנת במסך הבית */
    try {
      if ('serviceWorker' in navigator && /^https?:$/.test(location.protocol)) {
        navigator.serviceWorker.register('sw.js').catch(function () { /* לא זמין בסביבה הזאת */ });
      }
    } catch (e) { /* לא זמין */ }
  }

  var hot = root.claude && root.claude.hot;
  try { if (hot && hot.snapshot) hot.snapshot(function () { return { state: S.state }; }); } catch (e) { /* לא זמין */ }
  if (hot && hot.ready) hot.ready(start); else start((hot && hot.data) || {});
})(typeof globalThis !== 'undefined' ? globalThis : this);
