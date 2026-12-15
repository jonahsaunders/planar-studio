"""Draw PA300 C3 JLCPCB review notes. Python 3 and ReportLab. All coordinates in mm."""
import csv
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas

from dfm import EDGES, ROOT, REVIEW

W, H = landscape(A3)
doc = canvas.Canvas(str(REVIEW / "PA300-C3-JLCPCB.pdf"), pagesize=(W, H), invariant=1)
doc.setTitle("PA300 C3 DFM3B | Selective plating and drill review | HOLD")
doc.setAuthor("Planar Studio")
ink, grey, teal, red = "#142D43", "#4D6474", "#00786D", "#A43021"
blue, pale = "#1B5793", "#EEF4F7"


def label(x, y, text, size=11, color=ink, bold=False, center=False):
    doc.setFillColor(HexColor(color))
    doc.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    (doc.drawCentredString if center else doc.drawString)(x, y, text)


def line(x, y, a, b, width=1, color=ink):
    doc.setStrokeColor(HexColor(color))
    doc.setLineWidth(width)
    doc.line(x, y, a, b)


def rect(x, y, w, h, color):
    doc.setFillColor(HexColor(color))
    doc.rect(x, y, w, h, stroke=0, fill=1)


def ring(x, y, r, color):
    doc.setStrokeColor(HexColor(color))
    doc.setLineWidth(1)
    doc.setFillColor(HexColor("#FFFFFF"))
    doc.circle(x, y, r, stroke=1, fill=1)


def chamfer_box(x, y, w, h, d, fill):
    points = [(x+d,y), (x+w-d,y), (x+w,y+d), (x+w,y+h-d),
              (x+w-d,y+h), (x+d,y+h), (x,y+h-d), (x,y+d)]
    shape = doc.beginPath()
    shape.moveTo(*points[0])
    for p in points[1:]:
        shape.lineTo(*p)
    shape.close()
    doc.setFillColor(HexColor(fill))
    doc.setStrokeColor(HexColor(ink))
    doc.setLineWidth(1.2)
    doc.drawPath(shape, stroke=1, fill=1)


def block(x, y, lines):
    for i, text in enumerate(lines):
        label(x, y-16*i, text, 11, grey)


with (ROOT/"checks/pads.csv").open(newline="") as f:
    pads = list(csv.DictReader(f))
u4 = sorted((float(r["x"]), float(r["y"])) for r in pads
            if r["ref"] == "U4" and r["pin"] == "61" and r["drill"] == "0.25")
if u4 != [(x, y) for x in (22.7, 24, 25.3) for y in (114.7, 116, 117.3)]:
    raise ValueError("Recheck exposed pad detail")

label(44, 798, "PLANAR STUDIO    /    PA300 C3 DFM3B     •     JLCPCB FABRICATION REVIEW", 11, teal, True)
label(44, 753, "Selective edge plating and filled holes", 31, ink, True)
rect(865, 748, 280, 59, "#FBEDE9")
label(883, 782, "ENGINEERING HOLD", 15, red, True)
label(883, 762, "Do not fabricate, assemble or energize.", 12, red)
line(44, 731, 1145, 731, 1, ink)
label(44, 705, "01    Top view", 15, ink, True)
label(180, 705, "Millimetres from the lower-left profile datum. Positive X right, positive Y up. Do not scale.", 11, grey)
line(940, 710, 970, 710, 5, teal)
label(979, 705, "Plate only these six spans", 11, teal, True)
ox, oy, scale = 111, 343, 2
xpos = lambda x: ox + scale*x
ypos = lambda y: oy + scale*y
chamfer_box(ox, oy, 968, 320, 12, pale)
for y, h in [(26.5,12.5), (71.5,17), (121,12.5)]:
    chamfer_box(xpos(203.5), ypos(y), 82, h*2, 2.4, "#FFFFFF")
for y in (0, 160):
    for left, right in EDGES:
        line(xpos(left), ypos(y), xpos(right), ypos(y), 6, teal)
        label(xpos((left+right)/2), ypos(y)+(12 if y else -21),
              "X %d to %d" % (left,right), 11, teal, True, True)
