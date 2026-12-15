"""Offline tests. Execute only on a host with Python 3.10 or later."""
import ast
import csv
from pathlib import Path
import runpy
import sys
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FIRMWARE = ROOT / "firmware"
WORDS = tuple(int(w, 16) for w in (ROOT/"checks/bridge.hex").read_text().split())


def encode():
    """Independent encoder for the fixed subset of MicroPython PIO used here."""
    tree = ast.parse((FIRMWARE/"pa300.py").read_text())
    routine = next(f for f in tree.body if getattr(f, "name", "")=="_bridge")
    labels = {}
    instructions = []
    for line in routine.body:
        fn = line.value.func.id
        args = [n.id if isinstance(n,ast.Name) else n.value for n in line.value.args]
        if fn=="label":
            labels[args[0]] = len(instructions)
        elif fn not in ("wrap_target","wrap"):
            instructions.append((fn,args))
    reg = {"x":1, "y":2, "pins":0, "isr":6, "osr":7}
    for op, args in instructions:
        if op in ("set","out"):
            yield (0xe000 if op=="set" else 0x6000) | reg[args[0]]<<5 | args[1]
        elif op=="mov":
            yield 0xa000 | reg[args[0]]<<5 | reg[args[1]]
        elif op=="jmp":
            cond = {"pin":6,"x_dec":2,"y_dec":4}[args[0]] if len(args)==2 else 0
            yield cond<<5 | labels[args[-1]]
        elif op=="nop":
            yield 0xa042
        elif op in ("push","pull") and args==["block"]:
            yield 0x8020 if op=="push" else 0x80a0
        else:
            raise ValueError((op,args))


def emulate(word, release=10**9):
    """Run one packet until the next low, blocking pull. Inputs are synchronized samples."""
    fifo = [] if word is None else [word]
    r = [0]*8
    pc = tick = 0
    changes, response = [(0,0)], []
    while tick < 300000:
        code = WORDS[pc]
        op, a, b = code>>13, (code>>5)&7, code&31
        pc = (pc+1)%len(WORDS)
        if code==0x80a0:
            if not fifo:
                return changes,response,r[0]
            r[7]=fifo.pop(0)
        elif code==0x8020:
            response.append(r[6])
            r[6]=0
        elif op==0:
            take = (a==0) or (a==6 and tick>=release)
            if a in (2,4):
                idx=a//2
                take=r[idx]!=0
                r[idx]=(r[idx]-1)&0xffffffff
            if take:
                pc=b
        elif op==3:
            r[a]=r[7]&((1<<b)-1)
            r[7]>>=b
        elif op==5:
            r[a]=r[b]
        elif op==7:
            r[a]=b
        else:
            raise ValueError(code)
        if r[0]!=changes[-1][1]:
            changes.append((tick,r[0]))
        tick+=1
    raise RuntimeError("did not stop")


class Pin:
    IN,OUT,PULL_UP=0,1,2
    levels={}
    contact=1
    def __init__(self, n, mode=None, pull=None, value=None):
        self.number=n
        if mode==self.OUT:
            self.levels[n]=value
    def value(self):
        if self.number!=6:
            raise RuntimeError("unexpected pin")
        return Pin.contact


class Machine:
    enabled=False
    words=[]
    mode="normal"
    def __init__(self, index, program=None, **kw):
        if index!=0:
            raise ValueError(index)
        if program is not None and (kw["freq"]!=-1 or kw["set_base"].number!=2 or kw["jmp_pin"].number!=6):
            raise ValueError(kw)
    def active(self, status):
        Machine.enabled=bool(status)
    def put(self, word):
        self.words.append(word)
        if self.mode=="interrupt":
            raise KeyboardInterrupt
        if self.mode=="release":
            Pin.contact=1
    def rx_fifo(self):
        return self.mode not in ("timeout","release")
    def get(self):
        return int(self.mode=="normal")


