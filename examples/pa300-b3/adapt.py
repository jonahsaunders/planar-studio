"""Build the B3 project from the archived B2 KiCad sources. Run in a disposable checkout."""
from pathlib import Path
import uuid,re,json,shutil,itertools
from decimal import Decimal
root=Path(__file__).resolve().parent
src=root.parent/'planar-plasma-300w'/'design'/'PA300'
dst=root/'design'/'PA300'
shutil.copytree(src,dst,dirs_exist_ok=True,ignore=shutil.ignore_patterns("XH*.step","JST_XH*","*.kicad_prl","*.lck"))
seq=itertools.count()
def uid():
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'PA300-B3-v1-'+str(next(seq))))
def renew(s):
    return re.sub(r'(?<=\(uuid ")[0-9a-f-]{36}',lambda _:uid(),s)
def save(name,text):
    (dst/name).write_text(text,encoding='utf8',newline='\n')
def get(name):
    return (src/name).read_text(encoding='utf8')
def block(s,ref,sch=False):
    ix=s.index('(property "Reference" "'+ref+'"')
    if sch:
        i=s.rindex('(symbol (lib_id ',0,ix)
        return s[i:s.index('\n',s.index('(instances',ix))]
    i=s.rindex('(footprint "',0,ix)
    return s[i:s.index('\n\t)',ix)+3]
def filters(s):
    add=iter(['MountingHole_3.2mm_M3_Pad SolderWire-1.5sqmm_1x01_D1.7mm_OD3.9mm','PA_SN','Wire_1x04_P2.50mm','Wire_1x06_P2.50mm'])
    s=re.sub(r'"Connector\*:\*_1x\?\?_\*"',lambda m:m[0][:-1]+' '+next(add)+'"',s)
    s=s.replace('Choke_* *Coil* Inductor_* L_*"','Choke_* *Coil* Inductor_* L_* PA_L"')
    return re.sub(r'(\(symbol "(?:Device:)?D_Schottky"[\s\S]*?ki_fp_filters" "[^"]+)"',r'\1 PA_TO247_2L"',s)
for lib in ('Connector_Generic.kicad_sym','Device.kicad_sym'):
    save(lib,filters(get(lib)))
sch=filters(get('PA300.kicad_sch'))
pcb=get('PA300.kicad_pcb')
def common(s):
    return (s.replace('B2','B3').replace('F L U X     /     B 2','F L U X     /     B 3')
            .replace('Yangjie','JSCJ').replace('C698728','C2924102')
            .replace('5V   G   EN   12V','5V   G   EN   15V').replace('340 V RUN','300 V TARGET')
            .replace('J4 is live. No user access.','J4 is live. Pin 4 requires regulated 15 V.')
            .replace('RC option, no plug','RC study only, keep empty'))
sch=common(sch)
pcb=common(pcb)
for ref in ['C2','C6']:
    def bypass(t):
        return t.replace('1u 50V','10u 25V').replace('CL31B105KBHNNNE','CL31B106KAHNNNE').replace('C1848','C14860')
    for_s=block(sch,ref,True)
    for_p=block(pcb,ref)
    sch=sch.replace(for_s,bypass(for_s))
    pcb=pcb.replace(for_p,bypass(for_p))

# R18 and R19 are on the low-potential side of the bootstrap diodes.
for y,yy,leg,ref,diode in [('59.69',40,'A','R18','D1'),('165.1',98,'B','R19','D2')]:
    def part(t):
        return t.replace('"R1"','"'+ref+'"').replace('4R7','2R2').replace('25121WJ047JT4E','25121WJ022JT4E').replace('C25489','C25480')
    sym=part(renew(block(sch,'R1',True)))
    sym=sym.replace('166.37','69.85').replace('57.15 90',f'{Decimal(y)-Decimal("7.62")} 90').replace('59.69 90',f'{Decimal(y)-Decimal("5.08")} 90').replace('64.77',y)
    symid=re.search(r'\(uuid "(.*?)"',sym)[1]
    old=f'(label "BIAS" (at 72.39 {y} 0)'
    assert old in sch
    sch=sch.replace(old,sym+'\n'+f'(wire (pts (xy 67.31 {y})(xy 55.88 {y}))(stroke(width 0)(type default))(uuid "{uid()}"))\n'
        +f'(label "BOOT_{leg}" (at 76.2 {y} 0) (effects (font (size 1.27 1.27)) (justify left bottom))(uuid "{uid()}"))\n'
        +f'(label "BIAS" (at 55.88 {y} 0)')
    fp=part(renew(block(pcb,'R1'))).replace('(at 101.5 42)',f'(at 83 {yy})')
    fp=fp.replace('/HO_A','/BIAS').replace('/GH_A','/BOOT_'+leg).replace('1c191681-b465-5264-ab45-8b97e12316ec',symid)
    pcb=pcb.replace('\n\t(footprint ', '\n\t'+fp+'\n\t(footprint ',1)
    d=block(pcb,diode)
    pcb=pcb.replace(d,d.replace('/BIAS','/BOOT_'+leg))
    vy=43.5 if yy==40 else 99
    pcb=pcb.replace(f'(at 88 {yy})\n\t\t(size 0.85)',f'(at 78.6 {vy})\n\t\t(size 0.85)')
    def trace(t):
        if '(net "/BIAS")' not in t[0]:return t[0]
        if f'(start 89.85 {yy})' in t[0]:return t[0].replace(f'(end 88 {yy})',f'(end 85.9625 {yy})').replace('/BIAS','/BOOT_'+leg)
        if f'(start 80.6 {yy})' in t[0] or f'(start 78.6 {yy+2})' in t[0]:return ''
        return t[0]
    pcb=re.sub(r'\(segment\n.*?\n\t\)',trace,pcb,flags=re.S)
    bend=80.0375 if yy==40 else 79.6
    ty=42.0625 if yy==40 else yy
    line=f'(segment (start 78.6 {vy})(end {bend} {ty})(width 0.65)(layer "F.Cu")(net "/BIAS")(uuid "{uid()}"))'
    line+=f'\n\t(segment (start {bend} {ty})(end 80.0375 {yy})(width 0.65)(layer "F.Cu")(net "/BIAS")(uuid "{uid()}"))'
    pcb=pcb.replace('\n\t(segment\n','\n\t'+line+'\n\t(segment\n',1)