for r in pads:
    if r["ref"].startswith("H"):
        ring(xpos(float(r["x"])), ypos(float(r["y"])), 3.4, grey)
label(232, 606, "H1-H8    /    8 x Ø3.40 plated    /    Ø6.40 land", 11, grey, True)
label(232, 590, "X 9, 155, 294, 475   at   Y 8 and 152", 11, grey)
label(232, 625, "CASE_N    /    Y 160", 11, teal, True)
label(232, 375, "CASE_S    /    Y 0", 11, teal, True)
line(80, oy, 80, oy+320, 0.7, grey)
for y in (oy,oy+320):
    line(73, y, 106, y, 0.7, grey)
doc.saveState()
doc.translate(68, 503)
doc.rotate(90)
label(0, 0, "160 mm", 11, grey, True, True)
doc.restoreState()
line(ox, 304, ox+968, 304, .7, grey)
for x in (ox, ox+968):
    line(x, 299, x, 335, .7, grey)
rect(552, 294, 86, 19, "#FFFFFF")
label(595, 300, "484 mm", 11, grey, True, True)
ring(xpos(24), ypos(116), 8, blue)
line(xpos(24)+8, ypos(116), 201, 575, 1, blue)
label(208, 571, "U4 pad 61    /    See detail 02", 12, blue, True)
label(138, 505, "J3", 11, grey, True)
line(113, 575, 131, 508, .8, grey)
label(367, 511, "USB end unplated", 12, ink, True, True)
label(367, 491, "Leave all four corner cuts bare.", 11, grey, center=True)
label(750, 511, "Three unplated T1 openings", 12, ink, True)
label(750, 491, "Preserve both intentional printed winding links.", 11, grey)
line(601, 503, 736, 503, .8, grey)
label(750, 434, "No side plating on the short ends or in the support gaps.", 11, grey)
label(750, 415, "Keep the upper and lower chassis rails electrically separate.", 11, grey)
line(44, 276, 1145, 276, 1, ink)
label(44, 250, "02    U4 exposed pad", 15, ink, True)
rect(60, 90, 132, 132, "#E0EDF9")
for x,y in u4:
    ring(126+(x-24)*132/3.4, 156+(y-116)*132/3.4, .125*132/3.4, blue)
label(126, 70, "3.40 × 3.40 pad", 10, grey, center=True)
label(217, 218, "9 × Ø0.25    /    1.30 pitch", 13, blue, True)
block(217, 193, ["X   22.70, 24.00, 25.30",
                 "Y   114.70, 116.00, 117.30",
                 "All nine X and Y combinations.",
                 "Epoxy fill, planarize and copper cap.",
                 "Classified as component drills.",
                 "Confirm the selection by position.",
                 "Exclude the other 66 Ø0.25 vias."])
label(480, 250, "03    Cross-section targets", 15, ink, True)
block(480, 220, ["Four-layer FR-4, nominal 2.00 mm, ENIG.",
                 "70 µm finished copper on all four layers.",
                 "Dielectrics from top to bottom in mm",
                 "0.24 prepreg / 1.24 core / 0.24 prepreg.",
                 "Black solder mask with white top legend.",
                 "Confirm actual dielectric and copper values",
                 "before accepting the winding construction.",
                 "Verify 0.16 trace and space on 2 oz",
                 "and U4 lands of 0.20 on 0.40 pitch."])
label(837, 250, "04    Fabricator checks", 15, ink, True)
block(837, 220, ["CNC route the profile. No V-score.",
                 "Support gaps on both long edges",
                 "X 105 to 121 and X 355 to 371.",
                 "Review panel support, corner radii and bow.",
                 "340 plated hits include four J3 slots.",
                 "Two 0.65 × 1.30 and two 0.70 × 1.40.",
                 "Confirm the finished slots and USB overhang.",
                 "Check both chassis rails separately and",
                 "verify T1 pairs 1-2 and 3-4 separately."])
line(44, 49, 1145, 49, .8, grey)
label(44, 26, "PA300    /    C3 DFM3B    /    FAB-01      •      Review dimensions only. See the KiCad profile and manufacturing notes.", 10, ink, True)
label(1074, 26, "1   /   1", 10, grey, True)
doc.save()
