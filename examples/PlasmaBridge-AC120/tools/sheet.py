import uuid,math
from sx import Q,dump
import symlib,parts
from symlib import SYM,U,eff
NS=uuid.UUID('7c41d6b0-52ae-4f0b-9a1e-120ac0a51200')
def uid(*a): return str(uuid.uuid5(NS,'/'.join(map(str,a))))
COL={'ac':(20,60,120),'hv':(143,60,36),'rail':(136,86,25),'gnd':(77,82,83),'sig':(35,107,68),'ctl':(36,92,112),'sense':(98,68,130),'box':(153,174,177)}
W={'ac':0.32,'hv':0.32,'rail':0.22,'gnd':0.2,'sig':0.2,'ctl':0.2,'sense':0.2}
GN=('SGND','PGND','PE')
FPMAP={}
def rnd(v): return round(v*100)/100
class Sheet:
    def __init__(s,name,file,paper,title,comments=(),root=False):
        s.name=name;s.file=file;s.paper=paper;s.title=title;s.comments=comments;s.items=[];s.pins={};s.segs=[];s.used=set();s.n=0;s.ncs=[];s.sheets=[];s.root=root;s.uuid=uid('sheet',file);s.symuuid=uid('sheetsym',file);s.pw_n=0;s.atts=[];s.placed=[]
    def _u(s,k): s.n+=1;return uid(s.file,k,s.n)
    def xf(s,d,x,y,rot,mir):
        def f(px,py):
            if mir=='y': px=-px
            if mir=='x': py=-py
            a=math.radians(rot);c,sn=round(math.cos(a)),round(math.sin(a))
            return rnd(x+px*c-py*sn),rnd(y-(px*sn+py*c))
        return f
    def sym(s,name,ref,value,x,y,rot=0,mir=None,fields={},refat=None,valat=None,dnp=False,just=None,unit=1):
        """x,y in grid units"""
        X,Y=rnd(x*U),rnd(y*U);d=SYM[name];s.used.add(name);f=s.xf(d,X,Y,rot,mir);pin={}
        PINS=d['units'][unit-1][0] if d['units'] else d['pins']
        for p in PINS: pin[p[0]]=f(p[2],p[3])
        it=['symbol',['lib_id',Q('AC120:'+name)],['at',X,Y,rot]]+([['mirror',mir]] if mir else [])+[['unit',unit],['exclude_from_sim','no'],['in_bom','no' if d['power'] or name in('TP','HOLE','LUG','XFMR') else 'yes'],['on_board','no' if d['power'] else 'yes'],['dnp','yes' if dnp else 'no'],['uuid',Q(uid(s.file,'sym',ref,*([unit] if unit>1 else [])))]]
        two=len(d['pins'])==2 and not d['names'] and name not in('PWR_FLAG',)
        def pos(which,off):
            if two and rot%180==90: return (X,Y-(4.3 if which=='ref' else 2.3),None)
            a=d[which];return (X+a[0],Y-a[1],a[2])
        ra=pos('ref',0);va=pos('val',0)
        if refat: ra=(X+refat[0],Y+refat[1],refat[2] if len(refat)>2 else None)
        if valat: va=(X+valat[0],Y+valat[1],valat[2] if len(valat)>2 else None)
        if rot==180:
            fl=lambda t:(t[0],t[1],{'left':'right','right':'left'}.get(t[2],t[2]));ra=fl(ra);va=fl(va)
        ta=(0 if rot%180==0 else 90)
        hideval=name in('TP','HOLE') and False
        it.append(['property',Q('Reference'),Q(ref),['at',rnd(ra[0]),rnd(ra[1]),ta],eff(1.27,ra[2],hide=d['power'])])
        it.append(['property',Q('Value'),Q(value),['at',rnd(va[0]),rnd(va[1]),ta],eff(1.2 if not d['power'] else 1.1,va[2],hide=name in('PWR_FLAG','TP','HOLE'))])
        for k in('Footprint','Datasheet','Description'): it.append(['property',Q(k),Q(fields.get(k,'')),['at',X,Y,0],eff(1.27,hide=True)])
        for k,v in fields.items():
            if k not in('Footprint','Datasheet','Description'): it.append(['property',Q(k),Q(v),['at',X,Y,0],eff(1.27,hide=True)])
        for p in PINS: it.append(['pin',Q(p[0]),['uuid',Q(uid(s.file,ref,p[0]))]])
        s.items.append((it,(ref,unit)));s.pins.setdefault(ref,{}).update(pin)
        for k,v in pin.items(): s.atts.append(v)
        return pin
    def p(s,ref,x,y,rot=0,mir=None,**k):
        t=parts.T[parts.P[ref]];sy,val,fp,lc,mpn=t[:5]
        f={'Footprint':'AC120:'+fp}
        if lc: f['LCSC']=lc
        if mpn: f['MPN']=mpn
        if t[5]: f['Assembly']={'J':'JLCPCB','H':'Hand'}[t[5]]
        if sy=='TP': val=[n for n,q in parts.NET.items() if ref+'.1' in q][0]
        s.placed.append(ref);return s.sym(sy,ref,val,x,y,rot,mir,f,**k)
    def P(s,a):
        if isinstance(a,str): r,n=a.split('.');return s.pins[r][n]
        return rnd(a[0]*U),rnd(a[1]*U)
    def w(s,*pts,c='sig'):
        """connect points; 'v'/'h' before a point sets the first leg direction (default h)"""
        cur=None;mode='h'
        for a in pts:
            if a in('h','v'): mode=a;continue
            q=s.P(a)
            if cur is not None:
                if abs(cur[0]-q[0])>0.01 and abs(cur[1]-q[1])>0.01:
                    m=(q[0],cur[1]) if mode=='h' else (cur[0],q[1]);s._seg(cur,m,c);s._seg(m,q,c)
                else: s._seg(cur,q,c)
            cur=q;mode='h'
    def _seg(s,a,b,c):
        if a!=b: s.segs.append((a,b,c))
    def pw(s,net,at,up=None):
        s.pw_n+=1;x,y=s.P(at);return s.sym('PWR_'+net,f'#PWR{s.idx}{s.pw_n:02d}',net,x/U,y/U)
    def flag(s,at):
        s.pw_n+=1;x,y=s.P(at);s.sym('PWR_FLAG',f'#FLG{s.idx}{s.pw_n:02d}','PWR_FLAG',x/U,y/U)
    def down(s,at,net='SGND',d=1,c='gnd'):
        x,y=s.P(at);s.w((x/U,y/U),(x/U,y/U+d),c=c);s.pw(net,(x/U,y/U+d))
    def up(s,at,net,d=1,c='rail'):
        x,y=s.P(at);s.w((x/U,y/U),(x/U,y/U-d),c=c);s.pw(net,(x/U,y/U-d))
    def nc(s,*a):
        for q in a: s.items.append((['no_connect',['at',*s.P(q)],['uuid',Q(s._u('nc'))]],None));s.atts.append(s.P(q))
    def hl(s,name,at,side='l',shape='input',c=None):
        x,y=s.P(at);ang=180 if side=='l' else 0
        s.items.append((['hierarchical_label',Q(name),['shape',shape],['at',x,y,ang],eff(1.27,'right' if side=='l' else 'left'),['uuid',Q(s._u('hl'))]],None));s.atts.append((x,y))
        s.hls=getattr(s,'hls',{});s.hls[name]=(side,shape)
    def lab(s,name,at,rot=0,just='left bottom'):
        x,y=s.P(at);s.items.append((['label',Q(name),['at',x,y,rot],eff(1.27,just),['uuid',Q(s._u('lb'))]],None));s.atts.append((x,y))
    def note(s,x,y,t,size=1.35,bold=False,c=None):
        s.items.append((['text',Q(t),['exclude_from_sim','no'],['at',rnd(x*U),rnd(y*U),0],eff(size,'left top',bold=bold),['uuid',Q(s._u('tx'))]],None))
    def notes(s,x,y,lines,dy=2.2,size=1.35):
        for l in lines:
            if l.startswith('#'): y+=0.8;s.note(x,y,l[1:].strip(),1.7);y+=dy*1.15
            else:
                if l: s.note(x,y,l,size)
                y+=dy if l else dy*0.5
    def box(s,x0,y0,x1,y1,title=None):
        s.items.append((['rectangle',['start',rnd(x0*U),rnd(y0*U)],['end',rnd(x1*U),rnd(y1*U)],['stroke',['width',0.15],['type','default'],['color',*COL['box'],1]],['fill',['type','none']],['uuid',Q(s._u('bx'))]],None))
        if title: s.note(x0+1.2,y0+1.0,title,1.75,True)
    def sheet(s,child,x,y,w,h,pins):
        """pins: (name,side,row,shape)"""
        X,Y=x*U,y*U;pp=[]
        for nm,side,row,shape in pins:
            px=X if side=='l' else X+w*U;py=Y+row*U
            pp.append(['pin',Q(nm),shape,['at',rnd(px),rnd(py),180 if side=='l' else 0],['uuid',Q(uid(child.file,'pin',nm))],eff(1.27,'left' if side=='l' else 'right')]);s.pins.setdefault(child.name,{})[nm]=(rnd(px),rnd(py));s.atts.append((rnd(px),rnd(py)))
        it=['sheet',['at',rnd(X),rnd(Y)],['size',rnd(w*U),rnd(h*U)],['exclude_from_sim','no'],['in_bom','yes'],['on_board','yes'],['dnp','no'],['stroke',['width',0.2],['type','solid'],['color',44,84,92,1]],['fill',['color',238,244,245,1.0]],['uuid',Q(child.symuuid)],
            ['property',Q('Sheetname'),Q(child.name),['at',rnd(X+w*U/2),rnd(Y+h*U/2),0],eff(2.2)],['property',Q('Sheetfile'),Q(child.file),['at',rnd(X),rnd(Y+h*U+1.5),0],eff(1.0,'left top',hide=True)]]+pp+[['instances',['project',Q('PlasmaBridge_AC120'),['path',Q('/'+s.uuid),['page',Q(str(child.idx))]]]]]
        s.items.append((it,None));s.sheets.append(child)
    def write(s,folder,paths):
        import collections
        ends=collections.Counter();ek={}
        for a,b,c in s.segs:
            for q in(a,b): ends[q]+=1;ek[q]=c
        for q in set(s.atts): 
            if q in ends: ends[q]+=1
        pinset=set(s.atts);jn=[]
        def inside(q,a,b):
            if a[0]==b[0]==q[0]: return min(a[1],b[1])<q[1]<max(a[1],b[1])
            if a[1]==b[1]==q[1]: return min(a[0],b[0])<q[0]<max(a[0],b[0])
        cand=set(ends)|pinset
        for q in cand:
            thru=sum(1 for a,b,c in s.segs if inside(q,a,b));c=ends.get(q,0) if q in ends else (1 if q in pinset else 0)
            if (thru and c>=1) or c>=3: jn.append((q,ek.get(q) or next((c for a,b,c in s.segs if inside(q,a,b)),'sig')))
        lib=['lib_symbols']+[symlib.sexpr(SYM[n],'AC120:') for n in sorted(s.used)]
        o=['kicad_sch',['version','20260306'],['generator',Q('eeschema')],['generator_version',Q('10.0')],['uuid',Q(s.uuid)],(['paper',Q(s.paper)] if isinstance(s.paper,str) else ['paper',Q('User'),*s.paper]),
           ['title_block',['title',Q(s.title)],['date',Q('2026-12-23')],['rev',Q('B')],['company',Q('PlasmaBridge  •  mains supply for R5')]]+[['comment',i+1,Q(t)] for i,t in enumerate(s.comments)],lib]
        for q,c in sorted(set(jn)): o.append(['junction',['at',*q],['diameter',0],['color',*COL[c],1],['uuid',Q(uid(s.file,'j',q))]])
        for i,(a,b,c) in enumerate(s.segs): o.append(['wire',['pts',['xy',*a],['xy',*b]],['stroke',['width',W[c]],['type','default'],['color',*COL[c],1]],['uuid',Q(uid(s.file,'w',i))]])
        for it,ref in s.items:
            if ref: it=it+[['instances',['project',Q('PlasmaBridge_AC120'),['path',Q(paths[s.file]),['reference',Q(ref[0])],['unit',ref[1]]]]]]
            o.append(it)
        if s.root: o.append(['sheet_instances',['path',Q('/'),['page',Q('1')]]])
        o.append(['embedded_fonts','no']);open(f'{folder}/{s.file}','w').write(dump(o)+'\n')
