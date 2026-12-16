# PA300ONE S0 · Interface review

**Design intent only.** Refer to the [actual schematic](review/schematic.pdf) and [pin ledger](review/pins.csv). Do not use this as an installation procedure. The card can retain hazardous energy after any shutdown request. J5 and J6 have no released load interface.

## One-board integration

| Domain | References | Contract |
| --- | --- | --- |
| Primary bus | J1, J2 | LINK_P and PRI_GND. Design range 115–125 V DC via a protected and independently interruptible supply. No mains input. |
| Auxiliary feed | J9, J10, J11, J12 | Three separately protected DC branches and a dedicated AUX_RET upstream of the main disconnect. AUX_RET and PRI_GND are distinct on the PCB. Their external source relationship needs review. |
| Primary bias | PS1–PS3, C51–C53 | [TEN 20WIRH series](https://www.tracopower.com/sites/default/files/products/datasheets/ten20wirh_datasheet.pdf). Single-output pin 4 is positive, pin 5 returns to PRI_GND. Remote and trim are open. The modules provide no credited reactor isolation. |
| Controller | J3, J8 | USB-C VBUS supplies the controller. J8.1, .2, .3 accept conditioned current, DGND and conditioned voltage respectively. External transducers must provide isolation. No high-voltage sense connection here. |
| Guard | J4, J108–J117 | Observation lands only. J4 in pin order carries VHOT, PRI_GND, EXT_EN, BIAS. J108 and R124.2 drive the request on J4.3 and U8.2. U8.4 is the separate local PERMIT. SOURCE_OK at J110 is a pilot request. |
| Primary contacts | J118, J120 | J118 pairs 1–2, 3–4, 5–6 represent current, cooling and external protection. J120 has stop and arm pairs. Their supervision and independent interruption belong to external equipment. |
| Pilot | J121 | COIL_N, P_12V, PRI_GND. Q101 drives a coil. D101 can delay release. This stage cannot interrupt the load. |
| Bank | J5, J6, J101–J105 | OUT_P reaches both J101 and J102 on different copper faces. They share the J5 origin. SEC_GND reaches J103 and J105 from J6. J104 is the separate 5 V sense rail. Both divider channels share a return and have common failure modes. |
| Secondary cable | J106, J107 | Separate pilot loop on the hazardous secondary domain. Keep separate from the status cable and controller. |
| Reactor status | J122 | Pins 1–2 are the independent H supply and return. Three contact pairs occupy pins 3–8. U115 transfers one combined indication. |
| Chassis | H1–H4, H5–H8 | CASE_N and CASE_S are separate enclosure contact rails. Neither establishes a protective-earth path by itself. |

## Contact loop revision

An earlier continuity-only chain could report healthy with a broken contact and a short elsewhere. Each S0 remote pair assumes its own **1 kΩ, 1% series resistor physically at the remote contact**. A short at the connector then removes a known resistance from the loop. The three pairs represent temperature (3–4), flow (5–6) and equipment health (7–8). The board contains none of the remote end resistors. They belong to the harness.

R139 supplies 1 kΩ. R140 and R141 form a 4 kΩ load. With all three contacts made, the divider midpoint is nominally half of H_5V. R142–R144 set nominal limits of 10/22 and 12/22 of that rail. [TLV3201 comparators](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) U116 and U117 qualify the upper and lower limits. Q102, Q103 and Q104 require a valid rail and both comparator outputs for the optocoupler request.

| Static screen | Result |
| --- | --- |
| Healthy fraction of rail | 0.49193–0.50500 |
| Range inside both thresholds across assumed corners | 0.46173–0.53827 |
| Highest modeled upper threshold | 0.55263 |
| Lowest modeled fraction with one contact pair bypassed | 0.56250 |
| Contact pin-pair shorts masking at least one open | 13 of 15 using continuity alone, 0 of 15 with the window in this model |

The [45-case comparison](review/contact-shorts.csv) considers three single opens with each bolted short across two of pins 3–8. It uses independent ±1% resistor bounds, total extra series resistance of 0–50 Ω and ±10 mV per threshold at a 4.5 V screening floor. The allocation is an assumption. Verify offsets, loading, resistor drift and the required operating voltage over temperature. At 5 V the nominal loop current is only 0.625 mA. Confirm contact wetting requirements.

**Residual faults** include welded contacts that retain their resistor, partial shorts that mimic the expected resistance, connector faults to rails, ground shifts, multiple faults, held-good sensors, optocoupler faults and a welded power path. No transient immunity, debounce, startup, delay, galvanic isolation or safety performance follows from the model. The separate latch model checks 131,072 settled combinations and 13 held-arm recovery sequences under ideal logic assumptions.

## Acceptance evidence still missing

1. Establish the actual chamber load and transient envelope with the process owner. Determine whether it uses this type of discharge at all.
2. Complete specialist reviews of the missing ignition and pulse isolation, stored-energy limit, trip timing, independent disconnect, emergency controls, thermal path and mechanical assembly.
3. Validate the current and voltage measurement chain, controller behavior, drive timing and safe response to faults. No drive firmware is supplied.
4. Obtain manufacturing approval, then obtain independent hardware and laboratory evidence for any power, discharge, reliability or environmental claims. An electrical rules pass cannot establish those claims.
