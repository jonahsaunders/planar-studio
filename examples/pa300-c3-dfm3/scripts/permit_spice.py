"""Run the forty passive release cases through shared ngspice and check the math."""
from pathlib import Path
import ctypes as ct
import os
import sys

import numpy as np
from permit import releases, transient


class Vector(ct.Structure):
    _fields_=[("name",ct.c_char_p),("kind",ct.c_int),("flags",ct.c_short),
              ("data",ct.POINTER(ct.c_double)),("imag",ct.c_void_p),("size",ct.c_int)]


def check():
    lib=os.environ.get("NGSPICE_LIB","libngspice.so")
    if sys.platform=="win32":
        folder=os.add_dll_directory(str(Path(lib).resolve().parent))
    dll=ct.CDLL(lib)
    logs=[]
    @ct.CFUNCTYPE(ct.c_int, ct.c_char_p, ct.c_int, ct.c_void_p)
    def log(msg,index,context):
        logs.append(msg.decode(errors="replace"))
        return 0
    dll.ngGet_Vec_Info.restype=ct.POINTER(Vector)
    dll.ngGet_Vec_Info.argtypes=[ct.c_char_p]

    def vec(name):
        ptr=dll.ngGet_Vec_Info(name.encode())
        if not ptr:
            raise RuntimeError(logs[-5:])
        v=ptr.contents
        data=np.ctypeslib.as_array(v.data,(v.size,))
        if not np.isfinite(data).all():
            raise ArithmeticError(name)
        return data

    lines=transient().encode("ascii").splitlines()+[None]
    if (dll.ngSpice_Init(log,None,None,None,None,None,None) or
            dll.ngSpice_Circ((ct.c_char_p*len(lines))(*lines)) or dll.ngSpice_Command(b"run")):
        raise RuntimeError(logs[-5:])
    t=vec("time")*1e6
    if t[-1]<11.99999:
        raise RuntimeError(logs[-5:])
    diff=[]
    for i,case in enumerate(releases()):
        v=vec(f"v(en{i})")
        if v[0]<=1.2 or v[-1]>=1.2 or np.any(np.diff(v)>1e-6):
            raise ValueError(case)
        at=np.interp(1.2,v[::-1],t[::-1])
        diff.append(abs(at-case[-1])*1e3)
    if max(diff)>.1:
        raise ArithmeticError("Crossing time mismatch")
    print(len(diff),"enable cases. Max crossing error (ns)",max(diff))


if __name__=="__main__":
    check()
