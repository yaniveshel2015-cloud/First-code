#!/usr/bin/env python3
"""Builds the PowerPoint animation practice deck (Hebrew) from the survival asset pack.

Every "demo" slide has real PowerPoint animations already defined (open the Animation Pane
to inspect them); every "your turn" slide has the same objects with no animation.

usage: python3 tools/build_practice_deck.py   ->  practice/survival-animation-practice.pptx
"""
import math
import os
import re
import tempfile

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.join(ROOT, 'practice', 'survival-animation-practice.pptx')
TMP = tempfile.mkdtemp(prefix='deck-bg-')

NS = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')

# palette
DARK = '2B1B10'      # outline / body text
WOOD = '7A4A22'      # title plank
WOOD_L = 'E9C48C'    # label planks
PARCH = 'FFF6DD'     # instruction panels
HEAD = '8B3A0E'      # panel headings
GREEN = '9BD98A'     # "demo" tag
ORANGE = 'FFA24A'    # "your turn" tag
FONT = 'Arial'

SW, SH = 13.333, 7.5


# --------------------------------------------------------------------------- helpers
def asset(rel):
    return os.path.join(ROOT, rel)


def char(cid, pose):
    return asset(f'01-characters/{cid}/{pose}.png')


TOM, MAYA, DAN, NOA, ORI, SHIRA, MOSHE, LEA, HOST = (
    '01-orange-tom', '02-blue-maya', '03-blue-dan', '04-orange-noa', '05-blue-ori',
    '06-orange-shira', '07-orange-moshe', '08-blue-lea', '09-host')


def bg_jpeg(name):
    """Backgrounds are converted to JPEG once to keep the deck small."""
    dst = os.path.join(TMP, name + '.jpg')
    if not os.path.exists(dst):
        Image.open(asset(f'02-backgrounds/{name}.png')).convert('RGB').save(dst, quality=90)
    return dst


def set_background(slide, name):
    _, rid = slide.part.get_or_add_image_part(bg_jpeg(name))
    bg = etree.fromstring(
        f'<p:bg {NS}><p:bgPr><a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/>'
        f'<a:srcRect/><a:stretch><a:fillRect/></a:stretch></a:blipFill><a:effectLst/></p:bgPr></p:bg>')
    slide._element.cSld.insert(0, bg)


def nb(text):
    """Non-breaking spaces inside English terms in parentheses, so "(Add Animation)" never splits across lines."""
    return re.sub(r'\(([A-Za-z][A-Za-z /]*)\)', lambda m: '(' + m.group(1).replace(' ', '\u00a0') + ')', text)


def add_runs(par, runs, size, color=DARK, bold=False):
    """runs: str or list of (text, bold) / (text, bold, color)."""
    if isinstance(runs, str):
        runs = [(runs, bold)]
    for item in runs:
        text, b = nb(item[0]), item[1]
        col = item[2] if len(item) > 2 else color
        r = par.add_run()
        r.text = text
        f = r.font
        f.size = Pt(size)
        f.bold = b
        f.name = FONT
        f.color.rgb = RGBColor.from_string(col)
        rpr = r._r.get_or_add_rPr()
        rpr.set('lang', 'he-IL')
        cs = etree.SubElement(rpr, qn('a:cs'))
        cs.set('typeface', FONT)


def fill_text(tf, paragraphs, align='r', anchor=MSO_ANCHOR.TOP, margin=0.12):
    """paragraphs: list of dicts {runs, size, color, bold, after, align}."""
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(min(margin, 0.08))
    for i, pd in enumerate(paragraphs):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        ppr = par._p.get_or_add_pPr()
        ppr.set('rtl', '1')
        ppr.set('algn', pd.get('align', align))
        if pd.get('after') is not None:
            par.space_after = Pt(pd['after'])
        add_runs(par, pd['runs'], pd.get('size', 15), pd.get('color', DARK), pd.get('bold', False))


def P(runs, size=15, bold=False, color=DARK, after=6, align=None):
    d = {'runs': runs, 'size': size, 'bold': bold, 'color': color, 'after': after}
    if align:
        d['align'] = align
    return d


def box(shapes, x, y, w, h, fill, line=DARK, line_w=2.25, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12, name=None):
    shp = shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        shp.adjustments[0] = radius
    shp.fill.solid()
    shp.fill.fore_color.rgb = RGBColor.from_string(fill)
    if line:
        shp.line.color.rgb = RGBColor.from_string(line)
        shp.line.width = Pt(line_w)
    else:
        shp.line.fill.background()
    style = shp._element.find(qn('p:style'))
    if style is not None:
        shp._element.remove(style)   # no theme shadow / effects
    if name:
        shp.name = name
    return shp


def textbox(shapes, x, y, w, h, paragraphs, align='r', anchor=MSO_ANCHOR.TOP, name=None, margin=0.05):
    tb = shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    fill_text(tb.text_frame, paragraphs, align=align, anchor=anchor, margin=margin)
    if name:
        tb.name = name
    return tb


def picture(shapes, path, x, y, h=None, w=None, name=None, alt=None):
    iw, ih = Image.open(path).size
    if h is None:
        h = w * ih / iw
    if w is None:
        w = h * iw / ih
    pic = shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        pic.name = name
    pic._element.nvPicPr.cNvPr.set('descr', alt or name or '')
    return pic


def character(shapes, cid, pose, cx, bottom, h, name, alt=None):
    """Place a character by the x of its centre and the y of its feet."""
    return picture(shapes, char(cid, pose), cx - h / 3, bottom - h, h=h, name=name, alt=alt or name)


def prop(shapes, rel, cx, bottom, h, name, alt=None):
    path = asset(f'04-props/{rel}.png')
    iw, ih = Image.open(path).size
    w = h * iw / ih
    return picture(shapes, path, cx - w / 2, bottom - h, h=h, name=name, alt=alt or name)


