"""Local STEP review using Open Cascade (cadquery-ocp). All dimensions in mm."""
import os,sys
from pathlib import Path
if os.environ.get("OCPLIB"):
    pkg=Path(os.environ['OCPLIB'])
    dlls=[os.add_dll_directory(str(pkg/p)) for p in ['cadquery_ocp.libs','vtk.libs','vtkmodules','OCP','.'] if (pkg/p).is_dir()]
    sys.path.append(str(pkg))
import OCP.OCP as occ
os.chdir(Path(__file__).resolve().parents[1])
from OCP.OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
from OCP.OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs

from OCP.OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.OCP.XCAFDoc import XCAFDoc_DocumentTool,XCAFDoc_ColorGen
from OCP.OCP.TDocStd import TDocStd_Document
from OCP.OCP.TCollection import TCollection_ExtendedString
from OCP.OCP.Quantity import Quantity_Color,Quantity_TOC_sRGB
from OCP.OCP.STEPCAFControl import STEPCAFControl_Writer
# Visual envelopes only. These are not toleranced supplier solids.
coal=(.135,.145,.17)
ink=(.07,.08,.095)
silver=(.76,.78,.80)
gold=(.90,.69,.28)
def create():
    global doc, shapes, colors
    doc=TDocStd_Document(TCollection_ExtendedString('MDTV-XCAF'))
    shapes=XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    colors=XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
def solid(body,color):
    label=shapes.AddShape(body.Shape(),False)
    colors.SetColor(label, Quantity_Color(*color,Quantity_TOC_sRGB),XCAFDoc_ColorGen)
def box(x,y,z,a,b,c,color):
    solid(BRepPrimAPI_MakeBox(gp_Pnt(x-a/2,y-b/2,z),a,b,c),color)
def disk(x,y,z,r,h,color):
    solid(BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1)),r,h),color)
def save(name):
    w=STEPCAFControl_Writer()
    w.SetColorMode(True)
    assert w.Transfer(doc,STEPControl_AsIs)
    assert w.Write('hardware/models/'+name+'.step')==occ.IFSelect.IFSelect_RetDone
create()
box(0,0,.09,7,7,.8,coal)
disk(-2.65,2.65,.89,.23,.015,silver)
box(0,0,0,3.4,3.4,.09,silver)
for i in range(-7,8):
    for side in [-1,1]:
        box(.4*i,3.32*side,0,.2,.4,.09,silver)
        box(3.32*side,.4*i,0,.4,.2,.09,silver)
save('RP2350A')
create()
box(0,0,.05,2,1.6,.95,coal)
disk(-.62,.46,1,.12,.015,silver)
save('L2016')
create()
box(0,0,.1,3.4,3.4,1,ink)
box(0,0,1.1,3.4,3.4,.16,silver)
disk(0,0,1.26,1,.65,coal)
for i in [-1,1]:
    for j in [-1,1]:
        box(i*1.95,j*1.075,.02,.75,.52,.24,silver)
save('Push')
create()
box(0,-.585,.08,7.5,5.5,.18,silver)
box(0,-.585,2.46,7.5,5.5,.18,silver)
for side in [-1,1]:
    box(3.65*side,-.585,.26,.2,5.5,2.2,silver)
box(0,1.55,.26,7.1,2.3,2.2,ink)
box(0,-.9,.66,4.45,2.6,.65,coal)
for i in range(-2,3):
    box(.65*i,-1.05,1.31,.23,2.25,.04,gold)
save('MicroB')
