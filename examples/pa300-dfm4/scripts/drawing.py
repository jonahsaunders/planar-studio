"""Dimensioned engineering drawing for the DFM4 review. PyMuPDF 1.24+."""
import csv
from pathlib import Path
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"evidence"
doc = pdf.open()
page = doc.new_page(width=1191,height=842)
doc.set_metadata({"title":"PA300 C3 DFM4 | Engineering review only", "author":"Planar Studio"})


def rgb(hexcode):
    return tuple(bytes.fromhex(hexcode)[j]/255 for j in range(3))


navy,grey,teal,red,white,pale,blue = map(rgb, ("102B43","435E70","007966","A1392A",
                                               "FFFFFF","EEF4F7","175E9A"))


def word(x,y,s,n=11,color=navy,bold=False,centre=False):
    font = "hebo" if bold else "helv"
    if centre:
        x-=pdf.get_text_length(s,fontname=font,fontsize=n)/2
    page.insert_text((x,y),s,fontsize=n,fontname=font,color=color)


def line(a,b,c,d,color=grey,w=.8):
    page.draw_line((a,b),(c,d),width=w,color=color)


def ring(x,y,r,color=grey):
    page.draw_circle((x,y),r,color=color,fill=white,width=1)


def box(x,y,w,h,d,fill):
    corners = [(x+d,y),(x+w-d,y),(x+w,y+d),(x+w,y+h-d),(x+w-d,y+h),
               (x+d,y+h),(x,y+h-d),(x,y+d),(x+d,y)]
    page.draw_polyline(corners,fill=fill,color=navy,width=1.2)


def load(name):
    with (OUT/name).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))


def block(x,y,lines):
    for i,s in enumerate(lines):
        word(x,y+16*i,s,11,grey)


def xy(r):
    return float(r["Origin X mm"]),float(r["Origin Y mm"])


parts = {r["Reference"]:r for r in load("population.csv")}
caps = [(float(r["X mm"]),float(r["Y mm"])) for r in load("u4-fill-review.csv")]
if len(parts)!=137 or len(caps)!=9 or any(r["Status"]!="HOLD" for r in parts.values()):
    raise ValueError("Wrong revision")

word(45,41,"PLANAR STUDIO     /     PA300   C3 DFM4     /     MANUFACTURING REVIEW",11,teal,True)
word(45,81,"Edge plating and selective via fill",31,navy,True)
page.draw_rect((840,27,1146,88),fill=rgb("FCEEEB"),color=None)
word(860,51,"ENGINEERING HOLD",14,red,True)
word(860,72,"Do not fabricate, assemble, program or energize.",11,red)
line(45,105,1146,105,navy)
word(45,133,"01    Top view",14,navy,True)
word(183,133,"All dimensions in mm from the lower-left datum. X increases right, Y increases up. Do not scale.",11,grey)
line(920,129,948,129,teal,5)
word(961,133,"Six plated sections",11,teal,True)

def pt(x,y):
    return 111+x*2,494-y*2

box(111,174,968,320,12,pale)
for lo,hi in ((26.5,39),(71.5,88.5),(121,133.5)):
    box(*pt(203.5,hi),82,(hi-lo)*2,2.4,white)
for r in parts.values():
    if r["Process"]=="Chassis":
        ring(*pt(*xy(r)),3.4)
for y in (0,160):
    for start,end in ((10,105),(121,355),(371,474)):
        line(*pt(start,y),*pt(end,y),teal,5.6)
        x,v=pt((start+end)/2,y)
        word(x,v+(-11 if y else 20),f"X {start} to {end}",11,teal,True,True)
for y in (174,494):
    line(72,y,106,y)
line(80,174,80,494)
page.draw_rect((55,316,104,349),fill=white,color=None)
word(80,337,"160",12,navy,True,True)
line(111,539,1079,539)
for x in (111,1079):
    line(x,507,x,545)
page.draw_rect((562,524,628,550),fill=white,color=None)
word(595,543,"484",12,navy,True,True)
word(211,208,"CASE_N    /    Y 160",11,teal,True)
word(211,465,"CASE_S    /    Y 0",11,teal,True)
for ref,tx,ty,title in [("U8",318,235,"U8    /    Local enable"),("U4",211,272,"U4    /    See detail 02"),
                         ("J3",153,325,"J3    /    Surface mount")]:
    x,y=pt(*xy(parts[ref]))
    ring(x,y,6,blue)
    line(x+5,y+3,tx-7,ty-4,blue,1)
    word(tx,ty,title,11,blue,True)
word(210,372,"Mounts H1-H8",12,navy,True)
block(210,392,["8 × Ø3.40 plated bores, Ø6.40 lands","X 9, 155, 294 and 475 at Y 8 and 152"])
line(608,334,714,334)
word(728,332,"Three unplated T1 openings",13,navy,True)
block(728,352,["X 203.5 to 244.5 on all three cuts","Y 26.5-39, 71.5-88.5 and 121-133.5"])
word(728,226,"Keep the two chassis rails separate",13,navy,True)
block(728,246,["Leave both short edges and all corner cuts bare.",
               "Leave X 105-121 and X 355-371 bare on both long edges."])
word(728,421,"Verify T1 continuity within each winding",13,navy,True)
block(728,441,["Check pins 1-2 and 3-4 separately. Verify isolation."])
line(45,566,1146,566,navy)
word(45,595,"02    U4 exposed pad",15,navy,True)
page.draw_rect((54,621,186,753),fill=rgb("DBECF7"),color=None)
for x,y in caps:
    ring(120+(x-24)*132/3.4,687-(y-116)*132/3.4,.125*132/3.4,blue)
word(120,774,"3.40 × 3.40",11,blue,True,True)
word(210,628,"9 × Ø0.25    /    1.30 pitch",12,blue,True)
block(210,650,["X 22.70, 24.00, 25.30","Y 114.70, 116.00, 117.30","All nine combinations are component",
               "drills within U4 pad 61. Review epoxy","fill, planarization and copper capping.",
               "Exclude 66 ordinary Ø0.25 vias.","Confirm by position in the drill file."])
word(461,595,"03    Stack targets",15,navy,True)
block(461,627,["FR-4, four layers, nominal 2.00 mm, ENIG.","Target 70 µm finished copper per layer.",
               "Dielectrics from top to bottom in mm","0.24 prepreg / 1.24 core / 0.24 prepreg.",
               "Black mask with white top legend.","Confirm etch and mask registration for",
               "0.16 tracks and spaces and 0.20 U4 lands","at 0.40 pitch. Confirm actual dielectric",
               "and copper values before winding review."])
word(817,595,"04    Drill and assembly review",15,navy,True)
block(817,627,["342 plated round hits, including 265 vias.","No plated slots. Route the profile and all",
               "three openings. Review tooling and bow.","Confirm 313 top paste openings and no",
               "paste at J7 or R31-R34. Review J3 shell",
               "attachment, cable clearance and overhang.","Confirm U4 paste coverage and X-ray limits.",
               "Reject earlier artwork, drill and pick files.",
               "No high-voltage protection release."])
line(45,797,1146,797)
word(45,820,"PA300     /     C3 DFM4     /     FAB-01         Engineering review only. Verify the routed KiCad profile and layer construction.",10,navy,True)
word(1095,820,"1   /   1",10,grey,True)
doc.save(OUT/"PA300-DFM4-FAB.pdf",garbage=4,deflate=True)
