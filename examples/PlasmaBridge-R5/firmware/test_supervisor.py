"""Runs supervisor.py against a small plant model: python3 -m unittest"""
import unittest
import supervisor as S

class Plant:
    def __init__(p): p.set=0;p.r=p.g=p.k=False;p.I=0.;p.V=0.;p.H=0.;p.arc=False;p.varc=285.;p.can=True;p.T=30.;p.es=True;p.en=False;p.f=0;p.max_set=0;p.over=0.;p.u=False
    def imon(p): return p.I+p.over
    def vx(p): return p.V
    def hv(p): return p.H
    def temp(p): return p.T
    def estop(p): return p.es
    def enable(p): return p.en
    def usb(p): return p.u
    def iset(p,a): p.set=a;p.max_set=max(p.max_set,a)
    def run(p,b): p.r=b
    def gate(p,b): p.g=b
    def relay(p,b): p.k=b
    def fan(p,x): p.f=x
    def leds(p,*a): p.l=a
    def step(p):
        if not(p.r and p.g): p.arc=False;p.I=0;p.V*=.8;p.H*=.8;return
        if p.arc: p.I+=(p.set-p.I)*.3;p.V=p.varc;p.H=p.V;return
        p.I=0;p.V+=(1230-p.V)*.6
        if p.k: p.H=min(7600,p.H+2100)
        if p.k and p.can and p.H>6000: p.arc=True;p.I=1.

class T(unittest.TestCase):
    def setUp(t): t.p=Plant();t.s=S.Supervisor(t.p)
    def go(t,ms):
        for _ in range(ms): t.p.step();t.s.tick()
    def test_idle_is_off(t): t.go(50);t.assertFalse(t.p.r or t.p.g or t.p.k)
    def test_strike_then_request(t):
        t.s.command('SET 0.8');t.assertEqual(t.s.command('START'),'OK');t.go(5);t.assertGreaterEqual(t.p.set,1.5);t.go(1500)
        t.assertEqual(t.s.state,S.ARC);t.assertFalse(t.p.k);t.assertAlmostEqual(t.p.I,.8,2)
    def test_no_arc_gives_up(t):
        t.p.can=False;t.s.command('START');t.go(4000);t.assertEqual(t.s.state,S.WAIT);t.go(30000);t.assertEqual(t.s.fault,'NO ARC');t.assertFalse(t.p.r or t.p.k)
    def test_restrike(t): t.s.command('START');t.go(1500);t.p.arc=False;t.go(4);t.assertTrue(t.p.k);t.go(1000);t.assertEqual(t.s.state,S.ARC);t.assertFalse(t.p.k)
    def test_estop(t):
        t.s.command('START');t.go(1500);t.p.es=False;t.go(1);t.assertFalse(t.p.r or t.p.g or t.p.k);t.assertEqual(t.s.command('CLR'),'ERR estop open');t.p.es=True;t.go(2000);t.assertEqual(t.s.state,S.FAULT)
        t.assertEqual(t.s.command('CLR'),'OK');t.go(100);t.assertEqual(t.s.state,S.IDLE);t.assertFalse(t.p.r)
    def test_over_temperature(t): t.s.command('START');t.go(1500);t.p.T=90;t.go(1);t.assertEqual(t.s.fault,'TEMP');t.assertFalse(t.p.r)
    def test_over_current(t): t.s.command('START');t.go(1500);t.p.over=3.5;t.go(2);t.assertEqual(t.s.fault,'CURRENT')
    def test_over_voltage(t): t.s.command('START');t.go(1500);t.p.varc=1700;t.go(3);t.assertEqual(t.s.fault,'VX')
    def test_power_ceiling(t): t.p.varc=400;t.s.command('SET 3');t.s.command('START');t.go(3000);t.assertAlmostEqual(t.p.set,1.25,2)
    def test_winding_limit(t):
        for v,a in((100,3.0),(167,2.32),(250,1.90),(285,1.754)):
            t.setUp();t.p.varc=v;t.s.command('SET 3');t.s.command('START');t.go(3000);t.assertAlmostEqual(t.p.set,a,2);t.assertLessEqual(t.p.set*t.p.varc*t.p.set,S.PI_MAX*1.005);t.assertLessEqual(t.p.set*t.p.varc,S.P_MAX*1.005)
    def test_fan_follows_load(t):
        t.p.varc=100;t.s.command('SET 3');t.s.command('START');t.go(3000);t.assertGreater(t.p.f,.98);t.s.command('SET 1');t.go(3000);t.assertAlmostEqual(t.p.f,.35,2);t.s.command('STOP');t.go(2);t.assertEqual(t.p.f,0)
    def test_enable_input(t):
        t.p.en=True;t.go(1500);t.assertEqual(t.s.state,S.ARC);t.p.en=False;t.go(2);t.assertEqual(t.s.state,S.IDLE);t.assertFalse(t.p.r);t.p.en=True;t.go(1500);t.assertEqual(t.s.state,S.ARC)
    def test_held_enable_does_not_restart_after_clear(t):
        t.p.en=True;t.go(1500);t.p.es=False;t.go(2);t.p.es=True;t.s.command('CLR');t.go(500);t.assertEqual(t.s.state,S.IDLE)
    def test_usb_blocks_high_voltage(t):
        t.p.u=True;t.assertEqual(t.s.command('START'),'ERR unplug USB');t.p.en=True;t.go(5);t.assertEqual(t.s.fault,'USB');t.assertFalse(t.p.r or t.p.g or t.p.k)
        t.p.u=False;t.s.command('CLR');t.p.en=False;t.go(2);t.s.command('START');t.go(1500);t.assertEqual(t.s.state,S.ARC);t.p.u=True;t.go(1);t.assertFalse(t.p.r)
    def test_stop(t): t.s.command('START');t.go(1500);t.s.command('STOP');t.go(5);t.assertFalse(t.p.r or t.p.g or t.p.k)
    def test_bad_input(t): t.assertTrue(t.s.command('SET 9').startswith('ERR'));t.assertTrue(t.s.command('SET x').startswith('ERR'));t.assertTrue(t.s.command('HELLO').startswith('ERR'));t.assertEqual(t.s.command(''),'')
if __name__=='__main__': unittest.main()
