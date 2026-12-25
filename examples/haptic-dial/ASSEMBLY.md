# Mechanical assembly and wiring

Use [Parts.csv](Parts.csv) for quantities and sources. The [STEP model](mechanical/HapticDial.step) contains both PCB bodies, the populated encoder, both magnet rotors, grip, spindle, frame, fasteners, seven leads and a two-sided reference model of the purchased controller. The [GLB](mechanical/HapticDial.glb?raw=true) adds the coil paths and markings. The bench power equipment, external USB and supply cables, strain relief and adhesives are outside this model.

![Motor coupling and encoder cutaway](review/Section.jpg)

Print each STL in millimetres and place its flat face on the print bed. Use a tough nonmagnetic material. Fit-test a pocket and bearing seat first. A service that offers PA12 or tough resin can supply the printed pieces.

![Nominal dimensions](review/section.svg)

## Inspect before assembly

1. Measure the three stator terminal pairs. Expect approximately 32 Ω each near 20 °C. The values include the two branches to the internal star. Reject an open circuit, a near short, or a large mismatch. Investigate differences above 5% between pairs. Check the bare encoder for a short between 5 V and ground.
2. Dry-fit the Ø6 × 35 mm shaft through both bearings and both printed hubs. Remove burrs. The shaft must slide through both inner races without rocking. Verify the Ø19.1 seats hold the bearing outer rings concentrically. Compensate for printer shrinkage before bonding. The 0.5 mm pocket floors must be flat and continuous.
3. Use eye protection and nonmagnetic fixtures. Strong magnets can pinch or shatter. Keep them away from children, pets and implanted medical devices. Handle one magnet at a time. Never spin a carrier with unsecured magnets. See [magnet handling guidance](https://www.kjmagnetics.com/blog/making-magnetic-art-sculptures).

## Build from the frame up

1. Seat two 626ZZ bearings from opposite sides of the frame against the internal shoulder. Apply fitting force only to the outer races. Temporarily slide the shaft through both to centre them. Install the four M3 × 25 screws into the 32 mm square pattern from the counterbored side. Heads must sit below the frame surface. Attach the 9 mm encoder spacers and encoder underneath, U1 facing up. Solder J1 leads from the underside before installation. Mount the four feet on solid corner material clear of the windows and nuts.
2. Set the two identical rotors in their installed angular orientation. Position the two Ø2 dowel holes on a common diameter. Magnet centres are on a 46 mm pitch circle at 22.5° intervals. Mark one face of each of the 32 axial magnets using a reference magnet. Alternate N and S around the upper ring. Match each lower magnet so the faces **across the PCB attract** at every index. Check all 16 pairs before gluing. Do not rely on unmarked magnet plating to identify polarity.
3. The flat, thin pocket floors face the stator. Bond magnets against the floors using a thin film of epoxy. Bond a retainer over each ring on its outer side. Wipe excess from the centre bores. Cure fully using flat fixtures. Verify both dowels fit the hub holes before closing the assembly.
4. Slide the shaft through the bearings. Place the 2 mm thrust spacer against the upper inner race, followed by the lower carrier with its hub nose up. Place the two nylon dowels in its hub. The lower carrier rests on the spacer. The upper end of the shaft should project 9 mm above the stator midplane after fitting.
5. Before fitting the stator, bolt the empty controller bracket onto H5–H8 as described below. Feed the three phase wires through the open centre of the bracket and solder them into TP1–TP3 with their insulated ends on top. Keep the two wire groups clear of both rotors. Feed the encoder wires under the frame, then up through H9. Put the 7.8 mm spacers on the original 80 mm square pattern and secure H1–H4 with the M3 × 30 hardware. The front edge extends 19 mm past the frame. Check the lower rotor turns freely.
6. With the lower assembly restrained, use temporary plastic gap shims to guide the upper rotor down the shaft. Keep fingertips out of the gap. Align the dowels and close both hub noses through the Ø24 opening. Centre the shaft and bond it to the two hubs. Keep both rotors parallel and keep epoxy away from the board and bearings. Remove the shims after curing. Bond the knob to the top retainer with the shaft end in its recess. A dab of orange paint in the index recess makes the grip position easier to see.
7. Fit the printed pickup cup to the bottom end of the shaft. Use a removable 0.20 mm shim between the lower bearing inner race and the small end of the cup to set axial play. The shaft end sits 3.4 mm below the lower bearing. Bond the **diametrically** magnetized pickup magnet flush against the shaft end in the cup. Allow approximately 1.35 mm between magnet face and U1 package. Temporarily remove the encoder for access, then reinstall it. Confirm one clean angle wrap per turn before committing the cup position.
8. Check axial and radial runout through a complete revolution at both extremes of shaft travel. Nominal carrier clearance is 0.8 mm each side. Aim to retain at least 0.4 mm after tolerance and float. Adjust spacers or remake warped parts if needed. If the rotor binds or any magnet is loose, leave motor power disconnected.

## Fit the controller

![Controller reference, MCU side up on the left and power side up on the right](review/Controller.jpg)

The [controller module](mechanical/modules/Controller.step) uses the board envelope and component groups in ST’s UM2516 drawings. Small parts, solder geometry, pad locations and package markings are representative. Use the actual silkscreen and schematic for wiring. The module is purchased complete. Its internals stay off the JLCPCB assembly order.

![Close-up of the STM32 daughterboard on the stator, with the encoder harness at right](review/Mount.jpg)

1. Print the [A2 bracket](mechanical/controller-cradle.stl) flat side down. Place it on the stator with the semicircular relief around TP1, facing the knob. H5–H8 form a 52 × 13 mm rectangle. Insert four M3 × 8 socket screws from above. Put the washers and nuts under the stator. Tighten evenly without bending the PCB.
2. Dry-fit the module above the bracket with the STM32G431 facing up, J7 on the left and the ST-LINK section nearest the dial. The USB socket should be accessible from the right. Confirm that the four tips contact clear board edges and miss the solder joints, pot, USB shell and power components. Adjust the printed supports as necessary for the hardware revision in hand.
3. Solder the three short wires to the power-side J7 pads before securing the module. Keep the conductors insulated through the bracket opening. Use insulating adhesive on the four tips to hold the module. Bolt the bracket to the stator. Keep the bolts clear of the ST board. Keep adhesive off the power stage and leave the underside ventilated.
4. Route the sensor bundle through the 6.4 mm unplated opening H9. Protect the wires at the edge and add strain relief under the PCB. Terminate them on J8. Route the supply leads away from the knob. Support the overhanging edge when plugging in USB. Check the actual plug body clears the hardware with the harness in place.
5. Verify the module is secure and that the grip turns freely. Nominal radial clearance between the module PCB and the grip is 4 mm. The potentiometer and pushbutton face into the gap below the board. Set any required adjustments before bonding.

## Wire the controller

Keep the ST-LINK daughterboard fitted. Identify the silk labels on the actual board and compare the [ST manual](https://www.st.com/resource/en/user_manual/dm00564746-electronic-speed-controller-discovery-kit-for-drones-with-stm32g431cb-stmicroelectronics.pdf) and [MB1419 B01 schematic](https://www.st.com/resource/en/schematic_pack/mb1419-g431cbu6-b01_schematic.pdf). The encoder uses the pull-ups on J8. Route the encoder bundle separately from the phases. The illustrated paths use about 131–143 mm for the encoder and 32–36 mm for the three phases, before stripping and service allowance. Start with 170 mm sensor leads and 60 mm phase leads. Trim to the shortest practical length after positioning the controller. Check the assembled 3.3 V rail and I²C waveform before relying on the sensor.

| From | To | Function |
|---|---|---|
| Stator A / TP1 | J7 OUT1 | Phase U |
| Stator B / TP2 | J7 OUT2 | Phase V |
| Stator C / TP3 | J7 OUT3 | Phase W |
| Encoder J1 pin 1, square | J8 5V | 5 V to regulator |
| Encoder J1 pin 2 | J8 GND | Common return |
| Encoder J1 pin 3, CL | J8 Z+ / H3, PB8 | SCL |
| Encoder J1 pin 4, DA | J8 B+ / H2, PB7 | SDA |
| J8 A+ / H1 | Leave open | Unused |
| ST-LINK Micro-B | Computer USB | Program and serial data |
| Supply +12 V through fuse and switch | ESC positive battery input | Motor power |
| Supply return | ESC negative battery input | Motor return |

The labelled A/B/C leads must remain distinct. A single **WINDING** net in KiCad describes DC continuity through the long copper traces. Do not tie the terminals together externally.

## First power

1. Disconnect motor power and phase leads. Flash the [firmware](firmware/README.md) over ST-LINK before connecting this motor. The development board may contain unrelated motor firmware on delivery.
2. Use a regulated current-limited 12 V bench supply for the first run. Begin with the motor disconnected and a 0.25 A supply limit. Verify polarity, regulator output, idle current and sensor response. Disconnect the supply leads when switching a bench supply off while USB remains connected, as described in ST's manual. Connect phase leads only with power removed.
3. Secure the frame and ESC. Reapply limited power. Run a brief wheel-mode alignment with the dial free and the cutoff switch in reach. Stop on buzzing, reversal, sensor dropout, rubbing, unstable motion or rapid heating. The supply limit does not bound individual PWM phase currents. Monitor current and temperature externally. Check winding temperature after 5 s, then 30 s. Stop before any exposed part reaches 45 °C during these trials. Cool between runs. Measure torque with a tangential force gauge at 30 mm radius. Multiply force in newtons by 30 to get mN·m.
4. After bench validation, a [12 V trigger cable](https://www.adafruit.com/product/5450) and a USB-C PD source explicitly listing 12 V can replace the bench supply. Measure the output and polarity at the barrel adapter before connection. This cable may fall back to 5 V. Use the fuse and switch. Avoid high-speed spinning or powered back-driving. The supply may be unable to absorb regenerated energy.
