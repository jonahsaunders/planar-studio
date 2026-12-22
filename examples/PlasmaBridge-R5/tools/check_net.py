#!/usr/bin/env python3
"""Compare the exported schematic netlist with parts.py pin by pin."""
import sys,parts
from sx import parse,find,one
n=parse(open(sys.argv[1]).read());got={}
for net in find(one(n,'nets'),'net'):
    for nd in find(net,'node'): got[f"{one(nd,'ref')[1]}.{one(nd,'pin')[1]}"]=str(one(net,'name')[1])
want={p:k for k,v in parts.NET.items() for p in v};bad=0
A={};B={}
for p,k in want.items(): A.setdefault(k,set()).add(p)
for p,k in got.items():
    if not k.startswith('unconnected-'): B.setdefault(k,set()).add(p)
Bi={p:k for k,v in B.items() for p in v}
for k,v in sorted(A.items()):
    m={}
    for p in v: m.setdefault(Bi.get(p,'NONE'),set()).add(p)
    if len(m)>1: bad+=1;print('SPLIT',k,{a:sorted(b)[:6] for a,b in m.items()})
Ai=want
for k,v in sorted(B.items()):
    m={}
    for p in v: m.setdefault(Ai.get(p,'NOT-INTENDED'),set()).add(p)
    if len(m)>1: bad+=1;print('SHORT',k,{a:sorted(b)[:5] for a,b in m.items()})
print('pins compared',len(want),'nets',len(A),'problems',bad);sys.exit(bad>0)
