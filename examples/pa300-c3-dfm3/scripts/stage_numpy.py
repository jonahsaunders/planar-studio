"""Stage the numerical sweeps in a NEW workspace for a machine without SciPy.
Requires the full repository and NumPy 2.x. Run only with a trusted checkout.
The original B2, B3 and C3 files remain untouched. Only these exact imports change.
"""
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE.parents[1]


def stage(dest):
    groups = {
        "pa300-c3/scripts":"matched loaded loss interlock presence cable supervisor open_steps backup outlet returns",
        "pa300-b3":"switching sensing regulation as_drawn disconnect",
        "pa300-b2-review":"limits",
    }
    other = {
        "pa300-b3":"as_drawn.csv disconnect.csv",
        "planar-plasma-300w/analysis":"magnetics.json rated.csv",
    }
    dest.mkdir()
    for directory, scripts in groups.items():
        path = dest/directory
        path.mkdir(parents=True,exist_ok=True)
        for name in scripts.split():
            folder = HERE if directory=="pa300-c3/scripts" else EXAMPLES/directory
            src = (folder/(name+".py")).read_text(encoding="utf8")
            for imported, substitute in [
                ("from scipy.linalg import expm","from maths import expm"),
                ("from scipy.optimize import brentq","from maths import root as brentq"),
                ("from scipy.integrate import solve_ivp","from maths import integrate as solve_ivp")
            ]:
                src = src.replace(imported, substitute)
            (path/(name+".py")).write_text(src,encoding="utf8")
    for directory, files in other.items():
        (dest/directory).mkdir(parents=True,exist_ok=True)
        for name in files.split():
            shutil.copyfile(EXAMPLES/directory/name,dest/directory/name)
    c3 = dest/"pa300-c3"
    shutil.copyfile(HERE/"numerics.py",c3/"scripts/maths.py")
    (c3/"checks").mkdir()
    print("Run the switching and cable sweeps in",c3)


if __name__=="__main__":
    stage(Path(sys.argv[1]).resolve())
