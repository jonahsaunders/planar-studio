"""Deliberately violate C3 spacings on a disposable copy using KiCad 10 Python."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import pcbnew as k

if not __debug__:
    raise RuntimeError("Enable Python assertions for this check")

os.chdir(Path(__file__).resolve().parents[1])
with tempfile.TemporaryDirectory() as folder:
    dest=Path(folder)
    for ext in ("kicad_pcb","kicad_pro","kicad_dru"):
        shutil.copy(Path("hardware")/("PA300."+ext),dest)
    board=dest/"PA300.kicad_pcb"
    b=k.LoadBoard(str(board))
    def test_track(net,x,y):
        t=k.PCB_TRACK(b)
        t.SetLayer(k.F_Cu)
        t.SetStart(k.VECTOR2I(round(x*1e6),round(y*1e6)))
        t.SetEnd(k.VECTOR2I(round((x+1)*1e6),round(y*1e6)))
        t.SetWidth(200000)
        t.SetNet(b.FindNet("/"+net))
        b.Add(t)
    test_track("USB_DP",43,78)
    test_track("QSPI_SS",30,20)
    test_track("BOOT_A",40,83)
    test_track("BL_A1",405,96)
    test_track("GH_A",275,130)
    test_track("GH_B",275,131.5)
    # Probe the isolation rule on actual no-connect pads without renaming them.
    for ref, pin, y in [("U3", "7", 100), ("U1", "8", 106)]:
        pad = next(p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber()==pin)
        pad.SetPosition(k.VECTOR2I(275000000, y*1000000))
    k.SaveBoard(str(board),b)
    shutil.copy("hardware/PA300.kicad_pro",dest)
    rpt=dest/"test.rpt"
    result=subprocess.run(["kicad-cli","pcb","drc","--refill-zones","--severity-error",
                           "--exit-code-violations","-o",str(rpt),str(board)],stdout=subprocess.DEVNULL)
    assert result.returncode!=0
    errors=rpt.read_text(encoding="utf-8").split("[clearance]")
    for net,rule in [("/USB_DP","Control isolation"),("/QSPI_SS","Metal chassis"),
                     ("/BOOT_A","Control isolation"),("/BL_A1","Secondary spacing"),
                     ("/GH_A","Opposite bridge legs"),("unconnected-(U3-NC-Pad7)","Control isolation"),
                     ("unconnected-(U1-NC-Pad8)", "Control isolation")]:
        assert any(rule in detail and "["+net+"]" in detail for detail in errors[1:]),(net,rule)
        print("Rejected",net,"under",rule)
