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
for n in [4,6]:
    writer=STEPControl_Writer()
    for i in range(n):
        for radius,z,height in [(.325,-3.5,4.7),(.85,1.2,13.8)]:
            ax=gp_Ax2(gp_Pnt(2.5*i,0,z),gp_Dir(0,0,1))
            solid=BRepPrimAPI_MakeCylinder(ax,radius,height).Shape()
            assert writer.Transfer(solid,STEPControl_AsIs)==occ.IFSelect.IFSelect_RetDone
    out=Path('design/PA300/models')/f'Tails{n}.step'
    assert writer.Write(str(out))==occ.IFSelect.IFSelect_RetDone
