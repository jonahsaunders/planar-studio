"""Generate or check the isolated RFQ-HOLD evidence. No upload or procurement."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import pcbnew as k
import cam_review
from inspect_r4 import project
from parts import ROOT, DNP, index, population, require, rows, save
from quote_variant import NAME, OVERRIDES
from rail_screen import compare

DEST = ROOT/'review/purchase'
ARCHIVE = ROOT/'source/quote-sources.csv'
SOURCES = ROOT.parent/'plasmabridge-sourcing'


def snapshot():
    original = rows(SOURCES/'PlasmaBridge-R4-JLCPCB.csv')
    alternatives = index(rows(SOURCES/'stock-review.csv'),'References')
    data=[]
    for r in original:
        a=alternatives[r['References']]
        require(a['Checked']==r['Checked']=='2026-12-17' and a['Release']=='HOLD', 'Snapshot revision')
        data.append({**{key:r[key] for key in ['References','Manufacturer','MPN','JLCPCB','Minimum',
                                                'Status','Stock','Need_5','JLCPCB_link']},
                     **{key:a[key] for key in ['Decision','Source','Reviewed_MPN','Reviewed_code',
                                               'Shown_stock','Listing','Checked']}})
    return data


def native(cfg,work,pop,promoted=()):
    board = k.LoadBoard(str(ROOT/cfg['pcb']))
    require(board.HasVariant(NAME) and not board.GetCurrentVariant(),'Default selection must be unchanged')
    footprints={f.GetReference():f for f in board.GetFootprints()}
    require({r for r,f in footprints.items() if f.HasVariant(NAME)}==OVERRIDES.keys(), 'Variant references')
    for ref, edits in OVERRIDES.items():
        variant=footprints[ref].GetVariant(NAME)
        # KiCad drops redundant field overrides when a proposal becomes the default.
        if ref in promoted:
            part=footprints[ref]
            require(all(part.GetFieldText(a)==b==part.GetFieldValueForVariant(NAME,a)
                        for a,b in edits.items()),ref+' promoted value')
        else:
            require(all(variant.GetFieldValue(a)==b for a,b in edits.items()),ref+' override fields')
        require(
                not variant.GetDNP() and not variant.GetExcludedFromBOM() and
                not variant.GetExcludedFromPosFiles(), ref+' board override')
    for channel, ref in enumerate(('Q321','Q341','Q361'),1):
        f=footprints[ref]
        pads=sorted(f.Pads(),key=lambda p:p.GetNumber())
        require([(p.GetNumber(),p.GetNetname(),k.ToMM(p.GetDrillSize())) for p in pads]==
                [(str(n),f'/FX{channel}_{net}',(1.25,1.25)) for n,net in enumerate(('GATE','DRAIN','SH'),1)],
                ref+' lead assignment')
        x,y=k.ToMM(pads[1].GetPosition())
        require([(round(a-x,2),round(b-y,2)) for a,b in [k.ToMM(p.GetPosition()) for p in pads]]==
                [(-2.54,5.0),(0,0),(2.54,5.0)],ref+' formed lead offsets')
    def run(kind,sub,extra,suffix,opts):
        path=work/(sub+suffix)
        subprocess.run(['kicad-cli',kind,'export',sub,cfg['pcb' if kind=='pcb' else 'schematic'],
                        *extra,*opts,'-o',str(path)],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        return path
    def get(label,opts):
        bom=index(rows(run('sch','bom',['--fields','Reference,Value,MPN,Manufacturer,LCSC,DNP,Footprint'],
                           label+'.csv',opts)))
        pos=index(rows(run('pcb','pos',['--format','csv','--units','mm','--exclude-dnp',
                            '--use-drill-file-origin'],label+'.csv',opts)),'Ref')
        xml=ET.parse(run('sch','netlist',['--format','kicadxml'],label+'.xml',opts))
        nets=Counter((n.get('name'),c.get('ref'),c.get('pin')) for n in xml.findall('nets/net')
                     for c in n.findall('node'))
        require({c.get('ref') for c in xml.findall('components/comp')
                 if c.find('property[@name="dnp"]') is not None}==DNP,'DNP netlist drift')
        return bom,pos,nets
    default,initial,net=get('base',[])
    quote,position,variant_net=get('quote',['--variant',NAME])
    require(net and net==variant_net,'Connectivity differs between variants')
    require(default.keys()==quote.keys() and initial.keys()==position.keys() and
            not DNP & position.keys(),'Position list differs')
    for ref,r in default.items():
        require({**r,**OVERRIDES.get(ref,{})}==quote[ref], f'KiCad BOM change at {ref}')
    for ref,r in initial.items():
        expected={**r,'Val':OVERRIDES.get(ref,{}).get('Value',r['Val'])}
        require(expected==position[ref],ref+' location or value drift')
    active={ref:r for ref,r in quote.items() if not r['DNP']}
    require(active.keys()=={r for r,p in pop.items() if p['Process'] in
            ('SMT','THT','Finished choke','Magnetic subassembly')},'Active BOM coverage')
    require(all(position[r]['Val']==active[r]['Value'] for r,p in pop.items() if p['Process']=='SMT'),
            'Variant placement values differ')
    return active,len(net)


def observation(r,mpn,code):
    # Never infer identity from a package, a near match, a reel change or a generic diode string.
    if r['References']=='D1 D2':
        return ['','','','','','https://www.digikey.com/en/products/detail/taiwan-semiconductor-corporation/ES2J/7368180']
    if (r['References'] in ('D202','R367','J122','Q321 Q341 Q361') or r['Decision']=='Exact') and (
            r['Reviewed_MPN']==mpn and (r['Source']!='JLCPCB' or r['Reviewed_code']==code)):
        return [r['Source'],mpn,r['Reviewed_code'],r['Shown_stock'],'',r['Listing']]
    if r['Status'] in ('In stock','Short') and r['MPN']==mpn and r['JLCPCB']==code and code:
        return ['JLCPCB',mpn,code,r['Stock'],r['Minimum'],r['JLCPCB_link']]
    return ['','','','','',r['JLCPCB_link']]


def basket(active,pop,out):
    if (SOURCES/"stock-review.csv").is_file() and (SOURCES/"PlasmaBridge-R4-JLCPCB.csv").is_file():
        require(rows(ARCHIVE)==snapshot(),'Refresh the dated supply review before using changed observations')
    found=set()
    records=[]
    for r in rows(ARCHIVE):
        refs=r['References'].split()
        require(not found.intersection(refs) and len(set(refs))==len(refs),'Repeated reference')
        found.update(refs)
        first=active[refs[0]]
        pn,code=first['MPN'],first['LCSC']
        require(pn and pn!='HOLD-spec' and all(active[x]['MPN']==pn and active[x]['LCSC']==code
                and active[x]['Footprint']==pop[x]['Footprint'] for x in refs),'Unresolved group '+str(refs))
        makers={active[x]['Manufacturer'] for x in refs if active[x]['Manufacturer']}
        require(len(makers)<=1,'Manufacturer conflict within group')
        maker=next(iter(makers),r['Manufacturer'])
        require(maker,'Maker missing')
        qty=sum(int(pop[x]['Core_halves'] or 1) for x in refs)
        require(qty*5==int(r['Need_5']),'Five-board quantity changed')
        vendor,observed,sku,stock,minimum,link=observation(r,pn,code)
        link={'C35':'https://www.tdk-electronics.tdk.com/en/3191480/products/product-catalog/film-capacitors/capacitors-for-dc-link/search-results-deltacap-capacitors?so=%7B%22orderingCode%22%3A%22B32774P6225J000%22%7D',
              'R41':'https://www.ohmite.com/assets/images/res-hvc.pdf',
              'D8':'https://www.digikey.com/en/products/detail/littelfuse-inc/30KPA350A/11504403',
              'R101':'https://www.digikey.com/en/products/detail/vishay-dale/TNPW120643K0BEEA/1608038',
              'C210':'https://www.digikey.com/en/products/detail/tdk/C4532C0G2J103K160KA/3952212'}.get(refs[0],link)
        hint={'D1':'Taiwan Semiconductor only. TDD code removed.',
              'D202':'Jingdao candidate. Qualify pulse, clamp and polarity.',
              'Q321':'Quote only. Verify lead forming, tab, gate drive, loss, clamp and thermal margins.',
              'J122':'Confirm alternative code, reel and mating connector.',
              'R367':'22k candidate. Verify FX3 limits and dynamics.',
              'D8':'Hold exact 30KPA350A. No family substitution.',
              'C35':'Request exact TDK lot and lead tolerance.',
              'R41':'Request exact 4020 cut quantity, no 2512.',
              'Q201':'Verify ordering suffix before merging stock.',
              'U105':'Alternate reel excluded until assembly review.'}.get(refs[0],'')
        if not hint and not stock:
            hint='Exact supply evidence required. Do not use an alternate.'
        records.append({'Reference':','.join(refs),'Manufacturer':maker,'MPN':pn,'LCSC Part #':code,
                        'Qty':qty,'Five_board_need':qty*5,'Process':pop[refs[0]]['Process'],
                        'Footprints':' | '.join(sorted({active[x]['Footprint'] for x in refs})),
                        'Observation_source':vendor,'Observed_MPN':observed,'Observed_SKU':sku,
                        'Observed_stock':stock,'Known_minimum':minimum,'Review':hint,
                        'Reference_link':link,'Status':'RFQ ONLY - HOLD'})
    require(found==active.keys() and len(records)==95,'Full quote coverage')
    save(out/'quote-bom-HOLD.csv',records)
    subprocess.run(['node',str(ROOT/'source/quote_stock.mjs'),str(out)],check=True)
    result=json.loads((out/'coverage.json').read_text())
    special=[]
    for ref,p in pop.items():
        if p['Process'] in ('SMT','THT') and not p['Candidate code']:
            q=active[ref]
            special.append(dict(ref=ref,default=p['MPN'],quote=q['MPN'],maker=q['Manufacturer'],
                                code=q['LCSC'],route='Candidate code' if q['LCSC'] else 'Direct RFQ',
                                status='HOLD'))
    require(len(special)==21 and sum(bool(r['code']) for r in special)==11,'Gap accounting')
    save(out/'sourcing-gaps.csv',special)
    return records,result


def scope(out,records,result):
    response=[]
    def add(key,description,need,unit,reason):
        response.append(dict(ID=key,Description=description,Need=need,Unit=unit,Review=reason,
                             Supplier='',Quote_ID='',Quoted_quantity='',Unit_USD='',One_time_USD='',
                             Lead_days='',Valid_until='',Status='HOLD'))
    for r,status in zip(records,result['lines'],strict=True):
        require(status['refs']==r['Reference'].split(','),'Inventory row order')
        add(r['Reference'].split(',')[0],r['Manufacturer']+' '+r['MPN'],r['Five_board_need'],'piece',
            (r['Review'] or 'Confirm identity, packing and lead time')+' / archive '+status['observation'])
    for line in rows(ROOT/'BOM/unquoted-HOLD.csv'):
        add(line['MPN_or_ID'],line['Part_or_service'],int(line['Need_five']),
            'lot' if line['MPN_or_ID']=='TEST' else 'piece','No prior quote')
    for key,name,n in [('FAB','Bare panel including rails, ENIG, fill, cap and test',5),
                       ('SMT','Front assembly labor, feeders, stencil, U4 inspection',5),
                       ('THT','Through-hole assembly labor excluding magnetics',5),
                       ('QA','Unpowered inspection and QA documentation only',5),
                       ('FREIGHT','Freight, duties and tax itemization',1)]:
        add(key,name,n,'lot' if n==1 else 'board','No parts included here. Separate nonrecurring fees.')
    require(len(index(response,'ID'))==106,'Quote scope')
    save(out/'vendor-response.csv',response)


def render(out,records,result):
    parts=[]
    for r,ob in zip(records,result['lines'],strict=True):
        parts.append(dict(ref=r['Reference'],description=r['Manufacturer']+' '+r['MPN'],
                          code=r['LCSC Part #'],vendor=r['Observation_source'],url=r['Reference_link'],
                          changed=bool(OVERRIDES.keys() & set(r['Reference'].split(','))),
                          need=r['Five_board_need'],qty=r['Observed_stock'],observation=ob['observation'],
                          note=r['Review'] or 'Confirm quantity, exact manufacturer and lead time.'))
    extras=[dict(ref=r['ID'],description=r['Description'],code='',vendor='',url='',changed=False,
                 need=r['Need']+' '+r['Unit'],qty='',observation='quote open',note=r['Review'])
            for r in rows(out/'vendor-response.csv')[95:]]
    require(len(parts)==95 and len(extras)==11 and sum(p['changed'] for p in parts)==7
            and (result['covered'],result['listed_short'],result['no_match'])==(84,3,8),
            'Update the fixed R4 report after reviewing changes')
    files={p:(out/p).read_text() for p in ('vendor-response.csv','quote-bom-HOLD.csv')}
    payload=json.dumps(dict(parts=parts,extra=extras,files=files),ensure_ascii=False,separators=(',',':'))
    template=(ROOT/'source/quotes.html.in').read_text()
    (out/'index.html').write_text(template.replace('/*DATA*/',payload.replace('<',r'\u003c')))


def build(work,out):
    cfg=project()
    pop=population()
    active, pins=native(cfg,work,pop)
    records,result=basket(active,pop,out)
    scope(out,records,result)
    render(out,records,result)
    rail=compare(out)
    cam=cam_review.audit(cfg['pcb'],work,out,pop)
    sources=[ROOT/cfg[x] for x in ('project','pcb','schematic')]+[ARCHIVE,ROOT/'BOM/Renco-population.csv',
             ROOT/'BOM/unquoted-HOLD.csv',ROOT/'magnetics/planars.json']
    summary=dict(status='HOLD',variant=NAME,inputs={str(p.relative_to(ROOT)):sha256(p.read_bytes()).hexdigest()
                 for p in sources},active_refs=len(active),matched_net_nodes=pins,
                 overrides=sorted(OVERRIDES),parts=len(records),units_for_five=sum(r['Five_board_need'] for r in records),
                 archived_supply={key:result[key] for key in ('covered','listed_short','no_match')},rail=rail,cam=cam)
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(NAME,summary['archived_supply'],cam['front_mask'],rail['candidate_V'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as folder:
        folder=Path(folder)
        out=folder/'purchase'
        out.mkdir()
        build(folder,out)
        if args.write:
            DEST.mkdir(exist_ok=True)
        for file in out.iterdir():
            if args.write:
                shutil.copyfile(file,DEST/file.name)
            else:
                require(file.read_bytes()==(DEST/file.name).read_bytes(),'Stale '+file.name)
