/* בדיקות ללוגיקה. הרצה: node tests/logic.test.js */
'use strict';
const assert = require('assert');
const D = require('../js/data.js');
const L = require('../js/logic.js');

let passed = 0;
function test(name, fn) {
  try { fn(); passed++; console.log('  ok  ' + name); }
  catch (e) { console.error('FAIL  ' + name + '\n      ' + e.message); process.exitCode = 1; }
}
const SUN = '2026-12-20'; // יום ראשון
/* פרופיל בסיס בלי ימי עבודה קבועים. ימי העבודה נבדקים בנפרד למטה. */
function profile() { const p = L.newProfile('eli', 'אלי', 'm', 'teal', SUN); p.work.days = []; return p; }
function eli() { return L.newProfile('eli', 'אלי', 'm', 'teal', SUN); }
function sigalit() { return L.newProfile('sigalit', 'סיגלית', 'f', 'berry', SUN); }
function slotMap(p, date) { const o = {}; L.daySlots(p, date).forEach(x => { o[x.id] = x; }); return o; }
function logWorkout(p, date, key, exId, w, reps, feel) {
  p.workouts.push({ date: date, key: key || 'A', items: [{ ex: exId || 'db_bench', feel: feel || 'right',
    sets: reps.map(r => ({ w: w, r: r, done: true })) }] });
}

test('dates: week starts on Sunday', () => {
  assert.strictEqual(L.dow(SUN), 0);
  assert.strictEqual(L.weekStart('2026-12-24'), SUN);
  assert.strictEqual(L.addDays(SUN, 7), '2026-12-27');
  assert.strictEqual(L.diffDays(SUN, '2027-01-03'), 14);
  assert.strictEqual(L.fromMin(L.toMin('06:30') - 450), '23:00');
});

test('every exercise in the templates exists and has cues', () => {
  Object.keys(D.TEMPLATES).forEach(level => ['A', 'B'].forEach(k => D.TEMPLATES[level][k].forEach(id => {
    const ex = D.EXERCISES[id];
    assert.ok(ex, 'missing exercise ' + id);
    assert.ok(ex.cues.length >= 3 && ex.watch, 'cues for ' + id);
    if (ex.track === 'wr' || ex.track === 'wt') assert.ok(ex.start && ex.start.length === 2, 'start weight for ' + id);
  })));
  Object.keys(D.EXERCISES).forEach(id => Object.values(D.EXERCISES[id].sub || {}).forEach(alts =>
    alts.forEach(a => assert.ok(D.EXERCISES[a], 'missing substitute ' + a + ' for ' + id))));
});

test('every menu entry points at a real meal', () => {
  [D.MENU, D.MENU_SIMPLE].forEach(menu => {
    assert.strictEqual(menu.length, 7);
    menu.forEach(day => Object.keys(day).forEach(slot =>
      assert.ok(D.MEALS[slot].some(m => m.id === day[slot]), slot + ' ' + day[slot])));
  });
});

test('new plan: one strength workout a week, stage 1', () => {
  const p = profile();
  assert.deepStrictEqual(p.plan.strengthDays, [0]);
  assert.strictEqual(p.plan.sets, 2);
  assert.strictEqual(L.nextKey(p), 'A');
  assert.strictEqual(L.sessionList(p.plan, 'A').length, 6);
});

test('short workout keeps first four and last', () => {
  const p = profile(); p.plan.short = true;
  const list = L.sessionList(p.plan, 'A');
  assert.deepStrictEqual(list, ['sit_stand', 'db_bench', 'lat_pulldown', 'seated_row', 'dead_bug']);
});

test('pain substitutions never leave a stressing exercise or duplicates', () => {
  ['knee', 'back', 'shoulder'].forEach(region => [1, 2, 3].forEach(level => {
    const w = L.buildWorkouts(level, [region]);
    ['A', 'B'].forEach(k => {
      assert.ok(w[k].length >= 4, region + ' level ' + level + ' ' + k + ' too short: ' + w[k]);
      assert.strictEqual(new Set(w[k]).size, w[k].length, 'duplicates in ' + w[k]);
      w[k].forEach(id => assert.ok(!(D.EXERCISES[id].sub || {})[region], id + ' still stresses ' + region));
    });
  }));
});

test('target: first time uses starting weight by gender', () => {
  const p = profile();
  assert.strictEqual(L.target(p, 'db_bench').w, 5);
  p.gender = 'f';
  assert.strictEqual(L.target(p, 'db_bench').w, 3);
});

test('target: all reps hit -> weight goes up; hard -> stays', () => {
  const p = profile();
  logWorkout(p, SUN, 'A', 'db_bench', 5, [12, 12], 'right');
  assert.strictEqual(L.target(p, 'db_bench').w, 6);
  const q = profile();
  logWorkout(q, SUN, 'A', 'db_bench', 5, [12, 12], 'hard');
  assert.strictEqual(L.target(q, 'db_bench').w, 5);
  const r = profile();
  logWorkout(r, SUN, 'A', 'db_bench', 5, [11, 10], 'right');
  assert.strictEqual(L.target(r, 'db_bench').w, 5);
  const s = profile(); s.plan.hold = true;
  logWorkout(s, SUN, 'A', 'db_bench', 5, [12, 12], 'easy');
  assert.strictEqual(L.target(s, 'db_bench').w, 5);
});

