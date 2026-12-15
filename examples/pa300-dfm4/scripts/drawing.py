"""Dimensioned engineering drawing for the DFM4C review. PyMuPDF 1.24+."""
import csv
from pathlib import Path
import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"evidence"
doc = pdf.open()
page = doc.new_page(width=1191,height=842)
doc.set_metadata({"title":"PA300 C3 DFM4C | Engineering review only", "author":"Planar Studio"})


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
if len(parts)!=140 or len(caps)!=9 or any(r["Status"]!="HOLD" for r in parts.values()):
    raise ValueError("Wrong revision")

word(45,41,"PLANAR STUDIO     /     PA300   C3 DFM4C     /     MANUFACTURING REVIEW",11,teal,True)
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
                         ("J3",153,325,"J3    /    USB-C     See sheet 2")]:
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
               "Exclude 65 ordinary Ø0.25 vias.","Confirm by position in the drill file."])
word(461,595,"03    Stack targets",15,navy,True)
block(461,627,["FR-4, four layers, nominal 2.00 mm, ENIG.","Target 70 µm finished copper per layer.",
               "Dielectrics from top to bottom in mm","0.24 prepreg / 1.24 core / 0.24 prepreg.",
               "Black mask with white top legend.","Confirm etch and mask registration for",
               "0.16 tracks and spaces and 0.20 U4 lands","at 0.40 pitch. Confirm actual dielectric",
               "and copper values before winding review."])
word(817,595,"04    Drill and assembly review",15,navy,True)
block(817,627,["346 plated round hits, including 269 vias.","Two nonplated J3 holes. Route all three",
               "T1 openings. Review tooling and bow.","Confirm 328 top paste openings and no",
               "paste at J7 or R31-R34. Review J3 shell",
               "attachment, cable clearance and overhang.","Confirm U4 paste coverage and X-ray limits.",
               "Reject earlier artwork, drill and pick files.",
               "No high-voltage protection release."])
line(45,797,1146,797)
word(45,820,"PA300     /     C3 DFM4C     /     FAB-01         Engineering review only. Verify the routed KiCad profile and layer construction.",10,navy,True)
word(1095,820,"1   /   2",10,grey,True)
page = doc.new_page(width=1191,height=842)
word(45,41,"PLANAR STUDIO     /     PA300   C3 DFM4C     /     ASSEMBLY REVIEW",11,teal,True)
word(45,81,"USB-C land pattern and inspection",31,navy,True)
page.draw_rect((840,27,1146,88),fill=rgb("FCEEEB"),color=None)
word(860,51,"ENGINEERING HOLD",14,red,True)
word(860,72,"For dimensional review only. Do not build.",11,red)
line(45,105,1146,105,navy)
word(45,138,"05    J3   /   GCT USB4110-GF-A",15,navy,True)
word(45,161,"Top view at the unplated left edge. Dimensions in mm from the sheet 1 datum. Do not scale.",11,grey)
word(698,138,"06    Coordinates and dimensions",15,navy,True)
x0,y0=xy(parts["J3"])
if (x0,y0)!=(3.675,119.85):
    raise ValueError("Check J3 origin and peg positions")


def pin(x,y):
    return 127+42*x,457-42*(y-y0)


def land(x,y,w,h,s,colour):
    u,v=pin(x,y)
    page.draw_rect((u-21*w,v-21*h,u+21*w,v+21*h),fill=colour,color=None)
    if s:
        word(u,v+4,s,10,white,True,True)


page.draw_rect((127,181,630,735),color=None,fill=pale)
line(127,181,127,735,navy,2)
for yy in (114.74,124.96):
    for xx in (2.85,6.78):
        land(xx,yy,2,2.18,"SH",navy)
for yy in (116.96,122.74):
    u,v=pin(6.28,yy)
    ring(u,v,.325*42,red)
    line(u-7,v,u+7,v,red)
    line(u,v-7,u,v+7,red)
