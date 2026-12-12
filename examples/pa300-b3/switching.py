"""B3 secondary-side switching sensitivity. Requires Python 3, NumPy, SciPy and shared ngspice.

Run from this directory. Set NGSPICE_LIB to the full path of the shared library.
A partial, open-loop model. Never use the results to authorize hardware.
"""
import csv
import ctypes as ct
import itertools
import json
import os
from pathlib import Path
import sys
from functools import lru_cache

import numpy as np
from scipy.linalg import expm

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pa300-b2-review"))
from limits import period

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "planar-plasma-300w" / "analysis"
MAG = next(x for x in json.loads((BASE/"magnetics.json").read_text()) if x["hz"] == 130000)
with (BASE/"rated.csv").open() as f:
    RATED = {(int(r["vin"]), int(r["R"])): float(r["d_eff"]) for r in csv.DictReader(f)}


@lru_cache(None)
def freewheel(vin, load, edge_ns, cn, watts=300.):
    # Initialize from the ideal B2 periodic solution, moved back into freewheel.
    # Match the ideal pulse to the center of the incoming ramp. Allow 250 ns to settle.
    _, z, _ = period(vin, 2.2, cn, 1.5, 1., load, watts)
    lc, c, lh = .0022, cn*1e-9, .0015
    off = np.array([[-.42/lc, -1/lc, 0, -1.8/lc],
                    [1/c, -1/(50000*c), -1/c, 0],
                    [0, 1/lh, -(load+.5)/lh, 0],
                    [0, 0, 0, 0]])
    return (expm(-off*(250+edge_ns/2)*1e-9) @ z[0])[:3]


def deck(vin, load, leak, edge_ns, cscale, step_ns, snub, ohm, lead, cn, *, watts=300.):
    """Six bipolar cycles, starting with zero leakage current and ideal periodic load states."""
    il, v, i = freewheel(vin, load, edge_ns, cn, watts)
    t = 1e9 / MAG["hz"]
    duty = RATED[vin, load] if watts == 300. else period(vin,2.2,cn,1.5,1.,load,watts)[0]
    width = t * duty / 2
    # Each pulse's area equals the ideal rectangular command. Start in freewheel.
    points = [(0.0, 0)]
    for half in range(12):
        start, sign = 250+half*t/2, (-1)**half
        amp = sign * vin * 3.5
        points.extend([(start, 0), (start+edge_ns, amp),
                       (start+width, amp), (start+width+edge_ns, 0)])
    pwl = "\n+ ".join(f"{x:.9f}n {y}" for x, y in points)
    rs = (0.16 + MAG['RpriAC_ohm']) * 3.5**2
    ls = MAG["Lsigma_H"] * leak * 3.5**2
    # Fcap copies dQ/dt from a 1 pF reference. q() in pC uses forward-positive voltage.
    return f"""PA300 B3 study. Hypothetical external network. HOLD
.options reltol=1e-5 abstol=1e-10 vntol=1e-7 method=gear maxord=2
.param mult={cscale}
.func q(x) {{51.76603*x+1175.23397*(max(0,x)+41.961658/1.287108*(pow(1-min(0,x)/41.961658,-1.287108)-1))}}
.model cond D(Is=2e-12 n=1.45 rs=0.035)
.subckt sic a k
Dforward a k cond
Bcharge q 0 v={{mult*q(v(a,k))}}
Vsense q c 0
Cref c 0 1p
Fcap a k Vsense 1
.ends sic
Vdrive src b PWL({pwl})
Rsource src mid {rs}
Lleak mid a {ls} ic=0
Rfloat b 0 1g
X3 a p sic
X4 0 a sic
X5 b p sic
X6 0 b sic
X7 0 p sic
Lseries a sn {lead}n
Rdamp sn sc {ohm}
Cdamp sc b {snub}p
L1 p s 2.2m ic={il}
R1 s h 0.35
Chead h 0 {cn}n ic={v}
Rhead h 0 50k
Lhead h j 1.5m ic={i}
Rload j 0 {load+0.5}
Bclamp h 0 i={{max(0,v(h)-428.1)/2.601}}
.save time v(a) v(b) v(p) v(h) i(Lleak) i(Lseries) v(sc) i(Lhead)
.tran {step_ns}n {6*t+250:.9f}n 0 {step_ns}n uic
.end"""


class Vector(ct.Structure):
    _fields_ = [("name", ct.c_char_p), ("kind", ct.c_int), ("flags", ct.c_short),
                ("data", ct.POINTER(ct.c_double)), ("imag", ct.c_void_p), ("size", ct.c_int)]