def bubble(slide, x, y, w, text, name='בועת דיבור', side='left', size=17, kind='speech-oval'):
    """Speech bubble picture + text box, grouped so they animate as one object."""
    path = asset(f'03-speech-bubbles/{kind}-tail-{side}.png')
    h = w * 580 / 800
    grp = slide.shapes.add_group_shape()
    grp.name = name
    picture(grp.shapes, path, x, y, w=w, name='ציור הבועה', alt='בועת דיבור')
    textbox(grp.shapes, x + 0.15 * w, y + 0.15 * h, 0.70 * w, 0.52 * h,
            [P(text, size=size, bold=True, after=0)], align='ctr', anchor=MSO_ANCHOR.MIDDLE, name='טקסט הבועה')
    return grp


def label(slide, cx, y, text_lines, w=1.9, h=0.78, name=None):
    shp = box(slide.shapes, cx - w / 2, y, w, h, WOOD_L, name=name or 'תווית')
    fill_text(shp.text_frame, [P(t, size=14, bold=True, after=0) for t in text_lines], align='ctr',
              anchor=MSO_ANCHOR.MIDDLE, margin=0.05)
    return shp


def _plain(item):
    return item if isinstance(item, str) else ''.join(r[0] for r in item)


def _text_height(texts, size, width, after):
    """Rough height (inches) of wrapped paragraphs: Arial Hebrew averages ~0.56 em per character."""
    cpl = width / (size / 72 * 0.56)
    return sum(math.ceil(len(t) * 1.06 / cpl) * size * 1.2 / 72 + after / 72 for t in texts)


def panel(slide, heading, items, x=8.85, y=1.5, w=4.1, max_h=5.55, foot=None, size=18):
    """Instruction card. items: list of str or run-lists. Uses the largest body size (<= size) that fits."""
    inner = w - 0.4
    for body in range(size, 13, -1):
        h = (_text_height([heading], 22, inner, 8) + _text_height([_plain(i) for i in items], body, inner, 7)
             + (_text_height([foot], body - 1, inner, 0) if foot else 0) + 0.4)
        if h <= max_h:
            break
    shp = box(slide.shapes, x, y, w, min(max_h, h + 0.1), PARCH, radius=0.06, name='לוח הסבר')
    pars = [P(heading, size=22, bold=True, color=HEAD, after=8)]
    for it in items:
        pars.append(P(it, size=body, after=7))
    if foot:
        pars.append(P(foot, size=body - 1, bold=True, color=HEAD, after=0))
    fill_text(shp.text_frame, pars, margin=0.2)
    return shp


def new_slide(prs, title, bg, tag=None, notes=None):
    slide = prs.slides.add_slide(prs.slide_layouts[5])   # "Title Only"
    set_background(slide, bg)
    t = slide.shapes.title
    t.name = 'כותרת'
    t.left, t.top, t.width, t.height = Inches(3.17), Inches(0.3), Inches(7.0), Inches(0.9)
    sppr = t._element.spPr
    for child in list(sppr):
        if child.tag != qn('a:xfrm'):
            sppr.remove(child)
    sppr.append(etree.fromstring(
        f'<a:prstGeom {NS} prst="roundRect"><a:avLst><a:gd name="adj" fmla="val 28000"/></a:avLst></a:prstGeom>'))
    sppr.append(etree.fromstring(f'<a:solidFill {NS}><a:srgbClr val="{WOOD}"/></a:solidFill>'))
    sppr.append(etree.fromstring(
        f'<a:ln {NS} w="28575"><a:solidFill><a:srgbClr val="{DARK}"/></a:solidFill></a:ln>'))
    fill_text(t.text_frame, [P(title, size=28, bold=True, color='FFF6DD', after=0)], align='ctr',
              anchor=MSO_ANCHOR.MIDDLE, margin=0.1)
    if tag:
        text, col = (('הדגמה', GREEN) if tag == 'demo' else ('תורך!', ORANGE))
        pill = box(slide.shapes, 10.42, 0.42, 1.7, 0.66, col, radius=0.5, name='תגית')
        fill_text(pill.text_frame, [P(text, size=20, bold=True, after=0)], align='ctr', anchor=MSO_ANCHOR.MIDDLE)
    if notes:
        ntf = slide.notes_slide.notes_text_frame
        ntf.text = notes
        for par in ntf.paragraphs:
            par._p.get_or_add_pPr().set('rtl', '1')
    return slide


# --------------------------------------------------------------------------- transitions
def set_transition(slide, kind):
    xml = {
        'fade': '<p:transition {ns} spd="med"><p:fade/></p:transition>',
        'push': '<p:transition {ns} spd="slow"><p:push dir="l"/></p:transition>',
        'wipe': '<p:transition {ns} spd="med"><p:wipe dir="r"/></p:transition>',
        'split': '<p:transition {ns} spd="med"><p:split orient="vert" dir="out"/></p:transition>',
        'cover': '<p:transition {ns} spd="med"><p:cover dir="l"/></p:transition>',
        'morph': ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" {ns}>'
                  '<mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159">'
                  '<p:transition spd="slow"><p159:morph option="byObject"/></p:transition></mc:Choice>'
                  '<mc:Fallback><p:transition spd="slow"><p:fade/></p:transition></mc:Fallback>'
                  '</mc:AlternateContent>'),
    }[kind].format(ns=NS)
    slide._element.append(etree.fromstring(xml))


# --------------------------------------------------------------------------- animations
FLY = {'left': (8, 'ppt_x', '0-#ppt_w/2'), 'right': (2, 'ppt_x', '1+#ppt_w/2'),
       'top': (1, 'ppt_y', '0-#ppt_h/2'), 'bottom': (4, 'ppt_y', '1+#ppt_h/2')}


