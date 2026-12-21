#!/usr/bin/env python3
"""Builds the grades 5-6 edition of the PowerPoint animation practice deck (Hebrew).

Same curriculum as build_practice_deck.py, restyled for older pupils: the teen character set,
graded (darker) backgrounds, a dark game-show look and wording addressed to a class.

usage: python3 tools/build_deck_grades56.py   ->  practice/animation-challenge-grades-5-6.pptx
"""
import os

from lxml import etree
from PIL import Image, ImageEnhance, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches

import build_practice_deck as base
from build_practice_deck import (NS, SH, SW, Timeline, asset, box, fill_text, finish, picture, prop, textbox,
                                 TOM, MAYA, DAN, NOA, ORI, SHIRA, HOST)

OUT = os.path.join(base.ROOT, 'practice', 'animation-challenge-grades-5-6.pptx')

# palette
INK = '171412'       # panels
INK_2 = '2A2420'     # raised chips
TEXT = 'F4EDE4'      # body text on dark
SOFT = 'CFC4B6'      # secondary text
AMBER = 'FFB347'     # headings / accents
FLAME = 'FF8A2B'     # "your turn" tag
RULE = '5B4B3C'      # hairlines
BLACK = '171412'     # text on light / amber

STAGES = 6


# --------------------------------------------------------------------------- helpers
def P(runs, size=15, bold=False, color=TEXT, after=6, align=None):
    return base.P(runs, size=size, bold=bold, color=color, after=after, align=align)


def lead(head, body):
    """Bold lead-in + regular text."""
    return [(head, True, 'FFFFFF'), (body, False)]


def set_alpha(shape, pct):
    clr = shape._element.spPr.find(qn('a:solidFill')).find(qn('a:srgbClr'))
    etree.SubElement(clr, qn('a:alpha')).set('val', str(pct * 1000))
    return shape


def dbox(shapes, x, y, w, h, fill=INK, alpha=None, line=None, line_w=1.0, **kw):
    shp = box(shapes, x, y, w, h, fill, line=line, line_w=line_w, **kw)
    if alpha:
        set_alpha(shp, alpha)
    return shp


GRADE = {  # name: (saturation, brightness, vignette strength)
    '02-beach-sunset': (0.92, 0.80, 0.75),
    '03-jungle': (0.80, 0.70, 0.80),
    '04-tribal-council': (0.95, 0.95, 0.55),
    '05-camp': (0.82, 0.72, 0.80),
    '06-challenge-arena': (0.80, 0.74, 0.80),
    '01-beach-day': (0.78, 0.74, 0.80),
    '09-wood-planks': (0.55, 0.36, 0.70),
}


def graded_bg(name):
    """Desaturate + darken a background and add a vignette, so bright characters and dark panels both read well."""
    dst = os.path.join(base.TMP, name + '-graded.jpg')
    if not os.path.exists(dst):
        sat, bright, vig = GRADE[name]
        im = Image.open(asset(f'02-backgrounds/{name}.png')).convert('RGB')
        im = ImageEnhance.Color(im).enhance(sat)
        im = ImageEnhance.Brightness(im).enhance(bright)
        im = ImageEnhance.Contrast(im).enhance(1.06)
        mask = Image.radial_gradient('L').resize(im.size).point(lambda v: int(max(0, v - 80) * 1.45 * vig))
        im = Image.composite(Image.new('RGB', im.size, (12, 9, 7)), im, mask)
        im.save(dst, quality=90)
    return dst


def set_background(slide, name):
    _, rid = slide.part.get_or_add_image_part(graded_bg(name))
    bg = etree.fromstring(
        f'<p:bg {NS}><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/>'
        f'<a:srcRect/><a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>')
    slide._element.cSld.insert(0, bg)


def character(shapes, cid, pose, cx, bottom, h, name, alt=None):
    """Teen character, placed by the x of its centre and the y of its feet."""
    return picture(shapes, asset(f'06-characters-teen/{cid}/{pose}.png'), cx - h / 3, bottom - h, h=h, name=name,
                   alt=alt or name)


def bubble(slide, x, y, w, text, side='left', size=18, name='בועת דיבור'):
    """Speech bubble picture + text box, grouped so they animate as one object."""
    h = w * 580 / 800
    grp = slide.shapes.add_group_shape()
    grp.name = name
    picture(grp.shapes, asset(f'03-speech-bubbles/speech-rounded-tail-{side}.png'), x, y, w=w, name='ציור הבועה',
            alt='בועת דיבור')
    textbox(grp.shapes, x + 0.07 * w, y + 0.09 * h, 0.86 * w, 0.62 * h,
            [P(text, size=size, bold=True, color=BLACK, after=0)], align='ctr', anchor=MSO_ANCHOR.MIDDLE,
            name='טקסט הבועה')
    return grp


def label(slide, cx, y, lines, w=1.9, name=None):
    """Dark caption chip: Hebrew line in cream, optional English term in amber."""
    h = 0.44 + 0.3 * (len(lines) - 1)
    shp = dbox(slide.shapes, cx - w / 2, y, w, h, INK, alpha=90, line=RULE, radius=0.22, name=name or 'תווית')
    pars = [P(t, size=14 if i == 0 else 12, bold=True, color=TEXT if i == 0 else AMBER, after=0)
            for i, t in enumerate(lines)]
    fill_text(shp.text_frame, pars, align='ctr', anchor=MSO_ANCHOR.MIDDLE, margin=0.05)
    return shp


