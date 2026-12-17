"""Generate the read-only OSCAR reference workspace and synthetic parser check."""
import base64
import json
from html import escape
from math import exp,sin
from pathlib import Path
from damped_study import verify
from mfg_board import OUT,DEST
from parts import require,rows,save

SOURCE=Path(__file__).parent
DOC=DEST/'oscar'
PUB='https://ntrs.nasa.gov/citations/'
EVIDENCE=[
 ('NASA overview','https://www.nasa.gov/oscar-orbital-syngas-commodity-augmentation-reactor/','Thermal waste processing and separate flight histories'),
 ('Ground rig',PUB+'20190027619','Powering OSCAR, Figure 1 and heater controls. Six heaters on that rig, NI cDAQ and LabVIEW.'),
 ('Suborbital study',PUB+'20220009118','Pitts et al., ICES 2022. Section on data acquisition, Figure 4, Table 4 and conclusions.'),
 ('Technology comparison',PUB+'20220013937','NASA comparison, slides 10–11 and 23. 1.18 kW is a system figure.'),
 ('Ground scale-up',PUB+'20240004481','ICES 2024 logistics overview, section E, page 12. Ground concept as of October 2023.'),
 ('Induction research',PUB+'20210024446','Separate project objective. No interchangeable cartridge or plasma interface established.'),
 ('Oxygen review',PUB+'20070022345','Compatibility assessment guidance for oxygen components and systems.'),
 ('Material requirements','https://standards.nasa.gov/standard/nasa/nasa-std-6001','Check applicability with the responsible project authority.'),
 ('Workmanship','https://standards.nasa.gov/standard/NASA/NASA-STD-87396','NASA implementation requirements. No certification implied.'),
 ('Assembly route','https://jlcpcb.com/capabilities/pcb-assembly-capabilities','Single-board and panel dimensions and thickness differ.'),
 ('General PCB limits','https://jlcpcb.com/capabilities/Capabilities','Review 2 oz mask separation, pad width and holes.'),
 ('Panel handling','https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes','5 mm rail allowance is a planning assumption.')]
BOUNDARY=[
 ('System configuration','Ground rig, suborbital experiment or OSCAR-FS','Configuration ID, revision, drawings, rated operating environment','Program'),
 ('Heaters','Do not connect to R4M or infer a heater rating','Per-zone count, heater type, cold and hot impedance, supply, surge, duty, temperature limits, independent cutouts','Thermal'),
 ('Heater distribution','External approved equipment only','Branch protection, contact feedback, isolation, wiring, grounding, fail-safe energy removal and hazard analysis','Electrical'),
 ('Reactor temperature','Four exported temperatures for flight comparison','Sensor type, axial order, calibration, cold junction and uncertainty','Instrumentation'),
 ('Pressure','One exported pressure for a chosen location','Absolute or gauge basis, tap location, calibrated range, uncertainty and response time','Instrumentation'),
 ('Event and command','Time-aligned recorded flags only','Logic meaning, clock origin, command channel, actual state feedback and latency','Controls'),
 ('Measured power','Optional recorded V and A pair','Measurement boundary, DC or synchronized instantaneous signals, calibration, time alignment and bandwidth','Metrology'),
 ('Gas and solids','No conversion or gas-yield decision from electrical data','Independent analytical records, mass accounting, sampling basis and uncertainty','Process'),
 ('Oxygen and containment','No energized use or exposure','Materials, contamination, ignition, overpressure, thermal isolation, off-gas handling and independent safety review','Safety'),
 ('R4M power path','Unconnected. No approved load compatibility','Separate design and protection validation including T2, interruption latency and stored energy','Power electronics'),
 ('Qualification','Ground engineering only','Defined article, configuration control, applicable standards, supplier capability and verification evidence','Quality')]


def sample(out,work):
    data=[]
    # Illustrative low-energy sensor bench values only, unrelated to reactor settings.
    for i in range(241):
        t=i/4
        cmd=int(10<=t<33)
        temps=[]
        for j in range(4):
            tau=6+j*1.8
            temp=(4-j*.5)*(1-exp(-min(max(t-10,0),23)/tau))*exp(-max(t-33,0)/(tau*1.8))
            temps.append(round(21+j/10+temp+.03*sin(t/2+j),4))
        data.append(dict(time_s=t,event=int(8<=t<39),heater_cmd=cmd,pressure_kPa=round(101.3+.05*sin(t/5),4),
              **{f'tc{j+1}_C':v for j,v in enumerate(temps)},valid=1,heater_V=5*cmd,heater_A=.25*cmd))
    save(out/'synthetic.csv',data)
    (out/'headers.csv').write_text(','.join(data[0])+'\n')
    save(out/'interface-review.csv',[dict(item=a,boundary=b,required=c,owner=d,document_id='',revision='',
        reviewer='',status='OPEN') for a,b,c,d in BOUNDARY])
    save(out/'sources.csv',[dict(label=a,link=b,scope=c,reviewed='2026-12-17') for a,b,c in EVIDENCE])
    save(out/'pressure-observations.csv',[dict(campaign=a,environment=b,n=n,reported_spike_kPa=value,
       lab_sd_kPa=sd,source='ICES 2022-005 Table 4',scope='Historical only') for a,b,n,value,sd in [
       (1,'flight',1,291.,''),(1,'ground',3,324.3,25.6),(2,'flight',1,406.8,''),(2,'ground',3,501.9,15.9)]])


def report(out,work):
    template=(SOURCE/'oscar.html.in').read_text()
    controls=(SOURCE/'oscar_log.mjs').read_text().replace('export ','')
    def encode(obj):
        return json.dumps(obj,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    mapping={'__LOGIC__':controls,'__DEMO__':encode((DOC/'synthetic.csv').read_text()),
         '__PARTS__':encode(rows(OUT/'source-actions.csv')),'__VOLUME__':encode(rows(OUT/'volume.csv')),
         '__IMAGE__':base64.b64encode((OUT/'registration.png').read_bytes()).decode(),
         '__BASIS__':''.join(f'<li><a href="{escape(url)}">{escape(title)}</a> · {escape(scope)}</li>' for title,url,scope in EVIDENCE),
         '__REVIEW__':''.join(f'<tr><td>{escape(name)}</td><td>{escape(doc)}</td><td>{escape(who)}</td></tr>' for name,_,doc,who in BOUNDARY)}
    for key,value in mapping.items():
        require(template.count(key)==1,key)
        template=template.replace(key,value)
    (out/'index.html').write_text(template)


if __name__=='__main__':
    verify(sample,DOC)
    verify(report,OUT)
