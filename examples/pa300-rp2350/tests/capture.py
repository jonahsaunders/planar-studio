"""Write a logic-analyzer reference for burst(250,8), before buffer delay."""
from test_controller import application, emulate, ROOT

p=application()
edges,rx,final=emulate(p._pack(250,8))
assert rx==[1] and final==0
names=("AH","AL","BH","BL")
lines=["$timescale 1ps $end","$scope module PA300 $end"]
for key,name in zip("abcd",names):
    lines.append(f"$var wire 1 {key} {name} $end")
lines.extend(["$upscope $end","$enddefinitions $end"])
for tick,mask in edges:
    lines.append("#"+str(round(tick*1e12/p.CLOCK)))
    lines.extend(f"{(mask>>i)&1}{key}" for i,key in enumerate("abcd"))
lines.append("#"+str(round((edges[1][0]+8*2*p.HALF)*1e12/p.CLOCK)))
(ROOT/"checks/packet.vcd").write_bytes(("\n".join(lines)+"\n").encode("ascii"))
