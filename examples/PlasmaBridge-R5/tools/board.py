"""Board writer: footprints, tracks, vias, zones. KiCad 10 file format."""
import math,uuid,copy,os
from sx import parse,dump,Q,find,one
import parts,place
from sheet import uid as suid
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=HERE+'/..'
NS=uuid.UUID('5b0e7a52-9d1c-4d0e-8c55-3a0f5e2d5005')
def uid(*a): return Q(str(uuid.uuid5(NS,'pcb/'+'/'.join(map(str,a)))))
r4=lambda v:round(v+0.0,4)
LAY=[(0,'F.Cu','signal'),(4,'In1.Cu','signal'),(6,'In2.Cu','signal'),(8,'In3.Cu','signal'),(10,'In4.Cu','signal'),(2,'B.Cu','signal'),(9,'F.Adhes','user','F.Adhesive'),(11,'B.Adhes','user','B.Adhesive'),(13,'F.Paste','user'),(15,'B.Paste','user'),(5,'F.SilkS','user','F.Silkscreen'),(7,'B.SilkS','user','B.Silkscreen'),(1,'F.Mask','user'),(3,'B.Mask','user'),(17,'Dwgs.User','user','User.Drawings'),(19,'Cmts.User','user','User.Comments'),(21,'Eco1.User','user','User.Eco1'),(23,'Eco2.User','user','User.Eco2'),(25,'Edge.Cuts','user'),(27,'Margin','user'),(31,'F.CrtYd','user','F.Courtyard'),(29,'B.CrtYd','user','B.Courtyard'),(35,'F.Fab','user'),(33,'B.Fab','user')]
CU=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
DI=[('prepreg',0.3555),('core',0.30),('prepreg',0.325),('core',0.30),('prepreg',0.3555)]      # JLCPCB JLC062022-7628, 2.0 mm
def netmap():
    n=parse(open(ROOT+'/review/netlist.net').read());m={}
    for net in find(one(n,'nets'),'net'):
        for nd in find(net,'node'): m[(str(one(nd,'ref')[1]),str(one(nd,'pin')[1]))]=str(one(net,'name')[1])
    return m
NM=netmap()
IN={k:NM[tuple(v[0].split('.'))] for k,v in parts.NET.items()}     # intended name -> KiCad name
INV={v:k for k,v in IN.items()}
def rot(x,y,a):
    t=math.radians(a);c,s=math.cos(t),math.sin(t);return x*c+y*s,-x*s+y*c