_FONT_FILE = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'   # metric-compatible with Arial
_fonts = {}


def text_width(text, size):
    """Width in inches, measured with the bold face so the result errs on the wide side."""
    if size not in _fonts:
        _fonts[size] = ImageFont.truetype(_FONT_FILE, size * 10)
    return _fonts[size].getlength(text) / 720


def text_height(texts, size, width, after):
    """Height in inches of word-wrapped paragraphs (falls back to the rough estimate without the font)."""
    if not os.path.exists(_FONT_FILE):
        return base._text_height(texts, size, width, after)
    total = 0
    for t in texts:
        lines, cur = 1, 0.0
        space = text_width(' ', size)
        for word in base.nb(t).split(' '):
            ww = text_width(word, size)
            if cur and cur + space + ww > width * 0.97:
                lines, cur = lines + 1, ww
            else:
                cur = cur + space + ww if cur else ww
        total += lines * size * 1.2 / 72 + after / 72
    return total


def panel(slide, heading, items, x=8.85, y=1.55, w=4.1, max_h=5.55, foot=None, size=19):
    """Instruction card on the right. Uses the largest body size (<= size) that fits."""
    inner = w - 0.52
    for body in range(size, 13, -1):
        h = (text_height([heading], 22, inner, 8) + text_height([base._plain(i) for i in items], body, inner, 7)
             + (text_height([foot], body - 1, inner, 0) if foot else 0) + 0.3)
        if h <= max_h:
            break
    h = min(max_h, h + 0.1)
    shp = dbox(slide.shapes, x, y, w, h, INK, alpha=90, line=RULE, radius=0.04, name='לוח הסבר')
    pars = [P(heading, size=22, bold=True, color=AMBER, after=8)]
    for it in items:
        pars.append(P(it, size=body, after=7))
    if foot:
        pars.append(P(foot, size=body - 1, bold=True, color=AMBER, after=0))
    fill_text(shp.text_frame, pars, margin=0.22)
    shp.text_frame.margin_right = Inches(0.3)
    dbox(slide.shapes, x + w - 0.09, y + 0.16, 0.09, h - 0.32, AMBER, shape=MSO_SHAPE.RECTANGLE, name='פס צבע')
    return shp


def notes(slide, text):
    ntf = slide.notes_slide.notes_text_frame
    ntf.text = text
    for par in ntf.paragraphs:
        par._p.get_or_add_pPr().set('rtl', '1')


def new_slide(prs, kicker, title, bg, tag=None, stage=0, note=None):
    """Top band: kicker + title on the right, progress marks and the demo/task tag on the left."""
    slide = prs.slides.add_slide(prs.slide_layouts[5])   # "Title Only"
    set_background(slide, bg)
    tree = slide.shapes._spTree
    band = dbox(slide.shapes, 0, 0, SW, 1.18, INK, alpha=88, shape=MSO_SHAPE.RECTANGLE, name='פס כותרת')
    rule = dbox(slide.shapes, 0, 1.18, SW, 0.05, AMBER, shape=MSO_SHAPE.RECTANGLE, name='קו כותרת')
    for el in (rule._element, band._element):
        tree.remove(el)
        tree.insert(2, el)                               # behind the title placeholder
    t = slide.shapes.title
    t.name = 'כותרת'
    t.left, t.top, t.width, t.height = Inches(4.6), Inches(0.44), Inches(8.3), Inches(0.66)
    fill_text(t.text_frame, [P(title, size=30, bold=True, color=TEXT, after=0)], align='r',
              anchor=MSO_ANCHOR.MIDDLE, margin=0.05)
    textbox(slide.shapes, 6.6, 0.12, 6.3, 0.34, [P(kicker, size=14, bold=True, color=AMBER, after=0)],
            anchor=MSO_ANCHOR.MIDDLE, name='שלב')
    if tag:
        if tag == 'demo':
            pill = dbox(slide.shapes, 0.45, 0.33, 1.55, 0.56, INK_2, line=AMBER, line_w=1.75, radius=0.5, name='תגית')
            fill_text(pill.text_frame, [P('הדגמה', size=18, bold=True, color=AMBER, after=0)], align='ctr',
                      anchor=MSO_ANCHOR.MIDDLE)
        else:
            pill = dbox(slide.shapes, 0.45, 0.33, 1.55, 0.56, FLAME, radius=0.5, name='תגית')
            fill_text(pill.text_frame, [P('תורכם', size=18, bold=True, color=BLACK, after=0)], align='ctr',
                      anchor=MSO_ANCHOR.MIDDLE)
    if stage:
        grp = slide.shapes.add_group_shape()
        grp.name = 'התקדמות'
        for i in range(STAGES):                           # stage 1 is the right-most mark (RTL)
            done = (STAGES - i) <= stage
            dbox(grp.shapes, 2.3 + i * 0.3, 0.52, 0.2, 0.2, AMBER if done else INK_2, line=AMBER if done else RULE,
                 shape=MSO_SHAPE.DIAMOND, name=f'שלב {STAGES - i}')
    if note:
        notes(slide, note)
    return slide


