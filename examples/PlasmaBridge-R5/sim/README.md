# Simulation

`pbsim.c` is a switching simulator written for this board: nodal analysis of the bridge, transformer, rectifier, clamp, chokes, ladder, blocking string and arc, with the UC3846 loop and its 300 ns delay.

`crosscheck.py` runs the power stage in ngspice at a fixed duty and compares the two. Output, input and choke current agree within 1.2 %, peak voltages within 2.1 %. Primary rms reads 6 to 18 % low here because backward Euler damps the leading-edge ringing; a smaller time step closes the gap. The ladder and the arc are only in `pbsim`.

```
gcc -O3 -march=native -ffast-math pbsim.c -lm -o pbsim
python3 run_steady.py      # regulation from 0.3 to 3 A
python3 run_losses.py      # loss by part
python3 run_steps.py       # load steps, shorts, open output
python3 run_strike.py      # cold start through breakdown to arc
python3 run_open.py        # unloaded strike voltage
python3 run_arc_sweep.py   # 324 arc cases per line, about 5 minutes each
python3 crosscheck.py      # against ngspice
python3 run_pairs.py       # peak voltage between every two nodes, for tools/hv_check.py
./run_all.sh               # everything above
```

`final.py` holds the board values. `results.txt` holds the output for this revision. The arc model is a fixed cathode fall plus a current-dependent column with a time constant; `run_arc_sweep.py` varies all of them because the real gap is unknown.