def engine(make_deck=deck, *, damped=True, extra_metrics=None):
    lib = os.environ.get("NGSPICE_LIB", "libngspice.so")
    if sys.platform == "win32":
        dll_path = os.add_dll_directory(str(Path(lib).resolve().parent))
    spice = ct.CDLL(lib)
    messages = []

    @ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
    def output(line, index, ctx):
        messages.append(line.decode(errors="replace"))
        return 0

    spice.ngGet_Vec_Info.restype = ct.POINTER(Vector)
    spice.ngGet_Vec_Info.argtypes = [ct.c_char_p]
    if spice.ngSpice_Init(output, None, None, None, None, None, None):
        raise RuntimeError("ngspice initialization failed")
    print(messages[:6])

    def vector(name):
        ptr = spice.ngGet_Vec_Info(name.encode())
        if not ptr:
            raise RuntimeError(messages[-10:])
        vec = ptr.contents
        return np.ctypeslib.as_array(vec.data, (vec.size,))

    def run(args):
        messages.clear()
        raw = make_deck(*args)
        duration = float(raw.split(".tran ")[1].split()[1].removesuffix("n"))*1e-9
        lines = raw.encode("ascii").splitlines() + [None]
        if spice.ngSpice_Circ((ct.c_char_p * len(lines))(*lines)) or spice.ngSpice_Command(b"run"):
            raise RuntimeError(messages[-10:])
        t, a, b, p, h, il, jo = map(vector, ["time", "v(a)", "v(b)", "v(p)", "v(h)", "i(lleak)", "i(lhead)"])
        if damped:
            ir, sc = vector("i(lseries)"), vector("v(sc)")
        else:
            # No physical RC branch. Report zero branch current, dissipation and voltage.
            ir, sc = np.zeros_like(t), b
        if t[-1] < duration - 1e-14 or not np.isfinite([a,b,p,h,il,ir,sc,jo]).all():
            raise RuntimeError((args, t[-1], messages[-10:]))
        # Exclude the initial UIC relaxation before the first edge.
        take = t >= 250e-9
        first = take & (t < 250e-9 + 1/MAG["hz"])
        volts = [p-a, a, p-b, b, p]
        result = [float(x[take].max()) for x in [*volts, h, abs(il)]]
        result.extend([max(float(x[first].max()) for x in volts), float(h[first].max())])
        last = t >= t[-1] - 1/MAG["hz"] - 1e-15
        avg = lambda x: float(np.trapezoid(x[last], t[last]) / np.ptp(t[last]))
        result.extend([avg(ir**2)*args[7],max(abs(ir[take])),max(abs((sc-b)[take])),avg(jo**2)*args[1],max(abs(jo[take]))])
        if extra_metrics:
            result.extend(extra_metrics(vector, args))
        spice.ngSpice_Command(b"destroy all")
        spice.ngSpice_Command(b"remcirc")
        return result

    run.callback = output  # Keep the C callback alive for the lifetime of this circuit runner.
    return run

FIELDS = ("vin","ohm","leak_x","edge_ns","charge_x","maxstep_ns","snub_pF","snub_ohm","lead_nH","head_nF",
          "D3_V","D4_V","D5_V","D6_V","D7_V","head_V","leak_peak_A","first_reverse_V","first_head_V",
          "R_last_W","R_peak_A","C_peak_V","load_last_W","load_peak_A")


def sweep():
    run = engine()
    scenarios = itertools.product((115,125),(34,270,375),(1,2,3),(20,80,200),(.75,1,1.25))
    rows = []
    for params in scenarios:
        args = (*params,1,150,150,50,47)
        rows.append([*args,*run(args)])
    stress = max(rows, key=lambda r: max(r[10:15]))
    high = max(rows, key=lambda r:r[15])
    hot = max(rows, key=lambda r:r[19])
    for case in (stress,high,hot):
        for step in (.5,.25):
            args = (*case[:5],step,*case[6:10])
            rows.append([*args,*run(args)])
    with (HERE/"switching.csv").open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(FIELDS)
        w.writerows([[f"{x:.8g}" for x in row] for row in rows])
    (HERE/"bridge.cir").write_text(deck(*stress[:10])+"\n",encoding="ascii")
    for load in (34,270,375):
        sub = [r for r in rows if r[1]==load and r[5]==1]
        print(load, len(sub), "over 340", sum(r[15]>340 for r in sub),
              "max reverse, head, R watts",max(max(r[10:15]) for r in sub),
              max(r[15] for r in sub),max(r[19] for r in sub))


if __name__ == "__main__":
    sweep()