def application():
    def asm_pio(**kw):
        if kw!={"set_init":(2,)*4,"out_shiftdir":1}:
            raise ValueError(kw)
        return lambda f: f
    stubs={"machine":types.SimpleNamespace(Pin=Pin,freq=lambda:150000000),
           "rp2":types.SimpleNamespace(PIO=types.SimpleNamespace(OUT_LOW=2,SHIFT_RIGHT=1),
                                      asm_pio=asm_pio, StateMachine=Machine)}
    with patch.dict(sys.modules,stubs):
        return types.SimpleNamespace(**runpy.run_path(str(FIRMWARE/"pa300.py")))


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.p=application()
        self.p.burst.__globals__["time"]=types.SimpleNamespace(
            sleep_ms=lambda ms:None,ticks_us=iter(range(0,100000,5000)).__next__,ticks_diff=lambda a,b:a-b)
        Pin.levels={}
        Pin.contact=1
        Machine.enabled=False
        Machine.mode="normal"
        Machine.words=[]

    def quiet(self):
        self.assertFalse(Machine.enabled)
        self.assertEqual({p:v for p,v in Pin.levels.items() if p!=25},{2:0,3:0,4:0,5:0})

    def test_debug_gpio(self):
        self.p.led(True)
        self.assertEqual(Pin.levels,{25:1})
        self.p.led(False)
        self.assertEqual(Pin.levels,{25:0})
        self.assertFalse(Machine.words)
        self.assertFalse(Machine.enabled)

    def test_blink_and_interrupt(self):
        samples=[]
        clock=self.p.blink.__globals__["time"]
        clock.sleep_ms=lambda ms:samples.append((Pin.levels[25],ms))
        self.p.blink(3,50)
        self.assertEqual(samples,[(1,50),(0,50),(1,50),(0,50),(1,50)])
        self.assertEqual(Pin.levels,{25:0})
        def interrupt(ms):
            raise KeyboardInterrupt
        clock.sleep_ms=interrupt
        with self.assertRaises(KeyboardInterrupt):
            self.p.blink()
        self.assertEqual(Pin.levels,{25:0})
        self.assertFalse(Machine.words)

    def test_led_rejects_invalid_calls(self):
        for x in (0,1,"on",None):
            with self.assertRaises(ValueError):
                self.p.led(x)
        for pair in ((0,20),(11,50),(1,9),(1,1001),(True,50),(1,50.0)):
            with self.assertRaises(ValueError):
                self.p.blink(*pair)
        self.assertEqual(Pin.levels,{})

    def test_led_independent_of_bridge(self):
        self.p.led(True)
        Pin.contact=0
        self.p.burst(250,1)
        self.quiet()
        self.assertEqual(Pin.levels[25],1)

    def test_code(self):
        self.assertEqual(tuple(encode()),WORDS)
        self.assertEqual(len(WORDS),28)
        self.assertEqual(emulate(None),([(0,0)],[],0))

    def test_every_width(self):
        for p in range(50,801):
            trace,rx,final=emulate(self.p._pack(p,2))
            self.assertEqual((rx,final),([1],0))
            self.assertEqual([v for _,v in trace],[0,9,0,6,0,9,0,6,0])
            edges=[t for t,v in trace[1:]]
            width=round(577*p/1000) if p!=500 else 289
            self.assertEqual([edges[i+1]-edges[i] for i in range(0,8,2)],[width]*4)
            self.assertEqual([edges[i+2]-edges[i] for i in range(0,5,2)],[577]*3)
            self.assertGreaterEqual(577-width,115)

    def test_counts(self):
        for n in (1,8,127,128,255,256):
            changes,rx,end=emulate(self.p._pack(800,n))
            self.assertEqual((len(changes),rx,end),(4*n+1,[1],0))
            self.assertEqual(changes[-2][0]-changes[1][0],(2*n-1)*577)

    def test_contact_opens(self):
        # Test every possible release tick in the first two periods at maximum width.
        word=self.p._pack(800,3)
        for release in range(2320):
            trace,rx,end=emulate(word,release)
            self.assertEqual((rx,end),([0],0))
            self.assertTrue(all(t<=release for t,v in trace if v))
            self.assertLessEqual(trace[-1][0],release+462)

    def test_reject(self):
        for p,c in [(0,1),(49,1),(801,1),(50,0),(100,257),(True,1),(60,True),(60.0,5)]:
            with self.assertRaises(ValueError):
                self.p.burst(p,c)
            self.quiet()
        with self.assertRaisesRegex(RuntimeError,"contact open"):
            self.p.burst(100)
        Pin.contact=0
        self.p.machine.freq=lambda:125000000
        with self.assertRaisesRegex(RuntimeError,"clock"):
            self.p.burst(100)
        self.quiet()
        self.assertFalse(Machine.words)

    def test_cleanup(self):
        for mode in ("abort","timeout","release","interrupt"):
            Pin.contact=0
            Machine.mode=mode
            with self.assertRaises(KeyboardInterrupt if mode=="interrupt" else RuntimeError):
                self.p.burst(150)
            self.quiet()

    def test_one_failed_gpio_does_not_skip_pio_stop(self):
        original=Pin.__init__
        def fail_second(pin,n,*args,**kwargs):
            if n==3 and kwargs.get("value")==0:
                raise OSError("simulated GPIO failure")
            original(pin,n,*args,**kwargs)
        with patch.object(Pin,"__init__",fail_second):
            Machine.enabled=True
            with self.assertRaisesRegex(OSError,"GPIO failure"):
                self.p.idle()
            self.assertFalse(Machine.enabled)
            self.assertEqual(Pin.levels,{2:0,4:0,5:0})

    def test_failed_gpio_after_packet_still_stops_pio(self):
        original=Pin.__init__
        def fail_during_cleanup(pin,n,*args,**kwargs):
            if n==2 and Machine.enabled and kwargs.get("value")==0:
                raise OSError("cleanup failure")
            original(pin,n,*args,**kwargs)
        Pin.contact=0
        with patch.object(Pin,"__init__",fail_during_cleanup):
            with self.assertRaisesRegex(OSError,"cleanup failure"):
                self.p.burst(250,1)
        self.assertFalse(Machine.enabled)
        self.assertEqual(len(Machine.words),1)

    def test_boot_and_packet(self):
        states=[]
        def observe(ms):
            self.quiet()
            self.assertFalse(Machine.words)
            states.append((Pin.levels[25],ms))
        self.p.blink.__globals__["time"].sleep_ms=observe
        with patch.dict(sys.modules,{"pa300":self.p}):
            runpy.run_path(str(FIRMWARE/"main.py"))
        self.assertEqual(states,[(1,100)])
        self.assertEqual(Pin.levels[25],0)
        self.quiet()
        self.assertFalse(Machine.words)
        Pin.contact=0
        self.assertEqual(self.p.burst(250)["on_ticks"],144)
        self.assertEqual(Machine.words,[self.p._pack(250,8)])
        self.quiet()


if __name__=="__main__":
    unittest.main()