class Timeline:
    """Collects effects in play order, then writes the slide's <p:timing> the way PowerPoint does."""

    def __init__(self, slide):
        self.slide = slide
        self.effects = []

    def add(self, shape, fx, start='click', dur=500, delay=0, **kw):
        """fx: entr.appear|fade|fly|zoom|wipe, emph.pulse|spin|grow, exit.fade|fly, path
        start: click | with | after"""
        self.effects.append(dict(spid=shape.shape_id, fx=fx, start=start, dur=dur, delay=delay, **kw))
        return self

    # ---- one effect
    def _effect(self, e, node_type, nid):
        spid, d, fx = e['spid'], e['dur'], e['fx']
        tgt = f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        eid = nid()

        def vis(val, at=0):
            return (f'<p:set><p:cBhvr><p:cTn id="{nid()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="{at}"/>'
                    f'</p:stCondLst></p:cTn>{tgt}<p:attrNameLst><p:attrName>style.visibility</p:attrName>'
                    f'</p:attrNameLst></p:cBhvr><p:to><p:strVal val="{val}"/></p:to></p:set>')

        def anim(attr, v0, v1, additive=True, hold=True):
            def val(v):
                return f'<p:fltVal val="{v}"/>' if isinstance(v, (int, float)) else f'<p:strVal val="{v}"/>'
            return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr{" additive=\"base\"" if additive else ""}>'
                    f'<p:cTn id="{nid()}" dur="{d}"{" fill=\"hold\"" if hold else ""}/>{tgt}'
                    f'<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>'
                    f'<p:tavLst><p:tav tm="0"><p:val>{val(v0)}</p:val></p:tav>'
                    f'<p:tav tm="100000"><p:val>{val(v1)}</p:val></p:tav></p:tavLst></p:anim>')

        def effect(transition, flt, extra=''):
            return (f'<p:animEffect transition="{transition}" filter="{flt}"><p:cBhvr>'
                    f'<p:cTn id="{nid()}" dur="{d}"{extra}/>{tgt}</p:cBhvr></p:animEffect>')

        attrs = ''
        if fx == 'entr.appear':
            pid, cls, sub, body = 1, 'entr', 0, vis('visible')
        elif fx == 'entr.fade':
            pid, cls, sub, body = 10, 'entr', 0, vis('visible') + effect('in', 'fade')
        elif fx == 'entr.fly':
            sub, attr, start = FLY[e.get('dir', 'left')]
            pid, cls = 2, 'entr'
            other = 'ppt_y' if attr == 'ppt_x' else 'ppt_x'
            a_main, a_other = anim(attr, start, '#' + attr), anim(other, '#' + other, '#' + other)
            body = vis('visible') + (a_main + a_other if attr == 'ppt_x' else a_other + a_main)
        elif fx == 'entr.zoom':
            pid, cls, sub = 53, 'entr', 16
            body = (vis('visible') + anim('ppt_w', 0, '#ppt_w', additive=False)
                    + anim('ppt_h', 0, '#ppt_h', additive=False) + effect('in', 'fade'))
        elif fx == 'entr.wipe':
            pid, cls, sub = 22, 'entr', FLY[e.get('dir', 'left')][0]
            body = vis('visible') + effect('in', f'wipe({e.get("dir", "left")})')
        elif fx == 'emph.pulse':
            pid, cls, sub = 26, 'emph', 0
            body = (effect('out', 'fade', ' tmFilter="0, 0; .2, .5; .8, .5; 1, 0"')
                    + f'<p:animScale><p:cBhvr><p:cTn id="{nid()}" dur="{d // 2}" autoRev="1" fill="hold"/>{tgt}'
                      f'</p:cBhvr><p:by x="105000" y="105000"/></p:animScale>')
        elif fx == 'emph.spin':
            pid, cls, sub = 8, 'emph', 0
            body = (f'<p:animRot by="21600000"><p:cBhvr><p:cTn id="{nid()}" dur="{d}" fill="hold"/>{tgt}'
                    f'<p:attrNameLst><p:attrName>r</p:attrName></p:attrNameLst></p:cBhvr></p:animRot>')
        elif fx == 'emph.grow':
            pid, cls, sub = 6, 'emph', 0
            body = (f'<p:animScale><p:cBhvr><p:cTn id="{nid()}" dur="{d}" fill="hold"/>{tgt}</p:cBhvr>'
                    f'<p:by x="150000" y="150000"/></p:animScale>')
        elif fx == 'exit.fade':
            pid, cls, sub = 10, 'exit', 0
            body = effect('out', 'fade') + vis('hidden', at=d - 1)
        elif fx == 'exit.fly':
            sub, attr, start = FLY[e.get('dir', 'right')]
            pid, cls = 2, 'exit'
            other = 'ppt_y' if attr == 'ppt_x' else 'ppt_x'
            end = start.replace('#', '')
            a_main = anim(attr, attr, end, hold=False)
            a_other = anim(other, other, other, hold=False)
            body = (a_main + a_other if attr == 'ppt_x' else a_other + a_main) + vis('hidden', at=d - 1)
        elif fx == 'path':
            pid, cls, sub = e.get('preset', 0), 'path', 0
            attrs = ' accel="50000" decel="50000"'
            body = (f'<p:animMotion origin="layout" path="{e["path"]}" pathEditMode="relative" rAng="0">'
                    f'<p:cBhvr><p:cTn id="{nid()}" dur="{d}" fill="hold"/>{tgt}<p:attrNameLst>'
                    f'<p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr>'
                    f'</p:animMotion>')
        else:
            raise ValueError(fx)
        if e.get('repeat', 1) > 1:
            attrs += f' repeatCount="{e["repeat"] * 1000}"'
        return (f'<p:par><p:cTn id="{eid}" presetID="{pid}" presetClass="{cls}" presetSubtype="{sub}"{attrs} '
                f'fill="hold" nodeType="{node_type}"><p:stCondLst><p:cond delay="{e["delay"]}"/></p:stCondLst>'
                f'<p:childTnLst>{body}</p:childTnLst></p:cTn></p:par>')

    # ---- whole slide
    def build(self):
        if not self.effects:
            return
        clicks = []
        for i, e in enumerate(self.effects):
            if e['start'] == 'click' or i == 0:
                clicks.append({'auto': e['start'] != 'click', 'groups': [{'t': 0, 'effects': [e]}]})
            elif e['start'] == 'with':
                clicks[-1]['groups'][-1]['effects'].append(e)
            else:  # after previous
                g = clicks[-1]['groups'][-1]
                end = g['t'] + max(x['delay'] + x['dur'] * x.get('repeat', 1) for x in g['effects'])
                clicks[-1]['groups'].append({'t': end, 'effects': [e]})
        counter = [2]

        def nid():
            counter[0] += 1
            return counter[0]

        node = {'click': 'clickEffect', 'with': 'withEffect', 'after': 'afterEffect'}
        body = ''
        for c in clicks:
            cid = nid()
            cond = '<p:cond delay="indefinite"/>'
            if c['auto']:
                cond += '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
            inner = ''
            for g in c['groups']:
                gid = nid()
                effs = ''.join(self._effect(e, node[e['start']], nid) for e in g['effects'])
                inner += (f'<p:par><p:cTn id="{gid}" fill="hold"><p:stCondLst><p:cond delay="{g["t"]}"/>'
                          f'</p:stCondLst><p:childTnLst>{effs}</p:childTnLst></p:cTn></p:par>')
            body += (f'<p:par><p:cTn id="{cid}" fill="hold"><p:stCondLst>{cond}</p:stCondLst>'
                     f'<p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par>')
        xml = (f'<p:timing {NS}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot">'
               f'<p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq">'
               f'<p:childTnLst>{body}</p:childTnLst></p:cTn>'
               f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
               f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
               f'</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')
        self.slide._element.append(etree.fromstring(xml))


