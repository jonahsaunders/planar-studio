"""RP2040 on the PlasmaBridge board, MicroPython (the standard RPI_PICO build: same chip, crystal and 2 MB flash).
Hold BOOT, tap RESET, drop the MicroPython .uf2 on the USB drive that appears, then copy this file and supervisor.py."""
from machine import Pin,PWM,ADC,I2C,UART,WDT
import time
from supervisor import Supervisor

RUN,GATE,RLY=(Pin(n,Pin.OUT,value=0) for n in(20,18,12))
FAN=PWM(Pin(23));FAN.freq(25000);FAN.duty_u16(0)
ISET=PWM(Pin(19));ISET.freq(61000);ISET.duty_u16(0)
ESTOP,EN,USB=Pin(21,Pin.IN),Pin(24,Pin.IN),Pin(29,Pin.IN)
LED=[Pin(n,Pin.OUT,value=0) for n in(0,1,2)]
A_I,A_VX,A_HV=ADC(26),ADC(27),ADC(28)
I2=I2C(0,sda=Pin(8),scl=Pin(9),freq=100000)
U=UART(1,115200,tx=Pin(4),rx=Pin(5),invert=UART.INV_TX)      # Q10 inverts TX
VREF=3.3;K=VREF/65535
R_VX=501.0;R_HV=(240e6+68e3)/68e3


class IO:
    t_c=25.0
    def imon(self): return A_I.read_u16()*K
    def vx(self): return A_VX.read_u16()*K*R_VX
    def hv(self): return A_HV.read_u16()*K*R_HV
    def temp(self): return self.t_c
    def estop(self): return ESTOP.value()==1
    def enable(self): return EN.value()==1
    def usb(self): return USB.value()==1
    def iset(self,a): ISET.duty_u16(min(65535,max(0,int(a/VREF*65535))))
    def run(self,b): RUN.value(1 if b else 0)
    def gate(self,b): GATE.value(1 if b else 0)
    def relay(self,b): RLY.value(1 if b else 0)
    def fan(self,x): FAN.duty_u16(int(x*65535))
    def leds(self,a,b,c):
        for p,v in zip(LED,(a,b,c)): p.value(1 if v else 0)
    def read_temp(self):
        try: d=I2.readfrom_mem(0x48,0,2);r=(d[0]<<8|d[1])>>5;self.t_c=(r-2048 if r>1023 else r)*0.125
        except OSError: self.t_c=200.0          # a dead sensor stops the supply


io=IO();io.read_temp();s=Supervisor(io);wd=WDT(timeout=1000);buf=b'';n=0;t=time.ticks_us()
while True:
    while time.ticks_diff(time.ticks_us(),t)<1000: pass
    t=time.ticks_add(t,1000)
    if time.ticks_diff(time.ticks_us(),t)>5000: t=time.ticks_us()
    s.tick();wd.feed();n+=1
    if n%200==0: io.read_temp()
    if n%50==0 and s.state!='IDLE': U.write(s.telemetry()+'\n')
    if U.any():
        buf+=U.read()
        while b'\n' in buf:
            l,buf=buf.split(b'\n',1)
            try: r=s.command(l.decode())
            except UnicodeError: r='ERR text'
            if r: U.write(r+'\n')
        if len(buf)>80: buf=b''
