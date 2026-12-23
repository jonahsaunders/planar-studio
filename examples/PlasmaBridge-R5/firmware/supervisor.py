"""PlasmaBridge R5 supervisor. The UC3846 owns the current loop; this code sequences it. Runs unchanged on a PC for the tests."""
IDLE,STRIKE,ARC,RAMP,WAIT,FAULT='IDLE','STRIKE','ARC','RAMP','WAIT','FAULT'

I_MIN,I_MAX=0.3,3.0        # A, regulated range
P_MAX=500.0                # W, output power ceiling
PI_MAX=900.0               # W*A, power times current. Loss in the T1 winding follows it, about 11 mW per W*A: 500 W to 1.8 A, 300 W at 3 A
I_STRIKE=1.5               # A, setpoint while the arc forms
VX_ARC,I_ARC=450.0,0.3     # arc present below this voltage and above this current
T_ARC=5                    # ms of both before K1 opens
T_LOST,I_LOST=2,0.1        # ms below this current means the arc is gone
T_STRIKE,T_WAIT,N_TRY=1000,4000,5
VX_TRIP,T_TRIP=1650.0,2    # V, ms
I_TRIP=3.6                 # A
TEMP_TRIP,TEMP_FAN=85.0,40.0
RAMP=0.002                 # A per ms
USB_OK=False               # True only with an isolated USB cable: the port ties the output return to the computer's ground


class Supervisor:
    """io provides: imon() vx() hv() temp() estop() enable() usb(), and iset(a) run(b) gate(b) relay(b) fan(x) leds(a,b,c)."""

    def __init__(self,io):
        self.io=io;self.req=1.0;self.host=False;self.fault='';self.state=IDLE
        self.t=self.tries=self.n_arc=self.n_lost=self.n_trip=0;self.i=self.v=self.h=0.0;self.set=0.0;self.last_en=False
        self.off()

    def off(self):
        io=self.io;io.run(False);io.gate(False);io.relay(False);io.iset(0);self.set=0.0

    def go(self,s): self.state=s;self.t=0;self.n_arc=self.n_lost=self.n_trip=0

    def trip(self,why): self.off();self.host=False;self.fault=why;self.go(FAULT)

    def strike(self):
        io=self.io;self.go(STRIKE);self.set=max(I_STRIKE,self.req);io.iset(self.set);io.relay(True);io.gate(True);io.run(True)

    def command(self,line):
        w=line.strip().upper().split()
        if not w: return ''
        if w[0]=='SET' and len(w)==2:
            try: a=float(w[1])
            except ValueError: return 'ERR number'
            if not I_MIN<=a<=I_MAX: return 'ERR range %.1f to %.1f A'%(I_MIN,I_MAX)
            self.req=a;return 'OK'
        if w[0]=='START':
            if self.state==FAULT: return 'ERR fault '+self.fault
            if self.io.usb() and not USB_OK: return 'ERR unplug USB'
            self.host=True;return 'OK'
        if w[0]=='STOP': self.host=False;self.off();self.go(IDLE);self.last_en=True;return 'OK'
        if w[0]=='CLR':
            if self.state==FAULT and self.io.estop(): self.fault='';self.tries=0;self.host=False;self.last_en=True;self.go(IDLE);return 'OK'
            return 'ERR estop open' if not self.io.estop() else 'OK'
        if w[0]=='STAT': return self.telemetry()
        return 'ERR command'

    def telemetry(self):
        return '%s I=%.3f VX=%.0f HV=%.0f SET=%.2f T=%.1f TRY=%d %s'%(self.state,self.i,self.v,self.h,self.set,self.io.temp(),self.tries,self.fault)

    def tick(self):
        """Call once per millisecond."""
        io=self.io;self.i,self.v,self.h=io.imon(),io.vx(),io.hv();self.t+=1;tc=io.temp();en=io.enable()
        start=self.host or (en and not self.last_en)
        if not en: self.last_en=False
        load=self.v*self.i*self.i/PI_MAX if self.state in(ARC,RAMP) else 0.0      # the sensor is far from T1, so the load drives the fan too
        io.fan(min(1.0,max(0.35 if self.state not in(IDLE,FAULT) else 0.0,(tc-TEMP_FAN)/25.0,load)))
        io.leds(self.state in(ARC,RAMP),self.state in(STRIKE,WAIT),self.state==FAULT)
        if self.state==FAULT: return
        if not io.estop(): return self.trip('ESTOP')
        if tc>TEMP_TRIP: return self.trip('TEMP')
        live=self.state in(STRIKE,ARC,RAMP)
        if io.usb() and not USB_OK and (live or self.state==WAIT or start): return self.trip('USB')
        self.n_trip=self.n_trip+1 if live and (self.v>VX_TRIP or self.i>I_TRIP) else 0
        if self.n_trip>=T_TRIP: return self.trip('VX' if self.v>VX_TRIP else 'CURRENT')
        if live and not (self.host or en): self.off();return self.go(IDLE)       # local enable released
        if self.state==IDLE:
            if start: self.last_en=en;self.tries=0;self.strike()
        elif self.state==STRIKE:
            self.n_arc=self.n_arc+1 if self.v<VX_ARC and self.i>I_ARC else 0
            if self.n_arc>=T_ARC: io.relay(False);self.tries=0;self.go(RAMP)
            elif self.t>=T_STRIKE:
                self.off();self.tries+=1
                if self.tries>N_TRY: self.trip('NO ARC')
                else: self.go(WAIT)
        elif self.state==WAIT:
            if not (self.host or en): self.go(IDLE)
            elif self.t>=T_WAIT: self.strike()
        else:
            self.n_lost=self.n_lost+1 if self.i<I_LOST else 0
            if self.n_lost>=T_LOST: return self.strike()
            v=max(self.v,1.0);goal=min(self.req,P_MAX/v,(PI_MAX/v)**.5);d=goal-self.set
            if abs(d)>RAMP: self.set+=RAMP if d>0 else -RAMP
            else: self.set=goal;self.state=ARC
            if self.state==ARC and abs(goal-self.set)>RAMP: self.state=RAMP
            io.iset(self.set)
