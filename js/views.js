/* צעד צעד — חמשת המסכים הראשיים: היום, אימונים, תזונה, מדדים, סיכום שבועי. */
(function (root) {
  'use strict';
  var TZ = root.TZ, D = TZ.data, L = TZ.logic, S = TZ.store, U = TZ.ui;
  var html = U.html, icon = U.icon;

  function kindName(k) { return k === 'strength' ? 'אימון כוח' : k === 'walk' ? 'הליכה' : 'מנוחה'; }

  function dayKind(p, d) {
    var dp = L.dayPlan(p, d), w = L.workoutOn(p, d), day = L.day(p, d);
    var walked = !!(day.walk && day.walk.min > 0);
    var kind = (dp.strength || w) ? 'strength' : (dp.cardio || walked) ? 'walk' : 'rest';
    return { kind: kind, done: kind === 'strength' ? !!w : kind === 'walk' ? walked : false, walked: walked };
  }

  /* פס השבוע: שבעה ימים, מה מתוכנן בכל יום ומה כבר בוצע */
  function weekStrip(p, today, ws) {
    return html`<ol class="strip" aria-label="לוח השבוע">${[0, 1, 2, 3, 4, 5, 6].map(function (i) {
      var d = L.addDays(ws, i), k = dayKind(p, d), work = L.workDay(p, d).on;
      var cls = 'strip-day k-' + k.kind + (d === today ? ' is-today' : '') + (k.done ? ' is-done' : '') +
        (d < today && !k.done && k.kind !== 'rest' ? ' is-missed' : '') + (work ? ' is-work' : '');
      return html`<li class="${cls}" aria-label="${D.DAYS[i]}: ${kindName(k.kind)}${k.done ? ', בוצע' : ''}${work ? ', יום עבודה' : ''}">
        <span class="strip-letter">${D.DAYS_SHORT[i]}</span>
        <span class="strip-mark">${k.done ? icon('check') : k.kind === 'strength' ? icon('dumbbell') : k.kind === 'walk' ? icon('walk') : U.raw('<i class="strip-dot"></i>')}</span>
        <span class="strip-work">${work ? 'עבודה' : ''}</span>
      </li>`;
    })}</ol>`;
  }
  U.weekStrip = weekStrip;

  var estimateMin = L.estimateMin;
  U.estimateMin = estimateMin;

  function targetText(p, id) {
    var t = L.target(p, id), ex = L.ex(p, id) || {}, side = ex.side ? ' לכל צד' : '';
    if (t.track === 't') return t.sets + ' × ' + t.sec + ' שניות';
    if (t.track === 'wt') return t.sets + ' × ' + t.sec + ' שניות · ' + L.num(t.w) + ' ק״ג ביד';
    var reps = t.repMin === t.repMax ? t.repMax : t.repMin + '–' + t.repMax;
    return t.sets + ' × ' + reps + ' חזרות' + side + (t.track === 'wr' ? ' · ' + L.num(t.w) + ' ק״ג' : '');
  }
  U.targetText = targetText;

  /* ================= היום ================= */
  function taskRow(o) {
    return html`<li class="task${o.done ? ' is-done' : ''}">
      <button type="button" class="task-check" data-act="${o.checkAct}" data-date="${o.date}" data-slot="${o.slot || ''}" aria-pressed="${o.done ? 'true' : 'false'}" aria-label="${o.done ? 'בוצע' : 'לסמן'}: ${o.title}">${icon('check')}</button>
      <button type="button" class="task-body" data-act="${o.openAct}" data-date="${o.date}" data-slot="${o.slot || ''}">
        <span class="task-time">${o.time || ''}</span>
        <span class="task-text"><b>${o.title}</b><small>${o.sub || ''}</small></span>
        <span class="task-go">${icon('fwd')}</span>
      </button>
    </li>`;
  }

  function mealSub(p, date, slotId) {
    var m = (L.day(p, date).meals || {})[slotId], planned = L.dayMeal(p, date, slotId);
    if (m && m.done) {
      if (m.text) return m.text;
      var o = L.mealById(p.plan, slotId, m.opt) || planned;
      return o ? o.title : '';
    }
    return planned ? planned.title : '';
  }
  U.mealSub = mealSub;

  function hours(wd) { return html`<span class="hours">${wd.start}–${wd.end}</span>`; }

  /* משפט קצר: מה יום העבודה (או היום החופשי) משנה בתוכנית */
  function workNotes(p, date) {
    var wd = L.workDay(p, date), dp = L.dayPlan(p, date), out = [];
    if (wd.on) {
      var n = L.packList(p, date).length;
      if (n) out.push(L.cnt(n, 'ארוחה אחת בעבודה', 'ארוחות בעבודה'));
      if (dp.movedTo != null) out.push('אימון הכוח עבר ליום ' + D.DAYS[dp.movedTo]);
      else if (dp.tight) out.push('אין יום פנוי השבוע, אז אימון קצר אחרי העבודה');
      else if (dp.strength) out.push('אימון כוח אחרי העבודה, ב-' + dp.trainTime);
      if (dp.cardio && dp.walkShort) out.push('הליכה קצרה אחרי ארוחת הצהריים');
    } else if (dp.strength && dp.from != null) {
      out.push('אימון הכוח עבר להיום מיום ' + D.DAYS[dp.from]);
    }
    return out;
  }
  U.workNotes = workNotes;

  function workCard(p, today) {
    var wd = L.workDay(p, today);
    if (!wd.set && !wd.on) {
      return html`<section class="block">
        <div class="block-head"><h2>עובדים היום?</h2></div>
        <p class="muted">לפי התשובה מתעדכנות שעות הארוחות, מה לוקחים לעבודה, האימון ושעת השינה.</p>
        <div class="row">
          <button type="button" class="btn btn-main" data-act="work-open" data-date="${today}" data-on="1">${icon('work')}<span>יום עבודה</span></button>
          <button type="button" class="btn btn-ghost" data-act="work-off" data-date="${today}">${icon('home')}<span>יום חופשי</span></button>
        </div>
        <button type="button" class="link" data-act="weekplan-open">לסמן את כל השבוע מראש</button>
      </section>`;
    }
    var notes = workNotes(p, today);
    return html`<section class="block">
      <div class="work-now">${icon(wd.on ? 'work' : 'home')}
        <div><b>${wd.on ? html`יום עבודה ${hours(wd)}` : 'יום חופשי'}</b>
          <small>${notes.length ? notes.join(' · ') : wd.on ? 'התוכנית של היום מותאמת לשעות העבודה' : 'התוכנית הרגילה, בשעות הרגילות'}</small></div>
        <button type="button" class="link" data-act="work-open" data-date="${today}">שינוי</button>
      </div>
      <button type="button" class="link" data-act="weekplan-open">ימי העבודה של השבוע</button>
    </section>`;
  }

  /* מה מחכה מחר: אם עובדים, מה מכינים כבר הערב */
  function tomorrowCard(p, today) {
    var tm = L.addDays(today, 1), tw = L.workDay(p, tm);
    if (!tw.on) {
      if (tw.set || !L.workDay(p, today).set) return '';
      return html`<section class="block">
        <div class="block-head"><h2>ומחר?</h2></div>
        <p class="muted">אם מחר עובדים, כדאי לדעת כבר הערב מה להכין.</p>
        <div class="row">
          <button type="button" class="btn btn-ghost" data-act="work-open" data-date="${tm}" data-on="1">${icon('work')}<span>מחר עובדים</span></button>
          <button type="button" class="btn btn-ghost" data-act="work-off" data-date="${tm}">${icon('home')}<span>מחר חופשי</span></button>
        </div>
      </section>`;
    }
    var pack = L.packList(p, tm);
    return html`<section class="block">
      <div class="block-head"><h2>מחר: יום עבודה</h2><span class="count">${hours(tw)}</span></div>
      ${pack.length ? html`<p class="lead">מכינים את הקופסאות הערב, ובבוקר רק לוקחים:</p>
        <ul class="packlist">${pack.map(function (x) {
          return html`<li><span class="task-time">${x.slot.time}</span><span class="task-text"><b>${x.meal ? x.meal.title : x.slot.name}</b><small>${x.slot.name}</small></span></li>`;
        })}</ul>` : ''}
      <button type="button" class="link" data-act="work-open" data-date="${tm}">מחר זה אחרת? שינוי</button>
    </section>`;
  }

  U.views.today = function () {
    var p = S.profile(), plan = p.plan, today = L.today(), now = new Date();
    var tasks = L.dayTasks(p, today), sc = L.dayScore(p, today), streak = L.streak(p, today);
    var stage = D.STAGES[plan.stage], day = L.day(p, today), dp = L.dayPlan(p, today);
    var due = L.checkinTarget(p, today), partner = S.partner(), ws = L.weekStart(today);
    var water = day.water || 0, key = L.nextKey(p);
    var lastCheck = p.checkins[p.checkins.length - 1];
    var showChanges = lastCheck && L.diffDays(lastCheck.date, today) <= 7 && lastCheck.changes && lastCheck.changes.length;

    var rows = tasks.filter(function (t) { return t.kind !== 'water'; }).map(function (t) {
      if (t.kind === 'meal') {
        return taskRow({ done: t.done, date: today, slot: t.slot.id, time: t.time, title: t.slot.name,
          sub: (t.slot.place === 'work' ? 'בעבודה · ' : '') + mealSub(p, today, t.slot.id), checkAct: 'meal-toggle', openAct: 'meal-open' });
      }
      if (t.kind === 'sleep') {
        return taskRow({ done: t.done, date: today, time: t.time, title: 'שינה',
          sub: t.done ? L.num(day.sleep) + ' שעות הלילה' : 'כמה שעות ישנת הלילה?', checkAct: 'sleep-open', openAct: 'sleep-open' });
      }
      if (t.kind === 'workout') {
        var w = L.workoutOn(p, today);
        return taskRow({ done: t.done, date: today, time: t.time, title: 'אימון כוח ' + (w ? w.key : key),
          sub: w ? 'בוצע · ' + Math.round((w.durSec || 0) / 60) + ' דקות' : p.session ? 'אימון באמצע. לוחצים כדי להמשיך' :
            L.sessionList(plan, key).length + ' תרגילים · כ-' + estimateMin(plan, L.sessionList(plan, key)) + ' דקות',
          checkAct: w ? 'workout-view' : 'workout-start', openAct: w ? 'workout-view' : 'workout-start' });
      }
      return taskRow({ done: t.done, date: today, time: t.time, title: 'הליכה',
        sub: t.done ? day.walk.min + ' דקות' : dp.cardioMin + ' דקות, ' + (dp.walkShort ? 'אחרי ארוחת הצהריים' : 'בקצב שאפשר לדבר בו'), checkAct: 'walk-open', openAct: 'walk-open' });
    });

    var pw = partner ? L.weekStats(partner, ws, today) : null, ps = partner ? L.dayScore(partner, today) : null;
    var tn = L.tonight(p, today);

    return html`
    <section class="hero">
      <p class="hero-meta">${L.fmtDateLong(today)} · שבוע ${L.weekNumber(p, today)} · שלב ${stage.name}</p>
      <h1 class="hero-hi">${L.greeting(now.getHours())}, ${p.name}</h1>
      <p class="hero-coach">${L.coach(p, today)}</p>
      ${weekStrip(p, today, ws)}
      <div class="hero-foot">
        <div class="hero-num"><b>${sc.done}<i>/${sc.total}</i></b><span>משימות היום</span></div>
        <div class="hero-num"><b>${streak}</b><span>${streak === 1 ? 'יום ברצף' : 'ימים ברצף'}</span></div>
        <div class="hero-num"><b>${p.workouts.length}</b><span>${p.workouts.length === 1 ? 'אימון כוח' : 'אימוני כוח'}</span></div>
      </div>
    </section>

    ${!S.persistent || S.failed ? html`<p class="notice notice-warn">${icon('info')}<span>הדפדפן הזה לא מאפשר לשמור נתונים. מה שתסמנו יימחק כשתסגרו את הדף.</span></p>` : ''}

    ${due ? html`<section class="callout">
      <div><h2>הגיע הזמן לסיכום השבוע</h2><p>שתי דקות של שאלות, והתוכנית מתעדכנת לפי מה שעבד לך.</p></div>
      <button type="button" class="btn btn-main" data-act="checkin-start" data-ws="${due}">לסיכום השבוע</button>
    </section>` : ''}

    ${!p.setupDone ? html`<section class="callout callout-soft">
      <div><h2>כמה פרטים, והתוכנית מותאמת לך</h2><p>ימי אימון, שעת קימה ומדידת פתיחה. דקה אחת.</p></div>
      <button type="button" class="btn btn-main" data-act="setup-open">להתאים את התוכנית</button>
    </section>` : ''}

    ${dp.makeup && !L.workoutOn(p, today) ? html`<section class="callout callout-soft">
      <div><h2>אימון הכוח של השבוע עוד מחכה</h2><p>אפשר להשלים אותו היום. גם אימון קצר נחשב.</p></div>
      <button type="button" class="btn btn-main" data-act="workout-start">להתאמן היום</button>
    </section>` : ''}

    ${p.setupDone && !(p.reminders && p.reminders.seen) ? html`<section class="callout callout-soft">
      <div><h2>רוצים תזכורות?</h2><p>ארוחות, אימון, הליכה ושינה: ביומן של הטלפון, או כהתראה מהאפליקציה.</p></div>
      <div class="row">
        <button type="button" class="btn btn-main" data-act="reminders-open">${icon('bell')}<span>להגדיר תזכורות</span></button>
        <button type="button" class="btn btn-ghost" data-act="reminders-later">לא עכשיו</button>
      </div>
    </section>` : ''}

    ${workCard(p, today)}

    <section class="block">
      <div class="block-head"><h2>המשימות של היום</h2>
        <button type="button" class="link link-ic" data-act="reminders-open">${icon('bell')}<span>תזכורות</span></button></div>
      <ul class="tasks">${rows}</ul>
    </section>

    ${tomorrowCard(p, today)}

    <section class="block">
      <div class="block-head"><h2>מים</h2><span class="count"><b>${water}</b> מתוך ${plan.water} כוסות</span></div>
      <div class="glasses" role="group" aria-label="כוסות מים">${Array.apply(null, Array(plan.water)).map(function (_, i) {
        return html`<button type="button" class="glass${i < water ? ' on' : ''}" data-act="water" data-n="${i + 1}" aria-label="כוס ${i + 1}" aria-pressed="${i < water ? 'true' : 'false'}">${icon('drop')}</button>`;
      })}</div>
    </section>

    <section class="block">
      <div class="block-head"><h2>שינה</h2><span class="count"><b>${L.num(plan.sleepHours)}</b> שעות בלילה</span></div>
      <p class="lead">הלילה נכנסים למיטה עד <b class="clock">${tn.bed}</b>, כדי לקום ב-<b class="clock">${tn.wake}</b>${tn.workTomorrow ? ' ליום העבודה של מחר' : ''}. מתחילים להירגע ב-<b class="clock">${tn.winddown}</b>.</p>
      ${tn.late ? html`<p class="notice">${icon('info')}<span>יום העבודה נגמר מאוחר, אז הלילה יוצאות בערך ${L.num(tn.hours)} שעות שינה. נכנסים למיטה ברגע שאפשר.</span></p>` : ''}
      <details class="more"><summary>למה זה חשוב, ואיך ישנים טוב יותר</summary>
        <p>${D.SLEEP_WHY}</p>
        <ul class="ticks">${D.SLEEP_TIPS.map(function (t) { return html`<li>${t}</li>`; })}</ul>
      </details>
    </section>

    ${plan.focus ? html`<section class="block focus">
      <p class="eyebrow">המיקוד של השבוע</p>
      <p class="focus-text">${icon('target')}<span>${D.FOCUS[plan.focus] || plan.focus}</span></p>
    </section>` : ''}

    ${showChanges ? html`<section class="block">
      <div class="block-head"><h2>מה השתנה בתוכנית השבוע</h2></div>
      <ul class="changes">${lastCheck.changes.map(function (c) { return html`<li><b>${c.title}</b><span>${c.why}</span></li>`; })}</ul>
    </section>` : ''}

    ${partner ? html`<section class="block partner c-${partner.color}">
      <p class="eyebrow">${icon('people')} ביחד זה קל יותר</p>
      <p class="lead"><b>${partner.name}</b>: ${ps.done} מתוך ${ps.total} משימות היום. השבוע: ${L.cnt(pw.strengthDone, 'אימון כוח אחד', 'אימוני כוח')}, ${L.cnt(pw.walksDone, 'הליכה אחת', 'הליכות')}.</p>
      <button type="button" class="btn btn-ghost btn-sm" data-act="profile" data-id="${partner.id}">לעמוד של ${partner.name}</button>
    </section>` : ''}

    <blockquote class="quote">${L.quote(p, today)}</blockquote>`;
  };

  /* ================= אימונים ================= */
  function nextStrengthLabel(p, today) {
    for (var i = 0; i < 8; i++) {
      var d = L.addDays(today, i);
      if (L.dayPlan(p, d).strength && !L.workoutOn(p, d)) {
        return i === 0 ? 'היום' : i === 1 ? 'מחר' : 'יום ' + D.DAYS[L.dow(d)];
      }
    }
    return '';
  }

  function exRow(p, id, i, act) {
    var ex = L.ex(p, id);
    if (!ex) return '';
    return html`<li><button type="button" class="ex-row" data-act="${act || 'ex-info'}" data-ex="${id}">
      <span class="ex-n">${i + 1}</span>
      <span class="ex-text"><b>${ex.name}</b><small>${targetText(p, id)}</small></span>
      <span class="task-go">${icon('info')}</span>
    </button></li>`;
  }

  U.views.workout = function () {
    var p = S.profile(), plan = p.plan, today = L.today(), key = p.session ? p.session.key : L.nextKey(p);
    var list = L.sessionList(plan, key), stage = D.STAGES[plan.stage], doneToday = L.workoutOn(p, today);
    var when = nextStrengthLabel(p, today), day = L.day(p, today), ws = L.weekStart(today);
    var walked = day.walk && day.walk.min > 0;
    var alternate = plan.strengthDays.length >= 2 || plan.stage >= 2, other = key === 'A' ? 'B' : 'A';
    var history = p.workouts.slice().reverse().slice(0, 8);
    var moves = [];
    L.weekSchedule(p, ws).forEach(function (x, i, sch) {
      if (x.strength && x.from != null) moves.push('אימון הכוח עבר מיום ' + D.DAYS[x.from] + ' ליום ' + D.DAYS[i] + ', כי ביום ' + D.DAYS[x.from] + ' עובדים עד ' + sch[x.from].work.end + '.');
      if (x.strength && x.tight) moves.push('ביום ' + D.DAYS[i] + ' עובדים עד ' + x.work.end + ' ואין יום פנוי השבוע. אימון קצר אחרי העבודה, או מסמנים יום חופשי כשיש.');
    });

    return html`
    <header class="page-head"><h1>אימונים</h1>
      <p>${L.cnt(plan.strengthDays.length, 'אימון כוח אחד', 'אימוני כוח')} בשבוע${plan.cardioDays.length ? ' · ' + L.cnt(plan.cardioDays.length, 'הליכה אחת', 'הליכות') : ''}. מתקדמים בהדרגה.</p>
    </header>

    <section class="card card-main">
      <p class="eyebrow">${p.session ? 'אימון באמצע' : doneToday ? 'האימון של היום בוצע. הבא בתור' : when ? 'האימון הבא · ' + when : 'האימון הבא'}</p>
      <h2 class="big-title">אימון כוח ${key}</h2>
      <p class="muted">${list.length} תרגילים · ${plan.sets} סטים · כ-${estimateMin(plan, list)} דקות${plan.short ? ' · גרסה קצרה' : ''}</p>
      <ol class="ex-list">${list.map(function (id, i) { return exRow(p, id, i); })}</ol>
      <button type="button" class="btn btn-main btn-xl" data-act="workout-start">${icon('play')}<span>${p.session ? 'להמשיך את האימון' : 'להתחיל אימון'}</span></button>
      <button type="button" class="btn btn-ghost" data-act="edit-workout" data-key="${key}">${icon('edit')}<span>עריכת התרגילים</span></button>
    </section>

    <section class="block">
      <div class="block-head"><h2>שלב ${plan.stage + 1} מתוך ${D.STAGES.length}: ${stage.name}</h2></div>
      <div class="stagebar" role="img" aria-label="שלב ${plan.stage + 1} מתוך ${D.STAGES.length}">${D.STAGES.map(function (s, i) {
        return html`<span class="${i < plan.stage ? 'past' : i === plan.stage ? 'now' : ''}"><i>${s.name}</i></span>`;
      })}</div>
      <p class="lead">${stage.about}</p>
      <p class="muted">${plan.sets} סטים · ${plan.repMin}–${plan.repMax} חזרות · ${plan.restSec} שניות מנוחה${plan.hold ? ' · השבוע לא מעלים משקלים' : ''}</p>
      <p class="muted">עולים שלב דרך הסיכום השבועי, כשהאימון מרגיש קל או אחרי ארבעה אימונים מוצלחים.</p>
    </section>

    <section class="block">
      <div class="block-head"><h2>השבוע שלי</h2>
        <button type="button" class="link" data-act="settings-open" data-sec="train">שינוי ימים</button></div>
      ${weekStrip(p, today, ws)}
      <ul class="legend"><li>${icon('dumbbell')} אימון כוח</li><li>${icon('walk')} הליכה</li><li><i class="strip-dot"></i> מנוחה</li></ul>
      ${moves.map(function (m) { return html`<p class="notice">${icon('info')}<span>${m}</span></p>`; })}
      <button type="button" class="link" data-act="weekplan-open">ימי העבודה של השבוע</button>
    </section>

    <section class="block">
      <div class="block-head"><h2>הליכה</h2><span class="count"><b>${plan.cardioMin}</b> דקות</span></div>
      <p class="lead">${walked ? 'היום כבר הלכת ' + day.walk.min + ' דקות. יפה.' : 'הליכון, אופניים או בחוץ. קצב שאפשר לדבר בו בלי להתנשף.'}</p>
      <div class="row">
        <button type="button" class="btn btn-main" data-act="walk-timer">${icon('timer')}<span>הליכה עם טיימר</span></button>
        <button type="button" class="btn btn-ghost" data-act="walk-open" data-date="${today}">לרשום הליכה</button>
      </div>
    </section>

    <section class="block">
      <div class="block-head"><h2>טיימרים</h2></div>
      <div class="row">
        <button type="button" class="btn btn-ghost" data-act="timers-open" data-mode="count">${icon('timer')}<span>ספירה לאחור</span></button>
        <button type="button" class="btn btn-ghost" data-act="timers-open" data-mode="interval">${icon('walk')}<span>הליכת אינטרוולים</span></button>
      </div>
    </section>

    ${alternate ? html`<section class="block">
      <div class="block-head"><h2>אימון ${other}</h2>
        <button type="button" class="link" data-act="edit-workout" data-key="${other}">עריכה</button></div>
      <ol class="ex-list">${L.sessionList(plan, other).map(function (id, i) { return exRow(p, id, i); })}</ol>
    </section>` : ''}

    <section class="block">
      <div class="block-head"><h2>אימונים קודמים</h2></div>
      ${history.length ? html`<ul class="history">${history.map(function (w) {
        var sets = 0; (w.items || []).forEach(function (it) { sets += it.sets.filter(function (s) { return s.done; }).length; });
        return html`<li><button type="button" class="hist-row" data-act="workout-view" data-id="${w.id}">
          <span class="hist-date">${L.fmtDate(w.date)}</span>
          <span class="task-text"><b>אימון כוח ${w.key}</b><small>${Math.round((w.durSec || 0) / 60)} דקות · ${sets} סטים</small></span>
          <span class="task-go">${icon('fwd')}</span></button></li>`;
      })}</ul>` : html`<p class="empty">האימון הראשון עוד לפניך. הוא יופיע כאן.</p>`}
    </section>`;
  };

  /* ================= תזונה ================= */
  function proteinToday(p, date) {
    var day = L.day(p, date), sum = 0;
    Object.keys(day.meals || {}).forEach(function (slotId) {
      var m = day.meals[slotId];
      if (!m || !m.done) return;
      var o = m.opt ? L.mealById(p.plan, slotId, m.opt) : null;
      sum += o ? (o.p || 0) : (m.text ? 0.5 : 0);
    });
    return sum;
  }

  function plate() {
    return html`<figure class="plate">
      <svg viewBox="0 0 220 220" role="img" aria-label="הצלחת: חצי ירקות, רבע חלבון, רבע פחמימה מלאה">
        <circle cx="110" cy="110" r="104" class="plate-rim"/>
        <circle cx="110" cy="110" r="90" class="plate-in"/>
        <path d="M110 20v180M110 110h90" class="plate-line"/>
        <text x="64" y="106" text-anchor="middle" class="plate-big">ירקות</text>
        <text x="64" y="128" text-anchor="middle" class="plate-small">חצי צלחת</text>
        <text x="152" y="72" text-anchor="middle" class="plate-big">חלבון</text>
        <text x="152" y="91" text-anchor="middle" class="plate-small">רבע</text>
        <text x="152" y="152" text-anchor="middle" class="plate-big">פחמימה</text>
        <text x="152" y="171" text-anchor="middle" class="plate-small">מלאה · רבע</text>
      </svg>
      <figcaption>ובנוסף כף של שומן טוב: שמן זית, טחינה או אבוקדו.</figcaption>
    </figure>`;
  }

  U.views.food = function () {
    var p = S.profile(), plan = p.plan, today = L.today(), ws = L.weekStart(today);
    var date = U.foodDate || today;
    if (date < ws || date > L.addDays(ws, 6)) date = today;
    var day = L.day(p, date), slots = L.daySlots(p, date), future = date > today;
    var wd = L.workDay(p, date), pack = wd.on ? L.packList(p, date) : [], asked = wd.on || wd.set;
    var prot = proteinToday(p, date), protGoal = L.proteinServings(p);
    var eaten = slots.filter(function (s) { return (day.meals || {})[s.id] && day.meals[s.id].done; }).length;

    return html`
    <header class="page-head"><h1>תזונה</h1>
      <p>${slots.length} ארוחות ביום, בשעות קבועות. מסמנים מה אכלתם, ומחליפים כל מנה שלא מתאימה.</p>
    </header>

    <div class="daytabs" role="tablist" aria-label="ימי השבוע">${[0, 1, 2, 3, 4, 5, 6].map(function (i) {
      var d = L.addDays(ws, i), on = d === date, work = L.workDay(p, d).on;
      return html`<button type="button" role="tab" aria-selected="${on ? 'true' : 'false'}" class="daytab${on ? ' on' : ''}${d === today ? ' is-today' : ''}${work ? ' is-work' : ''}" data-act="food-day" data-date="${d}"${work ? U.raw(' aria-label="יום ' + D.DAYS[i] + ', יום עבודה"') : ''}>
        <span>${D.DAYS_SHORT[i]}</span><small>${L.parse(d).getDate()}</small></button>`;
    })}</div>

    <div class="work-now work-bar">${icon(wd.on ? 'work' : 'home')}
      <div><b>${wd.on ? html`יום עבודה ${hours(wd)}` : asked ? 'יום חופשי' : 'עובדים ביום הזה?'}</b>
        <small>${wd.on ? 'השעות והמנות מותאמות לעבודה' : 'ביום עבודה השעות והמנות משתנות'}</small></div>
      <button type="button" class="link" data-act="work-open" data-date="${date}">${asked ? 'שינוי' : 'לסמן'}</button>
    </div>

    <section class="block">
      <div class="block-head"><h2>${date === today ? 'התפריט של היום' : 'התפריט ל' + L.fmtDateLong(date)}</h2>
        ${future ? '' : html`<span class="count"><b>${eaten}</b> מתוך ${slots.length}</span>`}</div>
      ${plan.portion === 'small' ? html`<p class="notice">${icon('info')}<span>מנות קטנות: מתחילים מהחלבון, אחר כך ירקות, ובסוף הפחמימה. לא חייבים לסיים.</span></p>` : ''}
      ${plan.portion === 'plus' ? html`<p class="notice">${icon('info')}<span>מנות מוגדלות: מוסיפים חצי מנת חלבון וכמה ירקות שרוצים, בלי להגדיל את הפחמימה.</span></p>` : ''}
      ${pack.length ? html`<p class="notice">${icon('work')}<span><b>לוקחים לעבודה:</b> ${pack.map(function (x) { return x.meal ? x.meal.title : x.slot.name; }).join(' · ')}</span></p>` : ''}
      <div class="meals">${slots.map(function (s) {
        var m = (day.meals || {})[s.id], done = !!(m && m.done), planned = L.dayMeal(p, date, s.id);
        var shown = done && m.opt ? (L.mealById(plan, s.id, m.opt) || planned) : planned;
        return html`<article class="meal${done ? ' is-done' : ''}">
          <div class="meal-head"><span class="meal-time">${s.time}</span><h3>${s.name}</h3>${s.place === 'work' ? html`<i class="tag tag-work">בעבודה</i>` : ''}</div>
          ${done && m.text ? html`<p class="meal-title">${m.text}</p><p class="meal-detail">אכלתי משהו אחר</p>` :
            shown ? html`<p class="meal-title">${shown.title}</p><p class="meal-detail">${shown.detail}</p>` : ''}
          <div class="meal-actions">
            ${future ? '' : html`<button type="button" class="btn btn-sm ${done ? 'btn-done' : 'btn-main'}" data-act="meal-toggle" data-date="${date}" data-slot="${s.id}" aria-pressed="${done ? 'true' : 'false'}">${icon('check')}<span>${done ? 'אכלתי' : 'אכלתי את זה'}</span></button>`}
            <button type="button" class="btn btn-sm btn-ghost" data-act="meal-open" data-date="${date}" data-slot="${s.id}">${icon('swap')}<span>${future ? 'החלפת המנה' : 'משהו אחר'}</span></button>
          </div>
        </article>`;
      })}</div>
    </section>

    ${future ? '' : html`<section class="block">
      <div class="block-head"><h2>חלבון</h2><span class="count"><b>${L.num(prot)}</b> מתוך ${protGoal} מנות</span></div>
      ${U.meter(prot, protGoal)}
      <p class="muted">מחושב מהארוחות שסומנו. מנת חלבון היא בערך כף יד של עוף או דג, שתי ביצים, גביע קוטג׳ או יוגורט חלבון. חלבון שומר על השריר בזמן שההיקפים יורדים.</p>
    </section>`}

    <section class="block">
      <div class="block-head"><h2>הצלחת שלי</h2></div>
      <div class="plate-wrap">
        ${plate()}
        <dl class="portions">${D.PORTIONS.map(function (x) {
          return html`<div><dt>${x.what} <span>${x.size}</span></dt><dd>${x.ex}</dd></div>`;
        })}</dl>
      </div>
    </section>

    <section class="block">
      <div class="block-head"><h2>הכללים שלנו</h2></div>
      ${D.PRINCIPLES.map(function (g, i) {
        return html`<details class="more"${i === 0 ? U.raw(' open') : ''}><summary>${g.title}</summary>
          <ul class="${g.good ? 'ticks' : 'crosses'}">${g.items.map(function (t) { return html`<li>${t}</li>`; })}</ul></details>`;
      })}
      <details class="more"${wd.on ? U.raw(' open') : ''}><summary>ביום עבודה</summary>
        <ul class="ticks">${D.WORK_TIPS.map(function (t) { return html`<li>${t}</li>`; })}</ul></details>
      ${plan.tips.indexOf('eatingOut') !== -1 ? html`<details class="more" open><summary>כשאוכלים בחוץ</summary>
        <ul class="ticks">${D.EATING_OUT.map(function (t) { return html`<li>${t}</li>`; })}</ul></details>` : ''}
    </section>

    <section class="block">
      <div class="row">
        <button type="button" class="btn btn-ghost" data-act="settings-open" data-sec="food">${icon('edit')}<span>שעות הארוחות והגדרות התפריט</span></button>
      </div>
    </section>`;
  };

  /* ================= מדדים ================= */
  function niceTicks(min, max, count) {
    var span = max - min || 1, raw = span / count, pow = Math.pow(10, Math.floor(Math.log10(raw))), n = raw / pow;
    var step = (n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10) * pow, start = Math.floor(min / step) * step, out = [];
    for (var v = start; v <= max + step * 0.999; v += step) out.push(Math.round(v * 100) / 100);
    return out;
  }

  /* גרף קו של מדד אחד לאורך זמן. ציר הזמן משמאל לימין. */
  function lineChart(points, unit, name) {
    var W = 340, H = 200, pl = 38, pr = 52, pt = 16, pb = 28;
    var vals = points.map(function (q) { return q.v; });
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals);
    if (hi - lo < 1) { lo -= 0.5; hi += 0.5; }
    var ticks = niceTicks(lo, hi, 3);
    lo = ticks[0]; hi = ticks[ticks.length - 1];
    var first = points[0].date, span = Math.max(1, L.diffDays(first, points[points.length - 1].date));
    function x(d) { return points.length === 1 ? pl + (W - pl - pr) / 2 : pl + L.diffDays(first, d) / span * (W - pl - pr); }
    function y(v) { return pt + (hi - v) / (hi - lo) * (H - pt - pb); }
    var pts = points.map(function (q) { return { x: Math.round(x(q.date) * 10) / 10, y: Math.round(y(q.v) * 10) / 10, v: q.v, date: q.date }; });
    var line = pts.map(function (q, i) { return (i ? 'L' : 'M') + q.x + ' ' + q.y; }).join(' ');
    var area = line + ' L' + pts[pts.length - 1].x + ' ' + (H - pb) + ' L' + pts[0].x + ' ' + (H - pb) + ' Z';
    var last = pts[pts.length - 1];
    var json = JSON.stringify(pts.map(function (q) { return [q.x, q.y, L.num(q.v), L.fmtDate(q.date)]; }));
    return html`<div class="chart" dir="ltr" data-points="${json}" data-unit="${unit}">
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${name} לאורך זמן, ${points.length} מדידות. הנתונים המלאים בטבלה שמתחת.">
        ${ticks.map(function (t) {
          return html`<line class="grid" x1="${pl}" x2="${W - pr}" y1="${y(t)}" y2="${y(t)}"/><text class="tick" x="${pl - 6}" y="${y(t) + 4}" text-anchor="end">${L.num(t)}</text>`;
        })}
        <text class="tick" x="${pts[0].x}" y="${H - 8}" text-anchor="${pts.length === 1 ? 'middle' : 'start'}">${L.fmtDate(points[0].date)}</text>
        ${pts.length > 1 ? html`<text class="tick" x="${last.x}" y="${H - 8}" text-anchor="end">${L.fmtDate(last.date)}</text>` : ''}
        ${pts.length > 1 ? html`<path class="area" d="${area}"/><path class="line" d="${line}"/>` : ''}
        ${pts.length > 1 && pts.length <= 12 ? pts.slice(0, -1).map(function (q) { return html`<circle class="dot-s" cx="${q.x}" cy="${q.y}" r="3"/>`; }) : ''}
        <line class="cross" x1="0" x2="0" y1="${pt}" y2="${H - pb}" visibility="hidden"/>
        <circle class="dot" cx="${last.x}" cy="${last.y}" r="5"/>
        <text class="endlabel" x="${last.x + 9}" y="${last.y + 5}">${L.num(last.v)}</text>
        <circle class="dot-h" cx="0" cy="0" r="6" visibility="hidden"/>
      </svg>
      <div class="tip" hidden></div>
    </div>`;
  }

  function delta(v, goodDown) {
    if (v == null || v === 0) return '';
    var good = goodDown ? v < 0 : v > 0;
    return html`<span class="delta ${good ? 'good' : 'flat'}">${v > 0 ? '+' : '−'}${L.num(Math.abs(v))}</span>`;
  }

  /* סרגל היחס: נקודה על ציר מ-0.4 עד 0.7, הטווח המומלץ מסומן, והיעד בקו מקווקו. הציר משמאל לימין. */
  function ratioScale(wr) {
    var W = 320, H = 78, pl = 16, pr = 16, lo = 0.4, hi = 0.7, y = 38;
    function x(v) { return Math.round((pl + (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * (W - pl - pr)) * 10) / 10; }
    var now = x(wr.ratio), start = wr.first && Math.abs(wr.first.ratio - wr.ratio) >= 0.005 ? x(wr.first.ratio) : null;
    var anchor = now < 34 ? 'start' : now > W - 34 ? 'end' : 'middle';
    return html`<div class="ratio" dir="ltr">
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="יחס מותניים לגובה: ${L.ratio2(wr.ratio)}. היעד: מתחת ל-0.5.${wr.first ? ' בנקודת הפתיחה: ' + L.ratio2(wr.first.ratio) + '.' : ''}">
        <rect class="ratio-zone" x="${x(0.4)}" y="${y - 9}" width="${x(0.5) - x(0.4)}" height="18" rx="4"/>
        <line class="ratio-axis" x1="${pl}" x2="${W - pr}" y1="${y}" y2="${y}"/>
        ${[0.4, 0.6, 0.7].map(function (t) { return html`<line class="ratio-axis" x1="${x(t)}" x2="${x(t)}" y1="${y - 4}" y2="${y + 4}"/><text class="ratio-tick" x="${x(t)}" y="${y + 26}" text-anchor="middle">${t}</text>`; })}
        <line class="ratio-goal" x1="${x(0.5)}" x2="${x(0.5)}" y1="${y - 12}" y2="${y + 13}"/>
        <text class="ratio-tick ratio-goal-label" x="${x(0.5)}" y="${y + 26}" text-anchor="middle">היעד 0.5</text>
        ${start != null ? html`<circle class="ratio-start" cx="${start}" cy="${y}" r="4.5"><title>נקודת הפתיחה: ${L.ratio2(wr.first.ratio)}</title></circle>` : ''}
        <circle class="ratio-now" cx="${now}" cy="${y}" r="7"><title>עכשיו: ${L.ratio2(wr.ratio)}</title></circle>
        <text class="ratio-value" x="${now}" y="${y - 19}" text-anchor="${anchor}">${L.ratio2(wr.ratio)}</text>
      </svg>
    </div>
    <ul class="legend ratio-legend">
      <li><i class="key key-now"></i> עכשיו ${L.ratio2(wr.ratio)}</li>
      ${start != null ? html`<li><i class="key key-start"></i> נקודת הפתיחה ${L.ratio2(wr.first.ratio)}</li>` : ''}
      <li><i class="key key-zone"></i> הטווח המומלץ: 0.4 עד 0.5</li>
    </ul>`;
  }

  function ratioBlock(p) {
    var wr = L.waistRatio(p);
    if (!wr) {
      return html`<section class="block">
        <div class="block-head"><h2>מותניים ביחס לגובה</h2></div>
        <p class="lead">היקף המותניים אומר יותר כשמשווים אותו לגובה. היעד פשוט: מותניים קטנים מחצי הגובה.</p>
        <div class="field"><span>הגובה שלי</span>${U.stepper({ id: 'h-height', value: null, placeholder: 170, step: 1, min: 120, max: 220, unit: 'ס״מ', label: 'גובה' })}</div>
        <button type="button" class="btn btn-main" data-act="height-save">שמירת הגובה</button>
      </section>`;
    }
    var edit = html`<button type="button" class="link" data-act="height-open">הגובה: ${L.num(wr.height)} ס״מ · שינוי</button>`;
    if (wr.ratio == null) {
      return html`<section class="block">
        <div class="block-head"><h2>מותניים ביחס לגובה</h2></div>
        <p class="lead">לפי הגובה שלך, היעד הוא היקף מותניים של פחות מ-${L.num(wr.goal)} ס״מ. אחרי מדידת המותניים הראשונה יופיע כאן המרחק מהיעד.</p>
        ${edit}
      </section>`;
    }
    var dropped = wr.first ? Math.round((wr.first.waist - wr.waist) * 10) / 10 : 0;
    return html`<section class="block">
      <div class="block-head"><h2>מותניים ביחס לגובה</h2></div>
      ${ratioScale(wr)}
      <p class="lead">${wr.zone === 'ok'
        ? html`המותניים (${L.num(wr.waist)} ס״מ) קטנים מחצי הגובה (${L.num(wr.goal)} ס״מ). זה היעד, ועכשיו שומרים עליו.`
        : html`המותניים: ${L.num(wr.waist)} ס״מ. חצי מהגובה: ${L.num(wr.goal)} ס״מ. <b>עוד ${wr.toGo === 0.5 ? 'חצי' : L.num(wr.toGo)} ס״מ עד היעד.</b>`}${dropped > 0 ? ' מאז ' + L.fmtDate(wr.first.date) + ' ירדו ' + L.num(dropped) + ' ס״מ.' : ''}</p>
      <details class="more"><summary>מה המספר הזה אומר</summary><p>${D.WAIST_RATIO_ABOUT}</p></details>
      ${edit}
    </section>`;
  }

  U.views.metrics = function () {
    var p = S.profile(), list = p.metrics;
    function has(id) { return list.some(function (x) { return x[id] != null; }); }
    function byId(id) { return D.METRICS.filter(function (m) { return m.id === id; })[0]; }
    // Until someone picks a metric, show one that already has measurements (waist first).
    var mdef = byId(U.metric) || (has('waist') ? byId('waist') : D.METRICS.filter(function (m) { return has(m.id); })[0]) || byId('waist');
    var cols = D.METRICS.filter(function (m) { return has(m.id); });
    var points = list.filter(function (m) { return m[mdef.id] != null; }).map(function (m) { return { date: m.date, v: m[mdef.id] }; });
    var withData = D.METRICS.filter(function (m) { return m.id === 'weight' || m.id === 'waist' || has(m.id); });
    function tile(id, label, unit) {
      var f = L.firstMetric(p, id), l = L.lastMetric(p, id);
      return html`<div class="stat"><span class="stat-label">${label}</span>
        <b class="stat-val">${l ? L.num(l[id]) : '—'}<i>${l ? unit : ''}</i></b>
        <span class="stat-sub">${f && l && f !== l ? html`${delta(Math.round((l[id] - f[id]) * 10) / 10, true)} מאז ${L.fmtDate(f.date)}` : l ? 'נקודת הפתיחה' : 'עוד לא נמדד'}</span></div>`;
    }
    var lab = p.labs[p.labs.length - 1], prevLab = p.labs[p.labs.length - 2];
    var height = p.info.height >= 100 ? p.info.height : null, showRatio = height && has('waist');

    return html`
    <header class="page-head"><h1>מדדים</h1>
      <p>מדידה אחת בשבוע מספיקה. המותניים מספרים על השינוי יותר מהמשקל.</p></header>

    <section class="stats">${tile('waist', 'מותניים', 'ס״מ')}${tile('weight', 'משקל', 'ק״ג')}</section>

    <button type="button" class="btn btn-main btn-xl" data-act="metric-open">${icon('plus')}<span>מדידה חדשה</span></button>

    ${ratioBlock(p)}

    <section class="block">
      <div class="block-head"><h2>המגמה שלי</h2></div>
      <div class="chips" role="group" aria-label="בחירת מדד">${withData.map(function (m) {
        return html`<button type="button" class="chip${m.id === mdef.id ? ' on' : ''}" data-act="metric-pick" data-v="${m.id}" aria-pressed="${m.id === mdef.id ? 'true' : 'false'}">${m.name}</button>`;
      })}</div>
      ${points.length ? html`<p class="chart-title">${mdef.name} (${mdef.unit})${mdef.id === 'waist' && height ? ' · היעד לפי הגובה: מתחת ל-' + L.num(height / 2) : ''}</p>${lineChart(points, mdef.unit, mdef.name)}
        ${points.length === 1 ? html`<p class="muted">זו נקודת הפתיחה. אחרי המדידה הבאה נראה כאן את המגמה.</p>` : ''}` :
        html`<p class="empty">עוד אין מדידות של ${mdef.name}. המדידה הראשונה היא נקודת הפתיחה שלך.</p>`}
    </section>

    <section class="block">
      <div class="block-head"><h2>כל המדידות</h2></div>
      ${list.length ? html`<div class="table-wrap"><table class="table">
        <thead><tr><th>תאריך</th>${cols.map(function (m) { return html`<th>${m.name}</th>`; })}${showRatio ? html`<th>יחס לגובה</th>` : ''}<th><span class="sr">עריכה</span></th></tr></thead>
        <tbody>${list.slice().reverse().map(function (m) {
          return html`<tr><th>${L.fmtDate(m.date)}</th>${cols.map(function (d) { return html`<td>${m[d.id] != null ? L.num(m[d.id]) : '·'}</td>`; })}
            ${showRatio ? html`<td>${m.waist != null ? L.ratio2(m.waist / height) : '·'}</td>` : ''}
            <td><button type="button" class="icon-btn icon-sm" data-act="metric-open" data-date="${m.date}" aria-label="עריכת המדידה מ-${L.fmtDate(m.date)}">${icon('edit')}</button></td></tr>`;
        })}</tbody></table></div>` : html`<p class="empty">כאן תופיע טבלה של כל המדידות.</p>`}
      <details class="more"><summary>איך מודדים נכון</summary>
        <ul class="ticks">${D.MEASURE_HOWTO.map(function (t) { return html`<li>${t}</li>`; })}</ul></details>
    </section>

    <section class="block">
      <div class="block-head"><h2>בדיקות דם ולחץ דם</h2>
        <button type="button" class="link" data-act="lab-open">הוספת בדיקה</button></div>
      ${lab ? html`<p class="muted">הבדיקה האחרונה: ${L.fmtDate(lab.date)}${prevLab ? ' · השינוי מהבדיקה הקודמת מוצג ליד כל ערך' : ''}</p>
        <dl class="labs">${D.LABS.filter(function (d) { return lab[d.id] != null; }).map(function (d) {
          var ch = prevLab && prevLab[d.id] != null ? Math.round((lab[d.id] - prevLab[d.id]) * 10) / 10 : null;
          return html`<div><dt>${d.name}</dt><dd><b>${L.num(lab[d.id])}</b> ${d.unit} ${ch ? delta(ch, d.id !== 'hdl') : ''}${d.ref ? html`<small>${d.ref}</small>` : ''}</dd></div>`;
        })}</dl>
        <button type="button" class="btn btn-ghost btn-sm" data-act="lab-open" data-date="${lab.date}">${icon('edit')}<span>עריכת הבדיקה האחרונה</span></button>` :
        html`<p class="empty">כשיש תוצאות של בדיקת דם, רושמים אותן כאן ורואים את השינוי מבדיקה לבדיקה.</p>`}
      <p class="muted">ערכי היעד כלליים בלבד. את היעד האישי קובעים עם רופא המשפחה.</p>
    </section>`;
  };

  /* ================= סיכום שבועי ================= */
  function statRow(label, done, total, note) {
    return html`<div class="wk-row"><div class="wk-top"><span>${label}</span><b>${done}<i> מתוך ${total}</i></b></div>${U.meter(done, total)}${note ? html`<small>${note}</small>` : ''}</div>`;
  }

  U.views.week = function () {
    var p = S.profile(), plan = p.plan, today = L.today();
    var ws = L.addDays(L.weekStart(today), U.weekOffset * 7), we = L.addDays(ws, 6);
    var s = L.weekStats(p, ws, today), isCur = U.weekOffset === 0;
    var check = p.checkins.filter(function (c) { return c.ws === ws; })[0];
    var due = L.checkinTarget(p, today);
    var canPrev = L.addDays(ws, -1) >= L.weekStart(plan.startDate), canNext = U.weekOffset < 0;
    var isLatest = check && p.checkins[p.checkins.length - 1] === check;
    var started = we >= plan.startDate;

    return html`
    <header class="page-head"><h1>סיכום שבועי</h1>
      <p>פעם בשבוע עוצרים, מסתכלים מה עבד, והתוכנית מתעדכנת בהתאם.</p></header>

    <div class="weeknav">
      <button type="button" class="icon-btn" data-act="week-nav" data-d="-1" aria-label="השבוע הקודם"${canPrev ? '' : U.raw(' disabled')}>${icon('back')}</button>
      <div><b>${isCur ? 'השבוע' : 'שבוע ' + L.weekNumber(p, ws)}</b><span>${L.fmtDate(ws)} עד ${L.fmtDate(we)}</span></div>
      <button type="button" class="icon-btn" data-act="week-nav" data-d="1" aria-label="השבוע הבא"${canNext ? '' : U.raw(' disabled')}>${icon('fwd')}</button>
    </div>

    ${due === ws || (!check && due && isCur) ? html`<section class="callout">
      <div><h2>${due === ws ? 'השבוע הזה מחכה לסיכום' : 'השבוע הקודם מחכה לסיכום'}</h2><p>עונים על כמה שאלות קצרות, והתוכנית לשבוע הבא מתעדכנת.</p></div>
      <button type="button" class="btn btn-main" data-act="checkin-start" data-ws="${due}">למלא סיכום</button>
    </section>` : ''}

    ${started ? html`<section class="block">
      <div class="block-head"><h2>השבוע במספרים</h2><span class="count"><b>${s.activeDays}</b> ${s.activeDays === 1 ? 'יום פעיל' : 'ימים פעילים'}</span></div>
      <div class="wk">
        ${statRow('אימוני כוח', s.strengthDone, Math.max(s.strengthPlan, s.strengthDone))}
        ${statRow('הליכות', s.walksDone, Math.max(s.walksPlan, s.walksDone), s.walkMin ? s.walkMin + ' דקות בסך הכול' : '')}
        ${statRow('ארוחות שסומנו', s.mealsDone, s.mealsPlan)}
        ${statRow('ימים עם מספיק מים', s.waterHits, s.days)}
        ${statRow('לילות ביעד השינה', s.sleepHits, s.days, s.sleepN ? 'ממוצע ' + L.num(s.sleepAvg) + ' שעות בלילה' : 'עוד לא נרשמה שינה')}
      </div>
      ${s.waistDelta != null || s.weightDelta != null ? html`<p class="lead">${s.waistDelta != null ? html`מותניים ${delta(s.waistDelta, true)} ס״מ` : ''}${s.waistDelta != null && s.weightDelta != null ? ' · ' : ''}${s.weightDelta != null ? html`משקל ${delta(s.weightDelta, true)} ק״ג` : ''}</p>` : ''}
    </section>` : html`<p class="empty">התוכנית התחילה אחרי השבוע הזה.</p>`}

    ${check ? html`<section class="block">
      <div class="block-head"><h2>מה עדכנו אחרי הסיכום</h2></div>
      <ul class="changes">${check.changes.map(function (c) { return html`<li><b>${c.title}</b><span>${c.why}</span></li>`; })}</ul>
      ${check.note ? html`<p class="lead">ההערה שלך: ${check.note}</p>` : ''}
      ${isLatest && check.before ? html`<button type="button" class="btn btn-ghost btn-sm" data-act="checkin-undo">ביטול השינויים וחזרה לתוכנית הקודמת</button>` : ''}
    </section>` : (isCur && !due && started ? html`<section class="block">
      <div class="block-head"><h2>סיכום השבוע</h2></div>
      <p class="lead">הסיכום נפתח ביום שישי. אפשר למלא אותו גם עכשיו.</p>
      <button type="button" class="btn btn-ghost" data-act="checkin-start" data-ws="${ws}">למלא כבר עכשיו</button>
    </section>` : '')}

    <section class="block">
      <div class="block-head"><h2>הישגים</h2><span class="count"><b>${Object.keys(p.badges).length}</b> מתוך ${D.BADGES.length}</span></div>
      <ul class="badges">${D.BADGES.map(function (b) {
        var got = p.badges[b.id];
        return html`<li class="badge${got ? ' got' : ''}"><span class="badge-ic">${icon(got ? 'star' : 'target')}</span><b>${b.name}</b><small>${got ? L.fmtDate(got) : b.desc}</small></li>`;
      })}</ul>
    </section>

    ${p.changes.length ? html`<section class="block">
      <div class="block-head"><h2>יומן שינויים בתוכנית</h2></div>
      <ul class="log">${p.changes.slice().reverse().slice(0, 12).map(function (c) { return html`<li><span>${L.fmtDate(c.date)}</span>${c.text}</li>`; })}</ul>
    </section>` : ''}`;
  };

  /* ---------- ריחוף על הגרף: קו אנכי ותווית עם הערך ---------- */
  function chartMove(ev) {
    var chart = ev.target.closest && ev.target.closest('.chart');
    if (!chart) return;
    var svg = chart.querySelector('svg'), box = svg.getBoundingClientRect();
    var pts = JSON.parse(chart.dataset.points), px = (ev.clientX - box.left) / box.width * 340, best = pts[0];
    pts.forEach(function (q) { if (Math.abs(q[0] - px) < Math.abs(best[0] - px)) best = q; });
    var cross = svg.querySelector('.cross'), dot = svg.querySelector('.dot-h'), tip = chart.querySelector('.tip');
    cross.setAttribute('x1', best[0]); cross.setAttribute('x2', best[0]); cross.setAttribute('visibility', 'visible');
    dot.setAttribute('cx', best[0]); dot.setAttribute('cy', best[1]); dot.setAttribute('visibility', 'visible');
    tip.hidden = false;
    tip.textContent = best[3] + ' · ' + best[2] + ' ' + chart.dataset.unit;
    var left = best[0] / 340 * box.width;
    tip.style.left = Math.max(48, Math.min(box.width - 48, left)) + 'px';
    tip.style.top = Math.max(0, best[1] / 200 * box.height - 40) + 'px';
  }
  function chartLeave(ev) {
    var chart = ev.target.closest && ev.target.closest('.chart');
    if (!chart) return;
    chart.querySelector('.cross').setAttribute('visibility', 'hidden');
    chart.querySelector('.dot-h').setAttribute('visibility', 'hidden');
    chart.querySelector('.tip').hidden = true;
  }
  document.addEventListener('pointermove', chartMove);
  document.addEventListener('pointerdown', chartMove);
  document.addEventListener('pointerout', function (ev) {
    var chart = ev.target.closest && ev.target.closest('.chart');
    if (chart && !(ev.relatedTarget && chart.contains(ev.relatedTarget))) chartLeave(ev);
  });

  /* ---------- פעולות של המסכים ---------- */
  U.actions.water = function (d) {
    var day = S.day(L.today()), n = +d.n;
    day.water = (day.water || 0) === n ? n - 1 : n;
    if (day.water === S.profile().plan.water) U.toast('יעד המים הושלם. ' + U.cheer(), 'good');
    U.commit();
  };
  U.actions['food-day'] = function (d) { U.foodDate = d.date; U.renderMain(); };
  U.actions['metric-pick'] = function (d) { U.metric = d.v; U.renderMain(); };

  /* גובה: נדרש כדי לחשב את יחס המותניים לגובה */
  U.actions['height-open'] = function () { U.openSheet('height', { title: 'גובה' }); };
  U.sheets.height = function () {
    var p = S.profile();
    return U.sheetFrame('הגובה שלי', html`
      <p class="muted">לפי הגובה מחושב יעד המותניים: פחות מחצי הגובה.</p>
      ${U.stepper({ id: 'h-height', value: p.info.height, placeholder: 170, step: 1, min: 120, max: 220, unit: 'ס״מ', label: 'גובה', big: true })}`,
      html`<button type="button" class="btn btn-main" data-act="height-save">שמירה</button>`);
  };
  U.actions['height-save'] = function () {
    var p = S.profile(), h = U.numVal('h-height');
    if (h == null || h < 120 || h > 220) { U.toast('מזינים גובה בסנטימטרים, בין 120 ל-220'); return; }
    p.info.height = Math.round(h);
    U.sheet = null;
    U.toast('הגובה נשמר. היעד: מותניים של פחות מ-' + L.num(L.waistRatio(p).goal) + ' ס״מ.', 'good'); U.commit();
  };
  U.actions['week-nav'] = function (d) { U.weekOffset = Math.min(0, U.weekOffset + (+d.d)); U.renderMain(); };

  /* סימון מהיר של ארוחה לפי התפריט המתוכנן */
  U.actions['meal-toggle'] = function (d) {
    var p = S.profile(), day = S.day(d.date);
    day.meals = day.meals || {};
    var m = day.meals[d.slot];
    if (m && m.done) { delete day.meals[d.slot]; }
    else {
      var planned = L.dayMeal(p, d.date, d.slot);
      day.meals[d.slot] = { done: true, opt: planned ? planned.id : null, text: '' };
      U.toast(U.cheer(), 'good');
    }
    U.commit();
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
