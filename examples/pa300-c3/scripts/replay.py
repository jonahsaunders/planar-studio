"""Compare rerun C3 tables with the reference set from a separate checkout."""
import csv
from pathlib import Path
import sys

import numpy as np

BASE = Path(__file__).resolve().parents[1]/"checks"
GRID = {
    "matched": (5,"C3_V C3_last_W worst_cycle_W"),
    "no-trip": (14,"peak_V peak_A"),
    "latched": (15,"peak_V peak_A stop_us"),
    "connected": (14,"min_A max_A"),
    "dropout": (15,"peak_V peak_A stop_us"),
    "edge": (1,"sample_V bound_V bound_A"),
    "bulk": (7,"C3_V peak_A"),
    "decay": (4,"stored_mJ tenth_s"),
    "stuck": (3,"first_limit_us"),
    "interlock": (6,"stop_A ceiling_V"),
}
for name in ("request","limited","spread","extended","first-limited","first-spread","first-extended"):
    GRID[name] = (14, "worst_cycle_W board_V head_V load_peak_A L1_peak_A")


def compare(rerun):
    if rerun.resolve()==BASE.resolve():
        raise ValueError("Rerun in a separate directory")
    for name,(ids,metrics) in GRID.items():
        def read(root):
            with (root/(name+".csv")).open() as f:
                r = csv.DictReader(f)
                return list(r)
        a,b = read(BASE),read(rerun)
        if not a or len(a)!=len(b) or list(a[0])!=list(b[0]):
            raise ValueError(name)
        for column in list(a[0])[:ids]:
            if not np.allclose([float(x[column]) for x in a],[float(y[column]) for y in b],
                               rtol=1e-9,atol=1e-10):
                raise ValueError((name,column))
        if name=="edge":
            for column in ("L1_mH","stray_nF","films","loop_nH","drive_us"):
                if [float(r[column]) for r in a]!=[float(r[column]) for r in b]:
                    raise ValueError((name,column))
        for key in metrics.split():
            x,y = (np.array([float(row[key]) for row in results]) for results in (a,b))
            diff = max(abs(y-x))
            if not np.isfinite([x,y]).all():
                raise ArithmeticError(name)
            yield [name,len(a),key,*[f"{v:.10g}" for v in (max(x),max(y),diff)]]


if __name__=="__main__":
    data = list(compare(Path(sys.argv[1])))
    with (BASE/"replay.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["study","cases","metric","original_max","rerun_max","max_abs_delta"])
        w.writerows(data)
    print(len(GRID),"studies",sum({r[0]:r[1] for r in data}.values()),"rows")
    print("Largest changes per metric",sorted(data,key=lambda r:-float(r[-1]))[:4])
