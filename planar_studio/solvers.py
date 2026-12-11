"""Local, optional solver jobs. The RPC accepts numeric models, never commands."""
import atexit
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid

from .server import RpcError

NUMBER = r"-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?"
NODE = re.compile(r"N[0-9]+ x=" + NUMBER + " y=" + NUMBER + " z=" + NUMBER)
EDGE = re.compile(r"E[0-9]+ N[0-9]+ N[0-9]+ w=" + NUMBER + " h=" + NUMBER + r"(?: wx=1 wy=0 wz=0)?")


def tools():
    femm = shutil.which("femm") or shutil.which("femm.exe")
    if not femm and os.name == "nt":
        for folder in (Path("C:/femm42/bin"), Path("C:/Program Files/femm42/bin")):
            if (folder / "femm.exe").is_file():
                femm = str(folder / "femm.exe")
                break
    bindings = all(importlib.util.find_spec(p) for p in ("openEMS", "CSXCAD", "numpy"))
    return {"FastHenry": shutil.which("fasthenry"), "FEMM": femm,
            "openEMS": sys.executable if bindings else None}


def value(x, lo, hi):
    if type(x) not in (int, float) or not math.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"Expected a number between {lo} and {hi}.")
    return x


def henry(payload):
    lines = payload["geometry"].splitlines()
    if not 8 <= len(lines) <= 40010 or len(lines) % 2 != 1:
        raise ValueError("Invalid FastHenry geometry.")
    count = (len(lines) - 5) // 2
    nodes = lines[3:3+count]
    edges = lines[3+count:-3]
    if not all(NODE.fullmatch(s) and len(s) <= 180 for s in nodes) or not all(
            EDGE.fullmatch(s) and len(s) <= 180 for s in edges):
        raise ValueError("Unsupported conductor geometry.")
    terminals = lines[-3]
    if not re.fullmatch(r"\.external N[0-9]+ N[0-9]+", terminals):
        raise ValueError("Expected a single series port.")
    sigma = value(payload["conductivity"], 1, 1e7)
    freq = value(payload["frequency"], 1, 1e12)
    n = int(value(payload["filaments"], 1, 9))
    return "\n".join(["* Planar Studio", ".units mm",
                      f".default sigma={sigma} nhinc={n} nwinc={n}",
                      *nodes, *edges, terminals, f".freq fmin={freq} fmax={freq} ndec=1", ".end", ""])


def rings(payload):
    count = int(value(payload["turns"], 1, 256))
    r = value(payload["radius"], .05, 1000)
    half = value(payload["half"], .0001, 1)
    width = value(payload["width"], .001, 200)
    gap = value(payload["gap"], .001, 200)
    size = value(payload["mesh"], .0005, 1)
    a = 6*r
    rows = ['newdocument(0)', 'mi_probdef(0,"millimeters","axi",1e-8,0,30)',
            'mi_getmaterial("Air")','mi_getmaterial("Copper")','mi_addcircprop("Series",1,1)',
            'mi_addboundprop("Far field",0,0,0,0,0,0,0,0,0)',
            f'mi_drawrectangle(0,-{a},{a},{a})']
    for x,y in ((0,0),(a,0),(r,a),(r,-a)):
        rows.extend([f'mi_selectsegment({x},{y})','mi_setsegmentprop("Far field",0,1,0,0)','mi_clearselected()'])
    rows.extend([f'mi_addblocklabel({r},{r})',f'mi_selectlabel({r},{r})',
                 'mi_setblockprop("Air",1,0,"<None>",0,0,0)','mi_clearselected()'])
    for i in range(count):
        x = r-(i+.5)*(width+gap)
        if x <= width/2:
            raise ValueError("Ring intersects axis.")
        rows.extend([f'mi_drawrectangle({x-width/2},-{half},{x+width/2},{half})',
                     f'mi_addblocklabel({x},0)',f'mi_selectlabel({x},0)',
                     f'mi_setblockprop("Copper",0,{size},"Series",0,1,1)','mi_clearselected()'])
    rows.extend(['mi_saveas("rings.fem")','mi_analyze(1)','mi_loadsolution()',
                 'i,v,flux=mo_getcircuitproperties("Series")','f=openfile("result.txt","w")',
                 'write(f,flux/i)','closefile(f)','quit()'])
    return "\n".join(rows)


