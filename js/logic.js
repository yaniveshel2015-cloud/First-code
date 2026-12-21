/* צעד צעד — לוגיקה טהורה (בלי DOM): תאריכים, תוכנית, התקדמות, סיכום שבועי.
   רץ גם בדפדפן וגם ב-node (לבדיקות). */
(function (root) {
  'use strict';
  var isNode = typeof module !== 'undefined' && module.exports;
  var D = isNode ? require('./data.js') : root.TZ.data;
  var L = {};

  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function has(arr, x) { return !!arr && arr.indexOf(x) !== -1; }
  L.clone = clone;
  L.pad = pad;

  /* ---------- תאריכים (שבוע מתחיל ביום ראשון) ---------- */
  L.ymd = function (d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); };
  L.parse = function (s) { var p = String(s).split('-'); return new Date(+p[0], +p[1] - 1, +p[2], 12, 0, 0); };
  L.today = function () { return L.ymd(new Date()); };
  L.addDays = function (s, n) { var d = L.parse(s); d.setDate(d.getDate() + n); return L.ymd(d); };
  L.dow = function (s) { return L.parse(s).getDay(); };
  L.weekStart = function (s) { return L.addDays(s, -L.dow(s)); };
  L.diffDays = function (a, b) { return Math.round((L.parse(b) - L.parse(a)) / 86400000); };
  L.toMin = function (hm) { var p = String(hm || '0:0').split(':'); return (+p[0]) * 60 + (+p[1] || 0); };
  L.fromMin = function (m) { m = ((m % 1440) + 1440) % 1440; return pad(Math.floor(m / 60)) + ':' + pad(m % 60); };
  L.fmtDate = function (s) { var d = L.parse(s); return d.getDate() + '.' + (d.getMonth() + 1); };
  L.fmtDateLong = function (s) { var d = L.parse(s); return 'יום ' + D.DAYS[d.getDay()] + ', ' + d.getDate() + '.' + (d.getMonth() + 1); };
  L.fmtClock = function (sec) { sec = Math.max(0, Math.round(sec)); return pad(Math.floor(sec / 60)) + ':' + pad(sec % 60); };
  L.num = function (n) { return (Math.round(n * 10) / 10).toString(); };
  /* ספירה בעברית: ״הליכה אחת״ או ״3 הליכות״ */
  L.cnt = function (n, one, many) { return n === 1 ? one : n + ' ' + many; };

  /* ---------- פרופיל ותוכנית התחלתיים ---------- */
  L.newPlan = function (today) {
    var st = D.STAGES[0];
    return {
      startDate: today,
      stage: 0, stageSince: today,
      sets: st.sets, repMin: st.repMin, repMax: st.repMax, restSec: st.restSec, holdSec: st.holdSec,
      strengthDays: [0], trainTime: '18:00',
      short: false, hold: false, avoid: [], avoidClear: 0,
      workouts: L.buildWorkouts(1, []),
      customEx: {},
      cardioDays: [2, 4], cardioMin: 20,
      slots: clone(D.SLOTS), menu: clone(D.MENU), menuMode: 'varied', myMeals: {},
      portion: 'normal', quick: false, tips: [],
      workMenu: {}, workSimple: false,
      water: 8, wake: '06:30', sleepHours: 7.5,
      focus: null
    };
  };

  /* שעות העבודה הרגילות של כל אחד. כל יום אפשר לשנות בנפרד, ואת הקבוע משנים בהגדרות. */
  L.newWork = function (id) {
    return id === 'sigalit'
      ? { days: [], start: '07:30', end: '21:00', prep: 60 }
      : { days: [0, 1, 2, 3, 4], start: '06:00', end: '18:00', prep: 60 };
  };

  /* תזכורות: מה מזכירים, כמה זמן לפני, ותזכורות שהוסיפו בעצמם */
  L.newReminders = function () {
    return {
      notify: false, seen: false,
      meals: { on: true, lead: 10, off: {} },
      workout: { on: true, lead: 30 },
      walk: { on: true, lead: 15 },
      pack: { on: true, time: '20:00' },
      sleep: { on: true, lead: 30 },
      measure: { on: true, dow: 5, time: '07:30' },
      checkin: { on: true, dow: 5, time: '14:00' },
      custom: [],
      cal: { last: null, range: 'month', seq: 0 }
    };
  };

  L.newProfile = function (id, name, gender, color, today) {
    return {
      id: id, name: name, gender: gender, color: color,
      setupDone: false,
      info: { age: null, height: null },
      work: L.newWork(id),
      reminders: L.newReminders(),
      plan: L.newPlan(today),
      days: {}, workouts: [], metrics: [], labs: [], checkins: [],
      badges: {}, changes: [], session: null
    };
  };

  L.newState = function (today) {
    return {
      v: 1, active: 'eli', device: 'both', welcomed: false, sound: true, fired: {},
      profiles: {
        eli: L.newProfile('eli', 'אלי', 'm', 'teal', today),
        sigalit: L.newProfile('sigalit', 'סיגלית', 'f', 'berry', today)
      }
    };
  };

  /* פנייה בלשון זכר/נקבה */
  L.g = function (profile, m, f) { return profile.gender === 'f' ? f : m; };

  /* ---------- תרגילים ואימונים ---------- */
  L.ex = function (profile, id) {
    return D.EXERCISES[id] || (profile && profile.plan.customEx && profile.plan.customEx[id]) || null;
  };

  /* מחליף תרגילים שמעמיסים על אזור כואב בחלופה עדינה */
  L.applyAvoid = function (list, avoid) {
    if (!avoid || !avoid.length) return list.slice();
    function stresses(id) {
      var e = D.EXERCISES[id];
      if (!e || !e.sub) return false;
      for (var i = 0; i < avoid.length; i++) if (e.sub[avoid[i]]) return true;
      return false;
    }
    var out = [];
    list.forEach(function (id) {
      if (!stresses(id)) { if (!has(out, id)) out.push(id); return; }
      var e = D.EXERCISES[id], pick = null, safe = [];
      avoid.forEach(function (region) {
        (e.sub[region] || []).forEach(function (alt) { if (!stresses(alt) && !has(safe, alt)) safe.push(alt); });
      });
      for (var i = 0; i < safe.length && !pick; i++) {
        if (!has(out, safe[i]) && !has(list, safe[i])) pick = safe[i];
      }
      if (pick) out.push(pick);
    });
    return out;
  };

  L.buildWorkouts = function (level, avoid, keepFrom) {
    var t = D.TEMPLATES[level] || D.TEMPLATES[1], out = {};
    ['A', 'B'].forEach(function (k) {
      out[k] = L.applyAvoid(t[k], avoid || []);
      /* תרגילים שהמשתמש יצר בעצמו נשמרים גם כשהרשימה מתחדשת */
      if (keepFrom && keepFrom[k]) keepFrom[k].forEach(function (id) { if (/^c_/.test(id) && !has(out[k], id)) out[k].push(id); });
    });
    return out;
  };

  L.setStage = function (plan, stage, today) {
    stage = Math.max(0, Math.min(D.STAGES.length - 1, stage));
    var prev = D.STAGES[plan.stage], st = D.STAGES[stage];
    plan.stage = stage; plan.stageSince = today;
    plan.sets = st.sets; plan.repMin = st.repMin; plan.repMax = st.repMax;
    plan.restSec = st.restSec; plan.holdSec = st.holdSec;
    if (!prev || prev.level !== st.level) plan.workouts = L.buildWorkouts(st.level, plan.avoid, plan.workouts);
    return plan;
  };

  /* רשימת התרגילים לאימון בפועל. אימון קצר: 4 הראשונים והאחרון. */
  L.sessionList = function (plan, key) {
    var list = (plan.workouts[key] || plan.workouts.A || []).slice();
    if (plan.short && list.length > 5) list = list.slice(0, 4).concat(list.slice(-1));
    return list;
  };

  L.nextKey = function (profile) {
    var p = profile.plan, last = profile.workouts[profile.workouts.length - 1];
    var alternate = p.strengthDays.length >= 2 || p.stage >= 2;
    if (!alternate || !last) return 'A';
    return last.key === 'A' ? 'B' : 'A';
  };

  L.lastLog = function (profile, exId) {
    for (var i = profile.workouts.length - 1; i >= 0; i--) {
      var items = profile.workouts[i].items || [];
      for (var j = 0; j < items.length; j++) {
        if (items[j].ex === exId && items[j].sets.some(function (s) { return s.done; })) {
          return { item: items[j], date: profile.workouts[i].date };
        }
      }
    }
    return null;
  };

  /* יעד לתרגיל: סטים, חזרות, משקל מוצע, והסבר קצר למה */
  L.target = function (profile, exId) {
    var plan = profile.plan, ex = L.ex(profile, exId) || {}, last = L.lastLog(profile, exId);
    var t = { sets: plan.sets, repMin: plan.repMin, repMax: plan.repMax, reps: plan.repMax, w: null, sec: null, note: '', track: ex.track || 'r' };
    var step = ex.step || 1;
    var done = last ? last.item.sets.filter(function (s) { return s.done; }) : [];
    var feel = last ? last.item.feel : null;

    if (t.track === 't' || t.track === 'wt') {
      var base = t.track === 'wt' ? Math.max(plan.holdSec, 30) : plan.holdSec;
      if (!done.length) t.sec = base;
      else {
        var lastSec = Math.max.apply(null, done.map(function (s) { return s.s || 0; })) || base;
        t.sec = (feel === 'hard' || plan.hold) ? lastSec : Math.min(lastSec + 5, 90);
        t.note = t.sec > lastSec ? 'בפעם הקודמת החזקת ' + lastSec + ' שניות. מוסיפים 5.' : 'אותו זמן כמו בפעם הקודמת.';
      }
    }
    if (t.track === 'wr' || t.track === 'wt') {
      if (!done.length) {
        t.w = ex.start ? ex.start[profile.gender === 'f' ? 0 : 1] : 0;
        t.note = 'משקל פתיחה מוצע. קל מדי או כבד מדי? משנים בחופשיות.';
      } else {
        var lastW = Math.max.apply(null, done.map(function (s) { return s.w || 0; }));
        var minReps = Math.min.apply(null, done.map(function (s) { return s.r || 0; }));
        if (t.track === 'wt') {
          t.w = lastW;
        } else if (plan.hold) {
          t.w = lastW; t.note = 'השבוע נשארים על אותו משקל.';
        } else if (minReps < plan.repMin - 3) {
          t.w = Math.max(0, lastW - step); t.note = 'בפעם הקודמת זה היה כבד. מורידים מעט ושומרים על טכניקה.';
        } else if (feel === 'hard' || minReps < plan.repMin) {
          t.w = lastW; t.note = 'אותו משקל, עד שכל החזרות יוצאות נקיות.';
        } else if (minReps >= plan.repMax) {
          t.w = lastW + step; t.reps = plan.repMin;
          t.note = 'בפעם הקודמת כל החזרות הצליחו עם ' + L.num(lastW) + ' ק״ג. מעלים משקל.';
        } else {
          t.w = lastW; t.note = 'אותו משקל. מנסים להוסיף חזרה אחת בכל סט.';
        }
      }
    }
    /* המשקולות בחדר הכושר מגיעות עד 20 ק״ג */
    var cap = ex.maxW || (/משקול/.test(ex.equip || '') ? 20 : null);
    if (cap && t.w != null && t.w > cap) { t.w = cap; t.reps = plan.repMax; t.note = 'זו המשקולת הכבדה ביותר בחדר. מתקדמים בחזרות ובקצב איטי יותר.'; }
    t.maxW = cap || 200;
    if (t.track === 'r' && done.length) {
      var minR = Math.min.apply(null, done.map(function (s) { return s.r || 0; }));
      if (minR >= plan.repMax && feel === 'easy') t.note = 'זה כבר קל. אפשר להחליף לגרסה מתקדמת יותר בעריכת האימון.';
    }
    return t;
  };

  /* ---------- היום ---------- */
  L.day = function (profile, date) { return profile.days[date] || {}; };

  L.workoutOn = function (profile, date) {
    for (var i = profile.workouts.length - 1; i >= 0; i--) if (profile.workouts[i].date === date) return profile.workouts[i];
    return null;
  };

  /* ---------- ימי עבודה ---------- */
  var TRAIN_AFTER_WORK_MAX = 17 * 60 + 30;  /* מסיימים עד 17:30: אפשר להתאמן אחרי העבודה */
  var WALK_AFTER_WORK_MAX = 18 * 60 + 30;   /* מסיימים עד 18:30: הליכה מלאה אחרי העבודה */
  var LATE_MEAL = 20 * 60 + 30;             /* ארוחה שיוצאת אחרי 20:30 עדיף לאכול לפני שיוצאים הביתה */
  function round5(m) { return Math.round(m / 5) * 5; }

  /* האם עובדים ביום הזה, ובאילו שעות. מה שסומן ליום גובר על ימי העבודה הקבועים. */
  L.workDay = function (profile, date) {
    var w = profile.work || { days: [], start: '08:00', end: '17:00', prep: 60 };
    var d = (profile.days[date] || {}).work, on, start = w.start, end = w.end, set = false;
    if (d) { set = true; on = !!d.on; if (d.start) start = d.start; if (d.end) end = d.end; }
    else on = has(w.days, L.dow(date));
    var s = L.toMin(start), e = L.toMin(end);
    if (e <= s) e = Math.min(1439, s + 60);
    return { on: on, set: set, start: start, end: end, s: s, e: e, hours: (e - s) / 60, canTrain: !on || e <= TRAIN_AFTER_WORK_MAX };
  };

  L.wakeTime = function (profile, date) {
    var p = profile.plan, wd = L.workDay(profile, date);
    if (!wd.on) return p.wake;
    var prep = (profile.work && profile.work.prep) || 60;
    return L.fromMin(Math.min(L.toMin(p.wake), Math.max(0, wd.s - prep)));
  };

  /* הלילה: מתי נכנסים למיטה כדי לקום מחר בזמן. אחרי משמרת שנגמרת מאוחר אי אפשר להקדים. */
  L.tonight = function (profile, date) {
    var p = profile.plan, tomorrow = L.addDays(date, 1), wake = L.wakeTime(profile, tomorrow);
    var bed = 1440 + L.toMin(wake) - Math.round(p.sleepHours * 60), wd = L.workDay(profile, date), late = false;
    if (wd.on && bed < wd.e + 90) { bed = wd.e + 90; late = true; }
    var wt = L.workDay(profile, tomorrow);
    return { wake: wake, bed: L.fromMin(bed), winddown: L.fromMin(bed - 30), late: late,
      hours: Math.round((1440 + L.toMin(wake) - bed) / 30) / 2, workTomorrow: wt.on, startTomorrow: wt.start };
  };

  /* הארוחות של יום מסוים. ביום עבודה השעות זזות סביב המשמרת, וכל ארוחה מסומנת: בבית או בעבודה. */
  L.daySlots = function (profile, date) {
    var base = L.slotsOn(profile.plan), wd = L.workDay(profile, date);
    if (!wd.on) return base.map(function (s) { return { id: s.id, name: s.name, time: s.time, on: true, place: null }; });
    var wake = L.toMin(L.wakeTime(profile, date));
    var out = base.map(function (s) {
      var t = L.toMin(s.time), place = 'home';
      if (t < wd.s - 20) {
        t = Math.max(t, Math.min(wake + 15, wd.s - 30));
      } else if (t < wd.s + 45) {
        /* נופל על היציאה לעבודה. מי שמתחיל מוקדם מאוד אוכל בעבודה, השאר אוכלים בבית לפני שיוצאים */
        if (wd.s >= 7 * 60) t = Math.max(wake + 15, wd.s - 30);
        else { t = wd.s + 60; place = 'work'; }
      } else if (t <= wd.e - 30) {
        place = 'work';
      } else if (wd.e + 45 > LATE_MEAL && wd.e + 45 > t) {
        t = Math.min(t, wd.e - 45); place = 'work';
      } else {
        t = Math.max(t, wd.e + 45);
      }
      return { id: s.id, name: s.name, time: L.fromMin(round5(t)), on: true, place: place };
    });
    out.sort(function (a, b) { return L.toMin(a.time) - L.toMin(b.time); });
    return out;
  };

  /* מתי מתאמנים ביום הזה: בשעה הרגילה, ואם היא נופלת על העבודה, אחרי העבודה */
  L.trainTime = function (profile, date) {
    var p = profile.plan, wd = L.workDay(profile, date), t = L.toMin(p.trainTime);
    if (!wd.on || t + 60 <= wd.s) return p.trainTime;
    return L.fromMin(round5(Math.max(t, wd.e + 45)));
  };

  /* ההליכה של היום. אחרי יום עבודה ארוך היא מתקצרת ל-10 דקות אחרי ארוחת הצהריים. */
  L.walkPlan = function (profile, date) {
    var p = profile.plan, wd = L.workDay(profile, date);
    if (!wd.on || wd.e <= WALK_AFTER_WORK_MAX) return { time: L.trainTime(profile, date), min: p.cardioMin, short: false };
    var atWork = L.daySlots(profile, date).filter(function (s) { return s.place === 'work'; });
    var lunch = atWork.filter(function (s) { return s.id === 'lunch'; })[0] || atWork[Math.floor(atWork.length / 2)];
    var t = lunch ? L.toMin(lunch.time) + 30 : Math.round((wd.s + wd.e) / 2);
    return { time: L.fromMin(round5(t)), min: Math.min(p.cardioMin, 10), short: true };
  };

  /* לוח השבוע. אימון כוח שנופל על יום עבודה ארוך עובר ליום פנוי, עדיף יום חופשי ובהמשך השבוע. */
  L.weekSchedule = function (profile, ws) {
    var p = profile.plan, days = [], taken = {}, pending = [], i;
    for (i = 0; i < 7; i++) days.push({ work: L.workDay(profile, L.addDays(ws, i)), strength: false, cardio: false, from: null, movedTo: null, tight: false });
    p.strengthDays.forEach(function (c) {
      if (days[c].work.canTrain) { days[c].strength = true; taken[c] = 1; } else pending.push(c);
    });
    pending.forEach(function (c) {
      var best = -1, bestScore = Infinity;
      for (var d = 0; d < 7; d++) {
        if (taken[d] || has(p.strengthDays, d) || !days[d].work.canTrain) continue;
        var score = (days[d].work.on ? 1000 : 0) + ((taken[d - 1] || taken[d + 1]) ? 100 : 0) + (d > c ? d - c : c - d + 7);
        if (score < bestScore) { bestScore = score; best = d; }
      }
      if (best === -1) { days[c].strength = true; days[c].tight = true; taken[c] = 1; }
      else { days[best].strength = true; days[best].from = c; days[c].movedTo = best; taken[best] = 1; }
    });
    p.cardioDays.forEach(function (d) {
      if (!days[d].strength) { days[d].cardio = true; return; }
      /* אימון כוח שעבר ליום של הליכה: ההליכה עוברת ליום שהתפנה */
      var from = days[d].from;
      if (from != null && !days[from].strength) days[from].cardio = true;
    });
    return days;
  };

  L.dayPlan = function (profile, date) {
    var p = profile.plan, d = L.dow(date), ws = L.weekStart(date), we = L.addDays(ws, 6);
    var sch = L.weekSchedule(profile, ws), me = sch[d], done = {}, extra = 0, open = [], i;
    profile.workouts.forEach(function (w) { if (w.date >= ws && w.date <= we) done[L.dow(w.date)] = 1; });
    /* אימון שנעשה ביום שלא תוכנן מכסה אימון מתוכנן שעוד לא בוצע, מהמוקדם למאוחר */
    for (i = 0; i < 7; i++) {
      if (done[i] && !sch[i].strength) extra++;
      if (sch[i].strength && !done[i] && L.addDays(ws, i) >= p.startDate) open.push(i);
    }
    open = open.slice(extra);
    var strength = me.strength && (!!done[d] || has(open, d));
    var cardio = !strength && me.cardio;
    /* אימון כוח שפוספס מוקדם יותר השבוע אפשר להשלים היום */
    var makeup = !strength && !done[d] && open.some(function (x) { return x < d; });
    var walk = L.walkPlan(profile, date);
    return {
      strength: strength, cardio: cardio, makeup: makeup, cardioMin: walk.min, walkTime: walk.time, walkShort: walk.short,
      trainTime: L.trainTime(profile, date), work: me.work,
      from: strength ? me.from : null, movedTo: me.movedTo, tight: strength && me.tight
    };
  };

  L.slotsOn = function (plan) {
    return plan.slots.filter(function (s) { return s.on; }).sort(function (a, b) { return L.toMin(a.time) - L.toMin(b.time); });
  };

  L.mealOptions = function (plan, slotId) {
    return (D.MEALS[slotId] || []).concat((plan.myMeals && plan.myMeals[slotId]) || []);
  };
  L.mealById = function (plan, slotId, id) {
    var list = L.mealOptions(plan, slotId);
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  };
  L.plannedMeal = function (plan, date, slotId) {
    var menu = plan.menu[L.dow(date)] || {};
    return L.mealById(plan, slotId, menu[slotId]) || L.mealOptions(plan, slotId)[0] || null;
  };

  function isPack(m) { return has(m.tags, 'pack') && !has(m.tags, 'out'); }

  /* המנה המתוכננת ליום מסוים. ארוחה שנאכלת בעבודה מקבלת מנה שאפשר לקחת בקופסה. */
  L.dayMeal = function (profile, date, slotId) {
    var plan = profile.plan, base = L.plannedMeal(plan, date, slotId);
    var slot = L.daySlots(profile, date).filter(function (s) { return s.id === slotId; })[0];
    if (!slot || slot.place !== 'work') return base;
    var dow = L.dow(date), wm = (plan.workMenu || {})[dow];
    var chosen = wm && wm[slotId] ? L.mealById(plan, slotId, wm[slotId]) : null;
    if (chosen) return chosen;
    var simple = !!plan.workSimple;
    if (base && (/^c_/.test(base.id) || (isPack(base) && (!simple || has(base.tags, 'quick'))))) return base;
    var packs = L.mealOptions(plan, slotId).filter(isPack);
    if (simple) {
      var quick = packs.filter(function (m) { return has(m.tags, 'quick'); });
      if (quick.length) packs = quick.slice(0, 2);
    } else {
      /* לא אותה מנה כמו אתמול או מחר */
      var near = [L.plannedMeal(plan, L.addDays(date, -1), slotId), L.plannedMeal(plan, L.addDays(date, 1), slotId)]
        .map(function (m) { return m && m.id; });
      var varied = packs.filter(function (m) { return !has(near, m.id); });
      if (varied.length) packs = varied;
    }
    return packs.length ? packs[dow % packs.length] : base;
  };

  /* מה לוקחים לעבודה ביום הזה */
  L.packList = function (profile, date) {
    return L.daySlots(profile, date).filter(function (s) { return s.place === 'work'; }).map(function (s) {
      return { slot: s, meal: L.dayMeal(profile, date, s.id) };
    });
  };

  L.dayTasks = function (profile, date) {
    var p = profile.plan, day = L.day(profile, date), dp = L.dayPlan(profile, date), tasks = [];
    tasks.push({ id: 'sleep', kind: 'sleep', time: L.wakeTime(profile, date), done: day.sleep != null });
    L.daySlots(profile, date).forEach(function (s) {
      var m = (day.meals || {})[s.id];
      tasks.push({ id: 'meal:' + s.id, kind: 'meal', slot: s, time: s.time, done: !!(m && m.done) });
    });
    var w = L.workoutOn(profile, date);
    if (dp.strength || w) tasks.push({ id: 'workout', kind: 'workout', time: dp.trainTime, done: !!w });
    else if (dp.cardio || (day.walk && day.walk.min > 0)) tasks.push({ id: 'walk', kind: 'walk', time: dp.walkTime, done: !!(day.walk && day.walk.min > 0) });
    tasks.sort(function (a, b) { return L.toMin(a.time) - L.toMin(b.time); });
    tasks.push({ id: 'water', kind: 'water', time: null, done: (day.water || 0) >= p.water });
    return tasks;
  };

  L.dayScore = function (profile, date) {
    var t = L.dayTasks(profile, date), done = t.filter(function (x) { return x.done; }).length;
    return { done: done, total: t.length, pct: t.length ? done / t.length : 0 };
  };

  L.isActiveDay = function (profile, date) { return L.dayScore(profile, date).pct >= 0.5; };

  L.streak = function (profile, today) {
    var d = today, n = 0;
    if (!L.isActiveDay(profile, d)) d = L.addDays(d, -1);
    while (d >= profile.plan.startDate && L.isActiveDay(profile, d) && n < 1000) { n++; d = L.addDays(d, -1); }
    return n;
  };

  L.weekNumber = function (profile, today) {
    return Math.max(1, Math.floor(L.diffDays(L.weekStart(profile.plan.startDate), today) / 7) + 1);
  };

  L.bedtime = function (plan) { return L.fromMin(L.toMin(plan.wake) - Math.round(plan.sleepHours * 60)); };
  L.winddown = function (plan) { return L.fromMin(L.toMin(plan.wake) - Math.round(plan.sleepHours * 60) - 30); };

  L.lastMetric = function (profile, field) {
    for (var i = profile.metrics.length - 1; i >= 0; i--) if (profile.metrics[i][field] != null) return profile.metrics[i];
    return null;
  };
  L.firstMetric = function (profile, field) {
    for (var i = 0; i < profile.metrics.length; i++) if (profile.metrics[i][field] != null) return profile.metrics[i];
    return null;
  };

  /* יחס מותניים לגובה: היקף המותניים חלקי הגובה. היעד המקובל: מותניים קטנים מחצי הגובה (מתחת ל-0.5). */
  L.ratio2 = function (r) { return (Math.round(r * 100) / 100).toFixed(2); };
  L.waistRatio = function (profile) {
    var h = profile.info ? profile.info.height : null;
    if (!h || h < 100) return null;
    var last = L.lastMetric(profile, 'waist'), first = L.firstMetric(profile, 'waist'), goal = Math.round(h) / 2;
    if (!last) return { height: h, goal: goal, ratio: null };
    var r = last.waist / h;
    return {
      height: h, goal: goal, waist: last.waist, date: last.date, ratio: r,
      zone: r < 0.5 ? 'ok' : r < 0.6 ? 'up' : 'high',
      toGo: r < 0.5 ? 0 : Math.max(0.5, Math.round((last.waist - goal) * 2) / 2),
      first: first !== last ? { ratio: first.waist / h, waist: first.waist, date: first.date } : null
    };
  };

  /* מנות חלבון ביום: כ-1.2 גרם לק״ג, מנה היא כ-25 גרם */
  L.proteinServings = function (profile) {
    var m = L.lastMetric(profile, 'weight'), n = m ? Math.round(m.weight * 1.2 / 25) : 4;
    n = Math.max(3, Math.min(6, n));
    if (profile.plan.portion === 'plus') n = Math.min(6, n + 1);
    return n;
  };

  /* ---------- סיכום שבוע ---------- */
  L.weekStats = function (profile, ws, today) {
    var p = profile.plan, s = {
      ws: ws, strengthDone: 0, strengthPlan: 0, walksDone: 0, walksPlan: 0, walkMin: 0,
      mealsDone: 0, mealsPlan: 0, sleepSum: 0, sleepN: 0, sleepAvg: 0, sleepHits: 0,
      waterSum: 0, waterHits: 0, activeDays: 0, days: 0, weightDelta: null, waistDelta: null
    };
    var slots = L.slotsOn(p).length, sch = L.weekSchedule(profile, ws);
    for (var i = 0; i < 7; i++) {
      var d = L.addDays(ws, i);
      if (d < p.startDate) continue;
      var future = today && d > today;
      if (sch[i].strength) s.strengthPlan++;
      else if (sch[i].cardio) s.walksPlan++;
      if (future) continue;
      s.days++;
      var day = L.day(profile, d);
      s.mealsPlan += slots;
      if (day.meals) Object.keys(day.meals).forEach(function (k) { if (day.meals[k] && day.meals[k].done) s.mealsDone++; });
      if (day.walk && day.walk.min > 0) { s.walksDone++; s.walkMin += day.walk.min; }
      if (day.sleep != null) { s.sleepSum += day.sleep; s.sleepN++; if (day.sleep >= p.sleepHours - 0.5) s.sleepHits++; }
      s.waterSum += day.water || 0;
      if ((day.water || 0) >= p.water) s.waterHits++;
      if (L.isActiveDay(profile, d)) s.activeDays++;
    }
    s.mealsDone = Math.min(s.mealsDone, s.mealsPlan);
    var we = L.addDays(ws, 6);
    profile.workouts.forEach(function (w) { if (w.date >= ws && w.date <= we) s.strengthDone++; });
    s.sleepAvg = s.sleepN ? s.sleepSum / s.sleepN : 0;
    s.waterAvg = s.days ? s.waterSum / s.days : 0;
    ['weight', 'waist'].forEach(function (f) {
      var before = null, inWeek = null;
      profile.metrics.forEach(function (m) {
        if (m[f] == null) return;
        if (m.date < ws) before = m;
        else if (m.date <= we) { if (!before) before = before || m; inWeek = m; }
      });
      if (before && inWeek && before !== inWeek) s[f + 'Delta'] = Math.round((inWeek[f] - before[f]) * 10) / 10;
    });
    return s;
  };

  /* איזה שבוע ממתין לסיכום. נפתח ביום שישי ונשאר פתוח עד שממלאים. */
  L.checkinTarget = function (profile, today) {
    var ws = L.weekStart(today);
    var target = L.dow(today) >= 5 ? ws : L.addDays(ws, -7);
    if (L.addDays(target, 6) < profile.plan.startDate) return null;
    /* צריך לפחות 3 ימים של תוכנית בשבוע הזה כדי שיהיה מה לסכם */
    if (L.diffDays(profile.plan.startDate, L.addDays(target, 6)) < 2) return null;
    var done = profile.checkins.some(function (c) { return c.ws === target; });
    return done ? null : target;
  };

  function dayName(i) { return 'יום ' + D.DAYS[i]; }

  /* יום חדש לאימון: הרחוק ביותר מהאימונים הקיימים, עדיף באמצע השבוע */
  L.pickDay = function (taken, blocked) {
    var best = -1, bestScore = -1;
    for (var d = 0; d < 7; d++) {
      if (has(taken, d) || has(blocked, d)) continue;
      var minDist = 7;
      taken.forEach(function (t) { var x = Math.abs(t - d); minDist = Math.min(minDist, Math.min(x, 7 - x)); });
      var score = (taken.length ? minDist : 3) * 10 + (d <= 4 ? 2 : d === 5 ? 1 : 0);
      if (score > bestScore) { bestScore = score; best = d; }
    }
    return best;
  };

  /* מנוע ההתאמה: מקבל את תשובות הסיכום השבועי ומחזיר תוכנית מעודכנת ורשימת שינויים מוסברים */
  L.adapt = function (profile, a, stats, today) {
    var plan = clone(profile.plan), ch = [];
    function say(title, why) { ch.push({ title: title, why: why }); }
    var regionNames = { knee: 'הברכיים', back: 'הגב התחתון', shoulder: 'הכתפיים' };
    var pains = (a.pain || []).filter(function (x) { return !!regionNames[x]; });
    var didnt = a.didnt || [];
    var total = profile.workouts.length;
    var atStage = profile.workouts.filter(function (w) { return w.date >= plan.stageSince; }).length;
    var prev = profile.checkins[profile.checkins.length - 1];
    var hold = false, holdSaid = false, focusHint = null;
    var wf = a.workoutFeel;

    /* 1. כאבים */
    if (pains.length) {
      pains.forEach(function (r) { if (!has(plan.avoid, r)) plan.avoid.push(r); });
      plan.avoidClear = 0;
      Object.keys(plan.workouts).forEach(function (k) { plan.workouts[k] = L.applyAvoid(plan.workouts[k], plan.avoid); });
      hold = true; holdSaid = true;
      say('החלפנו תרגילים שמעמיסים על ' + pains.map(function (r) { return regionNames[r]; }).join(' ועל '),
        'דיווחת על כאב. עוברים לתנועות עדינות יותר ולא מעלים משקלים. כאב חד או כאב שלא עובר תוך כמה ימים: מתייעצים עם רופא או פיזיותרפיסט.');
    } else if (plan.avoid.length) {
      plan.avoidClear = (plan.avoidClear || 0) + 1;
      if (plan.avoidClear >= 2) {
        plan.avoid = []; plan.avoidClear = 0;
        plan.workouts = L.buildWorkouts(D.STAGES[plan.stage].level, [], plan.workouts);
        hold = true; holdSaid = true;
        say('החזרנו את התרגילים המלאים', 'שבועיים בלי כאבים. חוזרים בהדרגה ובמשקל קל.');
      } else {
        say('עוד שבוע עם התרגילים העדינים', 'השבוע לא היו כאבים. אם גם בשבוע הבא לא יהיו, נחזיר את התרגילים המלאים.');
      }
    }

    /* 2. עומס האימון */
    if (wf === 'hard') {
      hold = true;
      if (plan.sets > 2) {
        plan.sets -= 1;
        say('סט אחד פחות בכל תרגיל', 'האימון היה קשה מדי. מורידים עומס ונותנים לגוף להסתגל.');
      } else if (!plan.short) {
        plan.short = true;
        say('אימון קצר יותר: 5 תרגילים', 'האימון היה קשה מדי. עדיף אימון קצר שמסיימים בהרגשה טובה.');
      }
      if (plan.restSec < 150) {
        plan.restSec += 30;
        say('מנוחה של ' + plan.restSec + ' שניות בין הסטים', 'מנוחה ארוכה יותר מאפשרת לבצע כל סט בטכניקה טובה.');
      }
      holdSaid = true;
    } else if (wf === 'easy' && !pains.length) {
      if (plan.short) {
        plan.short = false;
        say('חזרנו לאימון המלא', 'האימון הקצר כבר קל. מחזירים את כל התרגילים.');
      } else if (plan.stage < D.STAGES.length - 1) {
        if (atStage >= 2) {
          L.setStage(plan, plan.stage + 1, today);
          say('עלינו לשלב ״' + D.STAGES[plan.stage].name + '״', D.STAGES[plan.stage].about);
        } else {
          say('נשארים בשלב ״' + D.STAGES[plan.stage].name + '״ עוד קצת',
            'עולים שלב אחרי שני אימונים לפחות בשלב הנוכחי. בינתיים אפשר להעלות משקל בתרגילים שמרגישים קלים.');
        }
      }
    } else if (wf === 'right' && !pains.length) {
      if (atStage >= 4 && plan.stage < D.STAGES.length - 1 && a.energy !== 'low') {
        L.setStage(plan, plan.stage + 1, today);
        say('עלינו לשלב ״' + D.STAGES[plan.stage].name + '״', 'ארבעה אימונים בשלב הקודם, והעומס התאים. ' + D.STAGES[plan.stage].about);
      }
    } else if (wf === 'none') {
      if (prev && prev.answers && prev.answers.workoutFeel === 'none' && !plan.short) {
        plan.short = true;
        say('אימון קצר: 5 תרגילים, כ-25 דקות', 'שבועיים בלי אימון כוח. חוזרים עם אימון קצר. אם היום הקבוע לא נוח, אפשר לשנות אותו בהגדרות.');
      }
      if (!focusHint) focusHint = 'train';
    }

    /* 3. מספר אימוני הכוח */
    if (a.freq === 'more') {
      if (pains.length || wf === 'hard') {
        say('עוד לא מוסיפים אימון', 'קודם מוודאים שהגוף מרגיש טוב עם העומס הנוכחי.');
      } else if (total < 3) {
        say('עוד לא מוסיפים אימון', 'מוסיפים אימון שני אחרי שלושה אימונים ראשונים. עד עכשיו: ' + total + '.');
      } else if (plan.strengthDays.length >= 3) {
        say('נשארים עם שלושה אימוני כוח', 'שלושה בשבוע הם המקסימום שמשאיר לשרירים זמן להתאושש.');
      } else {
        var nd = L.pickDay(plan.strengthDays, []);
        if (nd >= 0) {
          plan.strengthDays.push(nd); plan.strengthDays.sort();
          plan.cardioDays = plan.cardioDays.filter(function (x) { return x !== nd; });
          say('הוספנו אימון כוח ב' + dayName(nd), 'ביקשת להוסיף. האימונים יתחלפו בין A ל-B, עם יום מנוחה לפחות ביניהם.');
        }
      }
    } else if (a.freq === 'less') {
      if (plan.strengthDays.length > 1) {
        var rm = plan.strengthDays.pop();
        say('הורדנו את אימון הכוח של ' + dayName(rm), 'פחות אימונים שמגיעים אליהם עדיפים על יותר אימונים שמדלגים עליהם.');
      } else if (!plan.short) {
        plan.short = true;
        say('אימון קצר: 5 תרגילים, כ-25 דקות', 'נשארים עם אימון אחד בשבוע, ומקצרים אותו.');
      }
    }

    /* 4. הליכות */
    if (a.walks === 'hard') {
      if (plan.cardioMin > 15) {
        plan.cardioMin -= 5;
        say('הליכות של ' + plan.cardioMin + ' דקות', 'היה קשה להספיק. מקצרים, כדי שיהיה קל להתחיל.');
      } else if (plan.cardioDays.length > 1) {
        var rc = plan.cardioDays.pop();
        say('הורדנו את ההליכה של ' + dayName(rc), 'היה קשה להספיק. נשארים עם פחות הליכות, ומקפידים עליהן.');
      }
    } else if (a.walks === 'more') {
      if (plan.cardioDays.length < 4) {
        var nc = L.pickDay(plan.cardioDays, plan.strengthDays);
        if (nc >= 0) {
          plan.cardioDays.push(nc); plan.cardioDays.sort();
          say('הוספנו הליכה ב' + dayName(nc), 'ביקשת יותר הליכות. הליכה היא הדרך הבטוחה ביותר להוריד היקפים.');
        }
      } else if (plan.cardioMin < 45) {
        plan.cardioMin += 5;
        say('הליכות של ' + plan.cardioMin + ' דקות', 'ביקשת יותר. מוסיפים 5 דקות לכל הליכה.');
      }
    } else if (a.walks === 'ok' && stats && stats.walksPlan > 0 && stats.walksDone >= stats.walksPlan &&
               plan.cardioMin < 40 && a.energy !== 'low' && !has(pains, 'knee')) {
      plan.cardioMin += 5;
      say('הליכות של ' + plan.cardioMin + ' דקות', 'עמדת בכל ההליכות השבוע. מוסיפים 5 דקות.');
    }

    /* 5. שינה ואנרגיה */
    var sleptLittle = a.sleep === 'little' || (stats && stats.sleepN >= 3 && stats.sleepAvg < plan.sleepHours - 1);
    if (sleptLittle) {
      focusHint = 'sleep';
      say('למיטה עד ' + L.bedtime(plan), 'שינה קצרה מעלה את התיאבון למתוק ומאטה את ההתאוששות. מתחילים להירגע ב-' + L.winddown(plan) + ', בלי מסכים.');
    }
    if ((a.energy === 'low' || has(didnt, 'tired')) && !holdSaid) {
      hold = true; holdSaid = true;
      say('לא מעלים עומס השבוע', 'אנרגיה נמוכה היא סימן להאט. נשארים על אותם משקלים ומתמקדים בשינה ובאוכל.');
    } else if (a.energy === 'low' || has(didnt, 'tired')) hold = true;

    /* 6. תזונה */
    function slot(id) { for (var i = 0; i < plan.slots.length; i++) if (plan.slots[i].id === id) return plan.slots[i]; return null; }
    if (a.menuEase === 'hard') {
      if (plan.menuMode !== 'simple') {
        plan.menuMode = 'simple'; plan.menu = clone(D.MENU_SIMPLE);
        say('עברנו לתפריט פשוט', 'פחות החלטות: אותה ארוחת בוקר כל יום, ומעט אפשרויות לצהריים ולערב.');
      }
    } else if (a.menuEase === 'easy' && plan.menuMode === 'simple') {
      plan.menuMode = 'varied'; plan.menu = clone(D.MENU);
      say('חזרנו לתפריט המגוון', 'התפריט הפשוט כבר קל. מוסיפים גיוון.');
    }
    if (has(didnt, 'taste')) {
      plan.menu = L.rotateMenu(plan);
      say('רעננו את התפריט', 'החלפנו את המנות לאחרות. כל מנה אפשר להחליף בלחיצה, ואפשר גם להוסיף מנות משלכם.');
    }
    if (a.hunger === 'hungry') {
      var s1 = slot('snack1'), s2 = slot('snack2');
      if (s1) s1.on = true; if (s2) s2.on = true;
      plan.portion = 'plus';
      say('מנת חלבון וירקות גדולה יותר, ושתי ארוחות ביניים', 'רעב רב מקשה להתמיד. מוסיפים נפח ושובע בלי להוסיף סוכר.');
    } else if (a.hunger === 'full' || has(didnt, 'noAppetite')) {
      var sn = slot('snack1');
      if (sn) sn.on = false;
      plan.portion = 'small';
      say('שלוש ארוחות קטנות וארוחת ביניים אחת', 'כשקשה לסיים ארוחות, מקטינים את המנות ומתחילים תמיד מהחלבון.');
    } else if (a.hunger === 'ok' && plan.portion !== 'normal') {
      plan.portion = 'normal';
    }
    if (has(didnt, 'sweets')) {
      var tr = slot('treat');
      if (tr && !tr.on) {
        tr.on = true;
        say('הוספנו ״מתוק מתוכנן״ אחרי ארוחת הערב', 'מתוק קטן ומתוכנן עדיף על מאבק שנגמר בחבילת עוגיות.');
      }
    }
    if (has(didnt, 'snacking')) {
      var sa = slot('snack2');
      if (sa) sa.on = true;
      plan.menu.forEach(function (dayMenu, i) { dayMenu.snack2 = i % 2 ? 's5' : 's2'; });
      say('ארוחת אחר הצהריים עם חלבון', 'נשנושים מגיעים כשעובר יותר מדי זמן בלי אוכל. יוגורט חלבון או ביצה קשה סוגרים את הפער.');
    }
    if (has(didnt, 'noTime')) {
      if (!plan.short && wf !== 'easy') {
        plan.short = true;
        say('אימון קצר: 5 תרגילים, כ-25 דקות', 'כשאין זמן, אימון קצר עדיף על אימון שלא קורה.');
      }
      if (!plan.quick) {
        plan.quick = true;
        plan.menu = L.quickMenu(plan);
        say('מנות מהירות בתפריט', 'החלפנו את ארוחות הצהריים והערב למנות שמכינים ב-10 דקות.');
      }
    }
    if (has(didnt, 'eatingOut') && !has(plan.tips, 'eatingOut')) {
      plan.tips.push('eatingOut');
      say('הוספנו כללים לאכילה בחוץ', 'ארבעה כללים קצרים, מופיעים בעמוד התזונה.');
    }
    if (has(didnt, 'workFood') && !plan.workSimple) {
      plan.workSimple = true;
      say('אוכל פשוט יותר לימי העבודה', 'בימי עבודה התפריט יציע רק מנות שמכינים בחמש דקות ואוכלים מקופסה, בלי חימום. אותן שתיים-שלוש מנות, כדי שלא יהיה צריך לחשוב.');
    }
    if (has(didnt, 'forgotWater')) {
      if (!focusHint) focusHint = 'water';
      say('כוס מים עם כל ארוחה', 'הדרך הפשוטה לזכור: כוס לפני כל ארוחה, וכוס ליד המיטה לבוקר.');
    }
    if (has(didnt, 'forgotLog')) {
      say('מסמנים פעם ביום, בערב', 'לא חייבים לסמן בזמן אמת. דקה אחת לפני השינה מספיקה.');
    }

    /* 7. קצב הירידה במשקל */
    var ws = profile.metrics.filter(function (m) { return m.weight != null && L.diffDays(m.date, today) <= 21; });
    if (ws.length >= 2) {
      var span = Math.max(1, L.diffDays(ws[0].date, ws[ws.length - 1].date)) / 7;
      var rate = (ws[ws.length - 1].weight - ws[0].weight) / span;
      if (span >= 1 && rate < -1) {
        var sp = slot('snack2');
        if (sp) sp.on = true;
        say('הירידה במשקל מהירה מדי', 'יותר מקילו בשבוע בא על חשבון השריר. מוודאים שאוכלים את כל הארוחות, כולל ארוחת ביניים עם חלבון.');
      }
    }

    plan.hold = hold;
    plan.focus = a.focus || focusHint || plan.focus || null;
    if (!ch.length) say('התוכנית נשארת כמו שהיא', 'מה שעובד, לא מחליפים. ממשיכים באותו קצב.');
    return { plan: plan, changes: ch };
  };

  /* מחליף כל מנה בתפריט לזו שאחריה ברשימה */
  L.rotateMenu = function (plan) {
    return plan.menu.map(function (dayMenu) {
      var out = {};
      Object.keys(dayMenu).forEach(function (slotId) {
        var list = L.mealOptions(plan, slotId), idx = -1;
        for (var i = 0; i < list.length; i++) if (list[i].id === dayMenu[slotId]) idx = i;
        out[slotId] = list.length ? list[(idx + 1) % list.length].id : dayMenu[slotId];
      });
      return out;
    });
  };

  L.quickMenu = function (plan) {
    return plan.menu.map(function (dayMenu, d) {
      var out = clone(dayMenu);
      ['lunch', 'dinner'].forEach(function (slotId) {
        var cur = L.mealById(plan, slotId, dayMenu[slotId]);
        if (cur && has(cur.tags, 'quick')) return;
        var quick = L.mealOptions(plan, slotId).filter(function (m) { return has(m.tags, 'quick'); });
        if (quick.length) out[slotId] = quick[d % quick.length].id;
      });
      return out;
    });
  };

  /* ---------- הישגים ---------- */
  L.earnedBadges = function (profile, today) {
    var got = {}, w = profile.workouts.length, walks = 0, waterDays = 0, sleepDays = 0, mealsDay = false;
    var slots = L.slotsOn(profile.plan).length;
    Object.keys(profile.days).forEach(function (d) {
      var day = profile.days[d];
      if (day.walk && day.walk.min > 0) walks++;
      if ((day.water || 0) >= profile.plan.water) waterDays++;
      if (day.sleep != null && day.sleep >= profile.plan.sleepHours - 0.5) sleepDays++;
      if (day.meals && slots) {
        var n = Object.keys(day.meals).filter(function (k) { return day.meals[k] && day.meals[k].done; }).length;
        if (n >= slots) mealsDay = true;
      }
    });
    var streak = L.streak(profile, today);
    if (w >= 1) got.first_workout = 1;
    if (w >= 3) got.w3 = 1;
    if (w >= 10) got.w10 = 1;
    if (w >= 25) got.w25 = 1;
    if (walks >= 5) got.walk5 = 1;
    if (walks >= 20) got.walk20 = 1;
    if (streak >= 3) got.streak3 = 1;
    if (streak >= 7) got.streak7 = 1;
    if (streak >= 21) got.streak21 = 1;
    if (mealsDay) got.meals_day = 1;
    if (waterDays >= 7) got.water7 = 1;
    if (sleepDays >= 5) got.sleep5 = 1;
    if (profile.metrics.length >= 1) got.measure1 = 1;
    var f = L.firstMetric(profile, 'waist'), l = L.lastMetric(profile, 'waist');
    if (f && l && f.waist - l.waist >= 2) got.waist2 = 1;
    if (f && l && f.waist - l.waist >= 5) got.waist5 = 1;
    var wr = L.waistRatio(profile);
    if (wr && wr.ratio != null && wr.ratio < 0.5) got.half = 1;
    if (profile.checkins.length >= 1) got.checkin1 = 1;
    if (profile.checkins.length >= 4) got.checkin4 = 1;
    return got;
  };

  /* מוסיף הישגים חדשים לפרופיל ומחזיר את החדשים */
  L.awardBadges = function (profile, today) {
    var got = L.earnedBadges(profile, today), fresh = [];
    Object.keys(got).forEach(function (id) {
      if (!profile.badges[id]) { profile.badges[id] = today; fresh.push(id); }
    });
    return fresh;
  };

  /* ---------- תזכורות ---------- */
  L.LEADS = [0, 5, 10, 15, 30, 60];
  L.leadText = function (lead) {
    return !lead ? 'בזמן' : lead === 60 ? 'שעה לפני' : lead + ' דקות לפני';
  };

  /* משך משוער של אימון כוח, בדקות */
  L.estimateMin = function (plan, list) {
    var sec = D.WARMUP.sec + D.COOLDOWN.sec;
    sec += list.length * (plan.sets * (45 + plan.restSec) + 45);
    return Math.max(15, Math.round(sec / 60 / 5) * 5);
  };

  /* התזכורות של יום מסוים, לפי התוכנית של אותו יום (כולל יום עבודה).
     min = השעה של הדבר עצמו בדקות מחצות (שינה אחרי חצות: מעל 1440), fire = מתי מזכירים. */
  L.reminders = function (profile, date, opts) {
    var r = profile.reminders || L.newReminders(), plan = profile.plan, day = L.day(profile, date), out = [];
    var plain = !!(opts && opts.plain), today = (opts && opts.today) || L.today();
    var dp = L.dayPlan(profile, date), tm = L.addDays(date, 1);
    function add(o) {
      o.lead = o.lead || 0;
      o.fire = Math.max(0, o.min - o.lead);
      o.time = L.fromMin(o.min); o.at = L.fromMin(o.fire);
      o.note = [o.pre, o.detail].filter(Boolean).join(' · ');
      if (!o.text) o.text = o.title + ' ב-' + o.time;
      if (plain) o.done = false;
      out.push(o);
    }
    if (r.meals.on) {
      L.daySlots(profile, date).forEach(function (s) {
        if (r.meals.off && r.meals.off[s.id]) return;
        var m = (day.meals || {})[s.id], meal = L.dayMeal(profile, date, s.id);
        add({ id: 'meal:' + s.id, kind: 'meal', slot: s.id, min: L.toMin(s.time), lead: r.meals.lead, dur: 20, title: s.name,
          pre: s.place === 'work' ? 'בעבודה' : '', detail: meal ? meal.title : '', tab: 'today', done: !!(m && m.done) });
      });
    }
    if (r.workout.on && dp.strength) {
      var list = L.sessionList(plan, L.nextKey(profile));
      add({ id: 'workout', kind: 'workout', min: L.toMin(dp.trainTime), lead: r.workout.lead, dur: L.estimateMin(plan, list), title: 'אימון כוח',
        detail: list.length + ' תרגילים, כ-' + L.estimateMin(plan, list) + ' דקות. נעליים ובקבוק מים.', tab: 'workout', done: !!L.workoutOn(profile, date) });
    }
    if (r.walk.on && dp.cardio) {
      add({ id: 'walk', kind: 'walk', min: L.toMin(dp.walkTime), lead: r.walk.lead, dur: dp.cardioMin, title: 'הליכה',
        detail: dp.cardioMin + ' דקות, ' + (dp.walkShort ? 'אחרי ארוחת הצהריים' : 'בקצב שאפשר לדבר בו'), tab: 'today', done: !!(day.walk && day.walk.min > 0) });
    }
    if (r.pack.on && L.workDay(profile, tm).on) {
      var pack = L.packList(profile, tm);
      if (pack.length) {
        var wd = L.workDay(profile, date), pt = L.toMin(r.pack.time);
        if (wd.on) pt = Math.max(pt, wd.e + 30);
        add({ id: 'pack', kind: 'pack', min: Math.min(pt, 1435), dur: 15, title: 'אוכל למחר', text: 'מחר עובדים: מכינים אוכל לקחת',
          detail: pack.map(function (x) { return x.meal ? x.meal.title : x.slot.name; }).join(', '), tab: 'today', done: false });
      }
    }
    if (r.sleep.on) {
      var tn = L.tonight(profile, date), bed = L.toMin(tn.bed);
      if (bed < 12 * 60) bed += 1440;
      add({ id: 'sleep', kind: 'sleep', min: bed, lead: r.sleep.lead, dur: 15, title: 'שעת שינה', text: 'למיטה ב-' + tn.bed,
        detail: 'קימה ב-' + tn.wake + ', ' + L.num(tn.hours) + ' שעות שינה', tab: 'today', done: false });
    }
    if (r.measure.on && L.dow(date) === r.measure.dow) {
      add({ id: 'measure', kind: 'measure', min: L.toMin(r.measure.time), dur: 10, title: 'מדידה שבועית',
        detail: 'משקל והיקף מותניים, לפני האוכל והשתייה', tab: 'metrics',
        done: profile.metrics.some(function (m) { return m.date === date; }) });
    }
    if (r.checkin.on && L.dow(date) === r.checkin.dow) {
      add({ id: 'checkin', kind: 'checkin', min: L.toMin(r.checkin.time), dur: 10, title: 'סיכום השבוע',
        detail: 'שתי דקות של שאלות, והתוכנית מתעדכנת', tab: 'week', done: date <= today && !L.checkinTarget(profile, date) });
    }
    (r.custom || []).forEach(function (c) {
      if (!c.on || !has(c.days, L.dow(date))) return;
      add({ id: 'c:' + c.id, kind: 'custom', min: L.toMin(c.time), dur: 10, title: c.title, detail: '', tab: 'today', done: false });
    });
    out.sort(function (a, b) { return a.fire - b.fire || a.min - b.min; });
    return out;
  };

  /* מה צריך להזכיר ברגע זה: מרגע התזכורת ועד grace דקות אחרי השעה עצמה, ורק מה שעוד לא בוצע ולא הוצג */
  L.remindersDue = function (profile, today, nowMin, fired, grace) {
    var out = [];
    [[today, 0], [L.addDays(today, -1), 1440]].forEach(function (x) {
      L.reminders(profile, x[0], { today: today }).forEach(function (it) {
        var key = x[0] + '|' + profile.id + '|' + it.id;
        if (it.done || nowMin < it.fire - x[1] || nowMin > it.min - x[1] + grace || (fired && fired[key])) return;
        it.key = key; it.date = x[0];
        out.push(it);
      });
    });
    return out;
  };

  /* ---------- יומן (קובץ ics) ---------- */
  var BYDAY = ['SU', 'MO', 'TU', 'WE', 'TH', 'FR', 'SA'];
  var CAL_GENERIC = { meal: 'המנה של היום מופיעה באפליקציה', pack: 'מה מכינים מופיע באפליקציה' };

  /* האירועים ליומן.
     week: שבעת הימים הקרובים, יום אחרי יום, כולל ימי העבודה שסומנו.
     month / always: אירועים שחוזרים כל שבוע לפי השבוע הקבוע, לארבעה שבועות או בלי תאריך סיום. */
  L.calendarEvents = function (profile, opts) {
    var range = opts.range || 'month', from = opts.from, nowMin = opts.nowMin == null ? -1 : opts.nowMin, out = [], i;
    function slug(id) { return String(id).replace(/[^A-Za-z0-9]+/g, '-'); }
    if (range === 'week') {
      for (i = 0; i < 7; i++) {
        var date = L.addDays(from, i);
        L.reminders(profile, date, { today: from }).forEach(function (it) {
          if (it.done || (i === 0 && it.min <= nowMin)) return;
          out.push({ uid: 'd-' + date + '-' + slug(it.id), date: it.min >= 1440 ? L.addDays(date, 1) : date, min: it.min % 1440,
            dur: it.dur, lead: it.lead, title: it.title, note: it.note, days: null, count: 0 });
        });
      }
      return out;
    }
    /* השבוע הקבוע: בלי מה שסומן לימים מסוימים ובלי מה שכבר בוצע */
    var tpl = {}, groups = {}, order = [];
    Object.keys(profile).forEach(function (k) { tpl[k] = profile[k]; });
    tpl.days = {}; tpl.workouts = []; tpl.metrics = [];
    for (i = 0; i < 7; i++) {
      var d0 = L.addDays(from, i);
      L.reminders(tpl, d0, { plain: true, today: from }).forEach(function (it) {
        var d = it.min >= 1440 ? L.addDays(d0, 1) : d0, min = it.min % 1440;
        if (d === from && min <= nowMin) d = L.addDays(d, 7);
        var key = it.id + '|' + min, g = groups[key];
        if (!g) {
          g = groups[key] = { uid: 'r-' + slug(it.id) + '-' + L.fromMin(min).replace(':', ''), date: d, min: min, dur: it.dur, lead: it.lead,
            title: it.title, kind: it.kind, pre: it.pre, details: [], days: [], count: 0 };
          order.push(key);
        }
        if (d < g.date) g.date = d;
        g.days.push(L.dow(d)); g.details.push(it.detail || '');
        if (it.pre !== g.pre) g.pre = '';
      });
    }
    order.forEach(function (key) {
      var g = groups[key], same = g.details.every(function (x) { return x === g.details[0]; });
      var detail = same ? g.details[0] : (CAL_GENERIC[g.kind] || g.details[0]);
      g.days.sort();
      out.push({ uid: g.uid, date: g.date, min: g.min, dur: g.dur, lead: g.lead, title: g.title,
        note: [g.pre, detail].filter(Boolean).join(' · '), days: g.days, count: range === 'month' ? 4 * g.days.length : 0 });
    });
    out.sort(function (a, b) { return a.min - b.min; });
    return out;
  };

  function icsText(s) {
    return String(s).replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
  }
  /* שורה ביומן לא עוברת 75 בתים. עברית היא שני בתים לאות, ולכן סופרים בתים ולא תווים. */
  function icsFold(line) {
    var out = '', len = 0;
    for (var i = 0; i < line.length; i++) {
      var cp = line.codePointAt(i), wide = cp > 0xFFFF, n = cp < 0x80 ? 1 : cp < 0x800 ? 2 : cp < 0x10000 ? 3 : 4;
      if (len + n > 75) { out += '\r\n '; len = 1; }
      out += wide ? line.substr(i, 2) : line.charAt(i);
      len += n;
      if (wide) i++;
    }
    return out;
  }
  function icsStamp(date, min) {
    if (min >= 1440) { date = L.addDays(date, Math.floor(min / 1440)); min = min % 1440; }
    return date.replace(/-/g, '') + 'T' + pad(Math.floor(min / 60)) + pad(min % 60) + '00';
  }

  /* קובץ היומן. השעות ״צפות״ (בלי אזור זמן), כלומר לפי השעון של הטלפון, גם כשעוברים לשעון קיץ. */
  L.ics = function (events, opts) {
    var lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Tzaad Tzaad//Reminders//HE', 'CALSCALE:GREGORIAN', 'METHOD:PUBLISH',
      'X-WR-CALNAME:' + icsText(opts.name)];
    events.forEach(function (e) {
      lines.push('BEGIN:VEVENT',
        'UID:tz-' + opts.pid + '-' + e.uid + '@tzaad-tzaad',
        'DTSTAMP:' + opts.stamp,
        'SEQUENCE:' + (opts.seq || 0),
        'DTSTART:' + icsStamp(e.date, e.min),
        'DTEND:' + icsStamp(e.date, e.min + Math.max(5, e.dur || 10)));
      if (e.days && e.days.length) {
        lines.push('RRULE:FREQ=WEEKLY;' + (e.count ? 'COUNT=' + e.count + ';' : '') + 'WKST=SU;BYDAY=' +
          e.days.map(function (d) { return BYDAY[d]; }).join(','));
      }
      lines.push('SUMMARY:' + icsText(e.title));
      lines.push('DESCRIPTION:' + icsText((e.note ? e.note + '\n' : '') + 'תזכורת מהאפליקציה ״צעד צעד״'));
      lines.push('CATEGORIES:' + icsText('צעד צעד'), 'TRANSP:TRANSPARENT',
        'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + icsText(e.title),
        'TRIGGER:' + (e.lead ? '-PT' + e.lead + 'M' : 'PT0M'), 'END:VALARM', 'END:VEVENT');
    });
    lines.push('END:VCALENDAR');
    return lines.map(icsFold).join('\r\n') + '\r\n';
  };

  /* ---------- מוטיבציה ---------- */
  L.greeting = function (hour) {
    if (hour >= 5 && hour < 12) return 'בוקר טוב';
    if (hour >= 12 && hour < 17) return 'צהריים טובים';
    if (hour >= 17 && hour < 22) return 'ערב טוב';
    return 'לילה טוב';
  };

  L.quote = function (profile, date) {
    var seed = L.diffDays('2024-01-01', date) + (profile.id === 'eli' ? 0 : 11);
    return D.QUOTES[((seed % D.QUOTES.length) + D.QUOTES.length) % D.QUOTES.length];
  };

  /* שורת המאמן: משפט אחד שמתאים למצב של היום */
  L.coach = function (profile, date) {
    var p = profile.plan, sc = L.dayScore(profile, date), dp = L.dayPlan(profile, date), st = L.streak(profile, date);
    var w = L.workoutOn(profile, date), day = L.day(profile, date);
    if (sc.total && sc.done === sc.total) return 'יום מלא. כל המשימות בוצעו.';
    if (w) return 'אימון הכוח של היום מאחוריך. עכשיו חלבון, מים ושינה טובה.';
    var wd = dp.work;
    if (dp.strength && wd.on) return 'יום עבודה, ואחריו אימון כוח ב-' + dp.trainTime + '. ' + (p.short ? 'כ-25 דקות' : 'גם אימון קצר נחשב') + '.';
    if (dp.strength) return 'היום אימון כוח. ' + (p.short ? 'כ-25 דקות' : 'כ-40 דקות') + ', וזה מאחוריך.';
    if (wd.on && dp.movedTo != null) return 'יום עבודה ארוך. אימון הכוח עבר ל' + dayName(dp.movedTo) + ', והיום מתרכזים באוכל ובמים.';
    if (dp.makeup && !wd.on) return 'אימון הכוח של השבוע עוד מחכה. אפשר להשלים אותו היום.';
    if (dp.cardio && !(day.walk && day.walk.min > 0)) {
      return dp.walkShort ? 'יום עבודה ארוך. 10 דקות הליכה אחרי ארוחת הצהריים עושות את שלהן.'
        : 'היום הליכה של ' + dp.cardioMin + ' דקות, בקצב שאפשר לדבר בו.';
    }
    if (wd.on) return 'יום עבודה. האוכל ארוז, בקבוק מים ליד, ואוכלים בשעות שנקבעו.';
    if (st >= 3) return st + ' ימים ברצף. ממשיכים את השרשרת.';
    if (!dp.cardio) return 'יום מנוחה מאימונים. האוכל, המים והשינה עושים היום את העבודה.';
    return L.quote(profile, date);
  };

  root.TZ = root.TZ || {};
  root.TZ.logic = L;
  if (isNode) module.exports = L;
})(typeof globalThis !== 'undefined' ? globalThis : this);
