"""Run the dial on the onboard CH340N serial port. An explicit flag enables torque."""
import argparse,sys,time
def events(mode,now,then):
    if mode not in ('v','e','w'):return 0
    # Hysteresis is provided by the physical detent in v/e modes.
    return max(-8,min(8,now-then))
def main():
    import serial
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('port')
    ap.add_argument('mode',choices=['raw','calibrate','read','volume','edit','spring','wheel','timer','lock'])
    ap.add_argument('--arm',action='store_true',help='allow alignment and torque with the rotor free')
    ap.add_argument('--keys',action='store_true',help='send media, arrow or wheel events to the active desktop')
    ap.add_argument('--marker',type=int,choices=range(10),default=1,help='strong edit detent interval in turns, 0 disables')
    ap.add_argument('--drag',choices=['light','heavy'],default='light')
    a=ap.parse_args()
    if a.mode not in ('read','raw','calibrate') and not a.arm:ap.error('drive requires --arm')
    if a.keys:
        from pynput.keyboard import Key,Controller
        from pynput.mouse import Controller as Mouse
        keyboard,mouse=Controller(),Mouse()
    with serial.Serial(a.port,115200,timeout=.06,write_timeout=.1) as ser:
        time.sleep(.3)
        ser.write(b'x');time.sleep(.12);ser.reset_input_buffer()
        try:
            if a.mode=='calibrate':
                ser.write(b'c')
                if ser.readline().strip()!=b'TURN':sys.exit('No calibration acknowledgement')
                input('With torque off, turn the grip slowly through at least one complete turn, then press Enter. ')
                ser.write(b'k')
                if ser.readline().strip()!=b'CALIBRATED':sys.exit('Sweep rejected. Check the four raw ADC values.')
                print('Calibrated until reset.')
                return
            if a.mode in ('read','raw'):
                while True:
                    ser.write(b'?' if a.mode=='read' else b'r')
                    print(ser.readline().decode().strip(),flush=True)
                    time.sleep(.06)
            ser.write(b'a')
            deadline=time.monotonic()+3
            while time.monotonic()<deadline:
                s=ser.readline().strip()
                if s==b'ALIGNED':break
                if s:sys.exit('Calibration halted: '+s.decode())
            else:sys.exit('No calibration response')
            mode=a.mode[0]
            ser.write((str(a.marker)+('+' if a.drag=='heavy' else '-')+mode).encode())
            last=0;ping=0;seen=time.monotonic()
            while True:
                now=time.monotonic()
                if now-seen>1:sys.exit('Telemetry lost')
                if now-ping>.15:ser.write(b'.');ping=now
                line=ser.readline().decode().strip()
                if not line:continue
                parts=line.split(',')
                if len(parts)!=4 or parts[0]!=mode:print(line);return
                pos=int(parts[1]);seen=time.monotonic()
                count=events(mode,pos,last);last=pos
                if a.keys and count:
                    if mode=='w':mouse.scroll(0,count)
                    else:
                        keys=(Key.media_volume_up,Key.media_volume_down) if mode=='v' else (Key.right,Key.left)
                        for _ in range(abs(count)):keyboard.tap(keys[int(count<0)])
                print(line,end='\r',flush=True)
        finally:
            ser.write(b'x')
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:pass
