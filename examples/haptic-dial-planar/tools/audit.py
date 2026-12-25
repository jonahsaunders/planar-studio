"""Verify final manufacturing files against the model and the three sensor loops."""
import csv,json,re,zipfile,math
from collections import Counter,defaultdict
from pathlib import Path
from dimensions import WIDTH,DEPTH,FRONT,MOUNT
from encoder import routes,feeds
from parts import pos,models,boards,U6_ALTERNATE
d=json.load(open('build/checked.json'))
def coord(x,y):return round(1e6*(WIDTH/2+x)),round(1e6*(-FRONT-y))
def span(a,b,w):return tuple(sorted((a,b)))+(round(w,6),)
expected=defaultdict(Counter);drills=Counter()
def hole(pt,w):
    drills[tuple(round(v/1e6,3) for v in coord(*pt)),w]+=1
def path(n,l,w,pts):
    if l=='via':hole(pts,.25);return
    for a,b in zip(pts,pts[1:]):
        p,q=coord(*a),coord(*b)
        if p!=q:expected[l,n][span(p,q,w)]+=1
for t in d['tracks']:
    path('WINDING',t['layer'],.3,[(x,-y) for x,y in t['pts']])
for p in d['pads']+d['vias']:
    n=p.get('number','')
    if n.endswith('.1'):continue
    hole((p['x'],-p['y']),1 if n in ['A','B','C'] else .30)
for l,pts in feeds():path('WINDING',l,.32,pts)
for n,w,l,pts in routes():
    if n in ('EXC','RX0','RX1') or n.startswith('ENC'):path(n,l,w,pts)
    elif l=='via':hole(pts,.25)
for _,_,l,p in json.load(open('tools/routing.json')):
    if l=='via':hole(p,.25)
for x in [19.15,20.35]:hole((x,76.7),.25)
for i in range(5):hole((-43,68+2.54*i),1)
z=zipfile.ZipFile('order/Stator-Gerbers.zip')
assert z.testzip() is None and len(z.namelist())==12
def read(ext):return z.read(next(fn for fn in z.namelist() if fn.endswith(ext))).decode()
def drill(kind):
    txt=read('-'+kind+'.drl');assert 'METRIC' in txt
    sizes=dict(re.findall(r'^T(\d+)C([\d.]+)',txt,re.M))
    result=Counter()
    for line in txt.splitlines():
        if re.fullmatch(r'T\d+',line):dia=float(sizes[line[1:]])
        if m:=re.fullmatch(r'X(-?[\d.]+)Y(-?[\d.]+)',line):
            result[tuple(float(v) for v in m.groups()),dia]+=1
    return result
actual=drill('PTH')
assert actual==drills,(list((actual-drills).items())[:4],list((drills-actual).items())[:4])
holes=Counter(((WIDTH/2+x,-FRONT+y),3.2) for x in (-MOUNT,MOUNT) for y in (-MOUNT,MOUNT))
holes.update(((x,5.6),.65) for x in (75.11,80.89))
assert drill('NPTH')==holes
xy=[(int(x)/1e6,int(y)/1e6) for x,y in re.findall(r'(?m)^X(-?\d+)Y(-?\d+)',read('.gm1'))]
assert [min(x for x,y in xy),max(x for x,y in xy),min(y for x,y in xy),max(y for x,y in xy)]==[0,WIDTH,0,DEPTH]
pads=set();summary={}
for layer,ext in zip(['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'],['gtl','g1','g2','g3','g4','gbl']):
    txt=read('.'+ext)
    sizes={int(k):float(s) for k,s in re.findall(r'%ADD(\d+)C,([0-9.]+)\*%',txt)}
    net=ref=None;prev=None;region=False;measured=defaultdict(Counter)
    for line in txt.splitlines():
        if line.startswith('%TO.N,'):net=line[6:-2].lstrip('/')
        if line.startswith('%TO.P,'):ref=line.split(',')[1]
        if line.startswith('%TD'):net=ref=None
        if line=='G36*':region=True
        if line=='G37*':region=False
        if m:=re.fullmatch(r'D(\d+)\*',line):size=sizes.get(int(m[1]))
        if m:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',line):
            p=tuple(map(int,m.groups()[:2]))
            if m[3]=='1' and not region and (layer,net) in expected:measured[net][span(prev,p,size)]+=1
            if m[3]=='3' and ref and layer=='F.Cu':pads.add((ref,p))
            prev=p
    summary[layer]={}
    for (l,n),want in expected.items():
        if layer!=l:continue
        got=measured[n]
        assert want==got,(l,n,len(want),len(got),list((want-got).items())[:1])
        summary[layer][n]=sum(got.values())
assert all((r,coord(x,-y)) in pads for r,_,x,y,w,h in json.load(open('build/lands.json')))
for kind in ('BOM','CPL'):
    def rows(label):
        with open('order/'+label+'-'+kind+'.csv') as f:
            data=list(csv.DictReader(f))
        indexed={r['Designator']:r for r in data}
        assert len(indexed)==len(data),label
        return indexed
    full=rows('Stator');pcba=rows('JLC')
    assert set(full)==set(models) and len(full)==51
    assert pcba==full
    if kind=='BOM':
        alternate=rows('JLC-LDC5071')
        part,code=U6_ALTERNATE
        assert alternate=={**full,'U6':{**full['U6'],'Comment':part,'LCSC Part #':code}}
        assert all(re.fullmatch('C[0-9]+',r['LCSC Part #']) for r in full.values())
    for r,fields in full.items():
        if kind=='BOM':assert fields['LCSC Part #']==boards['Stator'][r][3]
        else:
            x,y,a=pos[r]
            assert coord(x,y)==tuple(round(1e6*float(fields[k])) for k in ['Mid X','Mid Y'])
            assert fields['Layer']=='T' and (float(fields['Rotation'])-a)%360==0
for cat in ['erc','drc']:
    report=json.load(open('review/Stator-'+cat+'.json'))
    assert all(not report.get(k) for k in ['violations','unconnected_items','schematic_parity'])
    assert all(not s['violations'] for s in report.get('sheets',[]))
report=dict(segments=summary,outline_mm=[WIDTH,DEPTH],round_plated=sum(drills.values()),
   nonplated=sum(holes.values()),verified_placements=len(full),pcba=len(pcba),hand_fit=[],
   u6_options={boards['Stator']['U6'][0]:boards['Stator']['U6'][3],part:code})
print(report)
Path('review/gerbers.json').write_text(json.dumps(report,indent=2)+'\n')