for i,(name,y) in enumerate([("A1 / B12   GND",123.05),("A4 / B9   VBUS",122.25),
                            ("B8   SBU2",121.6),("A5   CC1",121.1),("B7   D-",120.6),
                            ("A6   D+",120.1),("A7   D-",119.6),("B6   D+",119.1),
                            ("A8   SBU1",118.6),("B5   CC2",118.1),
                            ("A9 / B4   VBUS",117.45),("A12 / B1   GND",116.65)]):
    shared=i in (0,1,10,11)
    x=7.475 if shared else 7.355
    colour=(navy if "GND" in name else red) if shared else (
             teal if i in (4,5,6,7) else grey if "SBU" in name else blue)
    land(x,y,1.15,.60 if shared else .30,"",colour)
    u,v=pin(x,y)
    line(u+28,v,483,v,grey,.5)
    word(490,v+3.7,name,10,navy,True)
    word(588,v+3.7,f"{y:.2f}",9,grey)
word(490,303,"CONTACT",9,grey,True)
word(588,303,"Y",9,grey,True)
word(127,757,"X = 0",10,grey,True,True)
word(54,445,"PORT",11,teal,True)
line(50,458,103,458,teal,1.5)
line(95,452,103,458,teal,1.5)
line(95,464,103,458,teal,1.5)
word(243,440,"2 × Ø0.65",13,red,True,True)
word(243,460,"Unplated locators",11,grey,False,True)
word(243,480,"5.78 centre spacing",11,grey,False,True)
for yy in (116.96,122.74):
    u,v=pin(6.28,yy)
    line(274,418 if yy>120 else 496,u-16,v,red,.8)
word(698,178,"Mounting",12,blue,True)
block(698,202,["Footprint origin X 3.675, Y 119.850. KiCad angle -90 degrees.",
               "Locators at X 6.280, Y 116.960 and 122.740.",
               "Four grounded shell lands, each 2.00 × 2.18.",
               "X 2.850 and 6.780 at both Y 114.740 and 124.960."])
word(698,299,"Contact row",12,blue,True)
block(698,323,["Eight narrow lands, 1.15 × 0.30, at X 7.355.",
               "Four shared lands, 1.15 × 0.60, at X 7.475.",
               "The table at left gives Y centres. Each shared A/B pair",
               "uses one copper land and one stencil opening.",
               "J3 has 12 contact openings plus four shield openings."])
page.draw_rect((682,419,1146,531),fill=rgb("FCEEEB"),color=None)
word(698,444,"Supplier confirmation required",13,red,True)
block(698,465,["All four wide lands move 0.12 mm inboard from the library",
               "pattern to preserve hole clearance. Check contact overlap,",
               "solder fillet and registration against current production parts.",
               "Validate plug access, reflow coplanarity and cable strain."])
word(698,567,"07    Circuit checks",15,navy,True)
block(698,593,["R51 and R52 are separate 5.1 k resistors to DGND.",
               "D10 pin 2 is DGND and pin 5 is VBUS. Check orientation.",
               "A7 / B7 reach RP2350 pin 51 via D10 and R28.",
               "A6 / B6 reach RP2350 pin 52 via D10 and R27.",
               "SBU1 and SBU2 remain isolated from all other nets.",
               "The controller port has no USB Power Delivery negotiation.",
               "Confirm both plug orientations and ESD performance.",
               "Keep J7 and R31-R34 open. No energized test release."])
word(200,757,"Pin locations are nominal. Pad corners simplified.",10,grey)
line(45,797,1146,797)
word(45,820,"PA300     /     C3 DFM4C     /     FAB-02         Compare with the KiCad source and current supplier drawing.",10,navy,True)
word(1095,820,"2   /   2",10,grey,True)
doc.save(OUT/"PA300-DFM4-FAB.pdf",garbage=4,deflate=True)