test('day tasks: strength day has a workout, walk day a walk', () => {
  const p = profile();
  assert.ok(L.dayTasks(p, SUN).some(t => t.kind === 'workout'));
  assert.ok(L.dayTasks(p, '2026-12-22').some(t => t.kind === 'walk'));
  assert.ok(!L.dayTasks(p, '2026-12-21').some(t => t.kind === 'walk' || t.kind === 'workout'));
  assert.strictEqual(L.dayTasks(p, SUN).filter(t => t.kind === 'meal').length, 5);
});

test('missed strength workout can be made up later in the week', () => {
  const p = profile();
  assert.strictEqual(L.dayPlan(p, '2026-12-21').makeup, true);
  logWorkout(p, SUN, 'A', 'db_bench', 5, [12, 12]);
  assert.strictEqual(L.dayPlan(p, '2026-12-21').makeup, false);
});

test('streak counts consecutive active days', () => {
  const p = profile();
  [SUN, '2026-12-21', '2026-12-22'].forEach(d => {
    p.days[d] = { sleep: 7.5, water: 8, meals: { breakfast: { done: true }, lunch: { done: true }, dinner: { done: true } } };
  });
  assert.strictEqual(L.streak(p, '2026-12-22'), 3);
  assert.strictEqual(L.streak(p, '2026-12-23'), 3); // היום עוד לא נגמר
  assert.strictEqual(L.streak(p, '2026-12-24'), 0);
});

test('week stats', () => {
  const p = profile();
  logWorkout(p, SUN, 'A', 'db_bench', 5, [12, 12]);
  p.days['2026-12-22'] = { walk: { min: 20 }, sleep: 7, water: 8 };
  p.days['2026-12-24'] = { walk: { min: 25 }, sleep: 8 };
  const s = L.weekStats(p, SUN, '2026-12-26');
  assert.strictEqual(s.strengthDone, 1); assert.strictEqual(s.strengthPlan, 1);
  assert.strictEqual(s.walksDone, 2); assert.strictEqual(s.walksPlan, 2);
  assert.strictEqual(s.walkMin, 45);
  assert.strictEqual(s.sleepAvg, 7.5);
  assert.strictEqual(s.mealsPlan, 35);
});

test('check-in opens on Friday of the first week', () => {
  const p = profile();
  assert.strictEqual(L.checkinTarget(p, '2026-12-23'), null);
  assert.strictEqual(L.checkinTarget(p, '2026-12-25'), SUN);
  assert.strictEqual(L.checkinTarget(p, '2026-12-28'), SUN);
  p.checkins.push({ ws: SUN, answers: {} });
  assert.strictEqual(L.checkinTarget(p, '2026-12-28'), null);
  assert.strictEqual(L.checkinTarget(p, '2027-01-01'), '2026-12-27');
});

test('adapt: too hard -> longer rest, shorter workout, weights held', () => {
  const p = profile();
  const r = L.adapt(p, { workoutFeel: 'hard', pain: ['none'] }, null, '2026-12-26');
  assert.strictEqual(r.plan.restSec, 120);
  assert.strictEqual(r.plan.short, true);
  assert.strictEqual(r.plan.hold, true);
  assert.ok(r.changes.length >= 2);
});

test('adapt: easy after two workouts -> next stage (3 sets)', () => {
  const p = profile();
  logWorkout(p, SUN, 'A', 'db_bench', 5, [12, 12]);
  logWorkout(p, '2026-12-27', 'A', 'db_bench', 6, [12, 12]);
  const r = L.adapt(p, { workoutFeel: 'easy', pain: ['none'] }, null, '2026-12-30');
  assert.strictEqual(r.plan.stage, 1);
  assert.strictEqual(r.plan.sets, 3);
  const one = profile();
  logWorkout(one, SUN, 'A', 'db_bench', 5, [12, 12]);
  assert.strictEqual(L.adapt(one, { workoutFeel: 'easy' }, null, '2026-12-26').plan.stage, 0);
});

test('adapt: level change swaps in the new exercise list', () => {
  const p = profile();
  L.setStage(p.plan, 1, SUN);
  logWorkout(p, SUN, 'A', 'db_bench', 5, [12, 12]);
  logWorkout(p, '2026-12-27', 'A', 'db_bench', 6, [12, 12]);
  const r = L.adapt(p, { workoutFeel: 'easy' }, null, '2026-12-30');
  assert.strictEqual(r.plan.stage, 2);
  assert.ok(r.plan.workouts.A.includes('goblet_box'));
});

test('adapt: asking for more workouts needs three done first', () => {
  const p = profile();
  let r = L.adapt(p, { workoutFeel: 'right', freq: 'more' }, null, '2026-12-26');
  assert.deepStrictEqual(r.plan.strengthDays, [0]);
  for (let i = 0; i < 3; i++) logWorkout(p, L.addDays(SUN, i * 7), 'A', 'db_bench', 5, [10, 10]);
  r = L.adapt(p, { workoutFeel: 'right', freq: 'more' }, null, '2027-01-08');
  assert.strictEqual(r.plan.strengthDays.length, 2);
  const added = r.plan.strengthDays.find(d => d !== 0);
  assert.ok(added >= 2 && added <= 5, 'second day should be mid-week, got ' + added);
  assert.ok(!r.plan.cardioDays.includes(added));
});

