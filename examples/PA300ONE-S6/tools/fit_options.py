"""Virtual overlays only. No write to the electrical design. Run with KiCad 10 Python."""
from pathlib import Path
import os,csv,math
import pcbnew as k
base=Path(__file__).resolve().parents[1]
b=k.LoadBoard(str(base/'PA300ONE_S6.kicad_pcb'))
fs={f.GetReference():f for f in b.GetFootprints()}
lib=Path(os.environ.get('KICAD10_FOOTPRINT_DIR','C:/Program Files/KiCad/10.0/share/kicad/footprints'))
out=base/'review/assembly'
def vector(p):return tuple(k.ToMM(p))
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def center(p,q):return tuple((x+y)/2 for x,y in zip(p,q))
def at(f,pin):return vector(f.FindPadByNumber(str(pin)).GetPosition())
def projected(f,dx,dy):
    box=f.GetBoundingBox(False,False)
    a,c=vector(box.GetOrigin());u,v=vector(box.GetEnd())
    return a+dx,c+dy,u+dx,v+dy
def overlaps(a,b):
    return min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
def rectangle(row):return tuple(float(row[q+' mm']) for q in ['Left','Top','Right','Bottom'])
with (out/'model-inventory.csv').open(encoding='utf8') as src:
    physical={p['Ref']:rectangle(p) for p in csv.DictReader(src) if p['Left mm']}
cases=[]
for r in ['Q1','Q2','Q3','Q4','Q201','Q321','Q341','Q361','J8','J118']:
    old=fs[r]
    if r.startswith('Q'):
        # A generic TO-263 courtyard is a first space claim, not an approved land pattern.
        fam='Package_TO_SOT_SMD'
        fp='TO-263-3_TabPin2'
        pin=3
        alt='IXFA72N30X3' if len(r)==2 else ('IPB65R045C7' if r=='Q201' else 'STB6N60M2')
        positions=[('body centre',a) for a in [0,90,180,270]]+[('pin axis',-90 if r=='Q201' else 90)]
    else:
        fam='Connector_JST'
        pin=3 if r=='J8' else 6
        alt=f'S{pin}B-XH-SM4-TB'
        fp=f'JST_XH_{alt}_1x0{pin}-1MP_P2.50mm_Horizontal'
        positions=[('pin axis',old.GetOrientationDegrees())]
    for how,angle in positions:
        option=k.FootprintLoad(str(lib/(fam+'.pretty')),fp)
        option.SetOrientationDegrees(angle)
        if how=='body centre':
            a,c,u,v=physical[r]
            x,y=(a+u)/2,(c+v)/2
            aa,cc,uu,vv=projected(option,0,0)
            x-=(aa+uu)/2;y-=(cc+vv)/2
        else:
            assert (at(old,pin)[0]-at(old,1)[0])*(at(option,pin)[0]-at(option,1)[0])>0
            x,y=center(at(old,1),at(old,pin))
            m,n=center(at(option,1),at(option,pin));x-=m;y-=n
        box=projected(option,x,y)
        others=sorted(q for q,other in physical.items() if q!=r and overlaps(box,other))
        cases.append([r,alt,how,angle,round(math.dist(at(old,1),at(old,pin)),3),
                      round(math.dist(at(option,1),at(option,pin)),3),
                      *[round(v,3) for v in box],len(others),' '.join(others),
                      'HOLD - inspect mechanical, thermal and electrical constraints'])
with (out/'virtual-overlays.csv').open('w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('Ref|Candidate|Placement|Degrees|Original pitch span mm|Candidate span mm|Left|Top|Right|Bottom|Overlaps|Nearby models|Status'.split('|'))
    w.writerows(cases)
for row in cases:
    if row[2]=='pin axis' or row[3] in (0,90):print(row[0],row[2],row[3],row[-2] or 'clear')
