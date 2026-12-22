"""R4Q inhibited host replay. Compile two independent optimization levels, never flash."""
import ctypes as c
from hashlib import sha256
from itertools import combinations,product
import json
from pathlib import Path
import subprocess
from damped_study import verify
from parts import require,save
from r4q_board import SCH,DEST,OUT
import r4m_interlocks as safety
import protect_host

SOURCE=Path(__file__).with_name('r4q_inhibit.c')
ALL=(1<<29)-1
WORD=c.c_int32
U=c.c_uint32
FRAME=WORD*23


class State(c.Structure):
    _fields_=[('state',U),('quiet',U),('first',U),('current',U),('seen',U),('invalid',U),('last',U*6)]


def compile_monitor(work,opt):
    target=work/('monitor'+opt+'.so')
    subprocess.run(['gcc','-std=c11','-ffreestanding','-fPIC','-shared','-Wall','-Wextra',
                   '-Werror','-pedantic',opt,SOURCE,'-o',target],check=True)
    lib=c.CDLL(str(target))
    lib.init_monitor.argtypes=[c.POINTER(State)]
    lib.init_monitor.restype=None
    lib.observe_frame.argtypes=[c.POINTER(State),c.POINTER(WORD),c.c_size_t]
    lib.observe_frame.restype=U
    lib.check_silence.argtypes=[c.POINTER(State),U]
    lib.check_silence.restype=U
    return lib


def frame(n,patch=None):
    fields=[n,50*n,n,n,50*n,50*n,1,2,ALL,0,1,0,0]+[0]*10
    for idx,v in (patch or {}).items():
        fields[idx]=v
    return FRAME(*fields)


def vectors():
    yield 'missing',{},1
    yield 'truncated',{},1
    yield 'clock absent',{},256
    yield 'clock reversed',{},256
    for idx in range(6):
        yield 'clock frozen '+str(idx),{idx:frame(3)[idx]},2
        yield 'negative clock '+str(idx),{idx:-1},2
    for idx in (4,5):
        yield 'future '+str(idx),{idx:201},2
    yield 'overdue',{1:251,4:251,5:251},2
    yield 'same source',{7:1},4
    yield 'swapped',{6:2,7:1},4
    yield 'arm',{11:1},32
    yield 'arm plus reset',{11:1,12:1},32
    yield 'invalid reset',{12:-1},32
    yield 'unexpected diagnostic',{8:ALL|(1<<29)},8
    for n in (1,2):
        for bits in combinations(range(29),n):
            yield 'loss '+','.join(map(str,bits)),{8:ALL-sum(1<<i for i in bits)},8
    for command,test in product(range(32),(0,1)):
        if command or not test:
            yield 'commands '+str(command)+' test '+str(test),{9:command,10:test},16
    for idx in range(13,23):
        limit=10 if idx in (17,22) else 100
        for value in (-2**31,-limit-1,limit+1,2**31-1):
            yield f'sensor {idx} value {value}',{idx:value},64|128
        yield 'disagreement '+str(idx),{idx:limit//2+1},128
    yield 'consistent but charged',{14:300000,19:300000},64
    yield 'short still circulating',{17:411,22:411},64
    yield 'remote still charged',{16:308000,21:308000},64
    yield 'bad sensors and arm, active request',{8:0,9:16,11:1,13:300000},8|16|32|64|128


def exercise(lib):
    rows=[]
    for name,patch,expected in vectors():
        m=State()
        lib.init_monitor(m)
        def enter(n,reset=0):
            return lib.observe_frame(c.byref(m),frame(n,{12:reset}),23)
        require([enter(0),enter(1),enter(2,1),enter(3)]==[0,0,1,2],'Boot or manual acknowledgement')
        if expected==256:
            observed=lib.check_silence(c.byref(m),251 if name=='clock absent' else 149)
        else:
            observed=lib.observe_frame(c.byref(m),None if name=='missing' else frame(4,patch),
                                       22 if name=='truncated' else 23)
        require(observed==0 and m.first==m.current==expected,'Fault miss '+name)
        start=m.last[0]+1
        replay=[enter(start+i,reset) for i,reset in enumerate((1,1,0,1,0,0,1,1,0))]
        history=[0]*9 if expected & (2|4|256|512) else [0,0,0,0,0,0,1,1,2]
        require(replay==history and m.first==expected,'Reset history '+name)
        rows.append(dict(fault=name,frame_patch=json.dumps(patch,separators=(',',':')),
                     expected=expected,observed=m.first,history=''.join(map(str,replay)),
                     status='LATCHED' if m.invalid else 'INHIBITED'))
    return rows


def trial(out,work):
    require(len(safety.SUPERVISION)==29,'Revisit bit map')
    protect_host.trial(out,work,sheet=SCH)
    pins=safety.audit(out,work,DEST)
    locks,wiring=safety.replay(out)
    save(out/'diagnostic-bits.csv',[dict(bit=i,signal=n,path=label) for i,(n,label) in enumerate(safety.SUPERVISION.items())])
    a,b=[exercise(compile_monitor(work,opt)) for opt in ('-O0','-O2')]
    require(a==b and len(a)>500,'Optimization mismatch')
    save(out/'controller-vectors.csv',a)
    result=dict(status='HOLD',actuation=False,source_sha256=sha256(SOURCE.read_bytes()).hexdigest(),
                builds=['gcc -std=c11 -ffreestanding -O0','gcc -std=c11 -ffreestanding -O2'],
                vectors=len(a),pins=pins,lockouts=locks,wiring=wiring)
    (out/'control.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    verify(trial,OUT)
