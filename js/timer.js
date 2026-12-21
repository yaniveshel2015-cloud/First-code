/* צעד צעד — טיימרים, צלילים, רטט והשארת המסך דולק. */
(function (root) {
  'use strict';
  var TZ = root.TZ;
  var T = { ctx: null, lock: null };

  /* טיימר הוא אובייקט פשוט שנשמר יחד עם האימון, ולכן ממשיך לרוץ גם אם הדף נטען מחדש */
  T.start = function (sec) { return { dur: sec, endAt: Date.now() + sec * 1000, left: null }; };
  T.idle = function (sec) { return { dur: sec, endAt: null, left: sec }; };
  T.left = function (t) { return t.left != null ? t.left : Math.max(0, (t.endAt - Date.now()) / 1000); };
  T.paused = function (t) { return t.left != null; };
  T.pause = function (t) { if (t.left == null) t.left = T.left(t); };
  T.resume = function (t) { if (t.left != null) { t.endAt = Date.now() + t.left * 1000; t.left = null; } };
  T.add = function (t, sec) {
    if (t.left != null) t.left = Math.max(0, t.left + sec); else t.endAt += sec * 1000;
    t.dur = Math.max(1, t.dur + sec);
  };

  /* הדפדפן מרשה להשמיע צליל רק אחרי לחיצה של המשתמש, ולכן קוראים ל-unlock מתוך לחיצה */
  T.unlock = function () {
    try {
      if (!T.ctx) {
        var AC = root.AudioContext || root.webkitAudioContext;
        if (AC) T.ctx = new AC();
      }
      if (T.ctx && T.ctx.state === 'suspended') T.ctx.resume();
    } catch (e) { /* אין צליל במכשיר הזה */ }
  };

  T.beep = function (freq, dur, delay) {
    if (!TZ.store.state.sound || !T.ctx) return;
    try {
      var o = T.ctx.createOscillator(), g = T.ctx.createGain(), t0 = T.ctx.currentTime + (delay || 0);
      o.type = 'sine'; o.frequency.value = freq;
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(0.5, t0 + 0.02);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g); g.connect(T.ctx.destination);
      o.start(t0); o.stop(t0 + dur + 0.05);
    } catch (e) { /* מתעלמים */ }
  };

  T.vibrate = function (pattern) {
    try { if (root.navigator && navigator.vibrate) navigator.vibrate(pattern); } catch (e) { /* אין רטט */ }
  };

  T.soundTick = function () { T.beep(660, 0.12); };
  T.soundDone = function () {
    T.beep(880, 0.18, 0); T.beep(880, 0.18, 0.25); T.beep(1175, 0.5, 0.5);
    T.vibrate([200, 100, 200, 100, 400]);
  };
  T.soundGo = function () { T.beep(990, 0.25); T.vibrate(150); };
  T.soundRemind = function () { T.beep(784, 0.18, 0); T.beep(988, 0.35, 0.22); T.vibrate([120, 80, 120]); };

  T.keepAwake = function (on) {
    try {
      if (on) {
        if (!T.lock && navigator.wakeLock && navigator.wakeLock.request) {
          navigator.wakeLock.request('screen').then(function (l) {
            T.lock = l;
            l.addEventListener('release', function () { T.lock = null; });
          }).catch(function () { /* לא נתמך */ });
        }
      } else if (T.lock) { T.lock.release(); T.lock = null; }
    } catch (e) { /* לא נתמך */ }
  };

  TZ.timer = T;
})(typeof globalThis !== 'undefined' ? globalThis : this);
