# Mechanical assembly and commissioning

[Materials and sources](Parts.csv) · [Assembly STEP](mechanical/HapticDial.step?raw=true) · [Exploded view](review/Motor.jpg) · [Order guide](order/README.md)

## Rotor and frame

1. Print the [frame](mechanical/frame.stl), [upper carrier](mechanical/upper-rotor.stl), [lower carrier](mechanical/lower-rotor.stl), two [lids](mechanical/retainer.stl), four [stator spacers](mechanical/stator-spacer.stl), [thrust spacer](mechanical/thrust-spacer.stl), [axial stop](mechanical/shaft-collar.stl) and [grip](mechanical/knob.stl) in millimetres. Use electrically insulating material. Avoid carbon or metal fillers near the sensor. Check fit and flatness before bonding.
2. Dry-fit the 6 × 35 mm brass shaft, two 626ZZ bearings and the two Ø2 × 10 mm nylon indexing pins. The Ø19.1 mm seats open from opposite sides of the frame. Only the outer races should be retained by the frame. Keep adhesive out of the bearings.
3. Mark all 32 magnet poles. Seat 16 axial Ø8 × 3 mm magnets per carrier with alternating polarity around the ring. Opposing faces across the stator should attract at every indexed position. The thin pocket floors face the stator. Bond the magnets and lids, then let the adhesive fully cure. Keep magnets controlled while handling the two carriers.

## Conductive target

![Silver aluminium and blue PET on the stator-facing side of the upper carrier](review/Target.jpg)

Cut one [aluminium sector](mechanical/aluminium.svg) in 0.15 mm nonmagnetic aluminium and one [insulating balance sector](mechanical/pet.svg) in 0.30 mm plain PET. Import at 1:1 in millimetres and cut the stroke centre. Both use inner radius 44.8 mm and outer radius 52.3 mm. The outer diameter across either chord is approximately 104.6 mm. Deburr the aluminium and remove any curl.

Bond both pieces flat to the **underside of the upper flange** with approximately 0.05 mm nonconductive transfer adhesive. Keep the common centre on the shaft axis and the straight edges 0.2 mm apart. The PET is a starting counterweight. Measure static balance with the completed rotor and trim the PET or add insulating film as needed. Leave the conductive arc intact. Verify that no piece can detach during rotation.

## Fit the assembly

1. Seat the bearings. Attach the lower carrier to the shaft and insert it from above the frame with the thrust spacer between the lower lid and the top bearing inner race. The shaft projects 9 mm above the stator midplane and 26 mm below it. Bond the lower stop to the shaft with nominal 0.2 mm end play.
2. Set the stator on its four 7.8 mm spacers and fasten it to the frame. Guide the hub through the 24 mm opening. Use temporary nonmagnetic shims and a fixture to control attraction while joining the upper carrier to the shaft and index pins. The two hub noses meet at the centre plane. Fit the grip and feet.
3. Check the complete sweep by hand at both ends of axial travel. Nominal mask clearances are 0.8 mm to each carrier, 1.3 mm to the motor magnets, 1.05 mm to the aluminium and 0.90 mm to the PET. Measure runout, board bow and minimum clearance. Resolve rubbing, wobble or loose parts before powering up.

## First power

1. Keep the supply disconnected and the three phase links R1–R3 open. Check for supply shorts. Expect approximately 32 Ω between any two phase test pads near room temperature. On a spare bare board, check EXC, RX0 and RX1 for continuity and isolation between coils. Measure the tank with the rotor fitted and record inductance and equivalent parallel resistance. An assembled U6 and the tuning capacitors load these measurements.
2. Check the fitted U6 marking and pin 1 against the chosen [assembly option](order/README.md). Use a protected, current-limited 5 V source and keep a physical disconnect accessible. Check the logic rail and verify that the bridge remains disabled. Flash through J3. Never feed 12 V into USB-C or the 5 V rail.
3. With the motor still isolated, check the oscillator across the full turn with low-capacitance instrumentation. Follow the limits for the fitted [LDC5071-Q1](https://www.ti.com/lit/ds/symlink/ldc5071-q1.pdf) or [LDC5072-Q1](https://www.ti.com/lit/ds/symlink/ldc5072-q1.pdf) for frequency, amplitude, inductance and equivalent parallel resistance. Loading from a probe can shift the result. If needed, tune both capacitors as a matched pair. Verify the four analog outputs for clipping or fault states.
4. Use the [calibration procedure](firmware/README.md). Compare the reported angle against an independent reference at multiple positions, in both directions and from a stationary start. Verify one continuous wrap. Assess the worst error against the intended detent spacing and eight pole pairs. Calibration alone cannot prove accuracy.
5. Disconnect power before fitting the three links. Use a guarded, unloaded fixture for the first short alignment test. Monitor current, temperature, oscillator stability and angle error under PWM before trying detents. Stop at unexpected motion, excess current, encoder faults or heating. The software controls voltage and has no current-feedback loop.
