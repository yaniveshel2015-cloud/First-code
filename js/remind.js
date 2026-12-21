/* צעד צעד — תזכורות: מסך העריכה, הוספה ליומן של הטלפון, והתראות כשהאפליקציה פתוחה. */
(function (root) {
  'use strict';
  var TZ = root.TZ, D = TZ.data, L = TZ.logic, S = TZ.store, U = TZ.ui, T = TZ.timer;
  var html = U.html, icon = U.icon;
  /* active: התזכורות שמוצגות עכשיו על המסך. grace: כמה דקות אחרי השעה עוד מזכירים. keep: כמה זמן התזכורת נשארת על המסך. */
  var R = { active: [], grace: 20, keep: 60 };
  var ICS = 'text/calendar;charset=utf-8';

  function rem() {
    var p = S.profile();
    if (!p.reminders) p.reminders = L.newReminders();
    return p.reminders;
  }
  function dayName(i) { return 'יום ' + D.DAYS[i]; }
  function slotsOn(plan) { return L.slotsOn(plan); }

  /* ================= מסך התזכורות ================= */
  var KINDS = [
    { k: 'meals', name: 'ארוחות', ic: 'food' },
    { k: 'workout', name: 'אימון כוח', ic: 'dumbbell' },
    { k: 'walk', name: 'הליכה', ic: 'walk' },
    { k: 'pack', name: 'אוכל לעבודה', ic: 'work' },
    { k: 'sleep', name: 'שינה', ic: 'moon' },
    { k: 'measure', name: 'מדידה שבועית', ic: 'chart' },
    { k: 'checkin', name: 'סיכום השבוע', ic: 'week' }
  ];
  function kindOf(k) { return KINDS.filter(function (x) { return x.k === k; })[0]; }

  function summary(p, k) {
    var r = p.reminders, c = r[k];
    if (k === 'meals') {
      var n = slotsOn(p.plan).filter(function (s) { return !c.off[s.id]; }).length;
      return L.leadText(c.lead) + ' · ' + L.cnt(n, 'ארוחה אחת', 'ארוחות');
    }
    if (k === 'workout' || k === 'walk') return L.leadText(c.lead);
    if (k === 'pack') return 'בערב שלפני יום עבודה, ב-' + c.time;
    if (k === 'sleep') return c.lead ? L.leadText(c.lead) + ' שעת השינה' : 'בשעת השינה';
    return dayName(c.dow) + ' ב-' + c.time;
  }

  function row(o) {
    return html`<li class="rm-row${o.on ? '' : ' is-off'}">
      <button type="button" class="rm-main" data-act="rem-edit" data-k="${o.k}" data-id="${o.id || ''}">
        <span class="rm-ic">${icon(o.ic)}</span>
        <span class="rm-text"><b>${o.name}</b><small>${o.sub} · <u>שינוי</u></small></span>
      </button>
      <label class="switch rm-switch"><input type="checkbox" data-change="rem-on" data-k="${o.k}" data-id="${o.id || ''}"${o.on ? U.raw(' checked') : ''}><span class="switch-ui"></span><span class="sr">להזכיר: ${o.name}</span></label>
    </li>`;
  }

  function daysText(days) {
    if (days.length === 7) return 'כל יום';
    return days.map(function (d) { return D.DAYS_SHORT[d]; }).join(' ');
  }

  function notifyBlock(r) {
    var perm = R.perm();
    return html`<section class="set" id="rem-notify"><h2>התראה מהאפליקציה</h2>
      <label class="switch"><input type="checkbox" data-change="rem-notify"${r.notify ? U.raw(' checked') : ''}><span class="switch-ui"></span>
        <span class="switch-text"><b>להתריע כשמגיע הזמן</b><small>תזכורת על המסך וצליל, כשהאפליקציה פתוחה.</small></span></label>
      ${r.notify ? html`
        ${perm === 'granted' ? html`<p class="notice">${icon('check')}<span>ההתראות מאושרות. הן מגיעות גם כשהאפליקציה ברקע.</span></p>` : ''}
        ${perm === 'default' ? html`<button type="button" class="btn btn-ghost" data-act="rem-allow">${icon('bell')}<span>לאשר התראות בטלפון</span></button>` : ''}
        ${perm === 'denied' ? html`<p class="notice notice-warn">${icon('info')}<span>ההתראות חסומות בהגדרות הדפדפן, ולכן התזכורות יופיעו רק בתוך האפליקציה. אפשר לאשר אותן בהגדרות האתר בדפדפן.</span></p>` : ''}
        ${perm === 'none' ? html`<p class="notice">${icon('info')}<span>${root.claude ? 'בתצוגה הזאת התזכורות מופיעות רק בתוך האפליקציה.' : 'בדפדפן הזה התזכורות מופיעות רק בתוך האפליקציה. באייפון: מוסיפים את האפליקציה למסך הבית, פותחים אותה משם ומאשרים התראות.'}</span></p>` : ''}
        <button type="button" class="btn btn-ghost" data-act="rem-test">${icon('play')}<span>תזכורת לדוגמה</span></button>` : ''}
      <p class="muted">כשהאפליקציה סגורה לגמרי היא לא יכולה להתריע. בשביל זה מוסיפים את התזכורות ליומן של הטלפון.</p>
    </section>`;
  }

  U.pages.reminders = function () {
    var p = S.profile(), r = rem(), today = L.today(), now = new Date(), nowMin = now.getHours() * 60 + now.getMinutes();
    var list = L.reminders(p, today, { today: today });
    return html`<div class="pg pg-reminders">
      <header class="pg-head">
        <button type="button" class="icon-btn" data-act="close-page" aria-label="חזרה">${icon('back')}</button>
        <h1>התזכורות של ${p.name}</h1><span class="pg-space"></span></header>
      <div class="pg-body">
        <section class="set" id="rem-cal"><h2>ביומן של הטלפון</h2>
          <p class="lead">היומן מזכיר גם כשהאפליקציה סגורה. מוסיפים אליו את התזכורות, והטלפון מתריע בזמן.</p>
          <button type="button" class="btn btn-main" data-act="cal-open">${icon('today')}<span>הוספה ליומן</span></button>
          ${r.cal.last ? html`<p class="muted">נוסף לאחרונה ב-${L.fmtDate(r.cal.last)}. אחרי שינוי בתזכורות או בשעות, מוסיפים שוב.</p>` : ''}
        </section>

        ${notifyBlock(r)}

        <section class="set" id="rem-what"><h2>מה מזכירים</h2>
          <p class="muted">השעות מגיעות מהתוכנית, וביום עבודה הן זזות יחד איתה. כאן קובעים מה מזכירים וכמה זמן לפני.</p>
          <ul class="rm-list">${KINDS.map(function (x) {
            return row({ k: x.k, name: x.name, ic: x.ic, on: r[x.k].on, sub: summary(p, x.k) });
          })}</ul>
        </section>

        <section class="set" id="rem-custom"><h2>תזכורות משלי</h2>
          ${r.custom.length ? html`<ul class="rm-list">${r.custom.map(function (c) {
            return row({ k: 'custom', id: c.id, name: c.title, ic: 'bell', on: c.on, sub: c.time + ' · ' + daysText(c.days) });
          })}</ul>` : html`<p class="muted">למשל: לקחת כדור, לשתות מים, מתיחות בערב.</p>`}
          <button type="button" class="btn btn-ghost" data-act="rem-edit" data-k="custom">${icon('plus')}<span>תזכורת חדשה</span></button>
        </section>

        <section class="set" id="rem-today"><h2>מה מזכירים היום</h2>
          ${list.length ? html`<ul class="packlist rm-today">${list.map(function (it) {
            var past = it.min + R.grace < nowMin;
            return html`<li class="${it.done || past ? 'is-past' : ''}"><span class="task-time">${it.at}</span>
              <span class="task-text"><b>${it.text}</b><small>${it.done ? 'בוצע, לא נזכיר' : it.note}</small></span></li>`;
          })}</ul>` : html`<p class="muted">אין תזכורות להיום. מפעילים למעלה את מה שרוצים.</p>`}
        </section>
      </div>
    </div>`;
  };

  U.actions['reminders-open'] = function () {
    var r = rem();
    if (!r.seen) { r.seen = true; S.save(); }
    U.openPage('reminders');
  };
  U.actions['reminders-later'] = function () { rem().seen = true; U.commit(); };

  function saved(text) {
    S.save(); U.renderMain(); U.renderPage(true); R.tick();
    if (text) U.toast(text, 'good');
  }

  U.changes['rem-on'] = function (d, el) {
    var r = rem();
    if (d.k === 'custom') {
      var c = r.custom.filter(function (x) { return x.id === d.id; })[0];
      if (c) c.on = el.checked;
    } else r[d.k].on = el.checked;
    saved();
  };

  U.changes['rem-notify'] = function (d, el) {
    var r = rem();
    r.notify = el.checked;
    saved(r.notify ? 'האפליקציה תזכיר כשהיא פתוחה' : null);
    if (r.notify && R.perm() === 'default') R.ask();
    if (!r.notify) { R.active = []; R.render(); }
  };
  U.actions['rem-allow'] = function () { R.ask(); };
  U.actions['rem-test'] = function () {
    R.push({ key: 'test', pid: S.state.active, test: true, text: 'כך נראית תזכורת', note: 'היא תופיע כאן כשמגיע הזמן לארוחה, לאימון או לשינה.', tab: 'today' }, true);
    if (R.perm() === 'granted') R.system('צעד צעד: כך נראית תזכורת', 'התראה כזאת תגיע כשמגיע הזמן.', 'test', 'today');
  };

  /* ---------- עריכת תזכורת ---------- */
  function leadChips(cur) {
    return html`<div class="chips" id="re-lead">${L.LEADS.map(function (n) {
      var on = n === cur;
      return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="pick" data-single data-v="${n}" aria-pressed="${on ? 'true' : 'false'}">${L.leadText(n)}</button>`;
    })}</div>`;
  }
  function dowChips(list, cur) {
    return html`<div class="chips" id="re-dow">${list.map(function (d) {
      var on = d === cur;
      return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="pick" data-single data-v="${d}" aria-pressed="${on ? 'true' : 'false'}">${dayName(d)}</button>`;
    })}</div>`;
  }

  U.actions['rem-edit'] = function (d) {
    var k = d.k, title = k === 'custom' ? (d.id ? 'עריכת תזכורת' : 'תזכורת חדשה') : 'תזכורת: ' + kindOf(k).name;
    U.openSheet('remEdit', { k: k, id: d.id || null, title: title });
  };

  U.sheets.remEdit = function (o) {
    var p = S.profile(), r = rem(), k = o.k, c = r[k], body;
    if (k === 'meals') {
      body = html`<div class="field"><span>מתי להזכיר</span>${leadChips(c.lead)}</div>
        <div class="field"><span>על אילו ארוחות</span>${slotsOn(p.plan).map(function (s) {
          return html`<label class="check"><input type="checkbox" class="re-slot" value="${s.id}"${c.off[s.id] ? '' : U.raw(' checked')}><span>${s.name} · <span class="clock">${s.time}</span></span></label>`;
        })}</div>
        <p class="muted">שעות הארוחות נקבעות בהגדרות. ביום עבודה הן זזות סביב המשמרת, והתזכורת זזה איתן.</p>
        <button type="button" class="link" data-act="settings-open" data-sec="food">לשינוי שעות הארוחות</button>`;
    } else if (k === 'workout') {
      body = html`<div class="field"><span>מתי להזכיר</span>${leadChips(c.lead)}</div>
        <p class="muted">האימון ב-${p.plan.trainTime}, ב${p.plan.strengthDays.map(dayName).join(', ')}. כשאימון עובר ליום אחר בגלל העבודה, התזכורת עוברת איתו.</p>
        <button type="button" class="link" data-act="settings-open" data-sec="train">לשינוי ימי האימון והשעה</button>`;
    } else if (k === 'walk') {
      body = html`<div class="field"><span>מתי להזכיר</span>${leadChips(c.lead)}</div>
        <p class="muted">${p.plan.cardioDays.length ? 'הליכה ב' + p.plan.cardioDays.map(dayName).join(', ') + '.' : 'לא נקבעו ימי הליכה.'} אחרי יום עבודה ארוך ההליכה קצרה, ואחרי ארוחת הצהריים.</p>
        <button type="button" class="link" data-act="settings-open" data-sec="walk">לשינוי ימי ההליכה</button>`;
    } else if (k === 'pack') {
      body = html`<label class="field"><span>באיזו שעה בערב</span><input id="re-time" type="time" value="${c.time}"></label>
        <p class="muted">מגיעה בערב שלפני יום עבודה, עם המנות שלוקחים. אם באותו ערב עוד עובדים, היא מגיעה חצי שעה אחרי סוף העבודה.</p>`;
    } else if (k === 'sleep') {
      body = html`<div class="field"><span>כמה זמן לפני שעת השינה</span>${leadChips(c.lead)}</div>
        <p class="muted">שעת השינה מחושבת משעת הקימה של מחר ומשעות השינה שנקבעו. הלילה: למיטה ב-${L.tonight(p, L.today()).bed}.</p>
        <button type="button" class="link" data-act="settings-open" data-sec="sleep">לשינוי שעת הקימה ושעות השינה</button>`;
    } else if (k === 'measure') {
      body = html`<div class="field"><span>באיזה יום</span>${U.dayChips('re-days', [c.dow], true)}</div>
        <label class="field"><span>באיזו שעה</span><input id="re-time" type="time" value="${c.time}"></label>
        <p class="muted">מדידה אחת בשבוע מספיקה: באותו יום, באותה שעה, לפני האוכל והשתייה.</p>`;
    } else if (k === 'checkin') {
      body = html`<div class="field"><span>באיזה יום</span>${dowChips([5, 6, 0], c.dow)}</div>
        <label class="field"><span>באיזו שעה</span><input id="re-time" type="time" value="${c.time}"></label>
        <p class="muted">הסיכום נפתח ביום שישי. אם כבר מילאתם אותו, לא תגיע תזכורת.</p>`;
    } else {
      var cu = o.id ? r.custom.filter(function (x) { return x.id === o.id; })[0] : null;
      body = html`<label class="field"><span>על מה להזכיר</span><input id="re-title" type="text" maxlength="40" value="${cu ? cu.title : ''}" placeholder="למשל: לקחת כדור"></label>
        <label class="field"><span>באיזו שעה</span><input id="re-time" type="time" value="${cu ? cu.time : '08:00'}"></label>
        <div class="field"><span>באילו ימים</span>${U.dayChips('re-days', cu ? cu.days : [0, 1, 2, 3, 4, 5, 6])}</div>`;
      return U.sheetFrame(o.title, body,
        html`<button type="button" class="btn btn-main" data-act="rem-save">שמירה</button>
          ${cu ? html`<button type="button" class="btn btn-danger" data-act="rem-del">${icon('trash')}<span>מחיקת התזכורת</span></button>` : ''}`);
    }
    return U.sheetFrame(o.title, body, html`<button type="button" class="btn btn-main" data-act="rem-save">שמירה</button>`);
  };

  function pickedLead() { var v = U.picked('re-lead')[0]; return v == null ? null : +v; }

  U.actions['rem-save'] = function () {
    var r = rem(), o = U.sheet, k = o.k, c = r[k], time = U.strVal('re-time'), lead = pickedLead();
    if (k === 'meals') {
      var off = {}, any = false;
      U.$$('.re-slot').forEach(function (el) { if (el.checked) any = true; else off[el.value] = true; });
      if (!any) { U.toast('בוחרים לפחות ארוחה אחת, או מכבים את התזכורת כולה'); return; }
      c.off = off; if (lead != null) c.lead = lead;
    } else if (k === 'workout' || k === 'walk' || k === 'sleep') {
      if (lead != null) c.lead = lead;
    } else if (k === 'pack') {
      if (!time) { U.toast('בוחרים שעה'); return; }
      c.time = time;
    } else if (k === 'measure' || k === 'checkin') {
      var dow = U.picked(k === 'measure' ? 're-days' : 're-dow')[0];
      if (!time || dow == null) { U.toast('בוחרים יום ושעה'); return; }
      c.dow = +dow; c.time = time;
    } else {
      var title = U.strVal('re-title').slice(0, 40), days = U.picked('re-days').map(Number).sort();
      if (!title) { U.toast('כותבים על מה להזכיר'); return; }
      if (!time) { U.toast('בוחרים שעה'); return; }
      if (!days.length) { U.toast('בוחרים לפחות יום אחד'); return; }
      var cu = o.id ? r.custom.filter(function (x) { return x.id === o.id; })[0] : null;
      if (cu) { cu.title = title; cu.time = time; cu.days = days; }
      else r.custom.push({ id: 'c' + Date.now().toString(36), title: title, time: time, days: days, on: true });
    }
    if (c && k !== 'custom') c.on = true;
    U.sheet = null; U.renderSheet();
    saved('התזכורת נשמרה');
  };
  U.actions['rem-del'] = function () {
    var r = rem(), id = U.sheet.id;
    r.custom = r.custom.filter(function (x) { return x.id !== id; });
    U.sheet = null; U.renderSheet();
    saved('התזכורת נמחקה');
  };

  /* ================= הוספה ליומן ================= */
  var RANGES = [
    ['week', 'שבוע', 'שבעת הימים הקרובים, בדיוק לפי ימי העבודה שסימנתם. מתאים כשהשבוע משתנה. בשבוע הבא מוסיפים שוב.'],
    ['month', 'חודש', 'ארבעה שבועות, לפי השבוע הקבוע שלכם. אחריהם האירועים נגמרים לבד, ומוסיפים שוב עם התוכנית המעודכנת.'],
    ['always', 'קבוע', 'חוזר כל שבוע בלי תאריך סיום. אם התוכנית משתנה, מוחקים ביומן את האירועים הישנים ומוסיפים שוב.']
  ];

  function calFile(range) {
    var p = S.profile(), r = rem(), now = new Date();
    var events = L.calendarEvents(p, { range: range, from: L.today(), nowMin: now.getHours() * 60 + now.getMinutes() });
    var text = L.ics(events, { name: 'צעד צעד · ' + p.name, pid: p.id, seq: r.cal.seq + 1,
      stamp: now.toISOString().replace(/[-:]/g, '').replace(/\.\d+/, '') });
    return { name: 'tzaad-' + p.id + '.ics', text: text, count: events.length };
  }
  R.calFile = calFile;

  U.actions['cal-open'] = function () {
    var r = rem();
    if (!r.seen) { r.seen = true; S.save(); }
    U.openSheet('calendar', { range: r.cal.range || 'month', title: 'הוספה ליומן' });
  };
  U.actions['cal-range'] = function (d) { U.sheet.range = d.v; U.renderSheet(true); };

  U.sheets.calendar = function (o) {
    var p = S.profile(), f = calFile(o.range), cur = RANGES.filter(function (x) { return x[0] === o.range; })[0];
    var can = U.canSave(), share = U.canShareFile(f.name, ICS);
    return U.sheetFrame('הוספה ליומן', html`
      <p class="lead">יורד קובץ עם התזכורות של ${p.name}. פותחים אותו, והטלפון מציע להוסיף את האירועים ליומן.</p>
      <div class="field"><span>לכמה זמן</span>
        <div class="chips" id="cal-range">${RANGES.map(function (x) {
          var on = x[0] === o.range;
          return html`<button type="button" class="chip${on ? ' on' : ''}" data-act="cal-range" data-v="${x[0]}" aria-pressed="${on ? 'true' : 'false'}">${x[1]}</button>`;
        })}</div>
        <small>${cur[2]}</small></div>
      ${f.count ? html`<p class="muted" id="cal-count">${L.cnt(f.count, 'אירוע אחד', 'אירועים')} בקובץ${o.range === 'week' ? '' : ', כל אחד חוזר בימים שלו'}.</p>`
        : html`<p class="notice notice-warn">${icon('info')}<span>כל התזכורות כבויות, אז אין מה להוסיף ליומן.</span></p>`}
      ${can ? '' : html`<p class="notice">${icon('info')}<span>בתצוגה הזאת אי אפשר להוריד קבצים. באתר של האפליקציה הכפתור עובד.</span></p>`}
      <details class="more"><summary>איך זה עובד?</summary>
        <ol class="how">
          <li>לוחצים ״הורדת הקובץ״ ופותחים את הקובץ שירד.</li>
          <li>הטלפון מציג את האירועים. מאשרים את ההוספה ובוחרים לאיזה יומן.</li>
          <li>מעכשיו היומן מתריע, לפי הזמן שנקבע כאן לכל תזכורת. אם ההתראה מגיעה בזמן אחר, בודקים את הגדרות ההתראות של היומן.</li>
          <li>הקובץ לא נפתח בטלפון? שולחים אותו לעצמכם ופותחים במחשב, ב-Google Calendar: הגדרות, ואז ״ייבוא וייצוא״.</li>
          <li>להסרה: מוחקים את האירוע ביומן ובוחרים ״כל האירועים״.</li>
        </ol>
      </details>`,
      html`${can ? html`<button type="button" class="btn btn-main" data-act="cal-save"${f.count ? '' : U.raw(' disabled')}>${icon('download')}<span>הורדת הקובץ</span></button>` : ''}
        ${share ? html`<button type="button" class="btn btn-ghost" data-act="cal-share"${f.count ? '' : U.raw(' disabled')}>${icon('upload')}<span>שליחת הקובץ</span></button>` : ''}`);
  };

  function calDone(range) {
    var r = rem();
    r.cal = { last: L.today(), range: range, seq: r.cal.seq + 1 };
    S.save(); U.renderPage(true);
  }
  U.actions['cal-save'] = function () {
    var range = U.sheet.range, f = calFile(range);
    if (!f.count) return;
    U.saveFile(f.name, f.text, ICS).then(function (res) {
      if (res === 'saved') { calDone(range); U.toast('הקובץ ירד. פותחים אותו כדי להוסיף ליומן.', 'good'); }
      else if (res !== 'declined') U.toast('ההורדה לא הצליחה במכשיר הזה');
    });
  };
  U.actions['cal-share'] = function () {
    var range = U.sheet.range, f = calFile(range);
    if (!f.count) return;
    U.shareFile(f.name, f.text, ICS, 'התזכורות של צעד צעד').then(function (res) {
      if (res === 'shared') calDone(range);
      else if (res !== 'declined') U.toast('השיתוף לא הצליח במכשיר הזה');
    });
  };

  /* ================= התראות ================= */
  /* granted, denied, default, או none כשאין התראות מערכת בכלל (וגם בתצוגה המקדימה, שם הן חסומות תמיד) */
  R.perm = function () {
    try { return !root.claude && 'Notification' in root ? root.Notification.permission : 'none'; } catch (e) { return 'none'; }
  };
  R.ask = function () {
    function done() { U.renderPage(true); }
    try {
      var q = root.Notification.requestPermission(done);
      if (q && q.then) q.then(done, done);
    } catch (e) { done(); }
  };

  /* התראת מערכת. בטלפונים היא עוברת דרך ה-service worker; בלעדיו מנסים ישירות. */
  R.system = function (title, body, tag, tab) {
    if (R.perm() !== 'granted') return;
    var opts = { body: body || '', tag: 'tz-' + tag, icon: 'icons/icon-192.png', lang: 'he', dir: 'rtl', data: { tab: tab || 'today' } };
    function direct() {
      try {
        var n = new root.Notification(title, opts);
        n.onclick = function () { try { root.focus(); } catch (e) { /* לא זמין */ } R.open(tab); n.close(); };
      } catch (e) { /* בטלפון אין התראה בלי service worker */ }
    }
    try {
      if (navigator.serviceWorker && navigator.serviceWorker.getRegistration) {
        navigator.serviceWorker.getRegistration().then(function (reg) {
          if (reg && reg.showNotification) return reg.showNotification(title, opts);
          direct();
        }).catch(direct);
      } else direct();
    } catch (e) { direct(); }
  };

  /* מהתראה שנלחצה: חוזרים לאפליקציה, למסך המתאים */
  R.open = function (tab) {
    if (U.page && U.page.name === 'player') return;
    U.sheet = null; U.renderSheet();
    if (U.page && U.page.name !== 'welcome') { U.page = null; U.renderPage(); }
    U.go(tab || 'today');
  };

  R.push = function (entry, loud) {
    R.active = R.active.filter(function (a) { return a.key !== entry.key; });
    R.active.push(entry);
    R.render();
    if (loud) T.soundRemind();
  };

  function visible() { return document.visibilityState !== 'hidden'; }

  /* נקרא כל כמה שניות: מה הגיע זמנו, ומה כבר לא רלוונטי */
  R.tick = function () {
    var st = S.state;
    if (!st || !st.welcomed) return;
    var p = S.profile(), r = p.reminders, now = new Date(), today = L.today(), nowMin = now.getHours() * 60 + now.getMinutes();
    var fired = st.fired || (st.fired = {}), yesterday = L.addDays(today, -1), changed = false;
    Object.keys(fired).forEach(function (k) { if (k.slice(0, 10) < yesterday) { delete fired[k]; changed = true; } });

    /* תזכורות שבוצעו בינתיים, או שעברה שעה מאז, יורדות מהמסך */
    var before = R.active.length;
    R.active = R.active.filter(function (a) {
      if (a.test) return true;
      var prof = st.profiles[a.pid];
      if (!prof || !prof.reminders || !prof.reminders.notify) return false;
      var it = L.reminders(prof, a.date, { today: today }).filter(function (x) { return x.id === a.id; })[0];
      var shift = a.date === today ? 0 : 1440;
      return !!it && !it.done && nowMin <= it.min - shift + R.keep;
    });

    var due = r && r.notify ? L.remindersDue(p, today, nowMin, fired, R.grace) : [];
    due.forEach(function (it) {
      fired[it.key] = 1;
      R.active.push({ key: it.key, pid: p.id, date: it.date, id: it.id, kind: it.kind, slot: it.slot || '', text: it.text, note: it.note, tab: it.tab });
      if (!visible()) R.system(it.text, it.note, it.key, it.tab);
    });
    if (due.length || changed) S.save();
    if (due.length || before !== R.active.length) R.render();
    if (due.length && visible()) T.soundRemind();
  };

  R.render = function () {
    var el = document.getElementById('remind');
    if (!el) return;
    var busy = U.page && (U.page.name === 'player' || U.page.name === 'timers' || U.page.name === 'welcome');
    var list = busy ? [] : R.active.filter(function (a) { return a.pid === S.state.active; }).slice(-3);
    el.hidden = !list.length;
    el.innerHTML = list.map(function (a) {
      return html`<div class="remind-card">
        <button type="button" class="remind-main" data-act="remind-go" data-key="${a.key}">
          <span class="remind-ic">${icon('bell')}</span>
          <span class="remind-text"><b>${a.text}</b>${a.note ? html`<small>${a.note}</small>` : ''}</span>
        </button>
        <button type="button" class="icon-btn" data-act="remind-close" data-key="${a.key}" aria-label="סגירת התזכורת">${icon('close')}</button>
      </div>`.s;
    }).join('');
  };

  function take(key) {
    var a = R.active.filter(function (x) { return x.key === key; })[0];
    R.active = R.active.filter(function (x) { return x.key !== key; });
    R.render();
    return a;
  }
  U.actions['remind-close'] = function (d) { take(d.key); };
  U.actions['remind-go'] = function (d) {
    var a = take(d.key), p = S.profile(), today = L.today();
    if (!a || a.test) return;
    R.open(a.tab);
    if (a.kind === 'meal' && a.date === today) U.actions['meal-open']({ date: a.date, slot: a.slot });
    else if (a.kind === 'walk' && a.date === today) U.actions['walk-open']({ date: a.date });
    else if (a.kind === 'measure') U.actions['metric-open']({});
    else if (a.kind === 'checkin') { var ws = L.checkinTarget(p, today); if (ws) U.actions['checkin-start']({ ws: ws }); }
  };

  R.start = function () {
    root.setInterval(R.tick, 15000);
    document.addEventListener('visibilitychange', function () { if (visible()) R.tick(); });
    try {
      if (navigator.serviceWorker) {
        navigator.serviceWorker.addEventListener('message', function (ev) {
          if (ev.data && ev.data.type === 'tz-remind') R.open(ev.data.tab);
        });
      }
    } catch (e) { /* לא זמין */ }
    R.tick();
  };

  TZ.remind = R;
})(typeof globalThis !== 'undefined' ? globalThis : this);
