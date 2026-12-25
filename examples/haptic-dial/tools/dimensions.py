"""Mechanical coordinates in millimetres. +Y points toward the back of the dial."""
WIDTH,DEPTH=96.,115.
BACK=48.
FRONT=BACK-DEPTH
# ST board centre and top face. Motor origin is unchanged.
EX,EY,EZ=0.,-49.,13.4
SUPPORTS=[(x,y) for x in (-26.,26.) for y in (-47.,-60.)]
PORT=(34.5,-53.5)
PORT_D=6.4
