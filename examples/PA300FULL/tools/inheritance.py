"""Compare PA300FULL with the two upstream projects in this checkout."""
from collections import Counter
from pathlib import Path
import json
import pcbnew as k

root=Path(__file__).resolve().parents[1]
def tracks(b):
    def sig(t):
        w=t.GetFrontWidth() if isinstance(t,k.PCB_VIA) else t.GetWidth()
        d=t.GetDrillValue() if isinstance(t,k.PCB_VIA) else 0
        return (t.GetNetname(),t.GetLayer(),w,d,*sorted((tuple(t.GetStart()),tuple(t.GetEnd()))))
    return Counter(sig(t) for t in b.GetTracks())
def inspect(src,dst,allow):
    before=k.LoadBoard(str(src))
    after=k.LoadBoard(str(dst))
    a,z=tracks(before),tracks(after)
    if a-z:raise ValueError(('old routes missing',len(a-z)))
    changed=set()
    for f in before.GetFootprints():
        ref=f.GetReference()
        g=after.FindFootprintByReference(ref)
        def geo(t):return t.GetFPIDAsString(),t.GetPosition(),t.GetOrientationDegrees(),t.GetLayer(),t.IsDNP(),t.GetPadCount()
        if not g or geo(f)!=geo(g):raise ValueError(ref+' placement changed')
        def pads(t):
            return sorted((p.GetNumber(),tuple(p.GetPosition()),tuple(p.GetSize()),tuple(p.GetDrillSize()),p.GetNetname()) for p in t.Pads())
        for old,new in zip(pads(f),pads(g)):
            if old[:-1]!=new[:-1]:raise ValueError(ref+' pad geometry changed')
            if old[-1]!=new[-1]:changed.add((ref,old[0],old[-1],new[-1]))
    if changed!=allow:raise ValueError(str(changed))
    return dict(source=src.relative_to(root.parent).as_posix(),preserved_footprints=len(list(before.GetFootprints())),preserved_track_and_via_count=sum(a.values()),added_tracks_and_vias=sum((z-a).values()),net_changes=sorted(changed))
if __name__=='__main__':
    records=[]
    for folder,name,old,allow in [
        ('01-Main','pa300-dfm4','PA300',{('U4','43','unconnected-(U4-GPIO29_ADC3-Pad43)','/ADC_I'),('U4','40','unconnected-(U4-GPIO26_ADC0-Pad40)','/ADC_V')}),
        ('02-Guard','pa300-guard','PA300_Guard',set())]:
        records.append(inspect(root.parent/name/'hardware'/(old+'.kicad_pcb'),next((root/folder).glob('*.kicad_pcb')),allow))
    print(records)
    (root/'inheritance.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