def prepare(solver, exe, payload, folder):
    if solver == "FastHenry":
        (folder / "winding.inp").write_text(henry(payload), encoding="ascii")
        return [exe, "winding.inp"], folder / "Zc.mat"
    if solver == "FEMM":
        (folder / "rings.lua").write_text(rings(payload), encoding="ascii")
        return [exe, "-lua-script=rings.lua"], folder / "result.txt"
    dims = payload["dimensions"]
    if not isinstance(dims, list) or len(dims) != 15:
        raise ValueError("Expected a rectangular patch.")
    value(dims[0], 1e6, 1e12)
    for i,x in enumerate(dims[1:]):
        value(x, .0001 if i < 6 else -10000, 10000)
    steps = int(value(payload["steps"], 1000, 250000))
    (folder / "geometry.json").write_text(json.dumps(dims), encoding="ascii")
    (folder / "steps.txt").write_text(str(steps), encoding="ascii")
    return [exe, str(Path(__file__).with_name("patch_solver.py").resolve())], folder / "output" / "s11.csv"


class SolverJobs:
    def __init__(self):
        self.lock = threading.Lock()
        self.jobs = {}
        atexit.register(self.shutdown)

    def shutdown(self):
        for job in list(self.jobs.values()):
            job["cancel"].set()

    def start(self, payload):
        name = payload.get("solver")
        exe = tools().get(name)
        if not exe:
            raise RpcError("Install the selected solver locally first.", kind="missing")
        with self.lock:
            if any(j["state"] == "running" for j in self.jobs.values()):
                raise RpcError("Another solver is already running.", kind="busy")
            if len(self.jobs) >= 12:
                self.jobs.pop(next(iter(self.jobs)))
            job_id = uuid.uuid4().hex
            job = self.jobs[job_id] = {"state":"running", "log":"Preparing model", "started":time.monotonic(),
                                      "cancel":threading.Event(),"solver":name}
            threading.Thread(target=self._run, args=(job,exe,payload), daemon=True).start()
        return {"id":job_id}

    def poll(self, params):
        with self.lock:
            job = self.jobs.get(params.get("id"))
            if not job:
                raise RpcError("Unknown solver job.", kind="missing")
            if params.get("cancel"):
                job["cancel"].set()
            return {k:job[k] for k in ("state","log","solver","output") if k in job}

    def _run(self, job, exe, payload):
        try:
            with tempfile.TemporaryDirectory(prefix="planar-study-") as td:
                root = Path(td)
                args,result = prepare(job["solver"], exe, payload, root)
                log = root / "solver.log"
                with log.open("wb") as stream:
                    with subprocess.Popen(args, cwd=td, stdout=stream, stderr=subprocess.STDOUT,
                                          stdin=subprocess.DEVNULL, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
                        try:
                            while proc.poll() is None:
                                if job["cancel"].wait(.25):
                                    job["state"] = "canceled"
                                    return
                                if time.monotonic()-job["started"] > 900:
                                    raise TimeoutError("Solver exceeded 15 minutes.")
                                with log.open("rb") as reader:
                                    reader.seek(max(0,log.stat().st_size-4096))
                                    job["log"] = reader.read(4096).decode("utf8","replace") or "Solving…"
                        finally:
                            if proc.poll() is None:
                                proc.kill()
                                proc.wait()
                if job["solver"] == "openEMS" and b"Unused primitive" in log.read_bytes():
                    raise ValueError("openEMS omitted geometry. Inspect the mesh and port before using this model.")
                if proc.returncode or not result.is_file() or not 0 < result.stat().st_size < 1000000:
                    raise ValueError(f"Solver exit {proc.returncode}. No usable result.")
                job["output"] = result.read_text(encoding="utf8",errors="replace")
            job["state"] = "completed"
        except Exception as exc:
            job["log"] += "\n"+str(exc)
            job["state"] = "failed"
