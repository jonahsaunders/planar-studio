#!/usr/bin/env python3
"""Project settings: fabrication limits, net classes and custom rules for PlasmaBridge_R5."""
import json,re
from board import IN,ROOT
from parts import NET
HVN=re.compile(r'(S|U|LA|LB|RO|Y)\d$|B\d_\d$|HD\d+$|HV_OUT$')
SECN=re.compile(r'SEC_[AB]$|M\d$|RECT_[PN]$|VCLAMP$|VC\d$|L[PN]\d$|VX$|VB\d$|XR\d$|K[AB]$|KR$|LI$|CLM$|CXM$')
PRIN={'IN_P','VFUSE','+120V','PGND','LX1','LX2','XF_P1','+12V_DRV','GH1','GH2','GL1','GL2','OH1','OH2','OL1','OL2','BST1','BST2','BR1','BR2'}
ISO={'GND_ISO','+5V_ISO','RS_A','RS_B','RS_Y','RS_Z'}
def cls(n): return 'HV_1K4' if n in('U0','LA0','LB0','S1','HD19','HD20','HD21','HD22','HD23','Y1','B1_1','B1_2') else 'HV_STRIKE' if HVN.match(n) else 'HV_1K4' if SECN.match(n) else 'PRIMARY' if n in PRIN else 'RS422_ISO' if n in ISO else None
def nc(name,clr,w,col,pri): return {"name":name,"clearance":clr,"track_width":w,"via_diameter":0.6,"via_drill":0.3,"microvia_diameter":0.3,"microvia_drill":0.1,"diff_pair_gap":0.25,"diff_pair_width":0.2,"diff_pair_via_gap":0.25,"line_style":0,"pcb_color":col,"schematic_color":"rgba(0, 0, 0, 0.000)","wire_width":6,"bus_width":12,"priority":pri}
G="rgba(0, 0, 0, 0.000)"
pro={"meta":{"filename":"PlasmaBridge_R5.kicad_pro","version":3},"erc":{"rule_severities":{"four_way_junction":"error"}},
 "board":{"design_settings":{"defaults":{},"rules":{"min_clearance":0.2,"min_track_width":0.2,"min_via_diameter":0.5,"min_through_hole_diameter":0.3,"min_via_annular_width":0.13,"min_copper_edge_clearance":0.5,"min_hole_clearance":0.25,"min_hole_to_hole":0.25,"min_text_height":0.7,"min_text_thickness":0.08,"solder_mask_to_copper_clearance":0.0},"rule_severities":{"lib_footprint_mismatch":"warning","starved_thermal":"warning"}}},
 "net_settings":{"meta":{"version":4},"classes":[nc("Default",0.2,0.25,G,2147483647),nc("PRIMARY",0.3,0.5,G,0),nc("HV_1K4",0.8,1.2,G,1),nc("HV_STRIKE",1.1,1.2,G,2),nc("RS422_ISO",0.2,0.25,G,3)],"net_colors":None,"netclass_assignments":None,
  "netclass_patterns":[{"netclass":cls(n),"pattern":IN[n]} for n in sorted(IN) if cls(n)]}}
json.dump(pro,open(ROOT+'/PlasmaBridge_R5.kicad_pro','w'),indent=2)
open(ROOT+'/PlasmaBridge_R5.kicad_dru','w').write('''(version 1)
# Barriers. Gaps set by one part's own pins (UCC21520, B1212S, URB1D12LD, FC-SCT5.0, HF115F, 1210 and SMA bodies) are left to that part.
(rule "primary to secondary"
  (constraint clearance (min 1.5mm))
  (condition "A.NetClass == 'PRIMARY' && B.NetClass != 'PRIMARY' && B.NetClass != 'HV_1K4' && !A.memberOfFootprint('U*') && !B.memberOfFootprint('U*') && !A.memberOfFootprint('PS*') && !B.memberOfFootprint('PS*') && !A.memberOfFootprint('T*') && !B.memberOfFootprint('T*') && !A.memberOfFootprint('C9') && !B.memberOfFootprint('C9') && A.NetName != '*CT_?' && B.NetName != '*CT_?' && A.NetName != '' && B.NetName != ''"))
(rule "strike nodes to low voltage"
  (constraint clearance (min 5mm))
  (condition "A.NetClass == 'HV_STRIKE' && B.NetClass == 'Default'"))
(rule "120 V area to the pins ahead of the fuse and thermistor"
  (layer inner)
  (constraint clearance (min 1mm))
  (condition "A.NetName == '*+120V' && (B.NetName == '*IN_P' || B.NetName == '*VFUSE')"))
''')