test('adapt: knee pain swaps squats and holds weights; clears after two quiet weeks', () => {
  const p = profile();
  let r = L.adapt(p, { workoutFeel: 'right', pain: ['knee'] }, null, '2026-12-26');
  assert.deepStrictEqual(r.plan.avoid, ['knee']);
  assert.ok(!r.plan.workouts.A.includes('sit_stand'));
  assert.strictEqual(r.plan.hold, true);
  p.plan = r.plan; p.checkins.push({ ws: SUN, answers: { pain: ['knee'] } });
  r = L.adapt(p, { workoutFeel: 'right', pain: ['none'] }, null, '2027-01-02');
  assert.deepStrictEqual(r.plan.avoid, ['knee']);
  p.plan = r.plan;
  r = L.adapt(p, { workoutFeel: 'right', pain: ['none'] }, null, '2027-01-09');
  assert.deepStrictEqual(r.plan.avoid, []);
  assert.ok(r.plan.workouts.A.includes('sit_stand'));
});

test('adapt: nutrition answers change slots, menu and portions', () => {
  const p = profile();
  const r = L.adapt(p, { menuEase: 'hard', hunger: 'full', didnt: ['sweets', 'eatingOut'] }, null, '2026-12-26');
  const slot = id => r.plan.slots.find(s => s.id === id);
  assert.strictEqual(r.plan.menuMode, 'simple');
  assert.strictEqual(slot('snack1').on, false);
  assert.strictEqual(slot('treat').on, true);
  assert.strictEqual(r.plan.portion, 'small');
  assert.ok(r.plan.tips.includes('eatingOut'));
  const h = L.adapt(p, { hunger: 'hungry' }, null, '2026-12-26');
  assert.strictEqual(h.plan.portion, 'plus');
});

test('adapt: walks grow by 5 minutes when all were done', () => {
  const p = profile();
  const r = L.adapt(p, { walks: 'ok', energy: 'mid' }, { walksPlan: 2, walksDone: 2 }, '2026-12-26');
  assert.strictEqual(r.plan.cardioMin, 25);
  const less = L.adapt(p, { walks: 'hard' }, { walksPlan: 2, walksDone: 0 }, '2026-12-26');
  assert.strictEqual(less.plan.cardioMin, 15);
});

test('adapt: nothing to change says so, and never mutates the profile', () => {
  const p = profile(), before = JSON.stringify(p);
  const r = L.adapt(p, { workoutFeel: 'right', pain: ['none'], freq: 'ok', walks: 'ok', energy: 'mid', sleep: 'ok', menuEase: 'ok', hunger: 'ok', focus: 'water' }, { walksPlan: 2, walksDone: 1 }, '2026-12-26');
  assert.strictEqual(r.changes.length, 1);
  assert.strictEqual(r.plan.focus, 'water');
  assert.strictEqual(JSON.stringify(p), before);
});

test('quick and rotated menus stay valid', () => {
  const p = profile();
  [L.quickMenu(p.plan), L.rotateMenu(p.plan)].forEach(menu => menu.forEach(day =>
    Object.keys(day).forEach(slot => assert.ok(L.mealById(p.plan, slot, day[slot]), slot + ' ' + day[slot]))));
  L.quickMenu(p.plan).forEach(day => ['lunch', 'dinner'].forEach(slot =>
    assert.ok(L.mealById(p.plan, slot, day[slot]).tags.includes('quick'))));
});

test('badges', () => {
  const p = profile();
  logWorkout(p, SUN, 'A', 'db_bench', 5, [12, 12]);
  p.metrics.push({ date: SUN, waist: 100 }, { date: '2027-01-10', waist: 97.5 });
  const fresh = L.awardBadges(p, '2027-01-10');
  assert.ok(fresh.includes('first_workout') && fresh.includes('measure1') && fresh.includes('waist2'));
  assert.deepStrictEqual(L.awardBadges(p, '2027-01-10'), []);
});

test('protein servings scale with weight', () => {
  const p = profile();
  assert.strictEqual(L.proteinServings(p), 4);
  p.metrics.push({ date: SUN, weight: 95 });
  assert.strictEqual(L.proteinServings(p), 5);
});

test('dumbbell suggestions never go above 20 kg', () => {
  const p = profile();
  logWorkout(p, SUN, 'A', 'db_bench', 20, [12, 12], 'easy');
  const t = L.target(p, 'db_bench');
  assert.strictEqual(t.w, 20);
  assert.strictEqual(t.maxW, 20);
  assert.strictEqual(L.target(p, 'lat_pulldown').maxW, 200);
});

test('counting in Hebrew', () => {
  assert.strictEqual(L.cnt(1, 'הליכה אחת', 'הליכות'), 'הליכה אחת');
  assert.strictEqual(L.cnt(3, 'הליכה אחת', 'הליכות'), '3 הליכות');
});

