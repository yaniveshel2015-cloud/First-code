/* צעד צעד — מסכים מלאים: פתיחה, סיכום שבועי, הגדרות, עריכת אימון. */
(function (root) {
  'use strict';
  var TZ = root.TZ, D = TZ.data, L = TZ.logic, S = TZ.store, U = TZ.ui;
  var html = U.html, icon = U.icon;

  function pageHead(title, act) {
    return html`<header class="pg-head">
      <button type="button" class="icon-btn" data-act="${act || 'close-page'}" aria-label="חזרה">${icon('back')}</button>
      <h1>${title}</h1><span class="pg-space"></span></header>`;
  }

  /* ================= מסך פתיחה ================= */
  U.pages.welcome = function (pg) {
    var who = pg.who || 'both';
    return html`<div class="welcome">
      <div class="welcome-hero">
        <p class="eyebrow">כושר ותזונה, בהדרגה</p>
        <h1>צעד צעד</h1>
        <p>תוכנית אחת לאלי ואחת לסיגלית. אימונים, תפריט, שינה ומדדים, עם סיכום שבועי שמתאים את הכול אליכם.</p>
      </div>
      <div class="welcome-body">
        <ul class="ticks">
          <li>אימון כוח אחד בשבוע להתחלה, עם טיימרים והסבר לכל תרגיל.</li>
          <li>תפריט יומי בשעות קבועות, שמתחשב בכולסטרול ובסוכר.</li>
          <li>פעם בשבוע עונים על כמה שאלות, והתוכנית מתעדכנת.</li>
        </ul>
        <div class="field"><span>מי משתמש במכשיר הזה?</span>
          <div class="chips">${[['both', 'שנינו'], ['eli', 'רק אלי'], ['sigalit', 'רק סיגלית']].map(function (o) {
            return html`<button type="button" class="chip${who === o[0] ? ' on' : ''}" data-act="welcome-who" data-v="${o[0]}" aria-pressed="${who === o[0] ? 'true' : 'false'}">${o[1]}</button>`;
          })}</div>
          <small>הנתונים נשמרים במכשיר הזה בלבד. אפשר לשנות בהגדרות.</small></div>
        <p class="notice">${icon('heart')}<span>${D.DISCLAIMER}</span></p>
        <button type="button" class="btn btn-main btn-xl" data-act="welcome-go">הבנתי, מתחילים</button>
      </div>
    </div>`;
  };
  U.actions['welcome-who'] = function (d) { U.page.who = d.v; U.renderPage(true); };
  U.actions['welcome-go'] = function () {
    var who = U.page.who || 'both';
    S.state.device = who; S.state.welcomed = true;
    S.state.active = who === 'both' ? 'eli' : who;
    S.flush();
    U.page = null; U.renderPage(); U.refresh();
    U.openSheet('setup', { title: 'התאמת התוכנית' });
  };

  /* ================= סיכום שבועי ================= */
  var STEPS = D.CHECKIN.length + 1;

  U.actions['checkin-start'] = function (d) {
    var p = S.profile(), ws = d.ws || L.weekStart(L.today());
    U.openPage('checkin', { ws: ws, step: 0, answers: { pain: [], worked: [], didnt: [] }, result: null, note: '' });
    if (!p.workouts.some(function (w) { return w.date >= ws && w.date <= L.addDays(ws, 6); })) U.page.answers.workoutFeel = 'none';
    U.renderPage();
  };

  U.pages.checkin = function (pg) {
    var p = S.profile(), today = L.today();
    if (pg.result) {
      var s = pg.stats;
      return html`<div class="pg pg-checkin">
        ${pageHead('התוכנית לשבוע הבא', 'checkin-close')}
        <div class="pg-body">
          <div class="result-hero">
            <p class="eyebrow">שבוע ${L.weekNumber(p, pg.ws)} הושלם</p>
            <h2>${s.strengthDone + s.walksDone > 0 ? 'שבוע של עבודה, ' + p.name : 'שבוע חדש מתחיל, ' + p.name}</h2>
            <p>${L.cnt(s.strengthDone, 'אימון כוח אחד', 'אימוני כוח')} · ${L.cnt(s.walksDone, 'הליכה אחת', 'הליכות')} · ${L.cnt(s.mealsDone, 'ארוחה אחת סומנה', 'ארוחות סומנו')} · ${L.cnt(s.activeDays, 'יום פעיל אחד', 'ימים פעילים')}</p>
          </div>
          <h3 class="sub">מה מתעדכן, ולמה</h3>
          <ul class="changes">${pg.result.changes.map(function (c) { return html`<li><b>${c.title}</b><span>${c.why}</span></li>`; })}</ul>
          ${pg.result.plan.focus ? html`<p class="focus-text">${icon('target')}<span>המיקוד של השבוע: ${D.FOCUS[pg.result.plan.focus]}</span></p>` : ''}
          <p class="muted">כל שינוי אפשר לערוך בהגדרות, או לבטל מעמוד הסיכום השבועי.</p>
          <h3 class="sub">ומה עם העבודה בשבוע הבא?</h3>
          <p class="muted">מסמנים באילו ימים עובדים ובאילו שעות, והתוכנית של כל יום מסתדרת סביב זה.</p>
          <button type="button" class="btn btn-ghost" data-act="weekplan-open"${L.dow(today) >= 5 ? U.raw(' data-next') : ''}>${icon('work')}<span>לסמן ימי עבודה</span></button>
          <h3 class="sub">תזכורות לשבוע החדש</h3>
          <p class="muted">אחרי שהתוכנית התעדכנה וימי העבודה סומנו, אפשר להוסיף את התזכורות ליומן של הטלפון.</p>
          <button type="button" class="btn btn-ghost" data-act="cal-open">${icon('bell')}<span>תזכורות ליומן</span></button>
        </div>
        <footer class="pg-foot"><button type="button" class="btn btn-main btn-xl" data-act="checkin-close">מעולה, ממשיכים</button></footer>
      </div>`;
    }
    var last = pg.step >= D.CHECKIN.length, q = D.CHECKIN[pg.step], body;
    if (last) {
      var lw = L.lastMetric(p, 'waist'), lk = L.lastMetric(p, 'weight');
      body = html`<h2 class="q">מדידה שבועית והערות</h2>
        <p class="muted">לא חובה. אם מדדתם השבוע, זה הזמן לרשום.</p>
        <div class="field"><span>מותניים</span>${U.stepper({ id: 'ck-waist', value: null, placeholder: lw ? lw.waist : 95, step: 0.5, min: 40, max: 200, unit: 'ס״מ', label: 'היקף מותניים' })}</div>
        <div class="field"><span>משקל</span>${U.stepper({ id: 'ck-weight', value: null, placeholder: lk ? lk.weight : 80, step: 0.1, min: 30, max: 250, unit: 'ק״ג', label: 'משקל' })}</div>
        <label class="field"><span>משהו נוסף שכדאי לזכור מהשבוע הזה?</span><textarea id="ck-note" rows="3" maxlength="300" placeholder="למשל: היה שבוע עמוס בעבודה">${pg.note || ''}</textarea></label>`;
    } else {
      var sel = pg.answers[q.id], many = q.type === 'many';
      body = html`<h2 class="q">${q.q}</h2>${q.hint ? html`<p class="muted">${q.hint}</p>` : ''}
        <div class="answers${many ? ' answers-many' : ''}" role="${many ? 'group' : 'radiogroup'}">${q.opts.map(function (o) {
          var on = many ? (sel || []).indexOf(o[0]) !== -1 : sel === o[0];
          return html`<button type="button" class="answer${on ? ' on' : ''}" data-act="checkin-pick" data-v="${o[0]}" ${many ? U.raw('aria-pressed="' + on + '"') : U.raw('role="radio" aria-checked="' + on + '"')}>
            <span class="opt-radio${many ? ' opt-box' : ''}">${on ? icon('check') : ''}</span><span>${o[1]}</span></button>`;
        })}</div>
        ${q.free ? html`<label class="field"><span>${q.free}</span><input id="ck-free" type="text" maxlength="120" data-change="checkin-free" value="${pg.answers[q.id + 'Text'] || ''}"></label>` : ''}`;
    }
    return html`<div class="pg pg-checkin">
      ${pageHead('סיכום השבוע', 'checkin-close-ask')}
      <div class="pg-progress">${U.meter(pg.step + 1, STEPS)}<span>שאלה ${pg.step + 1} מתוך ${STEPS}</span></div>
      <div class="pg-body">${body}</div>
      <footer class="pg-foot"><div class="row row-2">
        <button type="button" class="btn btn-ghost btn-xl" data-act="checkin-prev"${pg.step === 0 ? U.raw(' disabled') : ''}>הקודם</button>
        <button type="button" class="btn btn-main btn-xl" data-act="${last ? 'checkin-submit' : 'checkin-next'}">${last ? 'לעדכן את התוכנית' : 'הבא'}</button>
      </div></footer>
    </div>`;
  };

  U.actions['checkin-pick'] = function (d) {
    var pg = U.page, q = D.CHECKIN[pg.step];
    if (q.type === 'many') {
      var list = pg.answers[q.id] || [], i = list.indexOf(d.v);
      if (i !== -1) list.splice(i, 1);
      else if (d.v === 'none') list = ['none'];
      else { list = list.filter(function (x) { return x !== 'none'; }); list.push(d.v); }
      pg.answers[q.id] = list;
      U.renderPage(true);
    } else {
      pg.answers[q.id] = d.v;
      U.renderPage(true);
      setTimeout(function () { if (U.page === pg && D.CHECKIN[pg.step] === q) { pg.step++; U.renderPage(); } }, 260);
    }
  };
  U.changes['checkin-free'] = function (d, el) {
    var pg = U.page, q = D.CHECKIN[pg.step];
    if (q) pg.answers[q.id + 'Text'] = el.value.trim().slice(0, 120);
  };
  U.actions['checkin-next'] = function () { var pg = U.page; if (pg.step < STEPS - 1) { pg.step++; U.renderPage(); } };
  U.actions['checkin-prev'] = function () {
    var pg = U.page;
    if (pg.step >= D.CHECKIN.length) pg.note = U.strVal('ck-note');
    if (pg.step > 0) { pg.step--; U.renderPage(); }
  };
  U.actions['checkin-close-ask'] = function () {
    U.confirm({ title: 'לצאת מהסיכום?', text: 'התשובות לא יישמרו. אפשר למלא את הסיכום מאוחר יותר.', yes: 'לצאת', no: 'להמשיך למלא', act: 'checkin-close' });
  };
  U.actions['checkin-close'] = function () { U.sheet = null; U.renderSheet(); U.page = null; U.renderPage(); U.go('week'); U.refresh(); };

  U.actions['checkin-submit'] = function () {
    var pg = U.page, p = S.profile(), today = L.today();
    var note = U.strVal('ck-note').slice(0, 300);
    U.saveMetric(p, today, { waist: U.numVal('ck-waist'), weight: U.numVal('ck-weight') });
    var stats = L.weekStats(p, pg.ws, today), r = L.adapt(p, pg.answers, stats, today);
    p.checkins.forEach(function (c) { delete c.before; });
    p.checkins.push({ ws: pg.ws, date: today, answers: pg.answers, note: note, changes: r.changes, before: L.clone(p.plan) });
    p.checkins.sort(function (a, b) { return a.ws < b.ws ? -1 : a.ws > b.ws ? 1 : 0; });
    r.changes.forEach(function (c) { p.changes.push({ date: today, text: c.title }); });
    if (p.changes.length > 60) p.changes = p.changes.slice(-60);
    p.plan = r.plan;
    pg.result = r; pg.stats = stats;
    U.commit({ quiet: true, delay: 900 });
    U.renderPage();
  };

  U.actions['checkin-undo'] = function () {
    U.confirm({ title: 'לבטל את השינויים?', text: 'התוכנית תחזור למצב שהייתה בו לפני הסיכום האחרון. התשובות עצמן יישארו.', yes: 'לבטל את השינויים', act: 'checkin-undo-go' });
  };
  U.actions['checkin-undo-go'] = function () {
    var p = S.profile(), c = p.checkins[p.checkins.length - 1];
    if (c && c.before) {
      p.plan = c.before; delete c.before;
      c.changes = [{ title: 'השינויים בוטלו', why: 'התוכנית חזרה למצב שהייתה בו לפני הסיכום.' }];
      p.changes.push({ date: L.today(), text: 'ביטול השינויים של הסיכום השבועי' });
    }
    U.sheet = null; U.toast('התוכנית הקודמת הוחזרה'); U.commit();
  };

  /* ================= הגדרות ================= */
  U.actions['settings-open'] = function (d) { U.openPage('settings', { sec: d.sec || null }); if (d.sec) { var el = document.getElementById('sec-' + d.sec); if (el) el.scrollIntoView(); } };

  function toggle(k, on, label, hint) {
    return html`<label class="switch"><input type="checkbox" data-change="set" data-k="${k}"${on ? U.raw(' checked') : ''}><span class="switch-ui"></span><span class="switch-text"><b>${label}</b>${hint ? html`<small>${hint}</small>` : ''}</span></label>`;
  }
  function setChips(k, opts, cur) {
    return html`<div class="chips">${opts.map(function (o) {
      var on = String(cur) === String(o[0]);
      return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="set-chip" data-k="${k}" data-v="${o[0]}" aria-pressed="${on ? 'true' : 'false'}">${o[1]}</button>`;
    })}</div>`;
  }
  function setDays(k, cur) {
    return html`<div class="chips chips-days">${D.DAYS_SHORT.map(function (n, i) {
      var on = cur.indexOf(i) !== -1;
      return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="set-day" data-k="${k}" data-v="${i}" aria-pressed="${on ? 'true' : 'false'}" aria-label="יום ${D.DAYS[i]}">${n}</button>`;
    })}</div>`;
  }
  function setStep(k, value, o) {
    return U.stepper({ id: 'set-' + k, value: value, step: o.step, min: o.min, max: o.max, unit: o.unit, label: o.label, change: 'set', data: 'data-k="' + k + '"' });
  }

  U.pages.settings = function () {
    var p = S.profile(), plan = p.plan, st = S.state;
    return html`<div class="pg pg-settings">
      ${pageHead('ההגדרות של ' + p.name)}
      <div class="pg-body">
        <p class="muted">כל שינוי נשמר מיד. ההגדרות כאן שייכות ל${p.name} בלבד.</p>

        <section class="set" id="sec-me"><h2>הפרטים שלי</h2>
          <label class="field"><span>שם</span><input type="text" maxlength="20" value="${p.name}" data-change="set" data-k="name"></label>
          <div class="field"><span>פנייה בלשון</span>${setChips('gender', [['m', 'זכר'], ['f', 'נקבה']], p.gender)}</div>
          <div class="field"><span>צבע העמוד שלי</span><div class="swatches">${D.COLORS.map(function (c) {
            return html`<button type="button" class="swatch c-${c.id}${p.color === c.id ? ' on' : ''}" data-act="set-chip" data-k="color" data-v="${c.id}" aria-pressed="${p.color === c.id ? 'true' : 'false'}" aria-label="${c.name}">${p.color === c.id ? icon('check') : ''}</button>`;
          })}</div></div>
          <div class="grid2">
            <label class="field"><span>גיל</span><input type="number" inputmode="numeric" min="18" max="100" value="${p.info.age != null ? p.info.age : ''}" data-change="set" data-k="age"></label>
            <label class="field"><span>גובה (ס״מ)</span><input type="number" inputmode="numeric" min="120" max="220" value="${p.info.height != null ? p.info.height : ''}" data-change="set" data-k="height"></label>
          </div>
          <label class="field"><span>תאריך תחילת התוכנית</span><input type="date" value="${plan.startDate}" max="${L.today()}" data-change="set" data-k="startDate"></label>
        </section>

        <section class="set" id="sec-work"><h2>עבודה</h2>
          <div class="field"><span>ימי עבודה קבועים</span>${setDays('workDays', p.work.days)}
            <small>ביום עבודה שעות הארוחות זזות סביב המשמרת, המנות מתאימות לקופסה, ואימון כוח עובר ליום פנוי. כל יום אפשר לשנות בנפרד מהמסך ״היום״.</small></div>
          <div class="grid2">
            <label class="field"><span>מתחילים</span><input type="time" value="${p.work.start}" data-change="set" data-k="workStart"></label>
            <label class="field"><span>מסיימים</span><input type="time" value="${p.work.end}" data-change="set" data-k="workEnd"></label>
          </div>
          <div class="field"><span>מהקימה ועד תחילת העבודה</span>${setStep('workPrep', p.work.prep, { step: 15, min: 15, max: 180, unit: 'דקות', label: 'דקות מהקימה עד תחילת העבודה' })}
            <small>לפי זה נקבעת שעת הקימה בימי עבודה, וממנה שעת השינה בלילה שלפני.</small></div>
          <button type="button" class="btn btn-ghost" data-act="weekplan-open">${icon('work')}<span>לסמן את ימי העבודה של השבוע</span></button>
        </section>

        <section class="set" id="sec-remind"><h2>תזכורות</h2>
          <p class="muted">ארוחות, אימון, הליכה, שינה ותזכורות משלך: ביומן של הטלפון, או כהתראה מהאפליקציה.</p>
          <button type="button" class="btn btn-ghost" data-act="reminders-open">${icon('bell')}<span>לעריכת התזכורות</span></button>
        </section>

        <section class="set" id="sec-train"><h2>אימוני כוח</h2>
          <div class="field"><span>ימי אימון</span>${setDays('strengthDays', plan.strengthDays)}
            <small>${plan.strengthDays.length === 1 ? 'אימון אחד בשבוע.' : plan.strengthDays.length + ' אימונים בשבוע.'} עדיף יום מנוחה בין אימון לאימון.</small></div>
          <label class="field"><span>שעת האימון</span><input type="time" value="${plan.trainTime}" data-change="set" data-k="trainTime"></label>
          <div class="field"><span>שלב בתוכנית</span>${setChips('stage', D.STAGES.map(function (s, i) { return [i, (i + 1) + '. ' + s.name]; }), plan.stage)}
            <small>${D.STAGES[plan.stage].about} שינוי שלב מעדכן סטים, חזרות, מנוחה ורשימת תרגילים.</small></div>
          <div class="grid2">
            <div class="field"><span>סטים לתרגיל</span>${setStep('sets', plan.sets, { step: 1, min: 1, max: 5, label: 'סטים' })}</div>
            <div class="field"><span>מנוחה בין סטים</span>${setStep('restSec', plan.restSec, { step: 15, min: 30, max: 240, unit: 'שנ׳', label: 'שניות מנוחה' })}</div>
            <div class="field"><span>חזרות, מינימום</span>${setStep('repMin', plan.repMin, { step: 1, min: 3, max: 30, label: 'מינימום חזרות' })}</div>
            <div class="field"><span>חזרות, מקסימום</span>${setStep('repMax', plan.repMax, { step: 1, min: 3, max: 30, label: 'מקסימום חזרות' })}</div>
          </div>
          <div class="field"><span>זמן החזקה בתרגילי זמן</span>${setStep('holdSec', plan.holdSec, { step: 5, min: 10, max: 120, unit: 'שנ׳', label: 'שניות החזקה' })}</div>
          ${toggle('short', plan.short, 'אימון קצר', 'ארבעת התרגילים הראשונים והאחרון. כ-25 דקות.')}
          ${toggle('hold', plan.hold, 'לא להעלות משקלים השבוע', 'ההצעות יישארו על המשקל הקודם.')}
          <div class="row">
            <button type="button" class="btn btn-ghost" data-act="edit-workout" data-key="A">${icon('edit')}<span>תרגילי אימון A</span></button>
            <button type="button" class="btn btn-ghost" data-act="edit-workout" data-key="B">${icon('edit')}<span>תרגילי אימון B</span></button>
          </div>
        </section>

        <section class="set" id="sec-walk"><h2>הליכות</h2>
          <div class="field"><span>ימי הליכה</span>${setDays('cardioDays', plan.cardioDays)}</div>
          <div class="field"><span>משך כל הליכה</span>${setStep('cardioMin', plan.cardioMin, { step: 5, min: 5, max: 120, unit: 'דקות', label: 'דקות הליכה' })}</div>
        </section>

        <section class="set" id="sec-food"><h2>ארוחות ותפריט</h2>
          <div class="slots">${plan.slots.map(function (s, i) {
            return html`<div class="slot-row">
              <label class="check"><input type="checkbox" data-change="set" data-k="slot-on" data-i="${i}"${s.on ? U.raw(' checked') : ''}><span class="sr">להפעיל את ${s.name}</span></label>
              <input type="text" maxlength="24" value="${s.name}" data-change="set" data-k="slot-name" data-i="${i}" aria-label="שם הארוחה">
              <input type="time" value="${s.time}" data-change="set" data-k="slot-time" data-i="${i}" aria-label="שעת ${s.name}">
            </div>`;
          })}</div>
          <div class="field"><span>סוג התפריט</span>${setChips('menuMode', [['varied', 'מגוון'], ['simple', 'פשוט, חוזר על עצמו']], plan.menuMode)}
            <small>בחירה כאן מחליפה את התפריט השבועי בתפריט ההתחלתי מהסוג שנבחר.</small></div>
          <div class="field"><span>גודל המנות</span>${setChips('portion', [['small', 'קטנות'], ['normal', 'רגילות'], ['plus', 'מוגדלות']], plan.portion)}</div>
          <div class="field"><span>יעד מים ביום</span>${setStep('water', plan.water, { step: 1, min: 4, max: 14, unit: 'כוסות', label: 'כוסות מים' })}</div>
        </section>

        <section class="set" id="sec-sleep"><h2>שינה</h2>
          <div class="grid2">
            <label class="field"><span>שעת קימה</span><input type="time" value="${plan.wake}" data-change="set" data-k="wake"></label>
            <div class="field"><span>שעות שינה</span>${setStep('sleepHours', plan.sleepHours, { step: 0.5, min: 5, max: 10, unit: 'שעות', label: 'שעות שינה' })}</div>
          </div>
          <p class="lead">למיטה עד <b class="clock" id="set-bed">${L.bedtime(plan)}</b>. ההמלצה למבוגרים: 7 עד 8 שעות בלילה.</p>
          <p class="muted">בלילה שלפני יום עבודה השעה מוקדמת יותר, לפי שעת תחילת העבודה. היא מופיעה במסך ״היום״.</p>
        </section>

        <section class="set" id="sec-device"><h2>המכשיר הזה</h2>
          <div class="field"><span>מי משתמש במכשיר</span>${setChips('device', [['both', 'שנינו'], ['eli', 'רק ' + st.profiles.eli.name], ['sigalit', 'רק ' + st.profiles.sigalit.name]], st.device)}</div>
          ${toggle('sound', st.sound, 'צלילים', 'צפצוף בסוף מנוחה ובסוף תרגיל, וצליל קצר בתזכורות.')}
        </section>

        <section class="set" id="sec-backup"><h2>גיבוי ושחזור</h2>
          <p class="muted">הנתונים שמורים רק במכשיר הזה. גיבוי מאפשר להעביר אותם לטלפון אחר, או לשמור עותק ליתר ביטחון.</p>
          <div class="row">
            ${U.canSave() ? html`<button type="button" class="btn btn-ghost" data-act="backup-download">${icon('download')}<span>להוריד קובץ גיבוי</span></button>` : ''}
            <button type="button" class="btn btn-ghost" data-act="backup-copy">${icon('copy')}<span>להעתיק את הגיבוי</span></button>
          </div>
          <details class="more"><summary>שחזור מגיבוי</summary>
            <label class="field"><span>בחירת קובץ גיבוי</span><input type="file" id="restore-file" accept=".json,application/json" data-change="restore-file"></label>
            <label class="field"><span>או הדבקת טקסט הגיבוי</span><textarea id="restore-text" rows="3" dir="ltr"></textarea></label>
            <button type="button" class="btn btn-ghost" data-act="restore-ask">לשחזר מהטקסט</button>
          </details>
        </section>

        <section class="set" id="sec-reset"><h2>התחלה מחדש</h2>
          <p class="muted">מוחק את כל הנתונים של ${p.name}: אימונים, ארוחות, מדדים וסיכומים. התוכנית חוזרת לנקודת ההתחלה.</p>
          <button type="button" class="btn btn-danger" data-act="reset-ask">${icon('trash')}<span>למחוק את הנתונים של ${p.name}</span></button>
        </section>

        <section class="set"><h2>חשוב לדעת</h2>
          <p class="notice">${icon('heart')}<span>${D.DISCLAIMER}</span></p>
        </section>
      </div>
    </div>`;
  };

  function afterSet(rerenderPage) {
    S.save(); U.profileClass(); U.renderTop(); U.renderMain();
    if (rerenderPage) U.renderPage(true);
  }

  U.changes.set = function (d, el) {
    var p = S.profile(), plan = p.plan, k = d.k, v = el.type === 'checkbox' ? el.checked : el.value, n = parseFloat(v), re = false;
    function clampNum(min, max, dflt) { return isNaN(n) ? dflt : Math.max(min, Math.min(max, n)); }
    if (k === 'name') { p.name = String(v).trim().slice(0, 20) || p.name; }
    else if (k === 'age') p.info.age = isNaN(n) ? null : n;
    else if (k === 'height') p.info.height = isNaN(n) ? null : n;
    else if (k === 'startDate') { if (v && v <= L.today()) { plan.startDate = v; if (plan.stageSince < v) plan.stageSince = v; } }
    else if (k === 'trainTime' || k === 'wake') { if (v) plan[k] = v; }
    else if (k === 'sets') plan.sets = clampNum(1, 5, plan.sets);
    else if (k === 'restSec') plan.restSec = clampNum(30, 240, plan.restSec);
    else if (k === 'repMin') { plan.repMin = clampNum(3, 30, plan.repMin); if (plan.repMax < plan.repMin) { plan.repMax = plan.repMin; re = true; } }
    else if (k === 'repMax') { plan.repMax = clampNum(3, 30, plan.repMax); if (plan.repMin > plan.repMax) { plan.repMin = plan.repMax; re = true; } }
    else if (k === 'holdSec') plan.holdSec = clampNum(10, 120, plan.holdSec);
    else if (k === 'cardioMin') plan.cardioMin = clampNum(5, 120, plan.cardioMin);
    else if (k === 'water') plan.water = Math.round(clampNum(4, 14, plan.water));
    else if (k === 'sleepHours') plan.sleepHours = clampNum(5, 10, plan.sleepHours);
    else if (k === 'short' || k === 'hold') plan[k] = !!v;
    else if (k === 'sound') S.state.sound = !!v;
    else if (k === 'slot-on') {
      plan.slots[+d.i].on = !!v;
      if (!plan.slots.some(function (s) { return s.on; })) { plan.slots[+d.i].on = true; re = true; U.toast('צריך לפחות ארוחה אחת ביום'); }
    }
    else if (k === 'workStart' || k === 'workEnd') {
      var ws = k === 'workStart' ? v : p.work.start, we = k === 'workEnd' ? v : p.work.end;
      if (!v || L.toMin(we) <= L.toMin(ws)) { U.toast('שעת הסיום צריכה להיות אחרי שעת ההתחלה'); re = true; }
      else { p.work.start = ws; p.work.end = we; }
    }
    else if (k === 'workPrep') p.work.prep = Math.round(clampNum(15, 180, p.work.prep));
    else if (k === 'slot-name') plan.slots[+d.i].name = String(v).trim().slice(0, 24) || plan.slots[+d.i].name;
    else if (k === 'slot-time') { if (v) plan.slots[+d.i].time = v; }
    var bed = document.getElementById('set-bed');
    if (bed) bed.textContent = L.bedtime(plan);
    afterSet(re);
  };

  U.actions['set-chip'] = function (d) {
    var p = S.profile(), plan = p.plan, k = d.k, v = d.v;
    if (k === 'gender') p.gender = v;
    else if (k === 'color') p.color = v;
    else if (k === 'stage') {
      if (+v !== plan.stage) {
        L.setStage(plan, +v, L.today());
        p.changes.push({ date: L.today(), text: 'מעבר ידני לשלב ״' + D.STAGES[plan.stage].name + '״' });
        U.toast('עברנו לשלב ״' + D.STAGES[plan.stage].name + '״', 'good');
      }
    }
    else if (k === 'menuMode') { plan.menuMode = v; plan.menu = L.clone(v === 'simple' ? D.MENU_SIMPLE : D.MENU); plan.quick = false; U.toast('התפריט השבועי הוחלף', 'good'); }
    else if (k === 'portion') plan.portion = v;
    else if (k === 'device') {
      S.state.device = v;
      if (v !== 'both') S.state.active = v;
    }
    afterSet(true);
  };

  U.actions['set-day'] = function (d) {
    var plan = S.profile().plan, k = d.k, day = +d.v, list = plan[k], i;
    if (k === 'workDays') {
      list = S.profile().work.days; i = list.indexOf(day);
      if (i !== -1) list.splice(i, 1); else { list.push(day); list.sort(); }
      afterSet(true);
      return;
    }
    i = list.indexOf(day);
    if (i !== -1) {
      if (k === 'strengthDays' && list.length === 1) { U.toast('צריך לפחות אימון כוח אחד בשבוע'); return; }
      list.splice(i, 1);
    } else {
      if (k === 'strengthDays' && list.length >= 4) { U.toast('ארבעה אימוני כוח בשבוע הם המקסימום'); return; }
      list.push(day); list.sort();
      /* יום לא יכול להיות גם אימון כוח וגם הליכה */
      var other = k === 'strengthDays' ? 'cardioDays' : 'strengthDays';
      if (k === 'strengthDays') plan[other] = plan[other].filter(function (x) { return x !== day; });
      else if (plan.strengthDays.indexOf(day) !== -1) { list.splice(list.indexOf(day), 1); U.toast('ביום הזה יש אימון כוח'); return; }
    }
    afterSet(true);
  };

  /* ---------- גיבוי ---------- */
  U.actions['backup-download'] = function () {
    U.saveFile('tzaad-tzaad-' + L.today() + '.json', S.exportText(), 'application/json').then(function (res) {
      if (res === 'saved') U.toast('קובץ הגיבוי ירד. אם לא, משתמשים ב״להעתיק את הגיבוי״.');
      else if (res !== 'declined') U.toast('ההורדה לא הצליחה. משתמשים ב״להעתיק את הגיבוי״.');
    });
  };
  U.actions['backup-copy'] = function () {
    var text = S.exportText();
    function fallback() { U.openSheet('backupText', { text: text, title: 'גיבוי' }); }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { U.toast('הגיבוי הועתק. מדביקים אותו בהודעה לעצמכם ושומרים.', 'good'); }, fallback);
      } else fallback();
    } catch (e) { fallback(); }
  };
  U.sheets.backupText = function (o) {
    return U.sheetFrame('טקסט הגיבוי', html`<p class="muted">מסמנים את כל הטקסט, מעתיקים, ושומרים בהודעה או בפתק.</p>
      <textarea class="backup-text" rows="8" dir="ltr" readonly>${o.text}</textarea>`);
  };
  U.changes['restore-file'] = function (d, el) {
    var f = el.files && el.files[0];
    if (!f) return;
    var r = new FileReader();
    r.onload = function () { var t = document.getElementById('restore-text'); if (t) t.value = String(r.result); U.actions['restore-ask'](); };
    r.onerror = function () { U.toast('לא הצלחנו לקרוא את הקובץ'); };
    r.readAsText(f);
  };
  U.actions['restore-ask'] = function () {
    var text = U.strVal('restore-text');
    if (!text) { U.toast('בוחרים קובץ או מדביקים את טקסט הגיבוי'); return; }
    try { var o = JSON.parse(text); if (!(o.state || o).profiles) throw new Error('bad'); }
    catch (e) { U.toast('זה לא נראה כמו גיבוי של צעד צעד'); return; }
    U.pendingRestore = text;
    U.confirm({ title: 'לשחזר מהגיבוי?', text: 'הנתונים שבגיבוי יחליפו את כל הנתונים שבמכשיר הזה, של אלי ושל סיגלית.', yes: 'לשחזר', danger: true, act: 'restore-go' });
  };
  U.actions['restore-go'] = function () {
    try { S.importText(U.pendingRestore); U.toast('הנתונים שוחזרו', 'good'); }
    catch (e) { U.toast('השחזור לא הצליח. הקובץ פגום.'); }
    U.pendingRestore = null; U.sheet = null; U.page = null; U.renderPage(); U.refresh();
  };
  U.actions['reset-ask'] = function () {
    var p = S.profile();
    U.confirm({ title: 'למחוק את הנתונים של ' + p.name + '?', text: 'כל האימונים, הארוחות, המדדים והסיכומים של ' + p.name + ' יימחקו. אי אפשר לבטל את הפעולה.', yes: 'למחוק הכול', danger: true, act: 'reset-go' });
  };
  U.actions['reset-go'] = function () {
    S.resetProfile(S.state.active);
    U.sheet = null; U.page = null; U.renderPage(); U.refresh();
    U.toast('התחלה חדשה. בהצלחה!');
  };

  /* ================= עריכת אימון ================= */
  U.actions['edit-workout'] = function (d) { U.openPage('editWorkout', { key: d.key || 'A' }); };

  U.pages.editWorkout = function (pg) {
    var p = S.profile(), plan = p.plan, list = plan.workouts[pg.key] || [];
    return html`<div class="pg">
      ${pageHead('תרגילי אימון ' + pg.key)}
      <div class="pg-body">
        <div class="chips">${['A', 'B'].map(function (k) {
          return html`<button type="button" class="chip${k === pg.key ? ' on' : ''}" data-act="edit-workout" data-key="${k}" aria-pressed="${k === pg.key ? 'true' : 'false'}">אימון ${k}</button>`;
        })}</div>
        <p class="muted">משנים סדר, מחליפים, מסירים או מוסיפים תרגילים. ${plan.short ? 'באימון קצר מבצעים את ארבעת הראשונים ואת האחרון.' : ''}</p>
        <ol class="edit-list">${list.map(function (id, i) {
          var ex = L.ex(p, id) || { name: id, group: '' };
          return html`<li>
            <div class="edit-main"><b>${i + 1}. ${ex.name}</b><small>${ex.group}${ex.equip ? ' · ' + ex.equip : ''}</small></div>
            <div class="edit-btns">
              <button type="button" class="icon-btn icon-sm" data-act="ew-move" data-i="${i}" data-d="-1" aria-label="להעלות את ${ex.name}"${i === 0 ? U.raw(' disabled') : ''}>${icon('up')}</button>
              <button type="button" class="icon-btn icon-sm" data-act="ew-move" data-i="${i}" data-d="1" aria-label="להוריד את ${ex.name}"${i === list.length - 1 ? U.raw(' disabled') : ''}>${icon('down')}</button>
              <button type="button" class="icon-btn icon-sm" data-act="ew-pick" data-i="${i}" aria-label="להחליף את ${ex.name}">${icon('swap')}</button>
              <button type="button" class="icon-btn icon-sm" data-act="ex-info" data-ex="${id}" aria-label="הסבר על ${ex.name}">${icon('info')}</button>
              <button type="button" class="icon-btn icon-sm" data-act="ew-remove" data-i="${i}" aria-label="להסיר את ${ex.name}">${icon('trash')}</button>
            </div></li>`;
        })}</ol>
        <div class="row">
          <button type="button" class="btn btn-main" data-act="ew-pick" data-i="-1">${icon('plus')}<span>להוסיף תרגיל</span></button>
          <button type="button" class="btn btn-ghost" data-act="ew-new">תרגיל חדש משלי</button>
        </div>
        <button type="button" class="btn btn-ghost" data-act="ew-reset-ask">לחזור לרשימה המומלצת לשלב</button>
      </div>
    </div>`;
  };

  U.actions['ew-move'] = function (d) {
    var list = S.profile().plan.workouts[U.page.key], i = +d.i, j = i + (+d.d);
    if (j < 0 || j >= list.length) return;
    var t = list[i]; list[i] = list[j]; list[j] = t;
    S.save(); U.renderPage(true); U.renderMain();
  };
  U.actions['ew-remove'] = function (d) {
    var list = S.profile().plan.workouts[U.page.key];
    if (list.length <= 1) { U.toast('אימון צריך לפחות תרגיל אחד'); return; }
    list.splice(+d.i, 1);
    S.save(); U.renderPage(true); U.renderMain();
  };
  U.actions['ew-pick'] = function (d) { U.openSheet('exPicker', { i: +d.i, title: 'בחירת תרגיל' }); };
  U.sheets.exPicker = function (o) {
    var p = S.profile(), plan = p.plan, cur = plan.workouts[U.page.key], groups = {};
    var all = Object.keys(D.EXERCISES).concat(Object.keys(plan.customEx || {}));
    all.forEach(function (id) {
      if (cur.indexOf(id) !== -1) return;
      var ex = L.ex(p, id);
      (groups[ex.group] = groups[ex.group] || []).push(id);
    });
    return U.sheetFrame(o.i >= 0 ? 'במה להחליף?' : 'איזה תרגיל להוסיף?', html`${Object.keys(groups).map(function (g) {
      return html`<h3 class="sub">${g}</h3><div class="opts">${groups[g].map(function (id) {
        var ex = L.ex(p, id);
        return html`<div class="opt"><button type="button" class="opt-main" data-act="ew-choose" data-ex="${id}">
          <span class="opt-text"><b>${ex.name}</b><small>${ex.equip || ''}</small></span></button>
          ${/^c_/.test(id) ? html`<button type="button" class="icon-btn icon-sm" data-act="ew-del-custom" data-ex="${id}" aria-label="מחיקת ${ex.name}">${icon('trash')}</button>` : ''}</div>`;
      })}</div>`;
    })}`);
  };
  U.actions['ew-choose'] = function (d) {
    var list = S.profile().plan.workouts[U.page.key], i = U.sheet.i;
    if (i >= 0) list[i] = d.ex; else list.push(d.ex);
    U.sheet = null; U.renderSheet();
    S.save(); U.renderPage(true); U.renderMain();
  };
  U.actions['ew-del-custom'] = function (d) {
    var plan = S.profile().plan;
    delete plan.customEx[d.ex];
    Object.keys(plan.workouts).forEach(function (k) { plan.workouts[k] = plan.workouts[k].filter(function (x) { return x !== d.ex; }); });
    S.save(); U.renderSheet(true); U.renderPage(true);
  };
  U.actions['ew-new'] = function () { U.openSheet('exNew', { title: 'תרגיל חדש' }); };
  U.sheets.exNew = function () {
    return U.sheetFrame('תרגיל חדש משלי', html`
      <label class="field"><span>שם התרגיל</span><input id="nx-name" type="text" maxlength="50" placeholder="למשל: רכיבה עצימה על האופניים"></label>
      <label class="field"><span>קבוצת שרירים</span><input id="nx-group" type="text" maxlength="30" placeholder="למשל: רגליים"></label>
      <div class="field"><span>מה רושמים בתרגיל?</span><div class="chips" id="nx-track">
        <button type="button" class="chip on" data-act="pick" data-single data-v="wr" aria-pressed="true">משקל וחזרות</button>
        <button type="button" class="chip" data-act="pick" data-single data-v="r" aria-pressed="false">חזרות בלבד</button>
        <button type="button" class="chip" data-act="pick" data-single data-v="t" aria-pressed="false">זמן בשניות</button>
      </div></div>
      <label class="field"><span>איך מבצעים (לא חובה)</span><textarea id="nx-cues" rows="3" maxlength="400" placeholder="שורה לכל שלב"></textarea></label>`,
      html`<button type="button" class="btn btn-main" data-act="ew-new-save">להוסיף לאימון ${U.page.key}</button>`);
  };
  U.actions['ew-new-save'] = function () {
    var plan = S.profile().plan, name = U.strVal('nx-name');
    if (!name) { U.toast('נותנים שם לתרגיל'); return; }
    var id = 'c_' + Date.now().toString(36);
    plan.customEx[id] = {
      name: name.slice(0, 50), group: U.strVal('nx-group').slice(0, 30) || 'התרגילים שלי', equip: '',
      track: U.picked('nx-track')[0] || 'wr', start: [2, 4], step: 1,
      cues: U.strVal('nx-cues').split('\n').map(function (x) { return x.trim(); }).filter(Boolean).slice(0, 8), watch: ''
    };
    plan.workouts[U.page.key].push(id);
    U.sheet = null; U.renderSheet();
    S.save(); U.renderPage(true); U.renderMain();
    U.toast('התרגיל נוסף', 'good');
  };
  U.actions['ew-reset-ask'] = function () {
    U.confirm({ title: 'לחזור לרשימה המומלצת?', text: 'רשימת התרגילים של שני האימונים תוחלף ברשימה המומלצת לשלב ״' + D.STAGES[S.profile().plan.stage].name + '״. תרגילים שיצרתם יישארו.', yes: 'להחליף', act: 'ew-reset' });
  };
  U.actions['ew-reset'] = function () {
    var plan = S.profile().plan;
    plan.workouts = L.buildWorkouts(D.STAGES[plan.stage].level, plan.avoid, plan.workouts);
    U.sheet = null; U.renderSheet();
    S.save(); U.renderPage(true); U.renderMain();
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
