/* צעד צעד — שמירת הנתונים במכשיר (localStorage), גיבוי ושחזור. */
(function (root) {
  'use strict';
  var TZ = root.TZ, L = TZ.logic;
  var KEY = 'tzaad-tzaad-v1';
  var S = { state: null, persistent: true, failed: false };
  var timer = null;

  /* משלים שדות חסרים בנתונים ישנים, כדי שגרסה חדשה של האפליקציה תטען אותם */
  function fill(target, defaults) {
    Object.keys(defaults).forEach(function (k) {
      if (target[k] === undefined || target[k] === null && defaults[k] !== null && typeof defaults[k] === 'object') {
        target[k] = L.clone(defaults[k]);
      } else if (defaults[k] && typeof defaults[k] === 'object' && !Array.isArray(defaults[k]) &&
                 typeof target[k] === 'object' && !Array.isArray(target[k])) {
        if (k !== 'days' && k !== 'badges' && k !== 'workouts' && k !== 'customEx' && k !== 'myMeals') fill(target[k], defaults[k]);
      }
    });
    return target;
  }

  function migrate(st) {
    var fresh = L.newState(L.today());
    if (!st || typeof st !== 'object' || !st.profiles) return fresh;
    fill(st, { v: 1, active: 'eli', device: 'both', welcomed: false, sound: true, fired: {} });
    ['eli', 'sigalit'].forEach(function (id) {
      if (!st.profiles[id]) st.profiles[id] = fresh.profiles[id];
      else fill(st.profiles[id], fresh.profiles[id]);
    });
    if (!st.profiles[st.active]) st.active = 'eli';
    return st;
  }
  S.migrate = migrate;

  S.load = function (fallback) {
    var raw = null;
    try { raw = root.localStorage.getItem(KEY); } catch (e) { S.persistent = false; }
    if (raw) { try { S.state = migrate(JSON.parse(raw)); } catch (e) { S.state = null; } }
    if (!S.state && fallback && fallback.profiles) S.state = migrate(fallback);
    if (!S.state) S.state = L.newState(L.today());
    return S.state;
  };

  S.flush = function () {
    if (timer) { clearTimeout(timer); timer = null; }
    try { root.localStorage.setItem(KEY, JSON.stringify(S.state)); S.failed = false; }
    catch (e) { S.failed = true; }
  };
  S.save = function () {
    if (timer) clearTimeout(timer);
    timer = setTimeout(S.flush, 150);
  };

  S.profile = function () { return S.state.profiles[S.state.active]; };
  S.partner = function () {
    if (S.state.device !== 'both') return null;
    return S.state.profiles[S.state.active === 'eli' ? 'sigalit' : 'eli'];
  };
  S.visibleProfiles = function () {
    return S.state.device === 'both' ? [S.state.profiles.eli, S.state.profiles.sigalit] : [S.state.profiles[S.state.device]];
  };
  S.day = function (date) {
    var p = S.profile();
    if (!p.days[date]) p.days[date] = {};
    return p.days[date];
  };

  S.exportText = function () {
    return JSON.stringify({ app: 'tzaad-tzaad', version: 1, exported: new Date().toISOString(), state: S.state });
  };
  S.importText = function (text) {
    var o = JSON.parse(text);
    var st = o && o.state ? o.state : o;
    if (!st || !st.profiles || !st.profiles.eli || !st.profiles.sigalit) throw new Error('bad backup');
    S.state = migrate(st);
    S.flush();
  };
  S.resetProfile = function (id) {
    var old = S.state.profiles[id];
    var p = L.newProfile(id, old.name, old.gender, old.color, L.today());
    S.state.profiles[id] = p;
    S.flush();
  };

  TZ.store = S;
})(typeof globalThis !== 'undefined' ? globalThis : this);