/* ---------- ימי עבודה ---------- */
const MON = '2026-12-21', TUE = '2026-12-22', FRI = '2026-12-25', SAT = '2026-12-26';

test('work: regular days by default, and a day can be overridden either way', () => {
  const p = eli();
  assert.strictEqual(L.workDay(p, SUN).on, true);
  assert.strictEqual(L.workDay(p, SUN).set, false);
  assert.strictEqual(L.workDay(p, FRI).on, false);
  p.days[SUN] = { work: { on: false } };
  p.days[FRI] = { work: { on: true, start: '07:00', end: '13:00' } };
  assert.strictEqual(L.workDay(p, SUN).on, false);
  assert.strictEqual(L.workDay(p, SUN).set, true);
  assert.deepStrictEqual([L.workDay(p, FRI).on, L.workDay(p, FRI).start, L.workDay(p, FRI).end], [true, '07:00', '13:00']);
  const s = sigalit();
  assert.strictEqual(L.workDay(s, SUN).on, false, 'no regular work days until she marks one');
});

test('work: early shift 06:00-18:00 eats at work, dinner at home', () => {
  const p = eli(), m = slotMap(p, SUN);
  assert.deepStrictEqual([m.breakfast.time, m.breakfast.place], ['07:30', 'work']);
  assert.deepStrictEqual([m.lunch.time, m.lunch.place], ['13:30', 'work']);
  assert.strictEqual(m.snack2.place, 'work');
  assert.deepStrictEqual([m.dinner.time, m.dinner.place], ['19:30', 'home']);
  assert.strictEqual(L.wakeTime(p, SUN), '05:00');
  p.days[SUN] = { work: { on: true, start: '06:00', end: '19:00' } };
  assert.deepStrictEqual([slotMap(p, SUN).dinner.time, slotMap(p, SUN).dinner.place], ['19:45', 'home'], 'dinner waits until he is home');
});

test('work: long shift 07:30-21:00 has breakfast at home first and dinner at work', () => {
  const p = sigalit();
  p.days[SUN] = { work: { on: true } };
  const m = slotMap(p, SUN);
  assert.deepStrictEqual([m.breakfast.time, m.breakfast.place], ['07:00', 'home']);
  assert.deepStrictEqual([m.dinner.time, m.dinner.place], ['19:30', 'work']);
  assert.strictEqual(L.packList(p, SUN).length, 4);
  const times = L.daySlots(p, SUN).map(x => L.toMin(x.time));
  assert.deepStrictEqual(times, times.slice().sort((a, b) => a - b));
});

test('work: a day off keeps the regular meal times', () => {
  const p = eli();
  assert.deepStrictEqual(L.daySlots(p, FRI).map(x => x.time), L.slotsOn(p.plan).map(x => x.time));
  assert.ok(L.daySlots(p, FRI).every(x => x.place === null));
  assert.strictEqual(L.wakeTime(p, FRI), p.plan.wake);
});

test('work: every meal eaten at work can be carried in a box', () => {
  [eli(), sigalit()].forEach(p => {
    for (let i = 0; i < 7; i++) {
      const d = L.addDays(SUN, i);
      p.days[d] = { work: { on: true } };
      L.packList(p, d).forEach(x => {
        assert.ok(x.meal && x.meal.tags.indexOf('pack') !== -1 && x.meal.tags.indexOf('out') === -1, d + ' ' + x.slot.id + ' ' + (x.meal && x.meal.id));
      });
    }
  });
  Object.keys(D.MEALS).forEach(slot => assert.ok(D.MEALS[slot].filter(m => m.tags.indexOf('pack') !== -1).length >= 2, slot));
});

test('work: at home the menu meal stays, and a chosen work meal is respected', () => {
  const p = eli();
  assert.strictEqual(L.dayMeal(p, FRI, 'lunch').id, L.plannedMeal(p.plan, FRI, 'lunch').id);
  assert.strictEqual(L.dayMeal(p, SUN, 'dinner').id, L.plannedMeal(p.plan, SUN, 'dinner').id, 'dinner is at home');
  assert.strictEqual(L.plannedMeal(p.plan, TUE, 'lunch').id, 'l2');
  assert.notStrictEqual(L.dayMeal(p, TUE, 'lunch').id, 'l2', 'baked fish is not a work lunch');
  p.plan.workMenu[2] = { lunch: 'l11' };
  assert.strictEqual(L.dayMeal(p, TUE, 'lunch').id, 'l11');
});

test('work: strength moves from a long work day to the next day off', () => {
  const p = eli();
  assert.deepStrictEqual(p.plan.strengthDays, [0]);
  assert.strictEqual(L.dayPlan(p, SUN).strength, false);
  assert.strictEqual(L.dayPlan(p, SUN).movedTo, 5);
  assert.strictEqual(L.dayPlan(p, FRI).strength, true);
  assert.strictEqual(L.dayPlan(p, FRI).from, 0);
  assert.ok(L.dayTasks(p, FRI).some(t => t.kind === 'workout'));
  assert.ok(!L.dayTasks(p, SUN).some(t => t.kind === 'workout'));
  /* מסמן את יום שלישי כיום חופשי: האימון עובר אליו, וההליכה של שלישי עוברת ליום ראשון */
  p.days[TUE] = { work: { on: false } };
  assert.strictEqual(L.dayPlan(p, TUE).strength, true);
  assert.strictEqual(L.dayPlan(p, FRI).strength, false);
  assert.strictEqual(L.dayPlan(p, SUN).cardio, true);
  assert.strictEqual(L.weekStats(p, SUN, SUN).strengthPlan, 1);
  assert.strictEqual(L.weekStats(p, SUN, SUN).walksPlan, 2);
});

