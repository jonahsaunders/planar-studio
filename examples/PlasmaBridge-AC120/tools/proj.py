#!/usr/bin/env python3
"""Project settings: fabrication limits, net classes and the mains barrier for PlasmaBridge_AC120."""
import json
from board import IN,ROOT
MAINS={'L_IN','L_F','N_IN','L_R','XD1'};PE={'PE'}
PRIHV={'+170V','LX1','LX2','XF_P1','BUS_LED'};HIGH={f'{a}{k}' for a in('GH','OH','BST','BR') for k in(1,2)}
PRILV={'PGND','+12V_P','PWM_A','PWM_B','AOUT','BOUT','CT_A','CT_B','CS_RAW','CS_P','V_CTL','VREF','COMP','CT_OSC','RT_OSC','SHDN','FB_C'}|{f'{a}{k}' for a in('GL','OL','DT') for k in(1,2)}
SECHV={'SEC_A','SEC_B','RECT_P','SNUB','VCLAMP','VCL_M'};OUT={'+120V_OUT','RECT_N'}
def cls(n): return next((c for c,S in(('MAINS',MAINS),('EARTH',PE),('PRI_170V',PRIHV),('HIGH_SIDE',HIGH),('PRIMARY',PRILV),('SEC_600V',SECHV),('OUTPUT',OUT)) if n in S),'SECONDARY')
def nc(name,clr,w,pri): return {"name":name,"clearance":clr,"track_width":w,"via_diameter":0.6,"via_drill":0.3,"microvia_diameter":0.3,"microvia_drill":0.1,"diff_pair_gap":0.25,"diff_pair_width":0.2,"diff_pair_via_gap":0.25,"line_style":0,"pcb_color":"rgba(0, 0, 0, 0.000)","schematic_color":"rgba(0, 0, 0, 0.000)","wire_width":6,"bus_width":12,"priority":pri}
if __name__=='__main__':
    pro={"meta":{"filename":"PlasmaBridge_AC120.kicad_pro","version":3},"erc":{"rule_severities":{"four_way_junction":"error"}},
     "board":{"design_settings":{"defaults":{},"rules":{"min_clearance":0.2,"min_track_width":0.2,"min_via_diameter":0.5,"min_through_hole_diameter":0.3,"min_via_annular_width":0.13,"min_copper_edge_clearance":0.5,"min_hole_clearance":0.25,"min_hole_to_hole":0.25,"min_text_height":0.7,"min_text_thickness":0.08,"solder_mask_to_copper_clearance":0.0},"rule_severities":{"lib_footprint_mismatch":"warning","starved_thermal":"warning"}}},
     "net_settings":{"meta":{"version":4},"classes":[nc("Default",0.2,0.25,2147483647),nc("MAINS",2.5,4.0,0),nc("EARTH",2.5,3.0,1),nc("PRI_170V",0.4,0.5,2),nc("HIGH_SIDE",0.4,0.5,7),nc("PRIMARY",0.2,0.25,3),nc("SEC_600V",1.3,2.0,4),nc("OUTPUT",0.4,2.0,5),nc("SECONDARY",0.2,0.25,6)],"net_colors":None,"netclass_assignments":None,
      "netclass_patterns":[{"netclass":cls(n),"pattern":IN[n]} for n in sorted(IN) if cls(n)]}}
    json.dump(pro,open(ROOT+'/PlasmaBridge_AC120.kicad_pro','w'),indent=2)
    P=' || '.join(f"A.NetClass == '{c}'" for c in('MAINS','PRI_170V','HIGH_SIDE','PRIMARY'));S=' || '.join(f"B.NetClass == '{c}'" for c in('SECONDARY','SEC_600V','OUTPUT'))
    open(ROOT+'/PlasmaBridge_AC120.kicad_dru','w').write(f'''(version 1)
# Gate, driver and bootstrap nodes ride on their own switch node: 12 V between them.
(rule "high side to its switch node"
  (constraint clearance (min 0.2mm))
  (condition "A.NetClass == 'HIGH_SIDE' && (B.NetClass == 'HIGH_SIDE' || B.NetName == '*LX1' || B.NetName == '*LX2')"))
# Mains barrier. T1, PS2, U4, U5 and C11 are the only parts that cross it. The T1 windings carry no net name; tools/barrier.py checks them.
(rule "mains barrier"
  (constraint clearance (min 6.4mm))
  (condition "({P}) && ({S}) && A.NetName != '' && B.NetName != ''"))
(rule "170 V to primary ground pours"
  (constraint clearance (min 0.5mm))
  (condition "A.NetClass == 'PRI_170V' && B.NetClass == 'PRIMARY' && A.Type == 'Zone'"))
''')
