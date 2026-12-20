/* צעד צעד — חלוניות: ארוחה, שינה, הליכה, מדידה, בדיקות דם, התאמה ראשונית, מידע על תרגיל. */
(function (root) {
  'use strict';
  var TZ = root.TZ, D = TZ.data, L = TZ.logic, S = TZ.store, U = TZ.ui;
  var html = U.html, icon = U.icon;
  var TAGS = { quick: 'מהיר', light: 'קל', fish: 'דג', legume: 'קטניות', pack: 'מתאים לעבודה', out: 'קונים בחוץ' };

  function slotOf(plan, id) { return plan.slots.filter(function (s) { return s.id === id; })[0]; }
  /* הארוחה כפי שהיא ביום הזה: השעה, והאם היא בעבודה */
  function daySlot(p, date, id) {
    return L.daySlots(p, date).filter(function (s) { return s.id === id; })[0] || slotOf(p.plan, id);
  }
  function isPack(m) { return (m.tags || []).indexOf('pack') !== -1; }

  /* כפתור בחירה שמתהפך במקום, בלי לרנדר מחדש (כדי לא לאבד מה שהוקלד בטופס) */
  U.actions.pick = function (d, el) {
    var group = el.closest('.chips');
    if (d.single !== undefined) {
      U.$$('.chip', group).forEach(function (c) { c.classList.remove('on'); c.setAttribute('aria-pressed', 'false'); });
      el.classList.add('on'); el.setAttribute('aria-pressed', 'true');
    } else {
      var on = !el.classList.contains('on');
      el.classList.toggle('on', on); el.setAttribute('aria-pressed', on ? 'true' : 'false');
    }
  };
  U.picked = function (groupId) {
    return U.$$('#' + groupId + ' .chip.on').map(function (c) { return c.dataset.v; });
  };
  function dayChips(id, selected, single) {
    return html`<div class="chips chips-days" id="${id}">${D.DAYS_SHORT.map(function (n, i) {
      var on = selected.indexOf(i) !== -1;
      return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="pick" data-v="${i}"${single ? U.raw(' data-single') : ''} aria-pressed="${on ? 'true' : 'false'}" aria-label="יום ${D.DAYS[i]}">${n}</button>`;
    })}</div>`;
  }
  U.dayChips = dayChips;

  /* ================= ארוחה ================= */
  U.actions['meal-open'] = function (d) {
    var p = S.profile(), m = (L.day(p, d.date).meals || {})[d.slot], planned = L.dayMeal(p, d.date, d.slot);
    var slot = slotOf(p.plan, d.slot);
    U.openSheet('meal', { date: d.date, slot: d.slot, pick: (m && m.opt) || (planned && planned.id) || null, title: slot ? slot.name : '' });
  };

  U.sheets.meal = function (o) {
    var p = S.profile(), plan = p.plan, slot = daySlot(p, o.date, o.slot), opts = L.mealOptions(plan, o.slot);
    var m = (L.day(p, o.date).meals || {})[o.slot], done = !!(m && m.done), future = o.date > L.today();
    var planned = L.dayMeal(p, o.date, o.slot), dayName = D.DAYS[L.dow(o.date)], atWork = slot.place === 'work';
    /* בעבודה: קודם המנות שאפשר לקחת בקופסה */
    if (atWork) opts = opts.filter(isPack).concat(opts.filter(function (x) { return !isPack(x); }));
    var body = html`
      <p class="muted">${slot.time} · ${L.fmtDateLong(o.date)}${atWork ? ' · בעבודה' : ''}. ${atWork ? 'בראש הרשימה המנות שאפשר לקחת בקופסה. אפשר גם לכתוב מה אכלתם בפועל.' : 'בוחרים מנה מהרשימה, או כותבים מה אכלתם.'}</p>
      <div class="opts" role="radiogroup" aria-label="אפשרויות ל${slot.name}">${opts.map(function (x) {
        var on = x.id === o.pick, own = /^c_/.test(x.id);
        return html`<div class="opt${on ? ' on' : ''}">
          <button type="button" class="opt-main" role="radio" aria-checked="${on ? 'true' : 'false'}" data-act="meal-pick" data-id="${x.id}">
            <span class="opt-radio">${on ? icon('check') : ''}</span>
            <span class="opt-text"><b>${x.title}</b><small>${x.detail}</small>
              <span class="tags">${planned && planned.id === x.id ? html`<i class="tag tag-on">בתפריט</i>` : ''}${(x.tags || []).map(function (t) { return TAGS[t] && (atWork || (t !== 'pack' && t !== 'out')) ? html`<i class="tag${t === 'pack' ? ' tag-work' : ''}">${TAGS[t]}</i>` : ''; })}${own ? html`<i class="tag">שלי</i>` : ''}</span>
            </span>
          </button>
          ${own ? html`<button type="button" class="icon-btn icon-sm" data-act="meal-del-own" data-id="${x.id}" aria-label="מחיקת המנה ${x.title}">${icon('trash')}</button>` : ''}
        </div>`;
      })}</div>
      ${future ? '' : html`<details class="more"${(done && m.text) || atWork ? U.raw(' open') : ''}><summary>${atWork ? 'אכלתי משהו אחר בעבודה' : 'אכלתי משהו אחר'}</summary>
        <label class="field"><span>מה אכלת?</span><textarea id="meal-text" rows="2" placeholder="${atWork ? 'למשל: שניצל וסלט מחדר האוכל' : 'למשל: סלט עוף במסעדה'}">${done && m.text ? m.text : ''}</textarea></label>
        <button type="button" class="btn btn-main" data-act="meal-save-text">לשמור ולסמן</button>
      </details>`}
      <details class="more"><summary>להוסיף מנה משלי לרשימה</summary>
        <label class="field"><span>שם המנה</span><input id="own-title" type="text" maxlength="60" placeholder="למשל: סלט עדשים של סיגלית"></label>
        <label class="field"><span>מה יש בה</span><textarea id="own-detail" rows="2" maxlength="200" placeholder="המרכיבים והכמויות"></textarea></label>
        <label class="check"><input id="own-protein" type="checkbox" checked><span>יש בה מנת חלבון</span></label>
        <button type="button" class="btn btn-ghost" data-act="meal-add-own">להוסיף לרשימה</button>
      </details>`;
    var foot = html`
      ${future ? '' : html`<button type="button" class="btn btn-main" data-act="meal-eat">${icon('check')}<span>אכלתי את זה</span></button>`}
      <button type="button" class="btn btn-ghost" data-act="meal-set-menu">${atWork ? 'לקבוע לימי ' + dayName + ' בעבודה' : 'לקבוע לכל יום ' + dayName}</button>
      ${done ? html`<button type="button" class="btn btn-ghost" data-act="meal-unmark">לבטל את הסימון</button>` : ''}`;
    return U.sheetFrame(slot.name, body, foot);
  };

  U.actions['meal-pick'] = function (d) { U.sheet.pick = d.id; U.renderSheet(true); };
  U.actions['meal-eat'] = function () {
    var o = U.sheet, day = S.day(o.date);
    if (!o.pick) { U.toast('בוחרים מנה מהרשימה'); return; }
    day.meals = day.meals || {};
    day.meals[o.slot] = { done: true, opt: o.pick, text: '' };
    U.sheet = null; U.toast(U.cheer(), 'good'); U.commit();
  };
  U.actions['meal-set-menu'] = function () {
    var o = U.sheet, p = S.profile(), plan = p.plan, dow = L.dow(o.date);
    if (!o.pick) { U.toast('בוחרים מנה מהרשימה'); return; }
    if (daySlot(p, o.date, o.slot).place === 'work') {
      /* לימי עבודה יש תפריט משלהם, כדי שהתפריט של הבית יישאר כמו שהוא */
      plan.workMenu = plan.workMenu || {};
      plan.workMenu[dow] = plan.workMenu[dow] || {};
      plan.workMenu[dow][o.slot] = o.pick;
      U.toast('התפריט לימי ' + D.DAYS[dow] + ' בעבודה עודכן', 'good');
    } else {
      plan.menu[dow][o.slot] = o.pick;
      U.toast('התפריט של יום ' + D.DAYS[dow] + ' עודכן', 'good');
    }
    U.sheet = null; U.commit();
  };
  U.actions['meal-save-text'] = function () {
    var o = U.sheet, text = U.strVal('meal-text');
    if (!text) { U.toast('כותבים בכמה מילים מה אכלתם'); return; }
    var day = S.day(o.date);
    day.meals = day.meals || {};
    day.meals[o.slot] = { done: true, opt: null, text: text.slice(0, 200) };
    U.sheet = null; U.toast('נרשם. ממשיכים הלאה.', 'good'); U.commit();
  };
  U.actions['meal-unmark'] = function () {
    var o = U.sheet, day = S.day(o.date);
    if (day.meals) delete day.meals[o.slot];
    U.sheet = null; U.commit();
  };
  U.actions['meal-add-own'] = function () {
    var o = U.sheet, plan = S.profile().plan, title = U.strVal('own-title'), detail = U.strVal('own-detail');
    if (!title) { U.toast('נותנים שם למנה'); return; }
    var own = { id: 'c_' + Date.now().toString(36), title: title.slice(0, 60), detail: detail.slice(0, 200), p: U.$('#own-protein').checked ? 1 : 0, tags: [] };
    plan.myMeals[o.slot] = plan.myMeals[o.slot] || [];
    plan.myMeals[o.slot].push(own);
    o.pick = own.id; S.save();
    U.toast('המנה נוספה לרשימה', 'good'); U.renderSheet(true);
  };
  U.actions['meal-del-own'] = function (d) {
    var o = U.sheet, plan = S.profile().plan;
    plan.myMeals[o.slot] = (plan.myMeals[o.slot] || []).filter(function (x) { return x.id !== d.id; });
    plan.menu.forEach(function (dayMenu) { if (dayMenu[o.slot] === d.id) dayMenu[o.slot] = D.MEALS[o.slot][0].id; });
    if (o.pick === d.id) o.pick = null;
    S.save(); U.renderSheet(true); U.renderMain();
  };

  /* ================= שינה ================= */
  U.actions['sleep-open'] = function (d) { U.openSheet('sleep', { date: d.date || L.today(), title: 'שינה' }); };
  U.sheets.sleep = function (o) {
    var p = S.profile(), day = L.day(p, o.date), cur = day.sleep != null ? day.sleep : p.plan.sleepHours;
    return U.sheetFrame('כמה שעות ישנת הלילה?', html`
      <p class="muted">היעד שלך: ${L.num(p.plan.sleepHours)} שעות. גם הערכה גסה מספיקה.</p>
      ${U.stepper({ id: 'sleep-h', value: cur, step: 0.5, min: 0, max: 14, unit: 'שעות', label: 'שעות שינה', big: true })}`,
      html`<button type="button" class="btn btn-main" data-act="sleep-save">שמירה</button>
        ${day.sleep != null ? html`<button type="button" class="btn btn-ghost" data-act="sleep-clear">מחיקה</button>` : ''}`);
  };
  U.actions['sleep-save'] = function () {
    var p = S.profile(), h = U.numVal('sleep-h');
    if (h == null) { U.toast('מזינים מספר שעות'); return; }
    S.day(U.sheet.date).sleep = Math.max(0, Math.min(14, h));
    U.toast(h >= p.plan.sleepHours - 0.5 ? 'לילה טוב. ככה בונים שריר.' : 'נרשם. הלילה למיטה עד ' + L.tonight(p, L.today()).bed + '.', 'good');
    U.sheet = null; U.commit();
  };
  U.actions['sleep-clear'] = function () { delete S.day(U.sheet.date).sleep; U.sheet = null; U.commit(); };

  /* ================= הליכה ================= */
  var WALK_KINDS = [['out', 'הליכה בחוץ'], ['treadmill', 'הליכון'], ['bike', 'אופניים']];
  U.actions['walk-open'] = function (d) { U.openSheet('walk', { date: d.date || L.today(), min: d.min ? +d.min : null, title: 'הליכה' }); };
  U.sheets.walk = function (o) {
    var p = S.profile(), day = L.day(p, o.date), w = day.walk;
    return U.sheetFrame('הליכה', html`
      <p class="muted">${L.fmtDateLong(o.date)}. כמה דקות הלכת, או רכבת על האופניים?</p>
      ${U.stepper({ id: 'walk-min', value: o.min || (w ? w.min : p.plan.cardioMin), step: 5, min: 0, max: 240, unit: 'דקות', label: 'דקות הליכה', big: true })}
      <div class="chips" id="walk-kind">${WALK_KINDS.map(function (k) {
        var on = (w ? w.kind : 'out') === k[0];
        return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="pick" data-single data-v="${k[0]}" aria-pressed="${on ? 'true' : 'false'}">${k[1]}</button>`;
      })}</div>`,
      html`<button type="button" class="btn btn-main" data-act="walk-save">שמירה</button>
        ${w ? html`<button type="button" class="btn btn-ghost" data-act="walk-clear">מחיקה</button>` : ''}`);
  };
  U.actions['walk-save'] = function () {
    var min = U.numVal('walk-min');
    if (!min) { U.toast('מזינים מספר דקות'); return; }
    S.day(U.sheet.date).walk = { min: Math.round(min), kind: U.picked('walk-kind')[0] || 'out' };
    U.toast(Math.round(min) + ' דקות הליכה. ' + U.cheer(), 'good');
    U.sheet = null; U.commit();
  };
  U.actions['walk-clear'] = function () { delete S.day(U.sheet.date).walk; U.sheet = null; U.commit(); };

  /* ================= מדידה ================= */
  U.actions['metric-open'] = function (d) { U.openSheet('metric', { date: d.date || null, title: 'מדידה' }); };
  U.sheets.metric = function (o) {
    var p = S.profile(), cur = o.date ? p.metrics.filter(function (m) { return m.date === o.date; })[0] : null;
    function field(m) {
      var last = L.lastMetric(p, m.id);
      return html`<div class="field"><span>${m.name}</span>${U.stepper({ id: 'm-' + m.id, value: cur && cur[m.id] != null ? cur[m.id] : null, placeholder: last ? last[m.id] : '', step: m.step, min: m.min, max: m.max, unit: m.unit, label: m.name })}</div>`;
    }
    var extraOpen = cur && D.METRICS.slice(2).some(function (m) { return cur[m.id] != null; });
    return U.sheetFrame(cur ? 'עריכת מדידה' : 'מדידה חדשה', html`
      <label class="field"><span>תאריך</span><input id="m-date" type="date" value="${o.date || L.today()}" max="${L.today()}"></label>
      ${field(D.METRICS[1])}${field(D.METRICS[0])}
      <details class="more"${extraOpen ? U.raw(' open') : ''}><summary>עוד היקפים: אגן, חזה, ירך, זרוע</summary>${D.METRICS.slice(2).map(field)}</details>
      <p class="muted">ממלאים רק מה שמדדתם. את השאר אפשר להשאיר ריק.</p>`,
      html`<button type="button" class="btn btn-main" data-act="metric-save">שמירה</button>
        ${cur ? html`<button type="button" class="btn btn-ghost" data-act="metric-del">מחיקת המדידה</button>` : ''}`);
  };
  U.saveMetric = function (p, date, values) {
    var entry = { date: date }, any = false;
    D.METRICS.forEach(function (m) { if (values[m.id] != null) { entry[m.id] = values[m.id]; any = true; } });
    if (!any) return null;
    var prevWaist = L.lastMetric(p, 'waist');
    p.metrics = p.metrics.filter(function (m) { return m.date !== date; });
    p.metrics.push(entry);
    p.metrics.sort(function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : 0; });
    return { entry: entry, prevWaist: prevWaist };
  };
  U.actions['metric-save'] = function () {
    var p = S.profile(), date = U.strVal('m-date') || L.today(), values = {};
    if (date > L.today()) date = L.today();
    D.METRICS.forEach(function (m) { values[m.id] = U.numVal('m-' + m.id); });
    if (U.sheet.date && U.sheet.date !== date) p.metrics = p.metrics.filter(function (m) { return m.date !== U.sheet.date; });
    var r = U.saveMetric(p, date, values);
    if (!r) { U.toast('מזינים לפחות ערך אחד'); return; }
    var msg = 'המדידה נשמרה';
    if (r.prevWaist && r.entry.waist != null && r.prevWaist.date < date) {
      var diff = Math.round((r.entry.waist - r.prevWaist.waist) * 10) / 10;
      if (diff < 0) msg = L.num(-diff) + ' ס״מ פחות במותניים. ' + U.cheer();
    }
    U.sheet = null; U.toast(msg, 'good'); U.commit();
  };
  U.actions['metric-del'] = function () {
    var p = S.profile(), date = U.sheet.date;
    p.metrics = p.metrics.filter(function (m) { return m.date !== date; });
    U.sheet = null; U.commit();
  };

  /* ================= בדיקות דם ================= */
  U.actions['lab-open'] = function (d) { U.openSheet('lab', { date: d.date || null, title: 'בדיקות' }); };
  U.sheets.lab = function (o) {
    var p = S.profile(), cur = o.date ? p.labs.filter(function (m) { return m.date === o.date; })[0] : null;
    return U.sheetFrame(cur ? 'עריכת בדיקה' : 'בדיקה חדשה', html`
      <label class="field"><span>תאריך הבדיקה</span><input id="lab-date" type="date" value="${o.date || L.today()}" max="${L.today()}"></label>
      <div class="grid2">${D.LABS.map(function (d) {
        return html`<label class="field"><span>${d.name} <small>${d.unit}</small></span>
          <input id="lab-${d.id}" type="number" inputmode="decimal" step="0.1" min="0" max="999" value="${cur && cur[d.id] != null ? cur[d.id] : ''}"></label>`;
      })}</div>
      <p class="muted">מעתיקים מתוצאות הבדיקה רק את מה שיש. את הפענוח עושים עם הרופא.</p>`,
      html`<button type="button" class="btn btn-main" data-act="lab-save">שמירה</button>
        ${cur ? html`<button type="button" class="btn btn-ghost" data-act="lab-del">מחיקת הבדיקה</button>` : ''}`);
  };
  U.actions['lab-save'] = function () {
    var p = S.profile(), date = U.strVal('lab-date') || L.today(), entry = { date: date }, any = false;
    D.LABS.forEach(function (d) { var v = U.numVal('lab-' + d.id); if (v != null) { entry[d.id] = v; any = true; } });
    if (!any) { U.toast('מזינים לפחות ערך אחד'); return; }
    p.labs = p.labs.filter(function (m) { return m.date !== date && m.date !== U.sheet.date; });
    p.labs.push(entry);
    p.labs.sort(function (a, b) { return a.date < b.date ? -1 : a.date > b.date ? 1 : 0; });
    U.sheet = null; U.toast('הבדיקה נשמרה', 'good'); U.commit();
  };
  U.actions['lab-del'] = function () {
    var p = S.profile(), date = U.sheet.date;
    p.labs = p.labs.filter(function (m) { return m.date !== date; });
    U.sheet = null; U.commit();
  };

  /* ================= התאמה ראשונית ================= */
  U.actions['setup-open'] = function () { U.openSheet('setup', { title: 'התאמת התוכנית' }); };
  U.sheets.setup = function () {
    var p = S.profile(), plan = p.plan;
    return U.sheetFrame('התאמת התוכנית ל' + p.name, html`
      <div class="field"><span>באיזה יום נוח לך אימון הכוח?</span>${dayChips('su-strength', plan.strengthDays.slice(0, 1), true)}
        <small>מתחילים מאימון אחד בשבוע. מוסיפים בהדרגה, דרך הסיכום השבועי.</small></div>
      <div class="field"><span>באילו ימים הולכים?</span>${dayChips('su-cardio', plan.cardioDays, false)}
        <small>שתיים או שלוש הליכות קצרות בשבוע הן התחלה מצוינת.</small></div>
      <div class="grid2">
        <label class="field"><span>שעת האימון</span><input id="su-train" type="time" value="${plan.trainTime}"></label>
        <label class="field"><span>שעת הקימה</span><input id="su-wake" type="time" value="${plan.wake}"></label>
      </div>
      <div class="field"><span>באילו ימים עובדים בדרך כלל?</span>${dayChips('su-work', p.work.days, false)}
        <small>אין ימים קבועים? משאירים ריק ומסמנים כל יום בנפרד. ביום עבודה הארוחות, האימון והשינה מותאמים לשעות.</small></div>
      <div class="grid2">
        <label class="field"><span>מתחילים לעבוד</span><input id="su-wstart" type="time" value="${p.work.start}"></label>
        <label class="field"><span>מסיימים</span><input id="su-wend" type="time" value="${p.work.end}"></label>
      </div>
      <div class="field"><span>מדידת פתיחה: מותניים</span>${U.stepper({ id: 'su-waist', value: null, placeholder: 95, step: 0.5, min: 40, max: 200, unit: 'ס״מ', label: 'היקף מותניים' })}</div>
      <div class="field"><span>מדידת פתיחה: משקל</span>${U.stepper({ id: 'su-weight', value: null, placeholder: 80, step: 0.1, min: 30, max: 250, unit: 'ק״ג', label: 'משקל' })}</div>
      <p class="muted">אין סרט מדידה או משקל בהישג יד? משאירים ריק ומוסיפים אחר כך בעמוד המדדים. הכול ניתן לשינוי בהגדרות.</p>`,
      html`<button type="button" class="btn btn-main" data-act="setup-save">שמירה ויוצאים לדרך</button>`);
  };
  U.actions['setup-save'] = function () {
    var p = S.profile(), plan = p.plan;
    var sd = U.picked('su-strength').map(Number), cd = U.picked('su-cardio').map(Number);
    if (sd.length) plan.strengthDays = sd;
    plan.cardioDays = cd.filter(function (x) { return plan.strengthDays.indexOf(x) === -1; }).sort();
    if (U.strVal('su-train')) plan.trainTime = U.strVal('su-train');
    if (U.strVal('su-wake')) plan.wake = U.strVal('su-wake');
    var ws = U.strVal('su-wstart'), we = U.strVal('su-wend');
    if (ws && we && L.toMin(we) <= L.toMin(ws)) { U.toast('שעת סיום העבודה צריכה להיות אחרי שעת ההתחלה'); return; }
    p.work.days = U.picked('su-work').map(Number).sort();
    if (ws && we) { p.work.start = ws; p.work.end = we; }
    U.saveMetric(p, L.today(), { waist: U.numVal('su-waist'), weight: U.numVal('su-weight') });
    p.setupDone = true;
    U.sheet = null; U.toast('התוכנית מוכנה. בהצלחה, ' + p.name + '!', 'good'); U.commit({ delay: 2800 });
  };

  /* ================= יום עבודה ================= */
  function badHours(start, end) { return !start || !end || L.toMin(end) <= L.toMin(start); }
  function workToast(p, date, on) {
    var notes = U.workNotes(p, date), isToday = date === L.today();
    var head = on ? (isToday ? 'יום עבודה. התוכנית של היום עודכנה' : 'יום עבודה נשמר') : (isToday ? 'יום חופשי. התוכנית של היום עודכנה' : 'יום חופשי נשמר');
    return head + (notes.length ? ': ' + notes.join(', ') : '') + '.';
  }

  U.actions['work-open'] = function (d) {
    U.openSheet('work', { date: d.date || L.today(), on: d.on === undefined ? null : d.on === '1', title: 'יום עבודה' });
  };
  U.actions['work-off'] = function (d) {
    var p = S.profile(), date = d.date || L.today();
    S.day(date).work = { on: false };
    U.toast(workToast(p, date, false), 'good'); U.commit();
  };
  U.sheets.work = function (o) {
    var p = S.profile(), wd = L.workDay(p, o.date), on = o.on === null ? (wd.on || !wd.set) : o.on;
    var base = L.toMin(p.work.end), quick = [base - 60, base, base + 60].filter(function (m) { return m > L.toMin(wd.start) && m < 1440; }).map(L.fromMin);
    return U.sheetFrame(L.fmtDateLong(o.date), html`
      <p class="muted">לפי זה מתעדכנים שעות הארוחות, האוכל שלוקחים, האימון ושעת השינה של אותו יום.</p>
      <div class="chips" id="wk-on">
        <button type="button" class="chip${on ? ' on' : ''}" data-act="work-pick" data-v="1" aria-pressed="${on ? 'true' : 'false'}">יום עבודה</button>
        <button type="button" class="chip${on ? '' : ' on'}" data-act="work-pick" data-v="0" aria-pressed="${on ? 'false' : 'true'}">יום חופשי</button>
      </div>
      <div class="work-hours${on ? '' : ' is-off'}" id="wk-hours">
        <div class="grid2">
          <label class="field"><span>מתחילים</span><input id="wk-start" type="time" value="${wd.start}"></label>
          <label class="field"><span>מסיימים</span><input id="wk-end" type="time" value="${wd.end}"></label>
        </div>
        <div class="field"><span>סיום מהיר</span><div class="chips">${quick.map(function (t) {
          return html`<button type="button" class="chip clock" data-act="work-end" data-v="${t}">${t}</button>`;
        })}</div></div>
        <label class="check"><input id="wk-remember" type="checkbox"><span>אלה השעות הרגילות שלי מעכשיו</span></label>
      </div>`,
      html`<button type="button" class="btn btn-main" data-act="work-save">שמירה</button>
        <button type="button" class="btn btn-ghost" data-act="weekplan-open" data-ws="${L.weekStart(o.date)}">לסמן את כל השבוע</button>`);
  };
  U.actions['work-pick'] = function (d, el) {
    U.$$('#wk-on .chip').forEach(function (c) { var on = c === el; c.classList.toggle('on', on); c.setAttribute('aria-pressed', on ? 'true' : 'false'); });
    U.$('#wk-hours').classList.toggle('is-off', d.v !== '1');
  };
  U.actions['work-end'] = function (d) { var el = U.$('#wk-end'); if (el) el.value = d.v; };
  U.actions['work-save'] = function () {
    var p = S.profile(), date = U.sheet.date, on = U.picked('wk-on')[0] === '1';
    if (on) {
      var start = U.strVal('wk-start'), end = U.strVal('wk-end');
      if (badHours(start, end)) { U.toast('שעת הסיום צריכה להיות אחרי שעת ההתחלה'); return; }
      S.day(date).work = { on: true, start: start, end: end };
      if (U.$('#wk-remember').checked) { p.work.start = start; p.work.end = end; }
    } else {
      S.day(date).work = { on: false };
    }
    U.sheet = null; U.toast(workToast(p, date, on), 'good'); U.commit();
  };

  /* ================= ימי העבודה של השבוע ================= */
  U.actions['weekplan-open'] = function (d) {
    var today = L.today(), cur = L.weekStart(today);
    /* בסוף השבוע מתכננים כבר את השבוע הבא */
    var ws = d.ws || (d.next !== undefined || L.dow(today) === 6 ? L.addDays(cur, 7) : cur);
    U.openSheet('weekPlan', { ws: ws, title: 'ימי העבודה' });
  };
  U.sheets.weekPlan = function (o) {
    var p = S.profile(), today = L.today(), cur = L.weekStart(today), next = L.addDays(cur, 7);
    var weeks = [[cur, 'השבוע'], [next, 'השבוע הבא']];
    if (o.ws !== cur && o.ws !== next) weeks.push([o.ws, L.fmtDate(o.ws) + ' עד ' + L.fmtDate(L.addDays(o.ws, 6))]);
    return U.sheetFrame('ימי העבודה של ' + p.name, html`
      <p class="muted">מסמנים את הימים שעובדים בהם, ומתקנים את השעות אם צריך. התוכנית של כל יום מתעדכנת בהתאם, ואימון כוח עובר ליום פנוי.</p>
      <div class="chips">${weeks.map(function (w) {
        var on = w[0] === o.ws;
        return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="wp-week" data-ws="${w[0]}" aria-pressed="${on ? 'true' : 'false'}">${w[1]}</button>`;
      })}</div>
      <div class="wp">${[0, 1, 2, 3, 4, 5, 6].map(function (i) {
        var d = L.addDays(o.ws, i), wd = L.workDay(p, d);
        return html`<div class="wp-row${wd.on ? ' is-work' : ''}" data-date="${d}">
          <button type="button" class="wp-day" data-act="wp-toggle" aria-pressed="${wd.on ? 'true' : 'false'}">
            <span class="opt-radio opt-box">${icon('check')}</span>
            <span class="wp-name"><b>יום ${D.DAYS[i]}</b><small>${L.fmtDate(d)}${d === today ? ' · היום' : ''}</small></span>
            <span class="wp-state"></span>
          </button>
          <div class="wp-times">
            <input type="time" class="wp-start" value="${wd.start}" aria-label="שעת התחלה ביום ${D.DAYS[i]}">
            <span>עד</span>
            <input type="time" class="wp-end" value="${wd.end}" aria-label="שעת סיום ביום ${D.DAYS[i]}">
          </div>
        </div>`;
      })}</div>`,
      html`<button type="button" class="btn btn-main" data-act="wp-save">שמירה</button>`);
  };
  U.actions['wp-toggle'] = function (d, el) {
    var row = el.closest('.wp-row'), on = !row.classList.contains('is-work');
    row.classList.toggle('is-work', on); el.setAttribute('aria-pressed', on ? 'true' : 'false');
  };
  /* שומר את מה שמסומן כרגע בחלונית. מחזיר false אם יש שעות לא תקינות */
  function applyWeekRows() {
    var rows = U.$$('.wp-row'), bad = null, out = [];
    rows.forEach(function (row) {
      var on = row.classList.contains('is-work'), start = U.$('.wp-start', row).value, end = U.$('.wp-end', row).value;
      if (on && badHours(start, end)) bad = bad || row.dataset.date;
      out.push({ date: row.dataset.date, work: on ? { on: true, start: start, end: end } : { on: false } });
    });
    if (bad) { U.toast('ב' + L.fmtDateLong(bad) + ' שעת הסיום צריכה להיות אחרי שעת ההתחלה'); return false; }
    out.forEach(function (x) { S.day(x.date).work = x.work; });
    return true;
  }
  U.actions['wp-week'] = function (d) {
    if (d.ws === U.sheet.ws || !applyWeekRows()) return;
    S.save(); U.sheet.ws = d.ws; U.renderSheet(); U.renderMain();
  };
  U.actions['wp-save'] = function () {
    if (!applyWeekRows()) return;
    var p = S.profile(), ws = U.sheet.ws, where = [];
    L.weekSchedule(p, ws).forEach(function (x, i) { if (x.strength) where.push('יום ' + D.DAYS[i]); });
    U.sheet = null;
    U.toast('ימי העבודה נשמרו. אימון כוח: ' + (where.join(', ') || 'אין השבוע') + '.', 'good'); U.commit();
  };

  /* ================= מידע על תרגיל ================= */
  U.exHowTo = function (p, id) {
    var ex = L.ex(p, id);
    if (!ex) return '';
    var q = encodeURIComponent((ex.en || ex.name) + ' how to');
    return html`<ol class="cues">${(ex.cues || []).map(function (c) { return html`<li>${c}</li>`; })}</ol>
      ${ex.watch ? html`<p class="watch">${icon('info')}<span><b>שימו לב:</b> ${ex.watch}</span></p>` : ''}
      <a class="link-out" href="https://www.youtube.com/results?search_query=${U.raw(q)}" target="_blank" rel="noopener noreferrer">${icon('video')}<span>סרטוני הדגמה ביוטיוב</span></a>`;
  };
  U.actions['ex-info'] = function (d) { U.openSheet('exinfo', { ex: d.ex, title: 'תרגיל' }); };
  U.sheets.exinfo = function (o) {
    var p = S.profile(), ex = L.ex(p, o.ex), t = L.target(p, o.ex), last = L.lastLog(p, o.ex);
    return U.sheetFrame(ex.name, html`
      <p class="muted">${ex.group}${ex.equip ? ' · ' + ex.equip : ''}</p>
      <p class="lead"><b>${U.targetText(p, o.ex)}</b></p>
      ${t.note ? html`<p class="notice">${icon('info')}<span>${t.note}</span></p>` : ''}
      ${last ? html`<p class="muted">בפעם הקודמת (${L.fmtDate(last.date)}): ${last.item.sets.filter(function (s) { return s.done; }).map(function (s) {
        return t.track === 't' ? s.s + ' שנ׳' : t.track === 'wt' ? L.num(s.w) + ' ק״ג, ' + s.s + ' שנ׳' : (t.track === 'wr' ? L.num(s.w) + ' ק״ג × ' : '') + s.r;
      }).join(' · ')}</p>` : ''}
      ${U.exHowTo(p, o.ex)}`);
  };

  /* ================= אימון שנרשם ================= */
  U.actions['workout-view'] = function (d) {
    var p = S.profile(), w = d.id ? p.workouts.filter(function (x) { return x.id === d.id; })[0] : L.workoutOn(p, d.date || L.today());
    if (w) U.openSheet('workout', { id: w.id, title: 'אימון' });
  };
  U.sheets.workout = function (o) {
    var p = S.profile(), w = p.workouts.filter(function (x) { return x.id === o.id; })[0];
    if (!w) return U.sheetFrame('אימון', html`<p class="empty">האימון לא נמצא.</p>`);
    var feelName = { easy: 'קל', right: 'בדיוק', hard: 'קשה' };
    return U.sheetFrame('אימון כוח ' + w.key + ' · ' + L.fmtDate(w.date), html`
      <p class="muted">${Math.round((w.durSec || 0) / 60)} דקות</p>
      <ul class="wlog">${(w.items || []).map(function (it) {
        var ex = L.ex(p, it.ex) || { name: it.ex }, sets = it.sets.filter(function (s) { return s.done; });
        var track = ex.track || 'r';
        return html`<li><b>${ex.name}</b>${it.feel ? html`<i class="tag">${feelName[it.feel]}</i>` : ''}
          <span>${sets.length ? sets.map(function (s) {
            return track === 't' ? s.s + ' שנ׳' : track === 'wt' ? L.num(s.w) + ' ק״ג, ' + s.s + ' שנ׳' : (track === 'wr' ? L.num(s.w) + ' ק״ג × ' : '') + s.r;
          }).join(' · ') : 'דילגתי'}</span></li>`;
      })}</ul>`,
      html`<button type="button" class="btn btn-ghost" data-act="workout-del-ask" data-id="${w.id}">מחיקת האימון</button>`);
  };
  U.actions['workout-del-ask'] = function (d) {
    U.confirm({ title: 'למחוק את האימון?', text: 'האימון יימחק מהיומן, כולל המשקלים שנרשמו בו.', yes: 'מחיקה', danger: true, act: 'workout-del', data: 'data-id="' + U.esc(d.id) + '"' });
  };
  U.actions['workout-del'] = function (d) {
    var p = S.profile();
    p.workouts = p.workouts.filter(function (x) { return x.id !== d.id; });
    U.sheet = null; U.commit();
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