# --------------------------------------------------------------------------- slides
def title_block(slide, kicker, title, sub, x=6.3, y=1.5, w=6.5, title_size=60):
    """Opening / closing card. Returns the group so it can be animated as one object."""
    grp = slide.shapes.add_group_shape()
    grp.name = 'כותרת ראשית'
    h = 3.8 if sub else 2.6
    dbox(grp.shapes, x, y, w, h, INK, alpha=86, line=RULE, radius=0.04, name='רקע הכותרת')
    dbox(grp.shapes, x + w - 0.12, y + 0.3, 0.12, h - 0.6, AMBER, shape=MSO_SHAPE.RECTANGLE, name='פס צבע')
    pars = [P(kicker, size=20, bold=True, color=AMBER, after=4)]
    lines = title if isinstance(title, list) else [title]
    pars += [P(t, size=title_size, bold=True, color=TEXT, after=6 if i == len(lines) - 1 else 0) for i, t in enumerate(lines)]
    for line in sub or []:
        pars.append(P(line, size=20, color=SOFT, after=2))
    textbox(grp.shapes, x + 0.3, y + 0.25, w - 0.75, h - 0.5, pars, anchor=MSO_ANCHOR.MIDDLE, name='טקסט הכותרת')
    return grp


def s_title(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    set_background(slide, '02-beach-sunset')
    t = slide.shapes.title
    t._element.getparent().remove(t._element)
    tom = character(slide.shapes, TOM, '10-confident', 1.55, 7.25, 4.5, 'טום')
    maya = character(slide.shapes, MAYA, '09-torch', 3.45, 7.25, 4.5, 'מאיה')
    dan = character(slide.shapes, DAN, '10-confident', 5.45, 7.25, 4.5, 'דן')
    card = title_block(slide, 'מצגת תרגול · PowerPoint', ['אתגר', 'ההנפשות'],
                       ['כניסה · תזמון · הדגשה', 'יציאה · נתיבי תנועה · מעברים'], x=6.9, y=1.15, w=5.9)
    start = dbox(slide.shapes, 9.3, 5.3, 3.5, 0.7, AMBER, radius=0.5, name='כפתור התחלה')
    fill_text(start.text_frame, [P('לחצו כדי להתחיל', size=20, bold=True, color=BLACK, after=0)], align='ctr',
              anchor=MSO_ANCHOR.MIDDLE)
    tl = Timeline(slide)
    tl.add(card, 'entr.fade', 'after', dur=800)
    tl.add(tom, 'entr.fly', 'after', dur=600, dir='bottom')
    tl.add(maya, 'entr.fly', 'with', dur=600, delay=200, dir='bottom')
    tl.add(dan, 'entr.fly', 'with', dur=600, delay=400, dir='bottom')
    tl.add(start, 'entr.wipe', 'after', dur=500, dir='right')
    finish(slide, 'fade', tl)
    notes(slide, 'שקופית פתיחה. כל ההנפשות כאן מוגדרות "לאחר הקודם" או "עם הקודם", ולכן הן רצות לבד בלי לחיצות.')


def s_how(prs):
    slide = new_slide(prs, 'לפני שמתחילים', 'כך עובדים עם המצגת', '09-wood-planks',
                      note='שלושת השלבים חוזרים בכל נושא: צופים בהדגמה, בודקים איך היא בנויה, ובונים לבד.')
    cards = [
        ('1', 'צופים', 'מריצים את המצגת עם F5 ולוחצים על העכבר כדי לראות כל הנפשה.'),
        ('2', 'חוקרים', 'יוצאים עם Esc, פותחים את לשונית הנפשות (Animations) ואת חלונית ההנפשה '
                        '(Animation Pane), ובודקים איך כל הנפשה מוגדרת.'),
        ('3', 'בונים', 'בשקופיות שמסומנות "תורכם" בונים את אותה הנפשה לבד, ואז משווים להדגמה.'),
    ]
    tl = Timeline(slide)
    w, gap = 3.9, 0.27
    for i, (num, head, body) in enumerate(cards):
        x = SW - 0.55 - w - i * (w + gap)
        grp = slide.shapes.add_group_shape()
        grp.name = f'כרטיס {num}'
        dbox(grp.shapes, x, 1.75, w, 3.55, INK, alpha=92, line=RULE, radius=0.05, name='רקע הכרטיס')
        dbox(grp.shapes, x, 1.75, w, 0.08, AMBER, shape=MSO_SHAPE.RECTANGLE, name='פס צבע')
        textbox(grp.shapes, x + w - 1.25, 1.95, 1.0, 1.0, [P(num, size=54, bold=True, color=AMBER, after=0)],
                anchor=MSO_ANCHOR.MIDDLE, name='מספר')
        textbox(grp.shapes, x + 0.2, 2.1, w - 1.5, 0.7, [P(head, size=28, bold=True, color=TEXT, after=0)],
                anchor=MSO_ANCHOR.MIDDLE, name='כותרת הכרטיס')
        textbox(grp.shapes, x + 0.2, 2.95, w - 0.45, 2.25, [P(body, size=20, after=0)], name='טקסט הכרטיס')
        tl.add(grp, 'entr.fade', 'after', dur=500, delay=250)
    strip = dbox(slide.shapes, 0.55, 5.6, SW - 1.1, 1.4, INK_2, alpha=94, line=RULE, radius=0.08, name='הגדרות')
    fill_text(strip.text_frame, [
        P([('הנפשה (Animation): ', True, AMBER), ('תנועה של אובייקט בתוך השקופית.', False)], size=20, after=6),
        P([('מעבר (Transition): ', True, AMBER), ('האפקט שבין שקופית לשקופית.', False)], size=20, after=0)],
        anchor=MSO_ANCHOR.MIDDLE, margin=0.35)
    finish(slide, 'push', tl)


ENTR = [  # (character, pose, name, label lines, effect, kwargs)
    (TOM, '00-standing', 'טום', ['1. הופעה', 'Appear'], 'entr.appear', {}),
    (MAYA, '01-wave', 'מאיה', ['2. דהייה', 'Fade'], 'entr.fade', {'dur': 800}),
    (DAN, '10-confident', 'דן', ['3. כניסה בתעופה', 'Fly In'], 'entr.fly', {'dir': 'left', 'dur': 800}),
    (NOA, '02-celebrate', 'נועה', ['4. זום', 'Zoom'], 'entr.zoom', {'dur': 700}),
]


def entrance_scene(slide, animate):
    tl = Timeline(slide)
    for i, (cid, pose, name, lines, fx, kw) in enumerate(ENTR):
        cx = 7.35 - i * 2.0
        ch = character(slide.shapes, cid, pose, cx, 6.35, 4.0, name)
        label(slide, cx, 6.45, lines if animate else [name], name=f'תווית {name}')
        if animate:
            tl.add(ch, fx, 'click', **kw)
    return tl


def s_entrance_demo(prs):
    slide = new_slide(prs, 'שלב 1 מתוך 6', 'כניסה (Entrance)', '03-jungle', 'demo', 1,
                      note='ארבע לחיצות, ארבעה אפקטי כניסה: הופעה, דהייה, כניסה בתעופה משמאל וזום. '
                           'כל אחד מהם מוגדר "בעת לחיצה".')
    tl = entrance_scene(slide, True)
    panel(slide, 'איך עושים את זה', [
        '1. לוחצים על הדמות.',
        '2. בלשונית הנפשות (Animations) בוחרים אפקט עם כוכב ירוק.',
        '3. באפשרויות אפקט (Effect Options) בוחרים כיוון, למשל משמאל.',
        '4. בודקים בתצוגה מקדימה (Preview) או עם F5.',
    ], foot='לחצו 4 פעמים כדי לראות את כל הדמויות נכנסות.')
    finish(slide, 'fade', tl)


def s_entrance_turn(prs):
    slide = new_slide(prs, 'משימה 1 מתוך 4', 'משימה: כניסה', '03-jungle', 'turn', 1,
                      note='פתרון: זהה לשקופית הקודמת. טום – הופעה, מאיה – דהייה, דן – כניסה בתעופה משמאל, נועה – זום.')
    entrance_scene(slide, False)
    panel(slide, 'המשימה', [
        'תנו לכל דמות אפקט כניסה:',
        lead('טום: ', 'הופעה (Appear)'),
        lead('מאיה: ', 'דהייה (Fade)'),
        lead('דן: ', 'כניסה בתעופה (Fly In) משמאל'),
        lead('נועה: ', 'זום (Zoom)'),
    ], foot='בדיקה עצמית: בחלונית ההנפשה יש 4 שורות, וליד כל דמות מופיע מספר.')
    finish(slide, 'push')


def timing_scene(slide, animate):
    tom = character(slide.shapes, TOM, '09-torch', 1.55, 7.2, 4.2, 'טום')
    bub = bubble(slide, 2.25, 1.6, 3.3, 'הגעתי למועצת השבט.')
    maya = character(slide.shapes, MAYA, '03-shocked', 5.55, 7.2, 4.0, 'מאיה')
    dan = character(slide.shapes, DAN, '06-thinking', 7.45, 7.2, 4.0, 'דן')
    tl = Timeline(slide)
    if animate:
        tl.add(tom, 'entr.fly', 'click', dur=1000, dir='left')
        tl.add(bub, 'entr.fade', 'after', dur=500, delay=500)
        tl.add(maya, 'entr.fade', 'click', dur=500)
        tl.add(dan, 'entr.fade', 'with', dur=500)
    return tl


def s_timing_demo(prs):
    slide = new_slide(prs, 'שלב 2 מתוך 6', 'תזמון (Timing)', '04-tribal-council', 'demo', 2,
                      note='לחיצה ראשונה: טום נכנס, וחצי שנייה אחריו הבועה מופיעה לבד. '
                           'לחיצה שנייה: מאיה ודן נכנסים יחד.')
    tl = timing_scene(slide, True)
    panel(slide, 'מה מוגדר כאן', [
        lead('טום: ', 'התחלה בעת לחיצה (On Click), משך שנייה אחת.'),
        lead('הבועה: ', 'התחלה לאחר הקודם (After Previous), השהיה חצי שנייה.'),
        lead('מאיה: ', 'התחלה בעת לחיצה.'),
        lead('דן: ', 'התחלה עם הקודם (With Previous), ולכן הוא נכנס יחד עם מאיה.'),
        lead('איפה משנים: ', 'בלשונית הנפשות, בשדות התחלה (Start), משך (Duration) והשהיה (Delay).'),
    ], foot='מספיקות שתי לחיצות לכל השקופית.')
    finish(slide, 'fade', tl)


def s_timing_turn(prs):
    slide = new_slide(prs, 'משימה 2 מתוך 4', 'משימה: תזמון', '04-tribal-council', 'turn', 2,
                      note='פתרון: זהה לשקופית הקודמת. אם צריך יותר משתי לחיצות, אחת ההנפשות נשארה על "בעת לחיצה".')
    timing_scene(slide, False)
    panel(slide, 'המשימה', [
        lead('טום: ', 'כניסה בתעופה משמאל, בעת לחיצה, משך שנייה אחת.'),
        lead('הבועה: ', 'דהייה, לאחר הקודם, השהיה חצי שנייה.'),
        lead('מאיה: ', 'דהייה, בעת לחיצה.'),
        lead('דן: ', 'דהייה, עם הקודם.'),
    ], foot='בדיקה עצמית: בהצגה מספיקות שתי לחיצות בלבד.')
    finish(slide, 'push')


def s_emphasis_demo(prs):
    slide = new_slide(prs, 'שלב 3 מתוך 6', 'הדגשה (Emphasis)', '02-beach-sunset', 'demo', 3,
                      note='שלוש לחיצות: הפסל פועם שלוש פעמים, הגביע מסתובב, והשרשרת גדלה.')
    idol = prop(slide.shapes, 'hidden-idol-glowing', 7.0, 6.25, 3.3, 'פסל החסינות')
    trophy = prop(slide.shapes, 'trophy', 4.4, 6.25, 3.1, 'הגביע')
    neck = prop(slide.shapes, 'immunity-necklace', 1.8, 6.25, 3.1, 'שרשרת החסינות')
    label(slide, 7.0, 6.4, ['1. פעימה', 'Pulse'])
    label(slide, 4.4, 6.4, ['2. סיבוב', 'Spin'])
    label(slide, 1.8, 6.4, ['3. הגדלה/הקטנה', 'Grow/Shrink'])
    tl = Timeline(slide)
    tl.add(idol, 'emph.pulse', 'click', dur=500, repeat=3)
    tl.add(trophy, 'emph.spin', 'click', dur=2000)
    tl.add(neck, 'emph.grow', 'click', dur=1500)
    panel(slide, 'איך עושים את זה', [
        'הדגשה מתאימה לאובייקט שכבר נמצא על השקופית, כשרוצים למשוך אליו תשומת לב.',
        '1. לוחצים על האובייקט.',
        '2. בלשונית הנפשות בוחרים אפקט עם כוכב צהוב.',
        '3. כדי שהאפקט יחזור כמה פעמים: לחיצה ימנית על השורה בחלונית ההנפשה, תזמון (Timing), חזרה (Repeat).',
    ], foot='לחצו 3 פעמים.')
    finish(slide, 'fade', tl)


def s_exit_demo(prs):
    slide = new_slide(prs, 'שלב 4 מתוך 6', 'יציאה (Exit) והוספת הנפשה', '04-tribal-council', 'demo', 4,
                      note='לאורי יש שתי הנפשות (כניסה ויציאה). הלפיד הדולק והלפיד הכבוי יושבים זה על זה: '
                           'אחד יוצא והשני נכנס באותו רגע.')
    ori = character(slide.shapes, ORI, '05-sad', 4.3, 7.2, 4.2, 'אורי')
    lit = prop(slide.shapes, 'torch-lit', 6.7, 7.2, 4.6, 'לפיד דולק')
    snuffed = prop(slide.shapes, 'torch-snuffed', 6.7, 7.2, 4.6, 'לפיד כבוי')
    tl = Timeline(slide)
    tl.add(ori, 'entr.fade', 'click', dur=600)
    tl.add(lit, 'exit.fade', 'click', dur=600)
    tl.add(snuffed, 'entr.fade', 'with', dur=600)
    tl.add(ori, 'exit.fly', 'click', dur=800, dir='right')
    panel(slide, 'מה קורה כאן', [
        lead('לחיצה 1: ', 'אורי נכנס בדהייה.'),
        lead('לחיצה 2: ', 'הלפיד הדולק יוצא בדהייה, והלפיד הכבוי נכנס עם הקודם.'),
        lead('לחיצה 3: ', 'אורי יוצא בתעופה (Fly Out) ימינה.'),
        [('חשוב: ', True, AMBER), ('לאורי יש שתי הנפשות. את השנייה מוסיפים בכפתור הוסף הנפשה '
                                   '(Add Animation). בחירה נוספת מהגלריה מוחקת את הראשונה.', False)],
    ], foot='אפקטי יציאה מסומנים בכוכב אדום.')
    finish(slide, 'fade', tl)


def s_emph_exit_turn(prs):
    slide = new_slide(prs, 'משימה 3 מתוך 4', 'משימה: הדגשה ויציאה', '05-camp', 'turn', 4,
                      note='פתרון: 1. שירה – כניסה בדהייה, בעת לחיצה. 2. הפסל – פעימה, לאחר הקודם. '
                           '3. שירה – הוסף הנפשה, יציאה בדהייה, בעת לחיצה. 4. הלפיד – יציאה בתעופה, עם הקודם.')
    prop(slide.shapes, 'torch-lit', 3.7, 7.1, 4.3, 'הלפיד')
    character(slide.shapes, SHIRA, '10-confident', 5.5, 7.1, 4.1, 'שירה')
    prop(slide.shapes, 'hidden-idol', 7.55, 7.0, 2.5, 'פסל החסינות')
    panel(slide, 'המשימה', [
        lead('שירה: ', 'כניסה בדהייה, בעת לחיצה.'),
        lead('הפסל: ', 'הדגשת פעימה (Pulse), לאחר הקודם.'),
        lead('שירה שוב: ', 'הוסיפו הנפשה שנייה, יציאה בדהייה, בעת לחיצה.'),
        lead('הלפיד: ', 'יציאה בתעופה (Fly Out), עם הקודם.'),
    ], foot='בדיקה עצמית: בחלונית ההנפשה שירה מופיעה פעמיים.')
    finish(slide, 'push')


def s_path_demo(prs):
    slide = new_slide(prs, 'שלב 5 מתוך 6', 'נתיב תנועה (Motion Path)', '01-beach-day', 'demo', 5,
                      note='לחיצה 1: טום נע ימינה בקו ישר עד הדגל. לחיצה 2: חלק הפאזל עף בקשת אל הצד השני.')
    prop(slide.shapes, 'flag-orange', 7.95, 7.15, 3.4, 'דגל הסיום')
    tom = character(slide.shapes, TOM, '08-presenting', 2.7, 7.2, 3.6, 'טום')
    piece = prop(slide.shapes, 'puzzle-piece', 3.7, 3.3, 1.2, 'חלק הפאזל')
    tl = Timeline(slide)
    tl.add(tom, 'path', 'click', dur=3000, path='M 0 0 L 0.29 0 E', preset=63)
    tl.add(piece, 'path', 'click', dur=2500, path='M 0 0 C 0.09 -0.1 0.21 -0.1 0.3 0.03 E')
    panel(slide, 'איך עושים את זה', [
        'בנתיב תנועה האובייקט זז ממקום למקום לאורך קו.',
        '1. לוחצים על האובייקט.',
        '2. בלשונית הנפשות גוללים בגלריה עד נתיבי תנועה (Motion Paths) ובוחרים קווים (Lines).',
        '3. גוררים את הנקודה האדומה אל סוף המסלול. ירוק מסמן התחלה, אדום מסמן סוף.',
        '4. למסלול מעוקל בוחרים קשתות (Arcs) או נתיב מותאם אישית (Custom Path).',
    ], foot='לחצו פעמיים: קודם טום, אחריו חלק הפאזל.')
    finish(slide, 'fade', tl)


def s_path_turn(prs):
    slide = new_slide(prs, 'משימה 4 מתוך 4', 'משימה: נתיב תנועה', '01-beach-day', 'turn', 5,
                      note='פתרון: נועה – נתיב תנועה, קווים, ימינה; גוררים את הנקודה האדומה עד התיבה; משך 2 שניות. '
                           'התיבה – הדגשת פעימה, לאחר הקודם.')
    character(slide.shapes, NOA, '00-standing', 2.8, 7.2, 3.9, 'נועה')
    prop(slide.shapes, 'treasure-chest', 7.1, 7.2, 1.9, 'תיבת האוצר')
    panel(slide, 'המשימה', [
        lead('נועה: ', 'נתיב תנועה בקו ישר ימינה, עד תיבת האוצר. משך 2 שניות, בעת לחיצה.'),
        lead('התיבה: ', 'הדגשת פעימה (Pulse), לאחר הקודם.'),
        lead('אתגר: ', 'הוסיפו את חלק הפאזל מהערכה ותנו לו נתיב בקשת.'),
    ], foot='בדיקה עצמית: בלחיצה אחת נועה נעה, וכשהיא מגיעה התיבה פועמת.')
    finish(slide, 'push')


def morph_objects(slide, big):
    """Same three pictures on both slides; '!!' names tell Morph to pair them."""
    if big:
        m = character(slide.shapes, MAYA, '01-wave', 3.6, 7.2, 4.6, '!!maya', alt='מאיה')
        c = prop(slide.shapes, 'treasure-chest', 6.6, 7.15, 2.3, '!!chest', alt='תיבת אוצר')
        n = prop(slide.shapes, 'immunity-necklace', 1.4, 4.2, 2.2, '!!necklace', alt='שרשרת חסינות')
    else:
        m = character(slide.shapes, MAYA, '01-wave', 1.5, 7.2, 2.8, '!!maya', alt='מאיה')
        c = prop(slide.shapes, 'treasure-chest', 7.4, 7.15, 1.2, '!!chest', alt='תיבת אוצר')
        n = prop(slide.shapes, 'immunity-necklace', 7.3, 3.2, 1.2, '!!necklace', alt='שרשרת חסינות')
    return m, c, n


def s_transitions(prs):
    slide = new_slide(prs, 'שלב 6 מתוך 6', 'מעברים (Transitions)', '05-camp', 'demo', 6,
                      note='השקופית הזאת נכנסת במעבר דחיפה. השקופית הבאה נכנסת במעבר שינוי צורה (Morph).')
    morph_objects(slide, False)
    panel(slide, 'איך עושים את זה', [
        'מעבר הוא האפקט שבין שקופית לשקופית.',
        '1. בלשונית מעברים (Transitions) בוחרים מעבר.',
        '2. באפשרויות אפקט בוחרים כיוון.',
        '3. בשדה משך (Duration) קובעים את המהירות.',
        '4. הכפתור החל על הכול (Apply To All) נותן את אותו מעבר לכל השקופיות.',
        'השקופית הזאת נכנסה במעבר דחיפה (Push).',
    ], foot='לחצו כדי לראות את המעבר הבא.')
    finish(slide, 'push')


def s_morph(prs):
    slide = new_slide(prs, 'בונוס', 'שינוי צורה (Morph)', '05-camp', 'demo', 6,
                      note='מאיה, התיבה והשרשרת נמצאות גם בשקופית הקודמת, במקום ובגודל אחרים. '
                           'המעבר "שינוי צורה" יוצר את התנועה ביניהן. קיים ב-PowerPoint 2019 ומעלה.')
    morph_objects(slide, True)
    panel(slide, 'איך עושים את זה', [
        'מאיה, התיבה והשרשרת זזו וגדלו בלי שום הנפשה. את התנועה יצר המעבר.',
        '1. משכפלים שקופית (Ctrl+D).',
        '2. בשקופית החדשה מזיזים, מגדילים או מסובבים את האובייקטים.',
        '3. בלשונית מעברים בוחרים שינוי צורה (Morph).',
        'המעבר קיים ב-PowerPoint 2019 ומעלה. בגרסה ישנה יותר תופיע דהייה רגילה.',
    ])
    finish(slide, 'morph')


def s_summary(prs):
    slide = new_slide(prs, 'סיכום', 'כל מה שצריך לזכור', '09-wood-planks',
                      note='שקופית לסיכום ולחזרה לפני המבחן.')
    cols = [
        ('ארבעת סוגי ההנפשה', [
            ('2EAF5A', 'star', 'כניסה (Entrance)', 'האובייקט מופיע על השקופית'),
            ('F2C230', 'star', 'הדגשה (Emphasis)', 'מושך תשומת לב לאובייקט שכבר מוצג'),
            ('E5484D', 'star', 'יציאה (Exit)', 'האובייקט נעלם מהשקופית'),
            ('5B8DEF', 'line', 'נתיב תנועה (Motion Path)', 'האובייקט זז ממקום למקום'),
        ]),
        ('תזמון', [
            (AMBER, '1', 'בעת לחיצה (On Click)', 'ההנפשה מחכה ללחיצת עכבר'),
            (AMBER, '2', 'עם הקודם (With Previous)', 'מתחילה יחד עם ההנפשה שלפניה'),
            (AMBER, '3', 'לאחר הקודם (After Previous)', 'מתחילה כשההנפשה שלפניה נגמרת'),
            (AMBER, '4', 'משך והשהיה', 'כמה זמן האפקט נמשך, וכמה מחכים לפניו'),
        ]),
        ('לזכור במבחן', [
            ('9BD98A', '✓', 'הוסף הנפשה (Add Animation)', 'רק כך נותנים אפקט שני לאותו אובייקט'),
            ('9BD98A', '✓', 'חלונית ההנפשה', 'גוררים שורות כדי לשנות את הסדר'),
            ('9BD98A', '✓', 'קיבוץ עם Ctrl+G', 'כך טקסט ובועה נכנסים יחד'),
            ('9BD98A', '✓', 'בדיקה עם F5', 'מריצים מההתחלה לפני שמגישים'),
        ]),
    ]
    w, gap, top, ch = 4.0, 0.165, 1.5, 4.72
    for ci, (head, rows) in enumerate(cols):
        x = SW - 0.5 - w - ci * (w + gap)
        dbox(slide.shapes, x, top, w, ch, INK, alpha=92, line=RULE, radius=0.05, name=f'כרטיס: {head}')
        dbox(slide.shapes, x, top, w, 0.08, AMBER, shape=MSO_SHAPE.RECTANGLE, name='פס צבע')
        textbox(slide.shapes, x + 0.15, top + 0.16, w - 0.3, 0.5, [P(head, size=22, bold=True, color=AMBER, after=0)],
                align='ctr', anchor=MSO_ANCHOR.MIDDLE, name=head)
        for ri, (col, icon, term, desc) in enumerate(rows):
            y = top + 0.86 + ri * 0.95
            ix = x + w - 0.8
            if icon == 'star':
                box(slide.shapes, ix, y, 0.66, 0.66, col, line=INK, line_w=1, shape=MSO_SHAPE.STAR_5_POINT, name='כוכב')
            elif icon == 'line':
                ln = box(slide.shapes, ix, y + 0.22, 0.66, 0.22, col, line=INK, line_w=1, shape=MSO_SHAPE.RIGHT_ARROW,
                         name='קו')
                ln.adjustments[0] = 0.4
            else:
                b = box(slide.shapes, ix + 0.05, y + 0.04, 0.56, 0.56, col, line=None, shape=MSO_SHAPE.OVAL, name='סימן')
                fill_text(b.text_frame, [P(icon, size=17, bold=True, color=BLACK, after=0)], align='ctr',
                          anchor=MSO_ANCHOR.MIDDLE, margin=0.01)
            tw = w - 0.95
            assert text_width(base.nb(term), 14) < (tw - 0.1) * 0.92, term      # the term must stay on one line
            textbox(slide.shapes, x + 0.12, y - 0.1, tw, 0.9,
                    [P(term, size=14, bold=True, color='FFFFFF', after=1), P(desc, size=13, color=SOFT, after=0)],
                    name=term)
    tip = dbox(slide.shapes, 0.5, 6.4, SW - 1.0, 0.72, INK_2, alpha=94, line=RULE, radius=0.2, name='טיפ')
    fill_text(tip.text_frame, [P([('טיפ למתקדמים: ', True, AMBER),
                                  ('מעתיק ההנפשה (Animation Painter) מעתיק הנפשה מוכנה מאובייקט אחד לאובייקט אחר.', False)],
                                 size=17, after=0)], anchor=MSO_ANCHOR.MIDDLE, margin=0.3)
    finish(slide, 'split')


EXAM = [
    lead('1. טום ', 'נכנס בתעופה משמאל, בעת לחיצה.'),
    lead('2. הבועה ', 'נכנסת בדהייה, לאחר הקודם, השהיה חצי שנייה.'),
    lead('3. כד ההצבעות ', 'מקבל הדגשת פעימה, בעת לחיצה.'),
    lead('4. מאיה ', 'נכנסת בזום, בעת לחיצה.'),
    lead('5. הפסל ', 'נכנס בדהייה, עם הקודם.'),
    lead('6. טום ', 'יוצא בדהייה, בעת לחיצה.'),
    lead('7. השקופית ', 'נכנסת במעבר דחיפה (Push).'),
]


def exam_scene(slide, animate):
    tom = character(slide.shapes, TOM, '08-presenting', 1.6, 7.2, 4.2, 'טום')
    bub = bubble(slide, 2.3, 1.6, 3.3, 'אני מצביע נגד...')
    urn = prop(slide.shapes, 'voting-urn', 4.2, 7.1, 2.2, 'כד ההצבעות')
    maya = character(slide.shapes, MAYA, '03-shocked', 6.0, 7.2, 4.0, 'מאיה')
    idol = prop(slide.shapes, 'hidden-idol-glowing', 7.75, 7.1, 2.3, 'פסל החסינות')
    tl = Timeline(slide)
    if animate:
        tl.add(tom, 'entr.fly', 'click', dur=800, dir='left')
        tl.add(bub, 'entr.fade', 'after', dur=500, delay=500)
        tl.add(urn, 'emph.pulse', 'click', dur=500, repeat=2)
        tl.add(maya, 'entr.zoom', 'click', dur=600)
        tl.add(idol, 'entr.fade', 'with', dur=600)
        tl.add(tom, 'exit.fade', 'click', dur=600)
    return tl


def s_exam(prs):
    slide = new_slide(prs, 'המשימה הסופית', 'מועצת השבט', '04-tribal-council', 'turn', 6,
                      note='הפתרון המלא נמצא בשקופית הבאה. כדאי לנסות קודם בלי להציץ.')
    exam_scene(slide, False)
    panel(slide, 'בנו את הסצנה', EXAM, foot='הפתרון בשקופית הבאה. נסו קודם בלי להציץ.')
    finish(slide, 'fade')


def s_exam_solution(prs):
    slide = new_slide(prs, 'המשימה הסופית', 'הפתרון', '04-tribal-council', 'demo', 6,
                      note='ארבע לחיצות. בחלונית ההנפשה צריכות להופיע שש שורות בסדר הזה: טום, בועת דיבור, '
                           'כד ההצבעות, מאיה, פסל החסינות, טום.')
    tl = exam_scene(slide, True)
    panel(slide, 'כך זה נראה בחלונית ההנפשה', [
        lead('טום: ', 'כניסה בתעופה, בעת לחיצה'),
        lead('בועת דיבור: ', 'דהייה, לאחר הקודם, השהיה 0.5'),
        lead('כד ההצבעות: ', 'פעימה, בעת לחיצה'),
        lead('מאיה: ', 'זום, בעת לחיצה'),
        lead('פסל החסינות: ', 'דהייה, עם הקודם'),
        lead('טום: ', 'יציאה בדהייה, בעת לחיצה (נוסף עם הוסף הנפשה)'),
    ], foot='ארבע לחיצות, שש שורות, מעבר דחיפה.')
    finish(slide, 'push', tl)


def s_end(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    set_background(slide, '02-beach-sunset')
    t = slide.shapes.title
    t._element.getparent().remove(t._element)
    card = title_block(slide, 'סיימתם את כל השלבים', 'בהצלחה במבחן!', None, x=3.4, y=0.55, w=6.53, title_size=54)
    cast = [(NOA, 1.7, 'נועה'), (TOM, 3.7, 'טום'), (MAYA, 9.6, 'מאיה'), (DAN, 11.6, 'דן')]
    shapes = [character(slide.shapes, cid, '02-celebrate', cx, 7.3, 4.2, name) for cid, cx, name in cast]
    trophy = prop(slide.shapes, 'trophy', 6.67, 7.1, 3.2, 'הגביע')
    tl = Timeline(slide)
    tl.add(card, 'entr.fade', 'after', dur=700)
    tl.add(trophy, 'entr.zoom', 'after', dur=700)
    for i, shp in enumerate(shapes):
        tl.add(shp, 'entr.fly', 'after' if i == 0 else 'with', dur=600, delay=i * 200, dir='bottom')
    tl.add(trophy, 'emph.pulse', 'after', dur=500, repeat=3)
    finish(slide, 'fade', tl)
    notes(slide, 'שקופית סיום. לגביע יש שתי הנפשות: כניסה בזום ואחריה הדגשת פעימה.')


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
    prs.core_properties.title = 'אתגר ההנפשות: מצגת תרגול ב-PowerPoint לכיתות ה׳–ו׳'
    prs.core_properties.author = ''
    prs.core_properties.language = 'he-IL'
    for build in (s_title, s_how, s_entrance_demo, s_entrance_turn, s_timing_demo, s_timing_turn,
                  s_emphasis_demo, s_exit_demo, s_emph_exit_turn, s_path_demo, s_path_turn,
                  s_transitions, s_morph, s_summary, s_exam, s_exam_solution, s_end):
        build(prs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    prs.save(OUT)
    print('saved', OUT, f'{os.path.getsize(OUT) / 1e6:.1f} MB', len(prs.slides), 'slides')


if __name__ == '__main__':
    main()
