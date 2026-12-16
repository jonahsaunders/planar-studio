"""Plot selected board tracks in matched, top-view windows. Run with KiCad Python, then plot_routes.py."""
from routing_audit import audit,old,ROOT
from pathlib import Path
import json,sys
def pull(root,rev):
    board,metrics,_,_,_,_,_,curves,pads = audit(root,rev)
    vias=[(t.GetNetname().lstrip('/'),t.GetPosition().x/1e6,t.GetPosition().y/1e6) for t in board.GetTracks() if hasattr(t,'GetDrillValue')]
    return dict(rev=rev,tracks=curves,pads=pads,vias=vias,sha256=metrics['board_sha256'])
if __name__=='__main__':
    Path(sys.argv[1]).write_text(json.dumps([pull(old,'S1'),pull(ROOT,'S2')]))
