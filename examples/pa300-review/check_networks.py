"""Offline checks of selected passive networks using the current KiCad XML.
No converter, driver, comparator, insulation or head model is implied here.
"""
import ctypes as ct
from math import exp, log
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET

import numpy as np

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'pa300-c3-dfm3'/'scripts'))
from permit_spice import Vector


def require(ok, message):
    if not ok:
        raise ValueError(message)


class Network:
    def __init__(self, path, ground):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/'net.xml'
            subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                            '-o',out,BASE/path], check=True)
            root = ET.parse(out)
        self.components = {c.get('ref'):c for c in root.findall('./components/comp')}
        self.names = {(p.get('ref'),p.get('pin')):n.get('name').removeprefix('/')
                      for n in root.findall('./nets/net') for p in n.findall('node')}
        self.ground = ground

    def node(self, ref, pin=1):
        name = self.names[ref,str(pin)]
        require(re.fullmatch(r'[a-zA-Z0-9_]+',name), (ref,pin,name))
        return '0' if name==self.ground else name.lower()

    def value(self, ref):
        part = self.components[ref]
        require(part.find("property[@name='dnp']") is None, ('unexpected DNP',ref))
        token = part.findtext('value').split()[0]
        m = re.fullmatch(r'(\d+)([Rkunp]?)(\d*)',token)
        require(m,token)
        return float(m[1]+'.'+m[3])*{'R':1,'':1,'k':1e3,'u':1e-6,'n':1e-9,'p':1e-12}[m[2]]

    def devices(self, refs, fault=None, initial=None):
        result = []
        for r in refs:
            if r==fault:
                continue
            v = self.value(r)
            ic = f' ic={initial}' if r.startswith('C') and initial is not None else ''
            result.append(f'{r} {self.node(r)} {self.node(r,2)} {v:.12g}{ic}')
        return result


class Simulator:
    def __init__(self):
        path = os.environ.get('NGSPICE_LIB','libngspice.so.0')
        if sys.platform=='win32':
            self.handle = os.add_dll_directory(str(Path(path).resolve().parent))
        dll = self.lib = ct.CDLL(path)
        self.log = []
        @ct.CFUNCTYPE(ct.c_int,ct.c_char_p,ct.c_int,ct.c_void_p)
        def receive(text, index, context):
            self.log.append(text.decode(errors='replace'))
            return 0
        self.callback = receive
        dll.ngGet_Vec_Info.restype = ct.POINTER(Vector)
        dll.ngGet_Vec_Info.argtypes = [ct.c_char_p]
        dll.ngSpice_Init.argtypes = [type(receive)]+[ct.c_void_p]*6
        require(not dll.ngSpice_Init(receive,None,None,None,None,None,None), 'ngspice init')

    def run(self, devices, duration, step, nodes):
        lines = ['PA300 offline passive subset', '.options reltol=1e-7 abstol=1e-12',
                 *devices, f'.tran {step:g} {duration:g} 0 {step:g} uic', '.end']
        deck = [s.encode('ascii') for s in lines]+[None]
        dll = self.lib
        self.log.clear()
        if dll.ngSpice_Circ((ct.c_char_p*len(deck))(*deck)) or dll.ngSpice_Command(b'run'):
            raise RuntimeError(self.log[-8:])
        data = []
        for name in ['time']+['v('+s+')' for s in nodes]:
            ptr = dll.ngGet_Vec_Info(name.encode('ascii'))
            if not ptr:
                raise RuntimeError((name,self.log[-8:]))
            vec = ptr.contents
            data.append(np.ctypeslib.as_array(vec.data,(vec.size,)).copy())
        dll.ngSpice_Command(b'destroy all')
        dll.ngSpice_Command(b'remcirc')
        require(np.isfinite(data).all() and data[0][-1]>=duration*.999999, self.log[-8:])
        return data


def discharge(sim):
    a = Network('pa300-c3-dfm3/hardware/PA300.kicad_sch','RECT_N')
    require(a.node('J6')=='0' and a.node('J5')=='out_p','main output')
    # Isolated, unloaded, normalized to 1 V. Remove one resistor at a time.
    resistors = [f'R{i}' for i in range(41,47)]
    for opening in [None,*resistors]:
        dev = a.devices(['C35','C36',*resistors],opening,initial=1)
        t,v = sim.run(dev,6,.002,[a.node('J5')])
        tau = 4.356 if opening else 2.178
        require(np.max(np.abs(v-np.exp(-t/tau)))<2e-5,('bleed error',opening))
        print(f'Bank {opening or "intact":>6}   tau {np.interp(exp(-1),v[::-1],t[::-1]):.6f} s')


def links(sim):
    a = Network('pa300-c3-dfm3/hardware/PA300.kicad_sch','DGND')
    dnp = {r for r,c in a.components.items() if c.find("property[@name='dnp']") is not None}
    require(dnp=={'R31','R32','R33','R34','J7'},dnp)
    # Apply a synthetic pulse upstream of the absent links. Independently
    # precharge the four receiver capacitors to test their passive returns.
    dev = a.devices([f'R{i}' for i in range(9,13)]+[f'C{i}' for i in range(31,35)],initial=1)
    nodes = []
    for i,pin in enumerate([3,6,8,11]):
        source,sense = a.node('U7',pin),a.node('U3',3+i)
        require(source==a.node('TP'+str(i+5))==a.node(f'R{31+i}'),source)
        require(sense==a.node(f'R{31+i}',2) and source!=sense,sense)
        dev.append(f'V{i} {source} 0 PULSE(0 1 5u 10n 10n 2u 5u)')
        nodes.append(sense)
    t,*ys = sim.run(dev,20e-6,4e-9,nodes)
    for n,v in zip(nodes,ys):
        require(max(abs(v-np.exp(-t/2.2e-6)))<2e-5,('control RC',n))
    print('Four DNP paths. Receiver time constants agree with 2.200 us.')


def sense(sim):
    a = Network('pa300-guard/hardware/PA300_Guard.kicad_sch','S_RET')
    require(a.node('J3')==a.node('J5')=='0','secondary return')
    tops = [f'R{i}' for i in [*range(1,7),*range(8,14)]]
    for opening in [None,*tops]:
        dev = a.devices([f'R{i}' for i in range(1,15)]+['C1','C2'],opening,0)
        nodes = []
        for j in (1,2):
            nodes.append(a.node('U'+str(j),4))
            require(a.node('U'+str(j),3)==a.node('U'+str(j+2),2),'reference polarity')
            dev.append(f'Vin{j} {a.node("J"+str(j))} 0 PULSE(0 340 100n 1n 1n 5u 10u)')
        t,*ys = sim.run(dev,1e-6,.2e-9,nodes)
        for i,v in enumerate(ys):
            broken = opening and (int(opening[1:])-1)//7 == i
            if broken:
                require(max(abs(v))<1e-7,('open leg',opening))
                continue
            require(abs(v[-1]-340/130)<1e-5,('divider ratio',opening))
            delay = (np.interp(2.5,v,t)-100e-9)*1e9
            # Account for the 1 ns source edge in the nominal delay.
            target = .5 - (258000*2000/260000)*22e-3*log(1-325/340)
            require(abs(delay-target)<.1,('threshold crossing',delay))
            if not opening:
                print(f'Sense {i+1}   {v[-1]:.6f} V at 340 V   2.5 V crossing {delay:.3f} ns')
    print('12 individual upper-resistor opens. The affected input falls low and the other still crosses.')


if __name__=='__main__':
    sim = Simulator()
    discharge(sim)
    links(sim)
    sense(sim)
    print('PASS for these passive subsets only. Engineering hold remains in force.')
