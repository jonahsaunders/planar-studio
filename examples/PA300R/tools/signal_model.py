"""Create a low-voltage SPICE model from the routed board pin report. No device I/O."""
from pathlib import Path
import ctypes as ct, sys, csv, os, shutil
root=Path(__file__).resolve().parents[1]
review=root/'01-Interface'/'review'
def csvrows(path):
    with path.open(encoding='utf8',newline='') as fp:return list(csv.DictReader(fp))

def circuit():
    pins={x['Pin']:x['Net'] for x in csvrows(review/'pins.csv')}
    model=['PA300R low-voltage regression - generic linear op amp, no instrument or load',
           '* 100k open loop gain, one 10 Hz pole, ideal output. No rail or fault model.',
           '.subckt bufferplus plus minus output','Eopen inner 0 plus minus 100000',
           'Rdom inner pole 1k','Cdom pole 0 15.9154943u','Edrive output 0 pole 0 1','.ends bufferplus',
           'Vref REF25 0 2.5','V5s V5 0 5','Vreq VREQ 0 pulse(0 2.5 100u 10u 10u 1m 3m)',
           'Vireq IREQ 0 pulse(0 2.5 200u 10u 10u 1m 3m)',
           'RsourceV VPROG 0 1meg','RsourceI IPROG 0 1meg',
           'Vsimv smv 0 pulse(0 4 300u 1u 1u 1m 3m)','Rvm smv VMON 100',
           'Vsimi smi 0 pulse(0 3 400u 1u 1u 1m 3m)','Rim smi IMON 100',
           'RcaptureV VADC 0 1meg','RcaptureI IADC 0 1meg']
    def node(r,i):
        n=pins[r+'.'+str(i)]
        return '0' if n=='GND' else n
    for x in csvrows(review/'population.csv'):
        r=x['Reference']
        if r[0] in 'RC' and r!='R21':model.append(' '.join([r,node(r,1),node(r,2),x['Value'].replace('4k7','4.7k')]))
    for part in ['U2','U3']:
        for nm,idx in [('A',[3,2,1]),('B',[5,6,7])]:
            model.append(' '.join(['X'+part+nm]+[node(part,i) for i in idx]+['bufferplus']))
    model+=['.tran 0.2u 2m','.end']
    return model

def run(model):
    # The user may specify the path to the shared ngspice library as the first argument.
    lib=Path(sys.argv[1]) if len(sys.argv)>1 else Path(shutil.which('kicad-cli')).with_name('ngspice.dll')
    if os.name=='nt':os.add_dll_directory(str(lib.resolve().parent))
    spice=ct.CDLL(str(lib.resolve()))
    msg=ct.CFUNCTYPE(ct.c_int,ct.c_char_p,ct.c_int,ct.c_void_p)
    messages=[]
    @msg
    def echo(s,id,data):
        messages.append(s.decode(errors='replace'))
        return 0
    spice.ngSpice_Init(echo,None,None,None,None,None,None)
    spice.ngSpice_Command(b'set nomoremode')
    circuit=(ct.c_char_p*(len(model)+1))(*[s.encode() for s in model],None)
    if spice.ngSpice_Circ(circuit) or spice.ngSpice_Command(b'run'):raise ValueError(messages[-10:])
    class Vec(ct.Structure):
        _fields_=[('name',ct.c_char_p),('type',ct.c_int),('flags',ct.c_short),('real',ct.POINTER(ct.c_double)),('cplx',ct.c_void_p),('size',ct.c_int)]
    spice.ngGet_Vec_Info.restype=ct.POINTER(Vec)
    def values(key):
        ptr=spice.ngGet_Vec_Info(key.encode())
        if not ptr:raise ValueError((key,messages[-12:]))
        v=ptr.contents
        return list(v.real[:v.size])
    time=values('time')
    data={k:values(k) for k in ['vprog','iprog','vadc','iadc']}
    if time[-1]<.001999:raise ValueError(messages[-10:])
    def sample(us,k):return data[k][min(range(len(time)),key=lambda i:abs(time[i]*1e6-us))]
    def verify(us,k,y,tol):
        actual=sample(us,k)
        if abs(y-actual)>tol:raise ValueError((us,k,actual,y))
    for k in data:
        verify(50,k,0,.001);verify(1980,k,0,.001)
    verify(150,'vprog',4.320507,.001);verify(150,'iprog',0,.001)
    verify(260,'iprog',2.022067,.001);verify(950,'vadc',1.9988,.001);verify(950,'iadc',1.4991,.001)
    verify(350,'vadc',1.25,.025);verify(350,'iadc',0,.001)
    with (root/'simulation'/'response.csv').open('w',newline='',encoding='utf8') as f:
        tab=csv.writer(f,lineterminator='\n');tab.writerow(['time_us']+[k+'_V' for k in data])
        for us in range(0,2001,5):tab.writerow([us]+[round(sample(us,k),6) for k in data])
    return {k:round(sample(950,k),6) for k in data}

if __name__=='__main__':
    d=root/'simulation'
    d.mkdir(exist_ok=True)
    model=circuit()
    (d/'signal.cir').write_text('\n'.join(model)+'\n',encoding='utf8',newline='\n')
    print('Generic linear model at 950 us',run(model))
