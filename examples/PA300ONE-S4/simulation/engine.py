"""Small synchronous adapter for ngspice shared library. No GUI or device I/O."""
import ctypes as c, os, sys
from pathlib import Path
import numpy as np
s=c.c_char_p
i=c.c_int
p=c.c_void_p
class Vector(c.Structure):
    _fields_=[('name',s),('kind',i),('flags',c.c_short),('values',c.POINTER(c.c_double)),('complex',p),('count',i)]
class Engine:
    def __init__(self):
        default=r'C:\Program Files\KiCad\10.0\bin\ngspice.dll' if sys.platform=='win32' else 'libngspice.so.0'
        path=os.getenv('NGSPICE_LIBRARY',default)
        if sys.platform=='win32':self.folder=os.add_dll_directory(str(Path(path).resolve().parent))
        self.lib=l=c.CDLL(path)
        self.msg=[]
        self.put=c.CFUNCTYPE(i,s,i,p)(lambda x,*_:self.msg.append(x.decode(errors='replace')) or 0)
        self.exit=c.CFUNCTYPE(i,i,c.c_bool,c.c_bool,i,p)(lambda n,*_:self.msg.append('abort '+str(n)) or 0)
        l.ngSpice_Init.argtypes=[p]*7
        l.ngSpice_Command.argtypes=[s]
        l.ngSpice_Circ.argtypes=[c.POINTER(s)]
        l.ngGet_Vec_Info.argtypes=[s]
        l.ngGet_Vec_Info.restype=c.POINTER(Vector)
        l.ngSpice_Init(self.put,None,self.exit,None,None,None,None)
        self.cmd('set nomoremode')
        self.cmd('set noaskquit')
        self.cmd('version')
        self.version=next((q.strip() for q in self.msg if 'ngspice-' in q.lower()),'ngspice')
    def cmd(self,cmd):
        if self.lib.ngSpice_Command(cmd.encode()):raise RuntimeError((cmd,self.msg[-5:]))
    def run(self,net,names):
        self.cmd('destroy all')
        self.cmd('remcirc')
        self.msg.clear()
        lines=net.strip().encode('ascii').splitlines()
        if self.lib.ngSpice_Circ((s*(len(lines)+1))(*lines,None)):raise ValueError(self.msg)
        self.cmd('run')
        if any(x in m.lower() for m in self.msg for x in ('fatal','error','aborted','too small','singular','abort ')):
            raise ValueError(self.msg[-14:])
        def get(name):
            a=self.lib.ngGet_Vec_Info(name.encode())
            if not a:raise ValueError((name,self.msg[-8:]))
            return np.ctypeslib.as_array(a.contents.values,shape=(a.contents.count,)).copy()
        return [get(name) for name in names.split()]