def finish(slide, transition, timeline=None):
    """Order matters in the slide XML: transition first, then timing."""
    set_transition(slide, transition)
    if timeline:
        timeline.build()


# --------------------------------------------------------------------------- slides
def s_title(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    set_background(slide, '01-beach-day')
    sign = picture(slide.shapes, asset('05-frames-and-signs/wooden-title-sign.png'), 2.37, 0.2, w=8.6,
                   name='שלט עץ', alt='שלט עץ תלוי')
    t = slide.shapes.title
    t.name = 'כותרת'
    t.left, t.top, t.width, t.height = Inches(3.0), Inches(0.92), Inches(7.33), Inches(1.9)
    fill_text(t.text_frame, [P('מצגת תרגול', size=44, bold=True, color='FFF6DD', after=0),
                             P('הנפשות ב-PowerPoint', size=30, bold=True, color='FFE3A8', after=0)],
              align='ctr', anchor=MSO_ANCHOR.MIDDLE)
    tree = slide.shapes._spTree
    tree.remove(t._element)
    tree.append(t._element)          # title text above the sign picture
    host = character(slide.shapes, HOST, '01-wave', 2.3, 7.3, 4.2, 'המנחה')
    bub = bubble(slide, 3.25, 3.05, 3.7, 'שלום אביטל! לחצי על העכבר כדי להתחיל', size=18)
    tom = character(slide.shapes, TOM, '02-celebrate', 9.0, 7.3, 3.9, 'טום')
    maya = character(slide.shapes, MAYA, '02-celebrate', 11.0, 7.3, 3.9, 'מאיה')
    tl = Timeline(slide)
    tl.add(host, 'entr.fly', 'after', dur=800, dir='left')
    tl.add(bub, 'entr.zoom', 'after', dur=500)
    tl.add(tom, 'entr.fly', 'after', dur=600, dir='bottom')
    tl.add(maya, 'entr.fly', 'with', dur=600, delay=250, dir='bottom')
    finish(slide, 'fade', tl)
    slide.notes_slide.notes_text_frame.text = (
        'שקופית פתיחה. כל ההנפשות כאן מוגדרות "לאחר הקודם", ולכן הן רצות לבד בלי לחיצות.')


def s_how(prs):
    slide = new_slide(prs, 'איך עובדים עם המצגת', '10-sand-light',
                      notes='שלושת השלבים חוזרים בכל נושא: צופים בהדגמה, בודקים איך היא בנויה, ובונים לבד.')
    character(slide.shapes, LEA, '08-presenting', 1.75, 6.95, 4.2, 'לאה')
    cards = [
        ('1', 'צופים', 'מריצים את המצגת עם F5 ולוחצים על העכבר כדי לראות כל הנפשה.'),
        ('2', 'חוקרים', 'יוצאים עם Esc, פותחים את לשונית הנפשות (Animations) ואת חלונית ההנפשה '
                        '(Animation Pane), ובודקים איך כל הנפשה מוגדרת.'),
        ('3', 'בונים', 'בשקופיות שכתוב עליהן "תורך!" בונים את אותה הנפשה לבד, ואז משווים להדגמה.'),
    ]
    tl = Timeline(slide)
    for i, (num, head, body) in enumerate(cards):
        x = 9.8 - i * 3.25
        grp = slide.shapes.add_group_shape()
        grp.name = f'כרטיס {num}'
        card = box(grp.shapes, x, 1.85, 3.0, 3.5, PARCH, radius=0.08, name='רקע הכרטיס')
        fill_text(card.text_frame, [P(head, size=26, bold=True, color=HEAD, after=8), P(body, size=17, after=0)],
                  margin=0.2)
        card.text_frame.margin_top = Inches(0.5)
        badge = box(grp.shapes, x + 2.45, 1.5, 0.8, 0.8, ORANGE, shape=MSO_SHAPE.OVAL, name='מספר')
        fill_text(badge.text_frame, [P(num, size=24, bold=True, after=0)], align='ctr', anchor=MSO_ANCHOR.MIDDLE,
                  margin=0.02)
        tl.add(grp, 'entr.fade', 'after', dur=500, delay=250)
    strip = box(slide.shapes, 3.3, 5.75, 9.5, 1.25, 'FFFFFF', radius=0.12, name='הגדרות')
    fill_text(strip.text_frame, [
        P([('הנפשה (Animation): ', True), ('תנועה של אובייקט בתוך השקופית.', False)], size=18, after=4),
        P([('מעבר (Transition): ', True), ('האפקט שבין שקופית לשקופית.', False)], size=18, after=0)],
        anchor=MSO_ANCHOR.MIDDLE, margin=0.25)
    finish(slide, 'push', tl)


ENTR = [  # (character, pose, name, label lines, effect, kwargs)
    (TOM, '00-standing', 'טום', ['1. הופעה', '(Appear)'], 'entr.appear', {}),
    (MAYA, '01-wave', 'מאיה', ['2. דהייה', '(Fade)'], 'entr.fade', {'dur': 800}),
    (DAN, '00-standing', 'דן', ['3. כניסה בתעופה', '(Fly In)'], 'entr.fly', {'dir': 'left', 'dur': 800}),
    (NOA, '02-celebrate', 'נועה', ['4. זום', '(Zoom)'], 'entr.zoom', {'dur': 700}),
]


def entrance_scene(slide, animate):
    tl = Timeline(slide)
    for i, (cid, pose, name, lines, fx, kw) in enumerate(ENTR):
        cx = 7.35 - i * 2.0
        ch = character(slide.shapes, cid, pose, cx, 6.4, 3.75, name)
        label(slide, cx, 6.5, lines if animate else [name], h=0.78 if animate else 0.55, name=f'תווית {name}')
        if animate:
            tl.add(ch, fx, 'click', **kw)
    return tl


def s_entrance_demo(prs):
    slide = new_slide(prs, '1. כניסה (Entrance)', '03-jungle', 'demo',
                      notes='ארבע לחיצות, ארבעה אפקטי כניסה: הופעה, דהייה, כניסה בתעופה משמאל וזום. '
                            'כל אחד מהם מוגדר "בעת לחיצה".')
    tl = entrance_scene(slide, True)
    panel(slide, 'איך עושים את זה', [
        '1. לוחצים על הדמות.',
        '2. בלשונית הנפשות (Animations) בוחרים אפקט עם כוכב ירוק.',
        '3. באפשרויות אפקט (Effect Options) בוחרים כיוון, למשל משמאל.',
        '4. בודקים בתצוגה מקדימה (Preview) או עם F5.',
    ], foot='לחצי 4 פעמים כדי לראות את כל הדמויות נכנסות.')
    finish(slide, 'fade', tl)


def s_entrance_turn(prs):
    slide = new_slide(prs, 'תרגול: כניסה', '03-jungle', 'turn',
                      notes='פתרון: זהה לשקופית הקודמת. טום – הופעה, מאיה – דהייה, דן – כניסה בתעופה משמאל, נועה – זום.')
    entrance_scene(slide, False)
    panel(slide, 'המשימה', [
        'תני לכל דמות אפקט כניסה:',
        [('טום: ', True), ('הופעה (Appear)', False)],
        [('מאיה: ', True), ('דהייה (Fade)', False)],
        [('דן: ', True), ('כניסה בתעופה (Fly In) משמאל', False)],
        [('נועה: ', True), ('זום (Zoom)', False)],
    ], foot='בדיקה: בחלונית ההנפשה יש 4 שורות, וליד כל דמות מופיע מספר.')
    finish(slide, 'push')


def timing_scene(slide, animate):
    tom = character(slide.shapes, TOM, '09-torch', 1.55, 7.2, 4.0, 'טום')
    bub = bubble(slide, 2.25, 1.55, 3.3, 'הגעתי למועצת השבט!')
    maya = character(slide.shapes, MAYA, '03-shocked', 5.55, 7.2, 3.8, 'מאיה')
    dan = character(slide.shapes, DAN, '06-thinking', 7.45, 7.2, 3.8, 'דן')
    tl = Timeline(slide)
    if animate:
        tl.add(tom, 'entr.fly', 'click', dur=1000, dir='left')
        tl.add(bub, 'entr.fade', 'after', dur=500, delay=500)
        tl.add(maya, 'entr.fade', 'click', dur=500)
        tl.add(dan, 'entr.fade', 'with', dur=500)
    return tl


def s_timing_demo(prs):
    slide = new_slide(prs, '2. תזמון (Timing)', '04-tribal-council', 'demo',
                      notes='לחיצה ראשונה: טום נכנס, וחצי שנייה אחריו הבועה מופיעה לבד. '
                            'לחיצה שנייה: מאיה ודן נכנסים יחד.')
    tl = timing_scene(slide, True)
    panel(slide, 'מה מוגדר כאן', [
        [('טום: ', True), ('התחלה בעת לחיצה (On Click), משך שנייה אחת.', False)],
        [('הבועה: ', True), ('התחלה לאחר הקודם (After Previous), השהיה חצי שנייה.', False)],
        [('מאיה: ', True), ('התחלה בעת לחיצה.', False)],
        [('דן: ', True), ('התחלה עם הקודם (With Previous), ולכן הוא נכנס יחד עם מאיה.', False)],
        [('איפה משנים: ', True), ('בלשונית הנפשות, בשדות התחלה (Start), משך (Duration) והשהיה (Delay).', False)],
    ], foot='מספיקות שתי לחיצות לכל השקופית.')
    finish(slide, 'fade', tl)


def s_timing_turn(prs):
    slide = new_slide(prs, 'תרגול: תזמון', '04-tribal-council', 'turn',
                      notes='פתרון: זהה לשקופית הקודמת. אם צריך יותר משתי לחיצות, אחת ההנפשות נשארה על "בעת לחיצה".')
    timing_scene(slide, False)
    panel(slide, 'המשימה', [
        [('טום: ', True), ('כניסה בתעופה משמאל, בעת לחיצה, משך שנייה אחת.', False)],
        [('הבועה: ', True), ('דהייה, לאחר הקודם, השהיה חצי שנייה.', False)],
        [('מאיה: ', True), ('דהייה, בעת לחיצה.', False)],
        [('דן: ', True), ('דהייה, עם הקודם.', False)],
    ], foot='בדיקה: בהצגה מספיקות שתי לחיצות בלבד.')
    finish(slide, 'push')


def s_emphasis_demo(prs):
    slide = new_slide(prs, '3. הדגשה (Emphasis)', '02-beach-sunset', 'demo',
                      notes='שלוש לחיצות: הפסל פועם שלוש פעמים, הגביע מסתובב, והשרשרת גדלה.')
    idol = prop(slide.shapes, 'hidden-idol-glowing', 7.0, 6.3, 3.3, 'פסל החסינות')
    trophy = prop(slide.shapes, 'trophy', 4.4, 6.3, 3.1, 'הגביע')
    neck = prop(slide.shapes, 'immunity-necklace', 1.8, 6.3, 3.1, 'שרשרת החסינות')
    label(slide, 7.0, 6.45, ['1. פעימה', '(Pulse)'])
    label(slide, 4.4, 6.45, ['2. סיבוב', '(Spin)'])
    label(slide, 1.8, 6.45, ['3. הגדלה/הקטנה', '(Grow/Shrink)'])
    tl = Timeline(slide)
    tl.add(idol, 'emph.pulse', 'click', dur=500, repeat=3)
    tl.add(trophy, 'emph.spin', 'click', dur=2000)
    tl.add(neck, 'emph.grow', 'click', dur=1500)
    panel(slide, 'איך עושים את זה', [
        'הדגשה מתאימה לאובייקט שכבר נמצא על השקופית, כשרוצים למשוך אליו תשומת לב.',
        '1. לוחצים על האובייקט.',
        '2. בלשונית הנפשות בוחרים אפקט עם כוכב צהוב.',
        '3. כדי שהאפקט יחזור כמה פעמים: לחיצה ימנית על השורה בחלונית ההנפשה, תזמון (Timing), חזרה (Repeat).',
    ], foot='לחצי 3 פעמים.')
    finish(slide, 'fade', tl)


def s_exit_demo(prs):
    slide = new_slide(prs, '4. יציאה (Exit) ו"הוסף הנפשה"', '04-tribal-council', 'demo',
                      notes='לאורי יש שתי הנפשות (כניסה ויציאה). הלפיד הדולק והלפיד הכבוי יושבים זה על זה: '
                            'אחד יוצא והשני נכנס באותו רגע.')
    ori = character(slide.shapes, ORI, '05-sad', 4.3, 7.2, 4.0, 'אורי')
    lit = prop(slide.shapes, 'torch-lit', 6.7, 7.2, 4.6, 'לפיד דולק')
    snuffed = prop(slide.shapes, 'torch-snuffed', 6.7, 7.2, 4.6, 'לפיד כבוי')
    tl = Timeline(slide)
    tl.add(ori, 'entr.fade', 'click', dur=600)
    tl.add(lit, 'exit.fade', 'click', dur=600)
    tl.add(snuffed, 'entr.fade', 'with', dur=600)
    tl.add(ori, 'exit.fly', 'click', dur=800, dir='right')
    panel(slide, 'מה קורה כאן', [
        [('לחיצה 1: ', True), ('אורי נכנס בדהייה.', False)],
        [('לחיצה 2: ', True), ('הלפיד הדולק יוצא בדהייה, והלפיד הכבוי נכנס עם הקודם.', False)],
        [('לחיצה 3: ', True), ('אורי יוצא בתעופה (Fly Out) ימינה.', False)],
        [('חשוב: ', True, HEAD), ('לאורי יש שתי הנפשות. את השנייה מוסיפים בכפתור הוסף הנפשה '
                                  '(Add Animation). בחירה נוספת מהגלריה מוחקת את הראשונה.', False)],
    ], foot='אפקטי יציאה מסומנים בכוכב אדום.')
    finish(slide, 'fade', tl)


def s_emph_exit_turn(prs):
    slide = new_slide(prs, 'תרגול: הדגשה ויציאה', '05-camp', 'turn',
                      notes='פתרון: 1. שירה – כניסה בדהייה, בעת לחיצה. 2. הפסל – פעימה, לאחר הקודם. '
                            '3. שירה – הוסף הנפשה, יציאה בדהייה, בעת לחיצה. 4. הלפיד – יציאה בתעופה, עם הקודם.')
    prop(slide.shapes, 'torch-lit', 3.9, 7.1, 4.2, 'הלפיד')
    character(slide.shapes, SHIRA, '00-standing', 5.6, 7.1, 3.9, 'שירה')
    prop(slide.shapes, 'hidden-idol', 7.6, 7.0, 2.5, 'פסל החסינות')
    panel(slide, 'המשימה', [
        [('שירה: ', True), ('כניסה בדהייה, בעת לחיצה.', False)],
        [('הפסל: ', True), ('הדגשת פעימה (Pulse), לאחר הקודם.', False)],
        [('שירה שוב: ', True), ('הוסיפי הנפשה שנייה, יציאה בדהייה, בעת לחיצה.', False)],
        [('הלפיד: ', True), ('יציאה בתעופה (Fly Out), עם הקודם.', False)],
    ], foot='בדיקה: בחלונית ההנפשה שירה מופיעה פעמיים.')
    finish(slide, 'push')


def s_path_demo(prs):
    slide = new_slide(prs, '5. נתיב תנועה (Motion Path)', '01-beach-day', 'demo',
                      notes='לחיצה 1: הסרטן הולך ימינה בקו ישר. לחיצה 2: התוכי עף בקשת.')
    crab = prop(slide.shapes, 'crab', 1.6, 7.15, 1.25, 'הסרטן')
    parrot = prop(slide.shapes, 'parrot', 1.5, 3.9, 1.9, 'התוכי')
    tl = Timeline(slide)
    tl.add(crab, 'path', 'click', dur=3000, path='M 0 0 L 0.4 0 E', preset=63)
    tl.add(parrot, 'path', 'click', dur=3000, path='M 0 0 C 0.13 -0.1 0.28 -0.1 0.42 0.1 E')
    panel(slide, 'איך עושים את זה', [
        'בנתיב תנועה האובייקט זז ממקום למקום לאורך קו.',
        '1. לוחצים על האובייקט.',
        '2. בלשונית הנפשות גוללים בגלריה עד נתיבי תנועה (Motion Paths) ובוחרים קווים (Lines).',
        '3. גוררים את הנקודה האדומה אל סוף המסלול. ירוק מסמן התחלה, אדום מסמן סוף.',
        '4. למסלול מעוקל בוחרים קשתות (Arcs) או נתיב מותאם אישית (Custom Path).',
    ], foot='לחצי פעמיים: קודם הסרטן, אחריו התוכי.')
    finish(slide, 'fade', tl)


def s_path_turn(prs):
    slide = new_slide(prs, 'תרגול: נתיב תנועה', '01-beach-day', 'turn',
                      notes='פתרון: נועה – נתיב תנועה, קווים, ימינה; גוררים את הנקודה האדומה עד התיבה; משך 2 שניות. '
                            'התיבה – הדגשת פעימה, לאחר הקודם.')
    character(slide.shapes, NOA, '00-standing', 1.9, 7.2, 3.8, 'נועה')
    prop(slide.shapes, 'treasure-chest', 7.1, 7.2, 1.9, 'תיבת האוצר')
    panel(slide, 'המשימה', [
        [('נועה: ', True), ('נתיב תנועה בקו ישר ימינה, עד תיבת האוצר. משך 2 שניות, בעת לחיצה.', False)],
        [('התיבה: ', True), ('הדגשת פעימה (Pulse), לאחר הקודם.', False)],
        [('אתגר: ', True), ('הוסיפי את הסרטן מהערכה ותני לו נתיב בקשת.', False)],
    ], foot='בדיקה: בלחיצה אחת נועה הולכת, וכשהיא מגיעה התיבה פועמת.')
    finish(slide, 'push')


def morph_objects(slide, big):
    """Same three pictures on both slides; '!!' names tell Morph to pair them."""
    if big:
        m = character(slide.shapes, MAYA, '01-wave', 3.6, 7.2, 4.4, '!!maya', alt='מאיה')
        c = prop(slide.shapes, 'treasure-chest', 6.5, 7.15, 2.3, '!!chest', alt='תיבת אוצר')
        p = prop(slide.shapes, 'parrot', 1.3, 3.6, 2.0, '!!parrot', alt='תוכי')
    else:
        m = character(slide.shapes, MAYA, '01-wave', 1.5, 7.2, 2.6, '!!maya', alt='מאיה')
        c = prop(slide.shapes, 'treasure-chest', 7.4, 7.15, 1.2, '!!chest', alt='תיבת אוצר')
        p = prop(slide.shapes, 'parrot', 7.3, 2.9, 1.2, '!!parrot', alt='תוכי')
    return m, c, p


def s_transitions(prs):
    slide = new_slide(prs, '6. מעברים (Transitions)', '06-challenge-arena', 'demo',
                      notes='השקופית הזאת נכנסת במעבר דחיפה. השקופית הבאה נכנסת במעבר שינוי צורה (Morph).')
    morph_objects(slide, False)
    panel(slide, 'איך עושים את זה', [
        'מעבר הוא האפקט שבין שקופית לשקופית.',
        '1. בלשונית מעברים (Transitions) בוחרים מעבר.',
        '2. באפשרויות אפקט בוחרים כיוון.',
        '3. בשדה משך (Duration) קובעים את המהירות.',
        '4. הכפתור החל על הכול (Apply To All) נותן את אותו מעבר לכל השקופיות.',
        'השקופית הזאת נכנסה במעבר דחיפה (Push).',
    ], foot='לחצי כדי לראות את המעבר הבא.')
    finish(slide, 'push')


def s_morph(prs):
    slide = new_slide(prs, 'בונוס: שינוי צורה (Morph)', '06-challenge-arena', 'demo',
                      notes='מאיה, התיבה והתוכי נמצאים גם בשקופית הקודמת, במקום ובגודל אחרים. '
                            'המעבר "שינוי צורה" יוצר את התנועה ביניהם. קיים ב-PowerPoint 2019 ומעלה.')
    morph_objects(slide, True)
    panel(slide, 'איך עושים את זה', [
        'מאיה, התיבה והתוכי זזו וגדלו בלי שום הנפשה. את התנועה יצר המעבר.',
        '1. משכפלים שקופית (Ctrl+D).',
        '2. בשקופית החדשה מזיזים, מגדילים או מסובבים את האובייקטים.',
        '3. בלשונית מעברים בוחרים שינוי צורה (Morph).',
        'המעבר קיים ב-PowerPoint 2019 ומעלה. בגרסה ישנה יותר תופיע דהייה רגילה.',
    ])
    finish(slide, 'morph')


def s_summary(prs):
    slide = new_slide(prs, 'דף סיכום', '09-wood-planks',
                      notes='שקופית לסיכום ולחזרה לפני המבחן.')
    cols = [
        ('ארבעת סוגי ההנפשה', [
            ('2EAF5A', 'star', 'כניסה (Entrance)', 'האובייקט מופיע על השקופית'),
            ('F2C230', 'star', 'הדגשה (Emphasis)', 'מושך תשומת לב לאובייקט שכבר מוצג'),
            ('E5484D', 'star', 'יציאה (Exit)', 'האובייקט נעלם מהשקופית'),
            ('5B8DEF', 'line', 'נתיב תנועה (Motion Path)', 'האובייקט זז ממקום למקום'),
        ]),
        ('תזמון', [
            (ORANGE, '1', 'בעת לחיצה (On Click)', 'ההנפשה מחכה ללחיצת עכבר'),
            (ORANGE, '2', 'עם הקודם (With Previous)', 'מתחילה יחד עם ההנפשה שלפניה'),
            (ORANGE, '3', 'לאחר הקודם (After Previous)', 'מתחילה כשההנפשה שלפניה נגמרת'),
            (ORANGE, '4', 'משך והשהיה', 'כמה זמן האפקט נמשך, וכמה מחכים לפניו'),
        ]),
        ('לזכור במבחן', [
            (GREEN, '✓', 'הוסף הנפשה (Add Animation)', 'רק כך נותנים אפקט שני לאותו אובייקט'),
            (GREEN, '✓', 'חלונית הנפשה', 'גוררים שורות כדי לשנות את הסדר'),
            (GREEN, '✓', 'קיבוץ עם Ctrl+G', 'כך טקסט ובועה נכנסים יחד'),
            (GREEN, '✓', 'בדיקה עם F5', 'מריצים מההתחלה לפני שמגישים'),
        ]),
    ]
    w, gap = 3.95, 0.24
    for ci, (head, rows) in enumerate(cols):
        x = SW - 0.5 - w - ci * (w + gap)
        card = box(slide.shapes, x, 1.55, w, 5.5, PARCH, radius=0.06, name=f'כרטיס: {head}')
        fill_text(card.text_frame, [P(head, size=22, bold=True, color=HEAD, after=0)], align='ctr', margin=0.15)
        card.text_frame.margin_top = Inches(0.18)
        for ri, (col, icon, term, desc) in enumerate(rows):
            y = 2.45 + ri * 1.12
            ix = x + w - 0.95
            if icon == 'star':
                box(slide.shapes, ix, y, 0.7, 0.7, col, shape=MSO_SHAPE.STAR_5_POINT, line_w=1.5, name='כוכב')
            elif icon == 'line':
                ln = box(slide.shapes, ix, y + 0.24, 0.7, 0.22, col, shape=MSO_SHAPE.RIGHT_ARROW, line_w=1.5, name='קו')
                ln.adjustments[0] = 0.4
            else:
                b = box(slide.shapes, ix + 0.05, y + 0.05, 0.6, 0.6, col, shape=MSO_SHAPE.OVAL, line_w=1.5, name='סימן')
                fill_text(b.text_frame, [P(icon, size=18, bold=True, after=0)], align='ctr',
                          anchor=MSO_ANCHOR.MIDDLE, margin=0.01)
            textbox(slide.shapes, x + 0.15, y - 0.08, w - 1.2, 0.95,
                    [P(term, size=16, bold=True, after=1), P(desc, size=14, after=0)], name=term)
    finish(slide, 'split')


EXAM = [
    [('1. טום ', True), ('נכנס בתעופה משמאל, בעת לחיצה.', False)],
    [('2. הבועה ', True), ('נכנסת בדהייה, לאחר הקודם, השהיה חצי שנייה.', False)],
    [('3. כד ההצבעות ', True), ('מקבל הדגשת פעימה, בעת לחיצה.', False)],
    [('4. מאיה ', True), ('נכנסת בזום, בעת לחיצה.', False)],
    [('5. הפסל ', True), ('נכנס בדהייה, עם הקודם.', False)],
    [('6. טום ', True), ('יוצא בדהייה, בעת לחיצה.', False)],
    [('7. השקופית ', True), ('נכנסת במעבר דחיפה (Push).', False)],
]


def exam_scene(slide, animate):
    tom = character(slide.shapes, TOM, '08-presenting', 1.6, 7.2, 4.0, 'טום')
    bub = bubble(slide, 2.3, 1.55, 3.3, 'אני מצביע נגד...')
    urn = prop(slide.shapes, 'voting-urn', 4.2, 7.1, 2.2, 'כד ההצבעות')
    maya = character(slide.shapes, MAYA, '03-shocked', 6.0, 7.2, 3.8, 'מאיה')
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
    slide = new_slide(prs, 'מבחן לדוגמה', '04-tribal-council', 'turn',
                      notes='הפתרון המלא נמצא בשקופית הבאה. כדאי לנסות קודם בלי להציץ.')
    exam_scene(slide, False)
    panel(slide, 'בני את הסצנה', EXAM, foot='הפתרון בשקופית הבאה.')
    finish(slide, 'fade')


def s_exam_solution(prs):
    slide = new_slide(prs, 'הפתרון למבחן לדוגמה', '04-tribal-council', 'demo',
                      notes='ארבע לחיצות. בחלונית ההנפשה צריכות להופיע שש שורות בסדר הזה: טום, בועת דיבור, '
                            'כד ההצבעות, מאיה, פסל החסינות, טום.')
    tl = exam_scene(slide, True)
    panel(slide, 'כך זה נראה בחלונית ההנפשה', [
        [('טום: ', True), ('כניסה בתעופה, בעת לחיצה', False)],
        [('בועת דיבור: ', True), ('דהייה, לאחר הקודם, השהיה 0.5', False)],
        [('כד ההצבעות: ', True), ('פעימה, בעת לחיצה', False)],
        [('מאיה: ', True), ('זום, בעת לחיצה', False)],
        [('פסל החסינות: ', True), ('דהייה, עם הקודם', False)],
        [('טום: ', True), ('יציאה בדהייה, בעת לחיצה (נוסף עם הוסף הנפשה)', False)],
    ], foot='ארבע לחיצות, שש שורות, מעבר דחיפה.')
    finish(slide, 'push', tl)


def s_end(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    set_background(slide, '02-beach-sunset')
    picture(slide.shapes, asset('05-frames-and-signs/wooden-title-sign.png'), 2.37, 0.2, w=8.6, name='שלט עץ',
            alt='שלט עץ תלוי')
    t = slide.shapes.title
    t.name = 'כותרת'
    t.left, t.top, t.width, t.height = Inches(3.0), Inches(0.92), Inches(7.33), Inches(1.9)
    fill_text(t.text_frame, [P('בהצלחה במבחן, אביטל!', size=40, bold=True, color='FFF6DD', after=0)],
              align='ctr', anchor=MSO_ANCHOR.MIDDLE)
    tree = slide.shapes._spTree
    tree.remove(t._element)
    tree.append(t._element)
    cast = [(NOA, 1.9), (TOM, 4.1), (MAYA, 9.2), (DAN, 11.4)]
    tl = Timeline(slide)
    shapes = [character(slide.shapes, cid, '02-celebrate', cx, 7.3, 3.9, name)
              for (cid, cx), name in zip(cast, ['נועה', 'טום', 'מאיה', 'דן'])]
    trophy = prop(slide.shapes, 'trophy', 6.67, 7.1, 3.3, 'הגביע')
    tl.add(trophy, 'entr.zoom', 'after', dur=700)
    for i, shp in enumerate(shapes):
        tl.add(shp, 'entr.fly', 'after' if i == 0 else 'with', dur=600, delay=i * 200, dir='bottom')
    tl.add(trophy, 'emph.pulse', 'after', dur=500, repeat=3)
    finish(slide, 'fade', tl)
    slide.notes_slide.notes_text_frame.text = 'שקופית סיום. לגביע יש שתי הנפשות: כניסה בזום ואחריה הדגשת פעימה.'


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SW), Inches(SH)
    prs.core_properties.title = 'מצגת תרגול: הנפשות ב-PowerPoint'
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
