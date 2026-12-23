#!/bin/sh
# every figure quoted in the README, about 20 minutes on two cores
gcc -O3 -march=native -ffast-math -w pbsim.c -lm -o pbsim
for s in steady losses steps strike open; do echo "== $s"; python3 run_$s.py; done
echo "== crosscheck against ngspice"; python3 crosscheck.py
echo "== arc_sweep"; python3 run_arc_sweep.py