class Board:
    def __init__(b): b.items=[];b.fps={};b.pads=[];b.n=0;b.sheets=None
    def u(b,k): b.n+=1;return uid(k,b.n)
    def load(b,sheetinfo):
        import sch
        fileof={r:v for v in sch.S.values() for r in v.placed}
        for ref,(x,y,a) in place.PL.items():
            t=parts.T[parts.P[ref]];fp=t[2];f=parse(open(f'{ROOT}/PB_R5.pretty/{fp}.kicad_mod').read())
            sh=fileof[ref];symid=suid(sh.file,'sym',ref);par=sch.S[sh.parent] if getattr(sh,'parent',None) else None;pre=f'/{par.symuuid}' if par else '';path='/'+symid if sh.root else f'{pre}/{sh.symuuid}/{symid}'
            f=[x_ for x_ in f if not(isinstance(x_,list) and x_[0] in('version','generator','generator_version','layer','embedded_fonts','at','uuid'))]
            f[1]=Q('PB_R5:'+fp);out=['footprint',f[1],['layer',Q('F.Cu')],['uuid',uid('fp',ref)],['at',r4(x),r4(y)]+([a] if a else [])]
            val=(t[1] if parts.P[ref]!='TP' else INV[NM[(ref,'1')]])
            for e in f[2:]:
                if isinstance(e,list):
                    e=copy.deepcopy(e)
                    if e[0]=='property':
                        if e[1]=='Reference': e[2]=Q(ref)
                        if e[1]=='Value': e[2]=Q(val);l=one(e,'layer');l[1]=Q('F.Fab')
                        at=one(e,'at');
                        if len(at)<4: at.append(0)
                        at[3]=r4((float(at[3])+a)%360)
                        if e[1]=='Footprint': continue
                    if e[0] in('fp_text',):
                        at=one(e,'at');at+= [0] if len(at)<4 else [];at[3]=r4((float(at[3])+a)%360)
                    if e[0]=='pad':
                        at=one(e,'at');at+= [0] if len(at)<4 else [];at[3]=r4((float(at[3])+a)%360)
                        net=NM.get((ref,str(e[1])))
                        if net and e[2]!='np_thru_hole':
                            i=next((k for k,q in enumerate(e) if isinstance(q,list) and q[0]=='uuid'),len(e));e.insert(i,['net',Q(net)])
                        px,py=rot(float(at[1]),float(at[2]),a);L=[str(q) for q in one(e,'layers')[1:]]
                        sz=[float(q) for q in one(e,'size')[1:]];dr=one(e,'drill')
                        b.pads.append(dict(ref=ref,num=str(e[1]),net=net,x=x+px,y=y+py,sx=sz[0],sy=sz[1],a=float(at[3]),shape=str(e[3]),kind=str(e[2]),layers=L,drill=dr,el=e))
                    if e[0]=='uuid' : continue
                    u=one(e,'uuid')
                    if u: u[1]=uid('fpi',ref,u[1])
                out.append(e)
            props=[('LCSC',t[3]),('MPN',t[4])]
            k=max(i for i,q in enumerate(out) if isinstance(q,list) and q[0]=='property')+1
            for nm,v in props:
                if v: out.insert(k,['property',Q(nm),Q(v),['at',0,0,0],['layer',Q('F.Fab')],['hide','yes'],['uuid',uid('pr',ref,nm)],['effects',['font',['size',1,1],['thickness',0.15]]]]);k+=1
            out.insert(k,['path',Q(path)]);out.insert(k+1,['sheetname',Q('/' if sh.root else (f'/{par.name}' if par else '')+f'/{sh.name}/')]);out.insert(k+2,['sheetfile',Q(sh.file)])
            b.fps[ref]=out
    def xy(b,ref,num,k=0):
        p=[q for q in b.pads if q['ref']==ref and q['num']==str(num)][k];return p['x'],p['y']
    def seg(b,net,layer,w,*pts):
        pts=[b.xy(*p.split('.')) if isinstance(p,str) else p for p in pts]
        for p,q in zip(pts,pts[1:]):
            if math.dist(p,q)>1e-4: b.items.append(['segment',['start',r4(p[0]),r4(p[1])],['end',r4(q[0]),r4(q[1])],['width',w],['layer',Q(layer)],['net',Q(net)],['uuid',b.u('s')]])
    def via(b,net,x,y,size=0.6,drill=0.3): b.items.append(['via',['at',r4(x),r4(y)],['size',size],['drill',drill],['layers',Q('F.Cu'),Q('B.Cu')],['free','yes'],['net',Q(net)],['uuid',b.u('v')]])
    def zone(b,net,layers,pts,clr=0.3,prio=0,solid=True,name='',mw=0.25,isl=1):
        layers=[layers] if isinstance(layers,str) else layers
        for l in layers:
            b.items.append(['zone',['net',Q(net)],['layer',Q(l)],['uuid',b.u('z')]]+([['name',Q(name)]] if name else [])+[['hatch','edge',0.5],['priority',prio],['connect_pads']+(['yes'] if solid else [])+[['clearance',clr]],['min_thickness',mw],['fill','yes',['thermal_gap',0.4],['thermal_bridge_width',0.6],['island_removal_mode',isl]]+([['island_area_min',5]] if isl==2 else []),['polygon',['pts']+[['xy',r4(x),r4(y)] for x,y in pts]]])
    def keep(b,layers,pts,tracks=True,name='',fps=False):
        b.items.append(['zone',['net',Q('')],['layers']+[Q(l) for l in layers],['uuid',b.u('k')],['name',Q(name)],['hatch','edge',0.5],['connect_pads',['clearance',0]],['min_thickness',0.25],['keepout',['tracks','not_allowed' if tracks else 'allowed'],['vias','not_allowed' if tracks else 'allowed'],['pads','allowed'],['copperpour','not_allowed'],['footprints','allowed']],['fill',['thermal_gap',0.5],['thermal_bridge_width',0.5]],['polygon',['pts']+[['xy',r4(x),r4(y)] for x,y in pts]]])
    def line(b,layer,w,*pts):
        for p,q in zip(pts,pts[1:]): b.items.append(['gr_line',['start',r4(p[0]),r4(p[1])],['end',r4(q[0]),r4(q[1])],['stroke',['width',w],['type','default']],['layer',Q(layer)],['uuid',b.u('g')]])
    def arc(b,layer,w,s,m,e): b.items.append(['gr_arc',['start',*map(r4,s)],['mid',*map(r4,m)],['end',*map(r4,e)],['stroke',['width',w],['type','default']],['layer',Q(layer)],['uuid',b.u('a')]])
    def text(b,t,x,y,s=1.0,layer='F.SilkS',a=0,just=None,th=None):
        ef=['effects',['font',['size',s,s],['thickness',th or round(s*0.15,3)]]]
        j=([just] if just else [])+(['mirror'] if layer.startswith('B.') else [])
        if j: ef.append(['justify']+j)
        b.items.append(['gr_text',Q(t),['at',r4(x),r4(y),a],['layer',Q(layer)],['uuid',b.u('t')],ef])
    def outline(b,W,H,r=3.0):
        L='Edge.Cuts';k=r*(1-math.sqrt(.5))
        b.line(L,0.1,(r,0),(W-r,0));b.line(L,0.1,(W,r),(W,H-r));b.line(L,0.1,(W-r,H),(r,H));b.line(L,0.1,(0,H-r),(0,r))
        b.arc(L,0.1,(W-r,0),(W-k,k),(W,r));b.arc(L,0.1,(W,H-r),(W-k,H-k),(W-r,H));b.arc(L,0.1,(r,H),(k,H-k),(0,H-r));b.arc(L,0.1,(0,r),(k,k),(r,0))
    def write(b,path):
        st=['stackup',['layer',Q('F.SilkS'),['type',Q('Top Silk Screen')]],['layer',Q('F.Paste'),['type',Q('Top Solder Paste')]],['layer',Q('F.Mask'),['type',Q('Top Solder Mask')],['thickness',0.01]]]
        for i,l in enumerate(CU):
            st.append(['layer',Q(l),['type',Q('copper')],['thickness',0.07 if i in(0,5) else 0.061]])
            if i<5: st.append(['layer',Q(f'dielectric {i+1}'),['type',Q(DI[i][0])],['thickness',DI[i][1]],['material',Q('FR4')],['epsilon_r',4.4],['loss_tangent',0.02]])
        st+=[['layer',Q('B.Mask'),['type',Q('Bottom Solder Mask')],['thickness',0.01]],['layer',Q('B.Paste'),['type',Q('Bottom Solder Paste')]],['layer',Q('B.SilkS'),['type',Q('Bottom Silk Screen')]],['copper_finish',Q('ENIG')],['dielectric_constraints','no']]
        o=['kicad_pcb',['version','20260206'],['generator',Q('pcbnew')],['generator_version',Q('10.0')],['general',['thickness',2.03],['legacy_teardrops','no']],['paper',Q('A3')],
           ['title_block',['title',Q('PlasmaBridge R5')],['date',Q('2026-12-22')],['rev',Q('R5')],['company',Q('PlasmaBridge')]],['layers']+[[l[0],Q(l[1]),l[2]]+([Q(l[3])] if len(l)>3 else []) for l in LAY],
           ['setup',st,['pad_to_mask_clearance',0],['allow_soldermask_bridges_in_footprints','yes'],['tenting',['front','yes'],['back','yes']],['aux_axis_origin',0,round(place.H,3)]]]
        o+=list(b.fps.values())+b.items+[['embedded_fonts','no']]
        open(path,'w').write(dump(o)+'\n')
