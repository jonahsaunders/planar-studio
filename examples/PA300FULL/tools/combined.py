"""Check PA300FULL A2, without energizing hardware. Requires KiCad 10 and matching pcbnew."""
import itertools, json, math, re, sys, tempfile, zipfile
from pathlib import Path
from collections import Counter
import review as r
from review import ROOT, require, readcsv, table, cli
from cam_check import artwork
import interconnect
from system_check import step, checks, same

M = r.BOARDS[0]
G = ('02-GuardMonitor',194,86,4)
OUT = ROOT/'A2'
METAL = [(11,66),(86,118),(124,148),(164,183)]
RENAME = dict(J2='J22',U1='U14',U2='U15',R1='R36',R2='R37',R3='R38',C1='C22',D1='D2',Q1='Q2')

def board_pins(folder):
    return {x['Pin']:x['Net'] for x in readcsv(ROOT/folder/'review/pins.csv')}

def check_sources(board):
    folder = ROOT/board[0]
    file, = folder.glob('*.kicad_pcb')
    require(json.loads((folder/'.backplane.json').read_text())['project']==file.with_suffix('.kicad_pro').name,'Backplane')
    sch = file.with_suffix('.kicad_sch')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        cli('sch','erc','--exit-code-violations','-o',path/'erc.txt',sch)
        cli('pcb','drc','--schematic-parity','--refill-zones','--exit-code-violations','-o',path/'drc.txt',file)
        cli('sch','export','netlist','--format','kicadxml','-o',path/'nets.xml',sch)
        b = r.k.LoadBoard(str(file))
        live = r.netcheck(1 if board==M else 4,b,folder,path)
        require(live==board_pins(board[0]),'stale pin export')
        parts = list(b.GetFootprints())
        pop = {x['Reference']:x for x in readcsv(folder/'review/population.csv')}
        require(len(pop)==len(parts),'population length')
        for f in parts:
            row=pop[f.GetReference()]
            require((f.GetValue(),f.GetFPIDAsString(),f.IsDNP())==(row['Value'],row['Footprint'],row['Process']=='DNP'),f.GetReference())
        return live

def inherited(g):
    wanted={k:v for k,v in board_pins('02-Guard').items() if not k.startswith('J19.')}
    for key,value in board_pins('03-Head').items():
        name,no=key.split('.')
        if name in ('J1','J3'):continue
        new=RENAME[name]+'.'+no
        require(new not in wanted,new)
        wanted[new]={'P_COL':'MON_OK','P_EMIT':'EXT_OK'}.get(value,value)
    require(g==wanted,set(g.items())^set(wanted.items()))
    return len(wanted)

def harness(pins):
    link={}; domains={}
    for row in readcsv(OUT/'interfaces.csv'):
        for endpoint in row['CAD endpoints'].split():
            ref,name=endpoint.split('=')
            require(ref not in link and pins[ref]==name,endpoint)
            require(domains.setdefault((ref[0],name),row['Domain'])==row['Domain'],ref)
            link[ref]=row['Signal']
    expected={p for p in pins if p[2]=='J'}-{'M.J3.A8','M.J3.B8','M.J7.1','M.J7.2'}
    require(set(link)==expected|{'G.U15.3','G.U15.4'},'connector coverage')
    for signal,items in {
        'ENABLE_REQUEST':'M.J4.3 G.J8.1','P5':'M.J4.1 G.J12.1','P0':'M.J4.2 G.J9.1 G.J13.1 G.J21.3',
        'P15':'M.J4.4','P12':'G.J21.2','BANK_POS':'M.J5.1 G.J1.1 G.J2.1','BANK_RET':'M.J6.1 G.J3.1 G.J5.1',
        'PILOT_SEND':'G.J6.1','PILOT_RETURN':'G.J7.1','FAULT_MONITOR':'G.J18.6 G.U15.4',
        'HEAD_RETURN':'G.U15.3 G.J15.1','H5':'G.J22.1 G.J22.3','H0':'G.J22.2',
        'TEMP_OK':'G.J22.4 G.J22.5','FLOW_OK':'G.J22.6 G.J22.7','HEAD_HEALTH':'G.J22.8',
        'ISENSE':'M.J8.1','VSENSE':'M.J8.3','COMMON':'M.J8.2'
    }.items():
        require({k for k,v in link.items() if v==signal}==set(items.split()),signal)
    return len(expected)

