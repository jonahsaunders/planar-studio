"""Compare each auxiliary winding stroke to the X2 copper in the review archive.
KiCad 10, 4.6 coordinates, plot origin at lower left. No assumptions about draw order.
"""
from collections import Counter
from pathlib import Path
import csv,hashlib,json,re,zipfile
root=Path(__file__).resolve().parents[1]
out=root/'review'
archive=out/'CAM-HOLD.zip'
def point(x,y):return round(1e6*float(x)),round(1e6*(370-float(y)))
def key(ref,layer,a,b,d):return ref,layer,tuple(sorted((a,b))),round(float(d)*1e6)
with (root/'magnetics/planars.csv').open() as f:
    wanted=Counter(key(q['Ref'],q['Layer'],point(q['X1'],q['Y1']),point(q['X2'],q['Y2']),q['Width']) for q in csv.DictReader(f))
actual=Counter()
with zipfile.ZipFile(archive) as package:
    for layer in ('F.Cu','In1.Cu','In2.Cu','B.Cu'):
        name='PlasmaBridge_R2-'+layer.replace('.','_')+'.gbr'
        s=package.read(name).decode()
        sizes=dict(re.findall(r'%ADD(\d+)C,([\d.]+)\*%',s))
        ref=style=prev=None;region=False
        for raw in s.splitlines():
            token=raw.strip()
            if token.startswith('%TO.C,'):ref=token[6:-2]
            elif token.startswith('%TD'):ref=None
            elif token=='G36*':region=True
            elif token=='G37*':region=False
            elif (q:=re.fullmatch(r'D(\d+)\*',token)):style=q[1]
            elif (q:=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',token)):
                now=(int(q[1]),int(q[2]))
                if q[3]=='1' and not region and ref in ('T321','T341','T361'):
                    actual[key(ref,layer,prev,now,sizes[style])]+=1
                prev=now
assert wanted and actual==wanted,(len(actual),len(wanted),list((wanted-actual).items())[:3],list((actual-wanted).items())[:3])
result=dict(archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),matched=sum(actual.values()),
            by_part=Counter(r for r,l,p,d in actual.elements()),by_layer=Counter(l for r,l,p,d in actual.elements()))
(out/'winding-cam.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
