"""Inert RP2350 MicroPython review source. No PWM, output pin, arming or retry path."""
INHIBITS=(2,3,4,5,16)
def hold(Pin):
    return [Pin(n,Pin.IN,Pin.PULL_DOWN) for n in INHIBITS]
if __name__=='__main__':
    from machine import Pin
    held=hold(Pin)
    print('PA300ONE-S3 HOLD  |  drive and charge paths must remain physically open')
