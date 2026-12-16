"""Read this KiCad job's positive copper files. Draw vector proofs and check all added SMD flashes.
Restricted to the apertures and operations used in A11. Do not use as a general CAM reader.
"""
import re,json,hashlib
from collections import Counter
from pathlib import Path
import pcbnew as pcb
root=Path(__file__).resolve().parents[1]
folder=root/'manufacturing/gerbers'
name='PS-FLYBACK-5W'
board=pcb.LoadBoard(str(root/'kicad'/(name+'.kicad_pcb')))
org=board.GetDesignSettings().GetAuxOrigin()
refs=['D5','D6','R9','R10','R1']
expected={}
def pt(x,y):return (x-org.x,org.y-y)
def fmt(x):return f'{x/1e6:.6f}'.rstrip('0').rstrip('.') or '0'
for fp in board.GetFootprints():
    ref=fp.GetReference()
    if ref not in refs:continue
    for p in fp.Pads():
        v=p.GetPosition();size=p.GetSize()
        expected[pt(v.x,v.y)]=(ref,p.GetNumber(),p.GetNetname(),(size.x,size.y))
assert len(expected)==10
def check(file,front,render):
    lines=file.read_text(encoding='utf8').splitlines()
    assert '%FSLAX46Y46*%' in lines and '%MOMM*%' in lines and '%LPD*%' in lines
    assert not any(l.startswith(('%LPC','%SR','%LM','%LR','%LS','G02','G03')) for l in lines)
    ap={};body=[];pos=None;region=None;idx=None;comp=None;pin=None;net=None;found=[];tracks=Counter()
    for s in lines:
        if s.startswith('%ADD'):
            m=re.fullmatch(r'%ADD(\d+)(RoundRect|C|R),([^*]+)\*%',s)
            assert m,s
            kind=m[2];v=[int(round(float(x)*1e6)) for x in m[3].split('X')]
            if kind=='C':w=h=v[0];r=w/2
            elif kind=='R':w,h=v;r=0
            else:
                assert len(v)==10 and v[-1]==0
                r=v[0];xs=v[1:9:2];ys=v[2:9:2]
                assert len(set(xs))==2 and len(set(ys))==2
                w=max(xs)-min(xs)+2*r;h=max(ys)-min(ys)+2*r
            ap[m[1]]=(w,h,r,kind)
        elif s.startswith('%TO.P,'):comp,pin=s[6:-2].split(',')[:2]
        elif s.startswith('%TO.C,'):comp=s[6:-2]
        elif s.startswith('%TO.N,'):net=s[6:-2]
        elif s=='%TD*%':comp=pin=net=None
        elif re.fullmatch(r'D\d+\*',s):idx=s[1:-1]
        elif s=='G36*':region=[]
        elif s=='G37*':
            body.append('<polygon fill-rule="evenodd" points="'+' '.join(fmt(x)+','+fmt(y) for x,y in region)+'"/>')
            region=None
        elif s.startswith(('X','Y')):
            m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',s)
            assert m,s
            x,y,d=int(m[1]),int(m[2]),m[3]
            if region is not None:
                assert d in '12'
                region.append((x,y))
            elif d=='3':
                w,h,r,kind=ap[idx]
                # R1.1 already has a filled VIN via on the same center as its SMD flash.
                is_via=render and comp is None and kind=='C' and w==600000 and (x,y) in expected and expected[x,y][:2]==('R1','1')
                if (x,y) in expected and front and not is_via:
                    ref,no,n,dim=expected[x,y]
                    assert (w,h)==dim and comp==ref,(ref,no,dim,comp,w,h)
                    if render:assert (pin,net)==(no,n),(pin,net,no,n)
                    found.append((x,y))
                if kind=='C':body.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}"/>')
                else:body.append(f'<rect x="{fmt(x-w/2)}" y="{fmt(y-h/2)}" width="{fmt(w)}" height="{fmt(h)}" rx="{fmt(r)}"/>')
            elif d=='1':
                w,h,r,kind=ap[idx]
                assert kind=='C' and pos
                if front:tracks[net,w,tuple(sorted([pos,(x,y)]))]+=1
                body.append(f'<path d="M{fmt(pos[0])} {fmt(pos[1])} L{fmt(x)} {fmt(y)}" stroke="#176253" stroke-width="{fmt(w)}" stroke-linecap="round"/>')
            pos=(x,y)
    if front:
        assert Counter(found)==Counter(expected.keys()),file.name
        if render:
            intended=Counter()
            for t in board.GetTracks():
                if isinstance(t,pcb.PCB_VIA) or t.GetLayer()!=pcb.F_Cu:continue
                a,b=t.GetStart(),t.GetEnd()
                intended[t.GetNetname(),t.GetWidth(),tuple(sorted([pt(a.x,a.y),pt(b.x,b.y)]))]+=1
            assert tracks==intended,(tracks-intended,intended-tracks)
    if render:
        out=root/'evidence/layers'/('Gerber-'+file.stem.split('-')[-1]+'.svg')
        out.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 94" width="44mm" height="94mm"><rect width="44" height="94" fill="#f5f6f1"/><g fill="#176253" transform="translate(0 94) scale(1 -1)">'+'\n'.join(body)+'</g></svg>',encoding='utf8')
    return dict(file=file.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),flashes_verified=len(found),top_segments_verified=sum(tracks.values()) if front and render else 0)
results=[]
for ext in ['gtl','g1','g2','g3','g4','gbl','gts','gtp']:
    f,=folder.glob('*.'+ext)
    results.append(check(f,ext in ('gtl','gts','gtp'),ext not in ('gts','gtp')))
audit={'status':'PASS','scope':'All F.Cu segments plus R1, D5, D6, R9, R10 centers and dimensions on top copper, mask and paste. Copper pin and net attributes verified. Vector plots omit drill and profile overlays.','layers':results}
(root/'evidence/audit/indicator-gerbers.json').write_text(json.dumps(audit,indent=2)+'\n')
print(audit['scope'])
