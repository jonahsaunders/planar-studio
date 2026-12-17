"""Nominal separator profiles for obtaining estimates only. Units are millimetres."""
from pathlib import Path
import csv
root=Path(__file__).resolve().parent
dest=(root.parent if root.name=='source' else root.parent/'PlasmaBridge-R3')/'magnetics'
def rect(x1,y1,x2,y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
def write(code,loops):
    # AC1015, closed lightweight polylines, millimetres. No text on cutting layers.
    d=[0,'SECTION',2,'HEADER',9,'$ACADVER',1,'AC1015',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES']
    for i,pts in enumerate(loops):
        d.extend([0,'LWPOLYLINE',5,format(16+i,'X'),100,'AcDbEntity',8,'0',100,'AcDbPolyline',90,len(pts),70,1])
        for x,y in pts:d.extend([10,x,20,y])
    d.extend([0,'ENDSEC',0,'EOF'])
    (dest/(code+'.dxf')).write_bytes(('\n'.join(map(str,d))+'\n').encode('ascii'))
rows=[('S100','T321 T341',27.9,43.2,.100,2),('S130','T361',27.9,43.2,.130,1),('S175','T2',37.5,102,1.75,1),('IL150','L1',36.6,45,.15,23)]
with (dest/'separators.csv').open('w',newline='',encoding='utf-8') as f:
    o=csv.writer(f,lineterminator='\n')
    o.writerow(['ID','Ref','X_mm','Y_mm','Thickness_mm','Qty_per_board','Qty_five','Profile','Status'])
    for code,ref,w,h,t,n in rows:
        if code!='IL150':loops=[rect(-w/2,-h/2,w/2,h/2)]
        else:loops=[rect(-18.3,-20,18.3,25),rect(-9.3,-11.3,9.3,11.3)[::-1]]
        write(code,loops)
        o.writerow([code,ref,w,h,'%.3f'%t,n,5*n,code+'.dxf','HOLD - nominal envelope for pricing only'])
