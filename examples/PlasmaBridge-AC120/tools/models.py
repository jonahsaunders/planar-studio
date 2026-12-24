"""Give every land pattern a 3D model inside the project, so the board shows complete on any computer.
KiCad library models are copied (CC-BY-SA 4.0 with the KiCad library exception). The core, choke, current transformer, screw and
test point come from PlasmaBridge R5; the terminal block is built here with CadQuery."""
import os,shutil,glob
from sx import parse,dump,Q,find
HERE=os.path.dirname(os.path.abspath(__file__));M=HERE+'/../models';R5=HERE+'/../../PlasmaBridge-R5/models';KM=os.environ.get('KB','')+'/share/kicad/3dmodels'
CUSTOM={'Transformer_CurrentSense_8.4x7.2mm':'CT_FC-SCT5.0','L_Toroid_Vertical_L22.3mm_W11.5mm_P10.2mm':'Choke_Toroid_22.3x11.5mm','T1_PlanarStudio_E43_6T_8T':'Core_ELP43_I43','MountingHole_3.2mm_M3':'Screw_M3_standoff','TestPoint_Pad_D1.5mm':'TestPoint_D1.5mm','Barrier_KF7.62_1x03_P7.62mm':'Barrier_7.62mm_3P'}
def block():
    import cadquery as cq
    C=lambda r,g,b:cq.Color(r,g,b);B=lambda x,y,z,cx,cy,z0:cq.Workplane('XY').box(x,y,z,centered=(True,True,False)).translate((cx,cy,z0));Cy=lambda d,h,x,y,z0:cq.Workplane('XY').circle(d/2).extrude(h).translate((x,y,z0))
    body=B(24.5,14,5,7.62,0,0.2)
    for x in(-3.81,3.81,11.43,19.05): body=body.union(B(1.3,14,12,x,0,0.2))
    body=body.union(B(24.5,1.6,10,7.62,0,0.2));m=s=None
    for k in range(3):
        for y in(-4,4):
            a=B(6,6,.8,7.62*k,y,5.2);c=Cy(5,2,7.62*k,y,6.0).cut(B(5,.8,1,7.62*k,y,7.2));m=a if m is None else m.union(a);s=c if s is None else s.union(c)
        m=m.union(B(1.2,.8,4,7.62*k,0,-3.8))
    a=cq.Assembly(name='b')
    for i,(q,c) in enumerate(((body,C(.09,.09,.1)),(m,C(.78,.78,.8)),(s,C(.62,.63,.66)))): a.add(q,name=f'p{i}',color=c)
    a.export(M+'/Barrier_7.62mm_3P.step')
def attach(folder):
    os.makedirs(M,exist_ok=True);done=0;bad=[]
    if not os.path.exists(M+'/Barrier_7.62mm_3P.step'): block()
    for f in sorted(glob.glob(folder+'/*.kicad_mod')):
        d=parse(open(f).read());n=os.path.basename(f)[:-10];old=find(d,'model');d[:]=[e for e in d if not(isinstance(e,list) and e[0]=='model')];c=CUSTOM.get(n)
        if c:
            if not os.path.exists(f'{M}/{c}.step'): shutil.copy(f'{R5}/{c}.step',M)
            m=['model',Q('${KIPRJMOD}/models/'+c+'.step'),['offset',['xyz',0,0,0]],['scale',['xyz',1,1,1]],['rotate',['xyz',0,0,0]]]
        else:
            if not old: bad.append(n);continue
            m=old[0];src=str(m[1]).split('}/',1)[1];p=f'{KM}/{src}';b=os.path.basename(src)
            if not os.path.exists(p) and not os.path.exists(f'{M}/{b}'):
                alt=f'{R5}/{b}'
                if os.path.exists(alt): p=alt
                else: bad.append(n+' '+src);continue
            if os.path.exists(p): shutil.copy(p,f'{M}/{b}')
            m[1]=Q('${KIPRJMOD}/models/'+b)
        i=next((i for i,e in enumerate(d) if isinstance(e,list) and e[0]=='embedded_fonts'),len(d));d.insert(i+1,m) if i<len(d) else d.append(m)
        open(f,'w').write(dump(d)+'\n');done+=1
    print('models attached',done,'without a model',bad or 'none')
if __name__=='__main__': attach(HERE+'/../AC120.pretty')
