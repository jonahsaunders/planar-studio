"""PA300 C3 RP2350A. Logic tests only with R31-R34 open and no power stage supplies."""
import machine
from machine import Pin
import rp2
import time

CLOCK = 150_000_000
HALF = 577
BASE = 2
REQUEST_N = 6
SM = 0
DEBUG_LED = 25


def led(on):
    """Set the active-high red D9 without touching PIO or the bridge pins."""
    if type(on) is not bool:
        raise ValueError("led expects True or False")
    Pin(DEBUG_LED, Pin.OUT, value=int(on))


def blink(count=1, ms=100):
    """Short, blocking diagnostic. Leave D9 off even if interrupted."""
    if type(count) is not int or not 1 <= count <= 10:
        raise ValueError("count must be 1..10")
    if type(ms) is not int or not 10 <= ms <= 1000:
        raise ValueError("ms must be 10..1000")
    try:
        for i in range(count):
            if i:
                time.sleep_ms(ms)
            led(True)
            time.sleep_ms(ms)
            led(False)
    finally:
        led(False)


@rp2.asm_pio(set_init=(rp2.PIO.OUT_LOW,) * 4, out_shiftdir=rp2.PIO.SHIFT_RIGHT)
def _bridge():
    # One TX entry describes a complete, finite packet. A stalled pull is low.
    wrap_target()
    set(pins, 0)
    pull(block)
    out(y, 8)
    mov(isr, osr)
    label("cycle")
    mov(osr, isr)
    out(x, 10)
    jmp(pin, "abort")
    set(pins, 9)
    label("positive")
    jmp(x_dec, "positive")
    set(pins, 0)
    out(x, 10)
    label("blank_a")
    jmp(x_dec, "blank_a")
    nop()  # Matches the loop-back instruction after the other polarity.
    mov(osr, isr)
    out(x, 10)
    jmp(pin, "abort")
    set(pins, 6)
    label("negative")
    jmp(x_dec, "negative")
    set(pins, 0)
    out(x, 10)
    label("blank_b")
    jmp(x_dec, "blank_b")
    jmp(y_dec, "cycle")
    set(x, 1)
    jmp("done")
    label("abort")
    set(pins, 0)
    set(x, 0)
    label("done")
    mov(isr, x)
    push(block)
    wrap()


def _pack(permille, cycles):
    if type(permille) is not int or not 50 <= permille <= 800:
        raise ValueError("active fraction must be an integer in 50..800 permille")
    if type(cycles) is not int or not 1 <= cycles <= 256:
        raise ValueError("packet must contain 1..256 complete cycles")
    width = (HALF * permille + 500) // 1000
    # SET + (x + 1) jumps. Blanking has 6 fixed instructions and x + 1 jumps.
    return (cycles - 1) | ((width - 2) << 8) | ((HALF - width - 7) << 18)


def timing(permille, cycles=8):
    """Describe a request without touching any pins."""
    word = _pack(permille, cycles)
    width = 2 + ((word >> 8) & 1023)
    return {"cycles": cycles, "clock_hz": CLOCK, "period_ticks": 2 * HALF,
            "on_ticks": width, "blank_ticks": HALF - width}


def _quiet():
    # A failing pin configuration must not skip the other three pins.
    error = None
    for i in range(BASE, BASE + 4):
        try:
            Pin(i, Pin.OUT, value=0)
        except BaseException as exc:
            if error is None:
                error = exc
    if error is not None:
        raise error


def idle():
    """Return all four lines to SIO low and reserve the test input."""
    try:
        _quiet()
    finally:
        rp2.StateMachine(SM).active(0)
    Pin(REQUEST_N, Pin.IN, Pin.PULL_UP)


def burst(permille, cycles=8):
    """One logic-only capture. SW3 must be held."""
    sm = None
    try:
        idle()
        word = _pack(permille, cycles)
        if machine.freq() != CLOCK:
            raise RuntimeError("requires an unmodified 150 MHz system clock")
        request = Pin(REQUEST_N, Pin.IN, Pin.PULL_UP)
        for _ in range(10):
            if request.value():
                raise RuntimeError("test contact open")
            time.sleep_ms(1)
        sm = rp2.StateMachine(SM, _bridge, freq=-1, set_base=Pin(BASE), jmp_pin=request)
        # Start with a blocking PULL. No additional commands are queued.
        sm.active(1)
        start = time.ticks_us()
        sm.put(word)
        while not sm.rx_fifo():
            if request.value():
                raise RuntimeError("test contact released")
            if time.ticks_diff(time.ticks_us(), start) > 20000:
                raise RuntimeError("PIO timeout")
        if sm.get() != 1 or request.value():
            raise RuntimeError("packet interrupted")
    finally:
        try:
            _quiet()
        finally:
            if sm is not None:
                sm.active(0)
    return timing(permille, cycles)