test('work: a shift that ends by 17:30 keeps the workout, after work', () => {
  const p = eli();
  p.days[SUN] = { work: { on: true, start: '06:00', end: '17:00' } };
  assert.strictEqual(L.dayPlan(p, SUN).strength, true);
  assert.strictEqual(L.dayPlan(p, SUN).trainTime, '18:00');
  p.plan.trainTime = '07:00';
  assert.strictEqual(L.dayPlan(p, SUN).trainTime, '17:45');
});

test('work: with no free day at all the workout stays put and is flagged', () => {
  const p = eli();
  for (let i = 0; i < 7; i++) p.days[L.addDays(SUN, i)] = { work: { on: true } };
  const dp = L.dayPlan(p, SUN);
  assert.strictEqual(dp.strength, true);
  assert.strictEqual(dp.tight, true);
});

test('work: a workout done on another day covers the planned one', () => {
  const p = eli();
  logWorkout(p, MON, 'A', 'db_bench', 6, [12, 12]);
  assert.strictEqual(L.dayPlan(p, FRI).strength, false);
  assert.strictEqual(L.dayPlan(p, SAT).makeup, false);
  assert.strictEqual(L.weekStats(p, SUN, SAT).strengthDone, 1);
});

test('work: bedtime follows tomorrow, and a late shift cannot be slept around', () => {
  const p = eli();
  const t = L.tonight(p, SUN);                       /* מחר (שני) עובדים מ-06:00 */
  assert.deepStrictEqual([t.wake, t.bed, t.workTomorrow], ['05:00', '21:30', true]);
  assert.strictEqual(L.tonight(p, FRI).wake, '06:30'); /* מחר שבת */
  const s = sigalit();
  s.plan.sleepHours = 9;
  s.days[SUN] = { work: { on: true } };
  s.days[MON] = { work: { on: true } };
  const late = L.tonight(s, SUN);                    /* מסיימת ב-21:00, קמה ב-06:30 */
  assert.deepStrictEqual([late.bed, late.late, late.hours], ['22:30', true, 8]);
});

test('work: the walk shrinks to 10 minutes after lunch on a very long day', () => {
  const s = sigalit();
  s.plan.cardioDays = [1];
  s.days[MON] = { work: { on: true } };
  const dp = L.dayPlan(s, MON);
  assert.deepStrictEqual([dp.cardio, dp.cardioMin, dp.walkShort, dp.walkTime], [true, 10, true, '14:00']);
  delete s.days[MON];
  assert.deepStrictEqual([L.dayPlan(s, MON).cardioMin, L.dayPlan(s, MON).walkShort], [20, false]);
});

test('adapt: trouble with food at work -> only quick boxed meals on work days', () => {
  const p = eli();
  const r = L.adapt(p, { workoutFeel: 'none', pain: [], worked: [], didnt: ['workFood'] }, L.weekStats(p, SUN, SAT), SAT);
  assert.strictEqual(r.plan.workSimple, true);
  assert.ok(r.changes.some(c => /ימי העבודה/.test(c.title)));
  p.plan = r.plan;
  for (let i = 0; i < 5; i++) L.packList(p, L.addDays(SUN, i)).forEach(x => assert.ok(x.meal.tags.indexOf('quick') !== -1, x.meal.id));
});

test('old saved data gets work settings when it loads', () => {
  require('../js/store.js');
  const S = globalThis.TZ.store, old = L.newState(SUN);
  delete old.profiles.eli.work; delete old.profiles.sigalit.work; delete old.profiles.eli.plan.workMenu;
  const st = S.migrate(JSON.parse(JSON.stringify(old)));
  assert.deepStrictEqual(st.profiles.eli.work, L.newWork('eli'));
  assert.deepStrictEqual(st.profiles.sigalit.work.start, '07:30');
  assert.deepStrictEqual(st.profiles.eli.plan.workMenu, {});
});

