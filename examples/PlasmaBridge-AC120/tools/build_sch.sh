#!/bin/sh
# draw, export the netlist, compare it with parts.py, run ERC and plot
set -e
cd "$(dirname "$0")"; python3 sch.py; cd ..; mkdir -p review
kicad-cli sch export netlist --format kicadsexpr -o review/netlist.net PlasmaBridge_AC120.kicad_sch >/dev/null
python3 tools/check_net.py review/netlist.net || true
kicad-cli sch erc --format json --severity-all -o review/erc.json PlasmaBridge_AC120.kicad_sch | tail -2
kicad-cli sch export pdf -o review/schematic.pdf PlasmaBridge_AC120.kicad_sch >/dev/null