def fault_screen(p):
    swaps=[('G.J22.1','G.J22.2'),('G.J22.8','G.J22.7'),('G.U15.3','G.U15.4'),
        ('M.J8.1','M.J8.3'),('G.J6.1','G.J7.1'),('M.J4.1','M.J4.4'),('M.J4.2','M.J8.2'),
        ('G.J21.1','G.J21.2'),('M.J4.4','G.J21.2'),('G.J20.2','G.J20.4')]
    for a,b in swaps:
        try:harness({**p,a:p[b],b:p[a]})
        except ValueError:continue
        raise ValueError('missed mutation '+a)
    n=0
    for v in itertools.product((0,1), repeat=len(checks)):
        for arm,prev,x,y in itertools.product((0,1),repeat=4):
            target=tuple(all(v) and (s or (arm and not prev)) for s in (x,y))
            require(step(p,v,arm,prev,(x,y))==(target,target),'latch error')
            n+=1
    good=[1]*len(checks)
    for i,name in enumerate(checks):
        bad=good.copy();bad[i]=0
        q=(0,0);prev=0
        for v,a,want in [(good,0,0),(good,1,1),(bad,1,0),(good,1,0),(good,0,0),(good,1,1)]:
            q,cmd=step(p,v,a,prev,q)
            require(cmd==(want,want),name);prev=a
    require(step(p,good,1,0,(0,0))[1]==(1,1),'undetected fault control')
    return dict(rejected_swaps=len(swaps),settled_states=n,held_arm_sequences=len(checks),
                unobserved=['bypassed cable contact','U15 C-E short','welded power path','false module healthy'])

def contacts():
    # G.J22 shorts between H nodes can bypass more than one remote contact.
    # Model continuity only. Never infer that a real short is harmless.
    nets=board_pins(G[0])
    node={i:nets['J22.'+str(i)] for i in range(1,9)}
    names=['temperature','flow','module']
    def returns(bits,short):
        paths=[(node[a],node[b]) for bit,(a,b) in zip(bits,[(3,4),(5,6),(7,8)]) if bit]+short
        seen={'H_5V'}
        for _ in range(len(paths)):
            for a,b in paths:
                if a in seen or b in seen:seen.update((a,b))
        return 'H_READY' in seen
    rows=[]
    for a,b in itertools.combinations([3,4,5,6,7,8],2):
        lost=[]
        for i in range(3):
            state=[True]*3
            state[i]=False
            require(not returns(state,[]),'missed open contact')
            if returns(state,[(node[a],node[b])]):lost.append(names[i])
        rows.append([a,b,node[a],node[b],' + '.join(lost) or 'none'])
    require(rows[4][-1]=='temperature + flow + module','complete bypass')
    table(OUT/'contact-faults.csv','J22 pin A|J22 pin B|Net A|Net B|Open contact masked by ideal short',rows)
    return dict(pairs_tested=len(rows),masking_pairs=sum(row[-1]!='none' for row in rows))

def wraps():
    folder=ROOT/G[0]
    pcb=next(folder.glob('*.kicad_pcb')).read_text(encoding='utf8')
    require('(edge_plating yes)' in pcb and '(copper_finish "ENIG")' in pcb,'edge finish')
    regions=Counter()
    for x1,x2 in METAL:
        for y1,y2 in [(-500000,800000),(85200000,86500000)]:
            regions[frozenset(itertools.product((x1*1000000,x2*1000000),(y1,y2)))]+=1
    with zipfile.ZipFile(folder/'review/CAM-HOLD.zip') as z:
        for layer in ('F_Cu','B_Cu','F_Mask','B_Mask','In1_Cu','In2_Cu'):
            name,=[n for n in z.namelist() if n.endswith('-'+layer+'.gbr')]
            g=z.read(name).decode()
            got=Counter()
            for block in re.findall(r'G36\*(.*?)G37\*',g,re.S):
                points=[(int(x),int(y)) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]\*',block)]
                if not any(y<0 or y>86000000 for x,y in points):continue
                require(len(points)==5 and points[0]==points[-1],layer+' edge region')
                got[frozenset(points)]+=1
            require(got==(Counter() if layer.startswith('In') else regions),layer+' wrap mismatch')
    table(OUT/'edge-map.csv','Board|Y mm|X start mm|X end mm|Length mm|Finish|Decision',
          [['G',y,a,b,b-a,'ENIG sidewall','HOLD'] for y in (0,86) for a,b in METAL])
    return dict(spans=regions.total(),total_mm=2*sum(b-a for a,b in METAL),fab_confirmed=False)

def parts():
    rows=[];gaps=[];fitted={}
    for code,board in [('M',M),('G',G)]:
        folder=ROOT/board[0]/'review'
        pop=readcsv(folder/'population.csv')
        fitted[code]={row['Reference']:row for row in pop}
        for x in pop:
            row=[code,x['Reference'],x['Process'],x['Value'],x['MPN'],x['Candidate code'],x['Footprint'],'HOLD']
            rows.append(row)
            if x['Process'] in ('SMT','THT') and not x['Candidate code']:gaps.append(row)
        want={x['Reference'] for x in pop if x['Process'] in ('SMT','THT')}
        actual=[x['Designator'] for x in readcsv(folder/'CPL-HOLD.csv')]
        bom=[j for x in readcsv(folder/'BOM-HOLD.csv') for j in x['Designator'].split(',')]
        require(Counter(actual)==Counter(bom)==Counter(want),code+' assembly lists')
    for name,content in [('parts',rows),('gaps',gaps)]:
        table(OUT/(name+'.csv'),'Board|Ref|Process|Value|MPN|Candidate|Footprint|Decision',content)
    stats=Counter(row[2] for row in rows)
    return fitted,dict(smt=stats['SMT'],tht=stats['THT'],unmatched=len(gaps),total_features=len(rows))

