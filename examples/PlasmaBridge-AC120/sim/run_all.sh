#!/bin/sh
# every case behind the README tables; results.txt is this script's output
cd "$(dirname "$0")"; cc -O3 -march=native -ffast-math acsim.c -lm -o /tmp/acsim || exit 1
r(){ n="$1"; shift; echo "$n"; echo "  $*"; /tmp/acsim "$@" | sed 's/^/  /'; }
r "3 A, 120 V line" Rl=40
r "5 A, 120 V line" Rl=24 Iset=5.2
r "5 A, 108 V line" Rl=24 Iset=5.2 Vac=108
r "5 A, 108 V line, weakest UC3846: gain 3.0, offset 0.55 V, optocoupler ratio 1.0" Rl=24 Iset=5.2 Vac=108 Voff=.55 Gcs=3 CTR=1
r "3 A, 132 V line" Rl=40 Vac=132
r "5 A, 132 V line" Rl=24 Iset=5.2 Vac=132
r "No load" Rl=1e6
r "No load, high optocoupler gain" Rl=1e6 CTR=3
r "30 V setting, 1 A" Vset=30 Rl=30
r "100 mA limit into 100 R" Iset=.1 Rl=100
r "Load step 60 mA to 5 A" Rl=2000 Rl2=24 Iset=5.2
r "Load step 60 mA to 5 A, high optocoupler gain" Rl=2000 Rl2=24 Iset=5.2 CTR=3
r "Load dump 5 A to 60 mA" Rl=24 Rl2=2000 Iset=5.2
r "Load dump 5 A to 60 mA, 132 V line" Rl=24 Rl2=2000 Iset=5.2 Vac=132
r "Short circuit from 3 A" Rl=40 Rl2=.05
r "Short circuit from 5 A, 132 V line" Rl=24 Rl2=.05 Iset=5.2 Vac=132
r "PlasmaBridge R5 at 300 W: 341 W constant power, 200 uF behind 5 R" Rl=1e6 Pcp=341 Cload=200e-6 Iset=5.2
r "PlasmaBridge R5 strike, 490 W, its input thermistor cold (5 R)" Rl=1e6 Pcp=490 Cload=200e-6 Iset=5.2
r "PlasmaBridge R5 strike, 490 W, its input thermistor warm (1 R)" Rl=1e6 Pcp=490 Cload=200e-6 Iset=5.2 Rth=1
r "Fault: voltage feedback opens at 100 ms, 3 A" Rl=40 fault=1 tfault=.1 Iset=5.2
r "Fault: voltage feedback opens, strongest UC3846: gain 2.5, offset 0.45 V" Rl=1e6 fault=1 tfault=.1 Vac=132 Iset=5.2 Voff=.45 Gcs=2.5 CTR=3
r "Fault: voltage feedback opens at 100 ms, no load, 132 V line" Rl=1e6 fault=1 tfault=.1 Vac=132 Iset=5.2
