"""Sensitivity of an unstuffed output link to coupling. No power circuit or silicon model."""
from pathlib import Path
import csv
import ctypes as ct
import itertools
import math
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
lib = os.environ.get("NGSPICE_LIB","libngspice.so")
if sys.platform=="win32":
    dll_path = os.add_dll_directory(str(Path(lib).resolve().parent))
spice=ct.CDLL(lib)
messages=[]
class Vector(ct.Structure):
    _fields_ = [("name",ct.c_char_p),("kind",ct.c_int),("flags",ct.c_short),
                ("data",ct.POINTER(ct.c_double)),("imag",ct.c_void_p),("size",ct.c_int)]

@ct.CFUNCTYPE(ct.c_int,ct.c_char_p,ct.c_int,ct.c_void_p)
def output(line,index,ctx):
    messages.append(line.decode(errors="replace"))
    return 0

spice.ngGet_Vec_Info.restype=ct.POINTER(Vector)
spice.ngGet_Vec_Info.argtypes=[ct.c_char_p]
if spice.ngSpice_Init(output,None,None,None,None,None,None):
    raise RuntimeError("ngspice init failed")

def vector(key):
    p=spice.ngGet_Vec_Info(key.encode())
    if not p:
        raise RuntimeError(messages[-8:])
    v=p.contents
    return v.data[:v.size]

def sweep(cgap,cin,r,edge,shunt):
    cload=cin+shunt
    # Single representative edge at one of TP5..8. Values in pF, ohms and ns.
    src=f"""C2 open series footprint sensitivity only
Vpad out 0 PULSE(0 3.3 5n {edge}n {edge}n 960n 7693n)
Cgap out in {cgap}p
Cin in 0 {cload}p
Rpull in 0 {r}
.tran 0.1n 1200n 0 0.1n
.save v(in)
.end"""
    lines=src.encode("ascii").splitlines()+[None]
    if spice.ngSpice_Circ((ct.c_char_p*len(lines))(*lines)) or spice.ngSpice_Command(b"run"):
        raise RuntimeError(messages[-10:])
    t,v=vector("time"),vector("v(in)")
    assert t[-1]>=1.19999e-6 and len(t)==len(v) and all(map(math.isfinite,v))
    tau=r*(cgap+cload)*.001
    exact=3.3*cgap/(cgap+cload)*tau/edge*(-math.expm1(-edge/tau))
    assert math.isclose(max(v),exact,rel_tol=.001,abs_tol=.00001)
    spice.ngSpice_Command(b"destroy all")
    spice.ngSpice_Command(b"remcirc")
    return [max(v),min(v),exact]

cases=itertools.product((.05,.2,.5,1,2),(2,5,10),(9900,10100),(1,5,20),(0,209,220,231))
rows=[[*args,*sweep(*args)] for args in cases]
with (ROOT/"checks/feedthrough.csv").open("w",newline="") as f:
    w=csv.writer(f,lineterminator="\n")
    w.writerow("coupling_pF input_pF pulldown_ohm edge_ns shunt_pF peak_V trough_V analytic_peak_V".split())
    w.writerows([[f"{v:.8g}" for v in r] for r in rows])
for shunt in (0,209,220,231):
    selected=[r for r in rows if r[4]==shunt]
    peak=max(r[5] for r in selected)
    print(len(selected),"cases at",shunt,"pF. Max V",peak,"min V",min(r[6] for r in selected))
    if shunt:assert peak<.032
