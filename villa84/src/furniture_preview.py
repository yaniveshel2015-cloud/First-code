"""Render the furniture DXF sheets to PNG and to one A3 PDF, to check them and to give a printable copy.
Usage: python furniture_preview.py file.dxf _sheets.json OUT_DIR [dpi] [only-sheet-name]
Hebrew strings are put in visual order for the renderer only; the DXF itself keeps logical order, as AutoCAD expects.
"""
import json
import os
import re
import sys

import ezdxf
from ezdxf import bbox
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from bidi.algorithm import get_display
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
from matplotlib.backends.backend_pdf import PdfPages

src, sheets, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
dpi = int(sys.argv[4]) if len(sys.argv) > 4 else 150
only = sys.argv[5] if len(sys.argv) > 5 else None
doc = ezdxf.readfile(src)
for st, font in (("HEB", "LiberationSans-Regular.ttf"), ("HEB-BOLD", "LiberationSans-Bold.ttf")):
    doc.styles.get(st).dxf.font = font
heb = re.compile("[\u0590-\u05ff]")
for e in doc.modelspace().query("TEXT"):
    if heb.search(e.dxf.text):
        e.dxf.text = get_display(e.dxf.text)
msp = doc.modelspace()
PW, PH = 42.0, 29.7
where = {}                                          # entity handle: a point of it, to draw each page from its own sheet only
for e in msp:
    box = bbox.extents([e], fast=True)
    if box.has_data:
        where[e.dxf.handle] = (box.center.x, box.center.y)
cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR, min_lineweight=0.09 * 72 / 25.4 * 300 / 72, lineweight_scaling=1.0)
pdf = None if only else PdfPages(os.path.join(out, os.path.splitext(os.path.basename(src))[0] + ".pdf"))
for name, x0, y0, s in sheets:
    if only and only not in name:
        continue
    fig = plt.figure(figsize=(PW / 2.54, PH / 2.54))
    ax = fig.add_axes([0, 0, 1, 1])
    def on_sheet(e, x0=x0, y0=y0, s=s):
        c = where.get(e.dxf.handle)
        return c is not None and x0 - 1 <= c[0] <= x0 + PW * s + 1 and y0 - 1 <= c[1] <= y0 + PH * s + 1

    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(msp, finalize=False, filter_func=on_sheet)
    ax.set_xlim(x0, x0 + PW * s)
    ax.set_ylim(y0, y0 + PH * s)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.savefig(os.path.join(out, name + ".png"), dpi=dpi)
    if pdf:
        pdf.savefig(fig)
    plt.close(fig)
    print("rendered", name)
if pdf:
    pdf.close()
