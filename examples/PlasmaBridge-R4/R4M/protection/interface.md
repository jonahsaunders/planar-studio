# Reactor interface and demonstration criteria

The [sealed-globe exercise](dual/README.md) checks visible light at home without the converter. Its optical-only exports cannot be used as reactor or shutdown records.

**Draft for #40 · no hardware authorization.** This is a functional boundary for review. All electrical links through external equipment below are proposed. Leave both output lands unterminated. The [R4M hold](../../READINESS.md) applies. No chamber, gas, pressure regime, approved fixture, field measurements or facility signatories were available for this review.

## Interface drawing

```mermaid
flowchart TD
  DC["Protected DC source"] --> CUT["Independent branch cutoffs"]
  CUT --> CARD["R4M power stage"]
  CUT --> AUX["Auxiliary and pulser feeds"]
  AUX --> CARD
  CARD --> STORE["OUT_P and BANK_D"]
  STORE --> BREAK["External series interruption"]
  STORE --> SINK["Supervised dissipation"]
  BREAK --> HEAD["Qualified fixture or reactor"]
  CARD --> T2["External insulated T2 assembly"]
  T2 --> HEAD
  STORE -.-> MON["Separate protection measurements"]
  HEAD -.-> MON
  MON -.-> TRIP["Independent latches and feedback"]
  TRIP -.-> CUT
  TRIP -.-> BREAK
  TRIP -.-> SINK
```

Solid arrows mark energy domains. Dotted arrows mark protection requirements. The layout does not implement this complete system. Review the [pin map](interfaces.csv), [harness cases](wiring.csv), [equipment scopes](../../R4P/review/equipment-inquiry.csv) and [electrical study](README.md) together.

| Boundary | Existing evidence | Required disposition |
| --- | --- | --- |
| DC input | 115–125 V DC comparison at J1/J2. The 140 V test is a simulated stress only. | Confirm independent limiting, interruption, return and source-state measurement. Keep AC mains off R4M. |
| Other feeds | J9–J11 share J12. J201/J202 is the pulser branch. J3 and J4 represent other supply and control paths. | Document every energy source, backfeed, loss of return and isolation barrier. A common loss must leave energy removal available. No USB connection. |
| Stored output | J123 and both existing monitors are upstream. J124 and J5 are downstream. J6 is common. | Require separate, valid readings on OUT_P, BANK_D and load side, including proof of discharge and contact state. The gap does not provide galvanic isolation. |
| Head and sensors | Only T2 primary on board. J8 expects externally conditioned signals. | Require approved insulation, feedthrough, cable, strain relief, isolation of the instruments and separate protection sensors with measured transfer functions. |
| Interlocks | J118, J120, J121, J122, pilot and source status | Audit shorts that mimic permissives. Prove independent stop, thermal and flow response, disconnected pilot, loss of communications, failed sensors and contact welding. J121 coil command cannot prove isolation. |

### Records needed before acceptance

Use the [template](protocol-template.json) to identify controlled documents or provide values with units, tolerances, measurement bandwidth and revision. Keep private records in the laboratory's controlled system. Include only approved references in this project.

- **Reactor owner** supplies chamber and electrode drawings with gap tolerances, insulation and cable return, gas composition, absolute pressure, flow, exhaust and cooling ranges. Include parasitic capacitance, breakdown scatter, sustaining voltage and current histories, open, short, extinction and recovery data. An oscillator trace or resistor screen alone cannot establish the load.
- **Facility owner and safety reviewer** approve the enclosure, exclusion zone, protective bonding, emergency isolation, stored energy verification, fire and thermal containment, optical and UV shielding, chemical and exhaust controls, pressure or vacuum protection and site response plan. Record the applicable procedures and independent reviewer. For US workplace context consult [OSHA 1910.333](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.333). Site applicability requires local review.
- **Instrumentation lead** supplies the independent fixture and calibration reports, signal definitions, signed voltage and current convention, bandwidth, synchronization error, power and voltage uncertainties, detector thresholds and worst-case interruption measurements. Confirm both storage nodes and the downstream side after every event.

## Proposed acceptance logic for archived records

The lab must agree the time windows, allowed energy in both directions, temperature, uncertainty, trial count, minimum repeat count, controls and abort limits **before** any exposure. The historical 10 s comparison is a separate claim with no assumed target. A control is a predeclared quiet reference. Record every trial, including failures. Independent acceptance of a non-reactor fixture and a separate decision for a reactor test are prerequisites.

| Observation | Classification |
| --- | --- |
| Electrical disturbance without correlated optical evidence | Switching artifact or inconclusive event. Retain as a miss. |
| Brief optical event with no verified coincident electrical event | Flash only. Retain as a miss. |
| Correlated ignition with loss before the declared end | Strike without demonstrated persistence. Retain as a miss. |
| Optical threshold, positive voltage and current threshold continuously satisfied from the declared post-flash start through the full observation window | Candidate persistent event subject to power, energy, thermal, uncertainty, control, repeatability and shutdown review. |

**Reject the evidence** if a signal saturates, timing or calibration is invalid, negative control is active, a limit is exceeded, or safe shutdown cannot be verified. Require independent termination for unsafe pressure, gas, flow, temperature, interlock, electrical, containment, control or measurement conditions. A failed or aborted capture must remain in the failure log even when the checker rejects the submission. No automatic retry.

### File contract

Declare `quiet_tail_ns` in the criteria as a positive integer. Each record must end with at least this duration of below-threshold absolute current and light with the flash flag clear. A quiet tail cannot replace independent evidence of residual voltage, branch isolation or contact state. Reformatting an existing numeric record does not count as a new trial.

1. Copy the JSON template. Use the R4M PCB, schematic and inquiry BOM hashes as design references. The laboratory must also identify the actual sample, as-built BOM, controller, protection equipment and fixture in the controlled records. Changes to those design files invalidate the current template.
2. Fill criteria and limits with approved numbers. Use at least two persistent candidates and at least one quiet control for the software comparison. The lab sets the required repetitions. The checker compares the declared bank maximum plus uncertainty with 325 V, and the moving power limit plus uncertainty with 300 W. Retain instantaneous peaks separately. A uniform sample count must correspond to one 130 kHz period within half a sample. Check alignment, uncertainty, signal aliasing and the difference between sample and continuous-time peaks independently.
3. In the attempts array, give each record a distinct ID, outcome (`persistent`, `miss` or `control`), raw SHA-256, unique shutdown report ID, maximum of both measured bank voltages and disposition. Use keys `id`, `outcome`, `raw_sha256`, `shutdown_id`, `bank_peak_V`, `disposition`. Supply one raw CSV per attempt in that order using the [signal header](../../R4P/review/signal-template.csv). All must share the stated measurement basis.
4. Run the [offline checker](../../source/README.md#r4m-protection-regression). It checks counts, data consistency, sample bounds and candidate persistence. The separate bank and shutdown records, physical isolation, calibration, independence, documented misses and signatures require human verification. A complete submission still returns HOLD.

No demonstration, power rating, system approval or flight qualification follows from this record.
