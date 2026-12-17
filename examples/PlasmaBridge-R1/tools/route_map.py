"""Draw four registered before and after pairs from saved copper. No external web assets."""
import json,math
from compare_routes import root,baseline,out,focus,xy,net,k
def draw():
    b=k.LoadBoard(str(root/'PlasmaBridge_R1.kicad_pcb'))
    before=json.loads((baseline/'S7J-tracks.json').read_text())['focus']
    after={}
    for t in b.GetTracks():
        v=isinstance(t,k.PCB_VIA)
        if not v and t.GetLayer()!=k.F_Cu and t.GetLayer()!=k.B_Cu:continue
        after.setdefault(net(t),[]).append(('via' if v else b.GetLayerName(t.GetLayer()),*xy(t.GetStart()),*xy(t.GetEnd()),k.ToMM(t.GetWidth(k.F_Cu) if v else t.GetWidth()),k.ToMM(t.GetDrillValue()) if v else 0))
    pads=[]
    for f in b.GetFootprints():
        for p in f.Pads():
            bb=p.GetBoundingBox()
            pads.append((net(p),*xy(bb.GetOrigin()),*xy(bb.GetEnd())))
    W,H=1200,1910
    paper='#f5f6f4';ink='#112838';muted='#4e6472';aqua='#4ee8cc';gold='#ffba5f';slate='#132838'
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><title>PlasmaBridge R1 routing compared to S7J</title>']
    put=svg.append
    def rect(x,y,w,h,c,r=0):
        put(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}" rx="{r}"/>')
    def label(x,y,s,size,c=ink,weight=400,anchor='start'):
        put(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{c}">{s}</text>')
    rect(0,0,W,H,paper)
    label(44,54,'PLANAR STUDIO     /     ROUTING REVIEW',19,'#006c61',700)
    label(1156,54,'ENGINEERING HOLD',18,'#983f26',700,'end')
    label(43,117,'PlasmaBridge R1',56,ink,700)
    label(44,159,'12 nets edited     /     15 vias removed     /     18.10 mm less routed copper',25)
    label(44,205,'S7J    /    Original',20,muted,700)
    label(610,205,'R1    /    Revised',20,muted,700)
    cases=[
      ('ADC inputs','ADC_I','ADC_V',21.4,37.47,8.2,'Both inputs stay on the front above DGND. Four vias removed.'),
      ('U7 fanout','B_AH','TEST_N',15.9,69.37,11,'Four vias removed. The test connection gains 3.58 mm.'),
      ('Flyback current sense','FX1_SH','FX1_GATE',269.95,336.2,12.7,'The same edit removes two vias in each of three channels.'),
      ('Monitor inputs','H_SENSE','H_HIGH',125,212.35,22.5,'U116 and U117 now connect on the front. One via removed.')]
    for i,(title,n1,n2,cx,cy,h,note) in enumerate(cases):
        y=224+i*395
        rect(44,y,1112,1,'#cbd4d4')
        label(44,y+36,title,25,ink,700)
        label(1156,y+35,note,19,muted,400,'end')
        for side in (0,1):
            x=44+side*566;w=546;hh=326;top=y+53;s=hh/h
            rect(x,top,w,hh,slate,9)
            key='p%d%d'%(i,side)
            put(f'<defs><clipPath id="{key}"><rect x="{x}" y="{top}" width="{w}" height="{hh}" rx="9"/></clipPath></defs><g clip-path="url(#{key})">')
            def X(u):return round(x+w*.5+(u-cx)*s,2)
            def Y(v):return round(top+hh*.5+(v-cy)*s,2)
            def show(l,t,r,b):return X(max(l,r))>=x-30 and X(min(l,r))<=x+w+30 and Y(max(t,b))>=top-30 and Y(min(t,b))<=top+hh+30
            def color(n):return {n1:aqua,n2:gold}.get(n,'#415768')
            dataset=after if side else {**after,**before}
            for n,l,t,r,bt in pads:
                if show(l,t,r,bt):
                    rect(X(l),Y(t),round((r-l)*s,2),round((bt-t)*s,2),{n1:'#217c77',n2:'#9b6839'}.get(n,'#354a5a'),3)
            for layer in ('F.Cu','B.Cu','via'):
                for n in sorted(dataset,key=lambda n:n in (n1,n2)):
                    for la,l,t,r,bt,width,drill in dataset[n]:
                        if la!=layer or not show(l,t,r,bt):continue
                        if la=='via':
                            put(f'<circle cx="{X(l)}" cy="{Y(t)}" r="{width*s/2:.2f}" fill="{color(n)}"/><circle cx="{X(l)}" cy="{Y(t)}" r="{drill*s/2:.2f}" fill="{slate}"/>')
                        elif la=='F.Cu' or n in (n1,n2):
                            dash='stroke-dasharray="6 9" ' if la=='B.Cu' else ''
                            put(f'<path d="M {X(l)} {Y(t)} L {X(r)} {Y(bt)}" stroke="{color(n)}" stroke-width="{width*s:.2f}" stroke-linecap="round" {dash}/>')
            put('</g>')
            rect(x+9,top+10,129,62,'#0c1c28',5)
            for j,(n,clr) in enumerate([(n1,aqua),(n2,gold)]):
                rect(x+20,top+26+j*25,10,10,clr,3)
                label(x+39,top+37+j*25,n,16,clr,700)
    label(44,1835,'Solid lines show front copper. Dashes show the selected rear traces. Rings mark vias.',21,ink,700)
    label(44,1873,'Paired views use matching scales. Pad outlines are simplified. Inspect the KiCad board for exact clearances.',19,muted)
    put('</svg>')
    (out/'routes.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')
if __name__=='__main__':draw()