def rect(x1,y1,x2,y2,layer,thick):
    return f'(fp_rect(start {x1} {y1})(end {x2} {y2})(stroke(width {thick})(type default))(fill no)(layer "{layer}")(uuid "{uid()}"))'
cyd='\n'.join(rect(-35,-53,35,53,layer,.05) for layer in ('F.CrtYd','B.CrtYd'))
tf=block(pcb,'T1')
pcb=pcb.replace(tf,tf.replace('(pad "1"',cyd+'\n(pad "1"'))
tp='PA.pretty/PA_T.kicad_mod'
save(tp,get(tp).replace('(pad "1"',cyd+'\n(pad "1"'))
# Retain pitch, pad shape, hole size, position, copper and pin numbers. Replace the
# unsupported 2 mm header fit with a solder termination and independent cable restraint.
for ref,n in [('J3',6),('J4',4)]:
    name=f'Wire_1x0{n}_P2.50mm'
    fname=f'JST_XH_B{n}B-XH-A_1x0{n}_P2.50mm_Vertical'
    value='CTRL_TAILS' if ref=='J3' else 'AUX_TAILS'
    def harness(t):
        t=t.replace(fname,name).replace(f'B{n}B-XH-A(LF)(SN)','').replace(f'B{n}B-XH-A',value)
        t=t.replace('"JST"','""').replace('"C144397"','""').replace('"C144395"','""')
        t=t.replace('(in_bom yes)','(in_bom no)').replace('(attr through_hole)','(attr through_hole exclude_from_pos_files exclude_from_bom)')
        t=re.sub(r'\(descr "JST.*?"\)','(descr "Insulated solder tails, external strain relief required")',t)
        return t.replace('connector JST XH vertical','solder tails').replace('connector/JST','PA300').replace(f'XH{n}.step',f'Tails{n}.step')
    a=block(sch,ref,True)
    sch=sch.replace(a,harness(a))
    b=block(pcb,ref)
    drawings='\n'.join([rect(-1.5,-1.65,(n-1)*2.5+1.5,1.65,'F.CrtYd',.05),
                       rect(-1.15,-1.3,(n-1)*2.5+1.15,1.3,'F.Fab',.1),
                       rect(-1.3,-1.48,(n-1)*2.5+1.3,1.48,'F.SilkS',.15),
                       f'(fp_line(start -1.6 -1.5)(end -1.6 1.5)(stroke(width 0.16)(type default))(layer "F.SilkS")(uuid "{uid()}"))'])
    def outline(t):
        t=harness(t)
        return t[:t.index('(fp_')]+drawings+'\n'+t[t.index('(pad "1"'):]
    pcb=pcb.replace(b,outline(b))
    save('PA.pretty/'+name+'.kicad_mod',outline(get('PA.pretty/'+fname+'.kicad_mod')))
save('PA300.kicad_sch',sch)
save('PA300.kicad_pcb',pcb)
pr=json.loads(get('PA300.kicad_pro'))
pr['board']['design_settings']['rule_severities']={k:'warning' for k in ['footprint_type_mismatch','missing_courtyard','track_endpoint_not_centered','track_not_centered_on_via','footprint_filters_mismatch']}
pr['erc']={'rule_severities':{k:'warning' for k in ['simulation_model_issue','single_global_label','four_way_junction','footprint_filter']}}
save('PA300.kicad_pro',json.dumps(pr,indent=2)+'\n')