def power(p,t):
    for name,items in {
        'OUT_P':'M.L1.2 M.C35.1 M.C36.1 M.J5.1','RECT_N':'M.C35.2 M.C36.2 M.J6.1',
        'RECT_P':'M.L1.1','EXT_EN':'M.U8.2 M.J4.3 M.R49.1 M.R50.1',
        'PERMIT':'M.U8.4 M.U1.4 M.U2.4 M.U3.10 G.J8.1 G.R24.2',
        'ADC_I':'M.U4.43 M.R53.2 M.R55.1 M.C38.1','ADC_V':'M.U4.40 M.R54.2 M.R56.1 M.C39.1',
        'EXT_OK':'G.U15.3 G.U8.12 G.R29.1','MON_OK':'G.U15.4 G.J18.6',
        'H_VALID':'G.U14.2 G.Q2.1 G.R37.1','H_A':'G.R36.2 G.U15.1',
        'H_K':'G.D2.1 G.U15.2 G.Q2.3','H_READY':'G.R36.1 G.R38.1 G.J22.8',
        'COIL_N':'G.Q1.3 G.D1.2 G.J21.1','K_GATE':'G.R34.2 G.R35.1 G.Q1.1',
        'SOURCE_OK':'G.R25.2 G.R34.1 G.J10.1'}.items():same(p,items,name)
    require({k for k in p if k.startswith('M.L1.')}=={'M.L1.1','M.L1.2'},'reassess ignition')
    require({k for k,v in t['M'].items() if v['Process']=='DNP'}=={'J7','R31','R32','R33','R34'},'drive changes')
    require(all(t['M'][ref]['Value']=='2u2 630V' for ref in ('C35','C36')),'bank')
    for base in [1,8]:
        require([t['G']['R'+str(i)]['Value'] for i in range(base,base+7)]==['43k']*6+['2k'],'divider')
    trip=2.5*(6*43000+2000)/2000
    cases=[]
    for origin,ohms in [('KSC Fig 6',68),('KSC Fig 6',270),('legacy model',34),('legacy model',300),('legacy model',375)]:
        v=math.sqrt(300*ohms)
        cases.append([origin,ohms,round(v,3),round(v/ohms,4),round(trip-v,3),round(.5*4.4e-6*v*v,5),
                      'above nominal trip' if v>=trip else 'below nominal trip'])
    table(OUT/'loads.csv','Resistance source|Ohm|V at 300 W|A at 300 W|Trip minus V|Bank J|Ideal steady DC only',cases)
    z=375.5/130000/.001875
    first=300*(375/34)*(-math.expm1(-2*z))/(2*z)
    require(first>1000 and cases[-1][4]<0,'lost failure case')
    return dict(ideal_trip_V=trip,ideal_300W_intersection_ohm=round(trip**2/300,3),
                legacy_change_first_period_W=round(first,3),bank_at_340V_J=round(.5*4.4e-6*340**2,5),
                ignition_present=False,hardware_tested=False)

def main():
    if '--export' in sys.argv:
        r.BOARDS.append(G)
        r.review_board(len(r.BOARDS))
    result={'decision':'HOLD - not for build or power'}
    m=check_sources(M)
    g=check_sources(G)
    p={code+'.'+k:v for code,pins in [('G',g),('M',m)] for k,v in pins.items()}
    result['preserved_or_remapped_G_pins']=inherited(g)
    result['schematic_pins']=len(p)
    result['connector_pins']=harness(p)
    result['system_drawing_pins']=interconnect.check()
    require(result['system_drawing_pins']==result['connector_pins'],'drawing coverage')
    label_for_net={}
    for port,(net,label) in interconnect.contract().items():
        require(label_for_net.setdefault((port[0],net),label)==label,'split net '+net)
    result['logic']=fault_screen(p)
    result['contact_faults']=contacts()
    result['edges']=wraps()
    populations,result['population']=parts()
    result['power']=power(p,populations)
    result['CAM']={b[0]:artwork(*b) for b in [M,G]}
    data=json.dumps(result,indent=2)+'\n'
    (OUT/'checks.json').write_text(data,encoding='utf8',newline='\n')
    print(data)
if __name__=='__main__':main()
