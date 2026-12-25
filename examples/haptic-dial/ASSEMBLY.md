# Mechanical assembly and wiring

Use [Parts.csv](Parts.csv) for quantities and sources. The [STEP model](mechanical/HapticDial.step) contains the populated stator, encoder, both magnet rotors, grip, spindle, frame, fasteners and four sensor wires. The [GLB](mechanical/HapticDial.glb?raw=true) adds the coil paths and markings. The bench power equipment, external USB and supply cables, strain relief and adhesives are outside this model.

![Motor coupling and encoder cutaway](review/Section.jpg)

Print each STL in millimetres and place its flat face on the print bed. Use a tough nonmagnetic material. Fit-test a pocket and bearing seat first. A service that offers PA12 or tough resin can supply the printed pieces.

![Nominal dimensions](review/section.svg)

## Inspect before assembly

1. With the power off, isolate the bridge by omitting or removing R1–R3. Measure TP1–TP2, TP2–TP3 and TP3–TP1. Expect approximately 32 Ω each near 20 °C. The values include the two branches to the internal star. Reject an open circuit, a near short, or a large mismatch. Investigate differences above 5% between pairs. Check the bare encoder for a short between 5 V and ground. Leave the links open for the first electrical checks.
2. Dry-fit the Ø6 × 35 mm shaft through both bearings and both printed hubs. Remove burrs. The shaft must slide through both inner races without rocking. Verify the Ø19.1 seats hold the bearing outer rings concentrically. Compensate for printer shrinkage before bonding. The 0.5 mm pocket floors must be flat and continuous.
3. Use eye protection and nonmagnetic fixtures. Strong magnets can pinch or shatter. Keep them away from children, pets and implanted medical devices. Handle one magnet at a time. Never spin a carrier with unsecured magnets. See [magnet handling guidance](https://www.kjmagnetics.com/blog/making-magnetic-art-sculptures).

## Build from the frame up

1. Seat two 626ZZ bearings from opposite sides of the frame against the internal shoulder. Apply fitting force only to the outer races. Temporarily slide the shaft through both to centre them. Install the four M3 × 25 screws into the 32 mm square pattern from the counterbored side. Heads must sit below the frame surface. Attach the 9 mm encoder spacers and encoder underneath, U1 facing up. Solder J1 leads from the underside before installation. Mount the four feet on solid corner material clear of the windows and nuts.
2. Set the two identical rotors in their installed angular orientation. Position the two Ø2 dowel holes on a common diameter. Magnet centres are on a 46 mm pitch circle at 22.5° intervals. Mark one face of each of the 32 axial magnets using a reference magnet. Alternate N and S around the upper ring. Match each lower magnet so the faces **across the PCB attract** at every index. Check all 16 pairs before gluing. Do not rely on unmarked magnet plating to identify polarity.
3. The flat, thin pocket floors face the stator. Bond magnets against the floors using a thin film of epoxy. Bond a retainer over each ring on its outer side. Wipe excess from the centre bores. Cure fully using flat fixtures. Verify both dowels fit the hub holes before closing the assembly.
4. Slide the shaft through the bearings. Place the 2 mm thrust spacer against the upper inner race, followed by the lower carrier with its hub nose up. Place the two nylon dowels in its hub. The lower carrier rests on the spacer. The upper end of the shaft should project 9 mm above the stator midplane after fitting.
5. Put the 7.8 mm outer spacers on the 80 mm square mounting pattern. Feed the four encoder leads under the frame and up to J2 on the front overhang. Attach the stator with M3 × 30 screws through H1–H4. The USB-C socket faces forward. Keep the wires away from the shaft, feet and bearings. Check that the lower carrier turns freely.
6. With the lower assembly restrained, use temporary plastic gap shims to guide the upper rotor down the shaft. Keep fingertips out of the gap. Align the dowels and close both hub noses through the Ø24 opening. Centre the shaft and bond it to the two hubs. Keep both rotors parallel and keep epoxy away from the board and bearings. Remove the shims after curing. Bond the knob to the top retainer with the shaft end in its recess. A dab of orange paint in the index recess makes the grip position easier to see.
7. Fit the printed pickup cup to the bottom end of the shaft. Use a removable 0.20 mm shim between the lower bearing inner race and the small end of the cup to set axial play. The shaft end sits 3.4 mm below the lower bearing. Bond the **diametrically** magnetized pickup magnet flush against the shaft end in the cup. Allow approximately 1.35 mm between magnet face and U1 package. Temporarily remove the encoder for access, then reinstall it. Confirm one clean angle wrap per turn before committing the cup position.
8. Check axial and radial runout through a complete revolution at both extremes of shaft travel. Nominal carrier clearance is 0.8 mm each side. Aim to retain at least 0.4 mm after tolerance and float. Adjust spacers or remake warped parts if needed. If the rotor binds or any magnet is loose, leave motor power disconnected.

## Connect the sensor and programmer

Read pin numbers from the top of each board. The square pad marks pin 1. Solder the four encoder wires directly underneath. Allow a service loop, then trim and secure the bundle so the solder joints carry no cable load.

| Main J2 | Encoder J1 | Lead | Function |
|---|---|---|---|
| 1 | 1 | Red | Switched 5 V to the local regulator |
| 2 | 2 | Black | Ground |
| 3 | 3 | Yellow | I²C1 SCL on PA15 |
| 4 | 4 | Green | I²C1 SDA on PB7 |

Use a 3.3 V compatible probe at J3. Connect pin 1 to the probe's target voltage **sense** input, pin 2 to SWDIO, pin 3 to SWCLK, pin 4 to NRST and pin 5 to ground. Power the target from J1. Never tie a programmer supply output to VREF.

## First power

1. Start with R1–R3 open. Inspect the USB-C row, driver pad and MCU orientation. Check continuity from each link to its intended test point and ensure the supply rails have no hard short to ground. Keep the rotor stationary.
2. Use a current-limited 5 V source at USB-C J1 with an accessible disconnect. Begin at 100 mA for the idle check. Stop and investigate if the supply stays in current limit or a part becomes hot. Verify about 5 V at J2 pin 1, 3.3 V at J3 pin 1, 3.3 V on encoder C2 and a low level on U2 pin 14 during reset.
3. Program over SWD. Disconnect the bench source before using a powered USB data port. Run the [read-only test](firmware/README.md) and check AS5600 status over a full turn. Scope TIM1 and the unloaded driver outputs during an alignment request with links open. The alignment should time out or fail with no rotor travel. Check that PB12 returns low and the bridge releases.
4. With power disconnected, fit R1–R3. Confirm all retainers are cured and the grip can turn freely. Use a 5 V current-limited data connection for the first driven trial. Check the actual current waveform, phase order, temperature, rail droop and any overshoot, especially when stopping. The 0.5 A resettable fuse is slow and does not regulate phase current.
5. Keep fingers clear for alignment. Try a short wheel-mode run. Test the stop command and unplug the USB cable if motion is unexpected. Disconnect power before mechanical work. Avoid high-speed spinning or use as a generator. There is no brake clamp or measured current loop.