test('waist-to-height: needs a height, then gives ratio, goal and distance', () => {
  const p = profile();
  assert.strictEqual(L.waistRatio(p), null);
  p.info.height = 175;
  assert.deepStrictEqual(L.waistRatio(p), { height: 175, goal: 87.5, ratio: null });
  p.metrics.push({ date: SUN, waist: 98 });
  let r = L.waistRatio(p);
  assert.deepStrictEqual([L.ratio2(r.ratio), r.zone, r.toGo, r.first], ['0.56', 'up', 10.5, null]);
  p.metrics.push({ date: '2027-01-03', waist: 95.5 });
  r = L.waistRatio(p);
  assert.deepStrictEqual([L.ratio2(r.ratio), r.toGo, L.ratio2(r.first.ratio), r.first.waist], ['0.55', 8, '0.56', 98]);
  assert.ok(!L.earnedBadges(p, '2027-01-03').half);
  p.metrics.push({ date: '2027-06-06', waist: 87.5 });
  assert.deepStrictEqual([L.waistRatio(p).zone, L.waistRatio(p).toGo], ['up', 0.5], 'exactly half is not yet under half');
  p.metrics.push({ date: '2027-07-04', waist: 87 });
  assert.deepStrictEqual([L.waistRatio(p).zone, L.waistRatio(p).toGo], ['ok', 0]);
  assert.strictEqual(L.earnedBadges(p, '2027-07-04').half, 1);
  p.info.height = 150;
  assert.strictEqual(L.waistRatio(p).zone, 'up');
  p.info.height = 140; p.metrics = [{ date: SUN, waist: 90 }];
  assert.strictEqual(L.waistRatio(p).zone, 'high');
});

/* ---------- תזכורות ויומן ---------- */
function rmap(p, date, opts) { const o = {}; L.reminders(p, date, opts || { today: SUN }).forEach(x => { o[x.id] = x; }); return o; }
function unfold(text) { return text.replace(/\r\n /g, '').split('\r\n'); }

test('reminders: a free day follows the plan, each with its own lead time', () => {
  const p = profile();                       // כוח ביום ראשון ב-18:00, הליכה בשלישי וחמישי
  let r = rmap(p, SUN);
  assert.deepStrictEqual([r['meal:breakfast'].time, r['meal:breakfast'].at, r['meal:breakfast'].lead], ['07:30', '07:20', 10]);
  assert.deepStrictEqual([r.workout.time, r.workout.at], ['18:00', '17:30']);
  assert.ok(!r.walk && !r.pack && !r.measure && !r.checkin, 'nothing that does not belong to Sunday');
  assert.deepStrictEqual([r.sleep.time, r.sleep.at, r.sleep.text], ['23:00', '22:30', 'למיטה ב-23:00']);
  assert.ok(!r['meal:treat'], 'a meal that is switched off in the plan is not reminded');
  r = rmap(p, TUE);
  assert.deepStrictEqual([r.walk.time, r.walk.at], ['18:00', '17:45']);
  assert.ok(!r.workout);
  r = rmap(p, FRI);
  assert.deepStrictEqual([r.measure.at, r.checkin.at], ['07:30', '14:00']);
  const order = L.reminders(p, SUN, { today: SUN }).map(x => x.fire);
  assert.deepStrictEqual(order, order.slice().sort((a, b) => a - b), 'sorted by when they fire');
});

test('reminders: editing — off switches, lead times, single meals, own reminders', () => {
  const p = profile(), rem = p.reminders;
  rem.meals.lead = 30; rem.meals.off = { snack1: true };
  rem.workout.on = false; rem.sleep.lead = 0;
  rem.custom.push({ id: 'a', title: 'כדור', time: '21:00', days: [0, 2], on: true }, { id: 'b', title: 'מים', time: '11:00', days: [0], on: false });
  let r = rmap(p, SUN);
  assert.strictEqual(r['meal:lunch'].at, '13:00');
  assert.ok(!r['meal:snack1'] && !r.workout && !r['c:b']);
  assert.strictEqual(r.sleep.at, '23:00');
  assert.deepStrictEqual([r['c:a'].at, r['c:a'].text], ['21:00', 'כדור ב-21:00']);
  assert.ok(!rmap(p, MON)['c:a'], 'only on its days');
  rem.meals.on = false;
  assert.ok(!Object.keys(rmap(p, SUN)).some(k => /^meal:/.test(k)));
  rem.measure.dow = 6; rem.measure.time = '08:15';
  assert.strictEqual(rmap(p, SAT).measure.at, '08:15');
  assert.ok(!rmap(p, FRI).measure);
});

test('reminders: on a work day the times move with the shift, and the workout reminder moves with the workout', () => {
  const p = eli();                            // עובד א׳–ה׳, 06:00–18:00
  let r = rmap(p, SUN);
  const slots = slotMap(p, SUN);
  ['breakfast', 'lunch', 'dinner'].forEach(id => assert.strictEqual(r['meal:' + id].time, slots[id].time));
  assert.ok(/^בעבודה · /.test(r['meal:lunch'].note));
  assert.ok(!r.workout, 'the workout left the long work day');
  assert.strictEqual(rmap(p, FRI).workout.time, '18:00');
  assert.deepStrictEqual([r.sleep.time, r.sleep.at], ['21:30', '21:00'], 'early night before a 06:00 start');
  /* ערב לפני יום עבודה: מה מכינים */
  assert.deepStrictEqual([r.pack.at, r.pack.text], ['20:00', 'מחר עובדים: מכינים אוכל לקחת']);
  assert.ok(r.pack.note.split(', ').length >= 3);
  assert.ok(!rmap(p, '2026-12-24').pack, 'Thursday evening: no work on Friday');
  assert.ok(rmap(p, SAT).pack, 'Saturday evening: work on Sunday');
  /* מי שעוד בעבודה ב-20:00 מקבלת את התזכורת אחרי המשמרת */
  const s = sigalit(); s.days[SUN] = { work: { on: true } }; s.days[MON] = { work: { on: true } };
  assert.strictEqual(rmap(s, SUN).pack.at, '21:30');
});

