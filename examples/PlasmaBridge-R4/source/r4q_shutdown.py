"""R4Q synchronized shutdown evidence checks. No authority to operate or release."""
import csv
from hashlib import sha256
from math import isfinite
from parts import require

HEADER='time_ns,out_V,store_V,land_V,remote_V,L1_A,line_A,trip_request,source_open,load_open,latched,valid'
TERMS=('max_break_ns','max_source_ns','timing_uncertainty_ns','residual_V','residual_A',
       'residual_voltage_error_V','residual_current_error_A','terminal_peak_V','pretrigger_ns')


def parameters(c):
    require(all(type(c[k]) in (int,float) and 0<c[k]<1e18 and isfinite(c[k]) for k in TERMS),'Stop limits')
    require(all(type(c[k]) is int for k in TERMS[:3]+('pretrigger_ns',)),'Time units')
    require(c['residual_voltage_error_V']<c['residual_V']<=.1 and
            c['residual_current_error_A']<c['residual_A']<=.01,'Residual margin')
    require(c['terminal_peak_V']+c['voltage_uncertainty_V']<=325 and
            c['pretrigger_ns']>=7693,'Terminal or prehistory bound')


def assess(blob,signals,attempt,c,period,dt):
    require(sha256(blob).hexdigest()==attempt['shutdown_sha256'],'Shutdown identity')
    a=list(csv.reader(blob.decode('utf-8-sig').splitlines(),strict=True))
    require(a and a[0]==HEADER.split(',') and len(a)==len(signals)+1,'Stop schema or time coverage')
    rows=a[1:]
    digest=sha256()
    active=[]
    powers=[]
    peak=0.
    for n,(r,src) in enumerate(zip(rows,signals)):
        require(len(r)==12 and r[0]==src[0] and r[0].isascii() and r[0].isdigit() and
                int(r[0])==int(rows[0][0])+n*dt and int(r[0])<2**63 and
                all(v in ('0','1') for v in r[7:]) and r[11]=='1','Stop alignment or validity')
        values=tuple(map(float,r[1:7]))
        require(all(isfinite(v) for v in values),'Stop measurement')
        out,store,land,remote,filter_i,load_i=values
        require(0<=min(out,store) and max(out,store)<=c['bank_max_V'],'Stored voltage excursion')
        peak=max(peak,out,store)
        require(max(abs(land),abs(remote),abs(float(src[1])))<=c['terminal_peak_V'],'Terminal excursion')
        require(abs(remote-float(src[1]))<=c['voltage_uncertainty_V'],'Terminal disagreement')
        require(abs(filter_i)<=4 and abs(load_i)<=3.2 and abs(float(src[2]))<=3.2,'Current excursion')
        if r[7]=='1':
            active.append(n)
        powers.append(float(src[1])*float(src[2]))
        digest.update(str((int(r[0]),tuple(v or 0. for v in values),r[7:])).encode())
    require(peak<=attempt['bank_peak_V'],'Underreported bank voltage')
    require(active and active==list(range(active[0],len(rows))),'Missing or dropped stop')
    stop=active[0]
    require(stop>=period and stop*dt>=c['pretrigger_ns'],'Missing pre-trip cycle')
    if attempt['outcome']=='persistent':
        require(rows[stop-1][8:11]==['0','0','0'] and
                any(s[7]=='1' for s in signals[:stop]),'Missing pre-trip contact state or event')
    # Conservative positive energy. Reverse flow cannot cancel forward exposure.
    total=0.
    for n,power in enumerate(powers):
        require(isfinite(power),'Invalid terminal power')
        total+=max(0.,power)
        if n>=period:
            total-=max(0.,powers[n-period])
        if n>=period-1:
            require(total/period+c['power_uncertainty_W']<=300,'Forward cycle power')
    for k,key in [(8,'max_source_ns'),(9,'max_break_ns'),(10,'max_break_ns')]:
        first=next((n for n in range(stop,len(rows)) if rows[n][k]=='1'),None)
        require(first is not None and all(r[k]=='1' for r in rows[first:]),'Unconfirmed stop or retry')
        require((first-stop)*dt+dt+c['timing_uncertainty_ns']<=c[key],'Stop latency')
    quiet=(c['quiet_tail_ns']+dt-1)//dt+1
    require(len(rows)-quiet>stop,'No post-stop observation')
    for r,s in zip(rows[-quiet:],signals[-quiet:]):
        require(r[7:]==['1']*5,'Unlatched final state')
        require(max(abs(float(v)) for v in r[1:5]+[s[1]])+c['residual_voltage_error_V']<=c['residual_V']
                and max(abs(float(v)) for v in r[5:7]+[s[2]])+c['residual_current_error_A']<=c['residual_A'],
                'Residual voltage or current')
    return digest.hexdigest()
