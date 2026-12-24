#!/bin/sh
# the whole board from source: magnetics, land patterns, schematic, rules, placement, routing, fill, checks, fabrication files
# needs KB=/path/to/backplane-kicad with its bin folder on PATH
set -e
cd "$(dirname "$0")"; node ../magnetics/design-t1.mjs >/dev/null; python3 fps.py; sh build_sch.sh; python3 proj.py; python3 place.py; python3 kiroute.py | tail -2
python3 pcb.py; python3 fill.py; python3 drc.py -s; python3 cost.py > ../review/cost.txt; python3 barrier.py > ../review/barrier.txt; tail -1 ../review/barrier.txt; bash export.sh; python3 gerber_check.py > ../review/gerber-check.txt; cat ../review/gerber-check.txt