test('reminders: what is already done is not reminded', () => {
  const p = profile();
  p.days[SUN] = { meals: { lunch: { done: true } } };
  logWorkout(p, SUN, 'A', 'db_bench', 6, [10, 10]);
  const r = rmap(p, SUN);
  assert.ok(r['meal:lunch'].done && r.workout.done && !r['meal:dinner'].done);
  p.metrics.push({ date: FRI, waist: 97 });
  assert.ok(rmap(p, FRI, { today: FRI }).measure.done);
  assert.ok(!rmap(p, FRI, { today: FRI }).checkin.done, 'the week is waiting for its check-in');
  p.checkins.push({ ws: SUN, date: FRI, changes: [] });
  assert.ok(rmap(p, FRI, { today: FRI }).checkin.done);
});

test('reminders due: from the reminder time until 20 minutes after, once, and never when done', () => {
  const p = profile(), fired = {};
  const at = (hm) => L.remindersDue(p, SUN, L.toMin(hm), fired, 20).map(x => x.id);
  assert.deepStrictEqual(at('07:19'), []);
  assert.deepStrictEqual(at('07:20'), ['meal:breakfast']);
  assert.deepStrictEqual(at('07:50'), ['meal:breakfast']);
  assert.deepStrictEqual(at('07:51'), [], 'too late to be useful');
  const due = L.remindersDue(p, SUN, L.toMin('13:25'), fired, 20);
  assert.deepStrictEqual(due.map(x => x.key), [SUN + '|eli|meal:lunch']);
  fired[due[0].key] = 1;
  assert.deepStrictEqual(at('13:26'), [], 'shown once');
  p.days[SUN] = { meals: { snack2: { done: true } } };
  assert.deepStrictEqual(at('16:25'), []);
  /* שעת שינה אחרי חצות שייכת ליום הקודם */
  p.plan.wake = '08:30'; p.plan.sleepHours = 7;
  const r = rmap(p, SUN);
  assert.deepStrictEqual([r.sleep.min, r.sleep.time, r.sleep.at], [1530, '01:30', '01:00']);
  assert.deepStrictEqual(L.remindersDue(p, MON, L.toMin('01:05'), {}, 20).map(x => x.key), [SUN + '|eli|sleep']);
});

test('calendar: the coming week, day by day, with the work days that were marked', () => {
  const p = sigalit();                        // בלי ימי עבודה קבועים
  p.days[TUE] = { work: { on: true } };       // יום שלישי: 07:30–21:00
  const ev = L.calendarEvents(p, { range: 'week', from: SUN, nowMin: L.toMin('12:00') });
  assert.ok(ev.every(e => e.days === null && e.count === 0));
  assert.strictEqual(new Set(ev.map(e => e.uid)).size, ev.length, 'unique ids');
  const day = (d) => ev.filter(e => e.date === d);
  assert.ok(!day(SUN).some(e => e.min <= L.toMin('12:00')), 'what already passed today is left out');
  assert.ok(day(SUN).some(e => e.uid === 'd-' + SUN + '-meal-lunch'));
  const tue = slotMap(p, TUE), find = (d, id) => ev.filter(e => e.uid === 'd-' + d + '-' + id)[0];
  assert.strictEqual(find(TUE, 'meal-breakfast').min, L.toMin(tue.breakfast.time));
  assert.ok(find(TUE, 'meal-breakfast').min < find(MON, 'meal-breakfast').min, 'on the work day breakfast is before leaving home');
  assert.ok(/^בעבודה · /.test(find(TUE, 'meal-lunch').note));
  assert.ok(find(MON, 'pack'), 'packing reminder the evening before');
  assert.ok(ev.every(e => e.date >= SUN && e.date <= L.addDays(SUN, 7)));
});

test('calendar: weekly events by the regular week, for a month or with no end', () => {
  const p = eli();
  p.days[MON] = { work: { on: false } };      // יום חופשי חד-פעמי לא משנה את השבוע הקבוע
  const ev = L.calendarEvents(p, { range: 'month', from: SUN, nowMin: L.toMin('08:00') });
  const by = {}; ev.forEach(e => { by[e.uid] = e; });
  assert.strictEqual(Object.keys(by).length, ev.length, 'unique ids');
  ev.forEach(e => {
    assert.ok(e.days.indexOf(L.dow(e.date)) !== -1, e.uid + ' starts on one of its days');
    assert.strictEqual(e.count, 4 * e.days.length);
    assert.ok(e.date >= SUN && e.date <= L.addDays(SUN, 7));
  });
  /* שינה: מוקדם לפני יום עבודה, בשעה הרגילה לפני יום חופשי */
  assert.deepStrictEqual(by['r-sleep-2130'].days, [0, 1, 2, 3, 6]);
  assert.deepStrictEqual(by['r-sleep-2300'].days, [4, 5]);
  assert.deepStrictEqual(by['r-workout-1800'].days, [5]);
  assert.deepStrictEqual(by['r-pack-2000'].days, [0, 1, 2, 3, 6]);
  assert.deepStrictEqual(by['r-measure-0730'].days, [5]);
  /* מה שכבר עבר היום מתחיל בשבוע הבא */
  const bf = ev.filter(e => /^r-meal-breakfast-/.test(e.uid) && e.days.indexOf(0) !== -1)[0];
  assert.ok(bf.min <= L.toMin('08:00') && bf.date > SUN);
  assert.strictEqual(by['r-meal-lunch-1330'].date, SUN);
  assert.strictEqual(by['r-meal-lunch-1330'].note, 'המנה של היום מופיעה באפליקציה');
  const always = L.calendarEvents(p, { range: 'always', from: SUN, nowMin: 0 });
  assert.ok(always.length === ev.length && always.every(e => e.count === 0));
  p.reminders.meals.on = false; p.reminders.sleep.on = false;
  assert.ok(!L.calendarEvents(p, { range: 'month', from: SUN, nowMin: 0 }).some(e => /meal|sleep/.test(e.uid)));
});

