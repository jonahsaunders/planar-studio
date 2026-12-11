"""Planar Studio edge-fed patch. Ideal copper and lossless uniform dielectric."""

def main():
    import json
    from pathlib import Path
    import numpy as np
    from openEMS import openEMS
    from CSXCAD import ContinuousStructure

    f0, h, er, z0, w, length, fw, feed_y, gw, gy0, gy1, x0, x1, y0, y1 = json.loads(Path("geometry.json").read_text())
    directory = Path.cwd() / "output"
    directory.mkdir()
    print("Simulation directory", directory)
    sim = openEMS(NrTS=int(Path("steps.txt").read_text()), EndCriteria=1e-5)
    sim.SetGaussExcite(f0, f0*0.45)
    sim.SetBoundaryCond(["MUR"]*6)
    model = ContinuousStructure()
    sim.SetCSX(model)
    grid = model.GetGrid()
    grid.SetDeltaUnit(0.001)
    air = 299792458000.0/f0/3
    grid.AddLine("x", [x0-air, x0, x1, x1+air])
    grid.AddLine("y", [y0-air, y0, y1, y1+air])
    grid.AddLine("z", [-air, h+air])
    grid.AddLine("z", np.linspace(0, h, 6))
    laminate = model.AddMaterial("laminate", epsilon=er)
    laminate.AddBox(start=[x0,y0,0], stop=[x1,y1,h], priority=1)
    top = model.AddMetal("patch")
    # Straddle the exact mesh plane to survive single-precision coordinate rounding.
    tol = min(h*1e-4, 1e-4)
    top.AddBox(start=[-w/2,-length/2,h-tol], stop=[w/2,length/2,h+tol], priority=10)
    top.AddBox(start=[-fw/2,feed_y,h-tol], stop=[fw/2,-length/2+fw/2,h+tol], priority=10)
    ground = model.AddMetal("ground")
    ground.AddBox(start=[-gw/2,gy0,0], stop=[gw/2,gy1,0], priority=10)
    for conductor in (top, ground):
        sim.AddEdges2Grid(dirs="xy", properties=conductor)
    grid.AddLine("x", np.linspace(-fw/2,fw/2,5))
    port = sim.AddLumpedPort(1,z0,[-fw/2,feed_y,0],[fw/2,feed_y,h],"z",1.0,priority=5,edges2grid="xy")
    grid.SmoothMeshLines("all", air*3/(1.45*25*np.sqrt(er)), 1.35)
    model.Write2XML(str(directory/"patch.xml"))
    sim.Run(str(directory))
    frequency = np.linspace(0.65*f0,1.35*f0,401)
    port.CalcPort(str(directory),frequency)
    reflection = port.uf_ref / port.uf_inc
    np.savetxt(directory/"s11.csv",np.column_stack((frequency,20*np.log10(np.maximum(np.abs(reflection),1e-15)))),
               delimiter=",",header="Frequency (Hz),S11 (dB)",comments="")


if __name__ == "__main__":
    main()