test('calendar file: valid ics lines, folded by bytes, escaped, with an alarm per event', () => {
  const p = eli();
  p.reminders.custom.push({ id: 'a', title: 'כדור; אחרי האוכל, עם מים', time: '21:00', days: [0, 1, 2, 3, 4, 5, 6], on: true });
  const ev = L.calendarEvents(p, { range: 'month', from: SUN, nowMin: 0 });
  const text = L.ics(ev, { name: 'צעד צעד · אלי', pid: 'eli', stamp: '20261220T060000Z', seq: 2 });
  assert.ok(/^BEGIN:VCALENDAR\r\nVERSION:2\.0\r\n/.test(text) && /END:VCALENDAR\r\n$/.test(text));
  assert.strictEqual(text.replace(/\r\n/g, '').indexOf('\n'), -1, 'CRLF only');
  text.split('\r\n').forEach(l => assert.ok(Buffer.byteLength(l, 'utf8') <= 75, 'line too long: ' + l));
  const lines = unfold(text), count = (re) => lines.filter(l => re.test(l)).length;
  assert.strictEqual(count(/^BEGIN:VEVENT$/), ev.length);
  assert.strictEqual(count(/^END:VEVENT$/), ev.length);
  assert.strictEqual(count(/^BEGIN:VALARM$/), ev.length);
  assert.strictEqual(count(/^UID:tz-eli-r-[a-z0-9-]+@tzaad-tzaad$/), ev.length);
  assert.strictEqual(count(/^DTSTART:\d{8}T\d{6}$/), ev.length, 'floating local times');
  assert.ok(lines.indexOf('SUMMARY:כדור\\; אחרי האוכל\\, עם מים') !== -1, 'text is escaped');
  assert.ok(lines.indexOf('RRULE:FREQ=WEEKLY;COUNT=4;WKST=SU;BYDAY=FR') !== -1);
  assert.ok(lines.indexOf('RRULE:FREQ=WEEKLY;COUNT=28;WKST=SU;BYDAY=SU,MO,TU,WE,TH,FR,SA') !== -1);
  const i = lines.indexOf('UID:tz-eli-r-workout-1800@tzaad-tzaad'), block = lines.slice(i, lines.indexOf('END:VEVENT', i));
  assert.ok(block.indexOf('DTSTART:20261225T180000') !== -1 && block.indexOf('DTEND:20261225T184000') !== -1);
  assert.ok(block.indexOf('TRIGGER:-PT30M') !== -1 && block.indexOf('SEQUENCE:2') !== -1 && block.indexOf('SUMMARY:אימון כוח') !== -1);
  assert.ok(lines.indexOf('TRIGGER:PT0M') !== -1, 'a reminder with no lead rings on time');
  /* אירוע חד-פעמי שנגמר אחרי חצות */
  const one = unfold(L.ics([{ uid: 'd-x', date: SUN, min: 1430, dur: 20, lead: 5, title: 'א', note: '', days: null, count: 0 }], { name: 'n', pid: 'eli', stamp: 's' }));
  assert.ok(one.indexOf('DTEND:20261221T001000') !== -1 && !one.some(l => /^RRULE/.test(l)));
});

test('old saved data gets reminder settings when it loads', () => {
  require('../js/store.js');
  const S = globalThis.TZ.store, old = L.newState(SUN);
  delete old.fired;
  ['eli', 'sigalit'].forEach(id => { delete old.profiles[id].reminders; });
  old.profiles.sigalit.reminders = { notify: true, meals: { on: false, lead: 5 }, custom: [{ id: 'a', title: 'x', time: '09:00', days: [1], on: true }] };
  const st = S.migrate(JSON.parse(JSON.stringify(old)));
  assert.deepStrictEqual(st.profiles.eli.reminders, L.newReminders());
  assert.deepStrictEqual(st.fired, {});
  const r = st.profiles.sigalit.reminders;
  assert.deepStrictEqual([r.notify, r.meals.on, r.meals.lead, r.meals.off, r.walk.lead, r.custom.length], [true, false, 5, {}, 15, 1], 'what was saved is kept, the rest is filled in');
  assert.ok(L.reminders(st.profiles.sigalit, SUN, { today: SUN }).length > 0);
});

console.log('\n' + passed + ' passed');
