# Reactor interface · open questions for the laboratory

For the later [OSCAR ground reference and offline data review](../PlasmaBridge-R4/R4M/oscar/README.md), see PlasmaBridge R4M. PA300R is a separate plasma study. Neither project establishes a direct interface to NASA equipment.

**PA300R R0 · Engineering hold**  
The interface is provisional. This document requests existing engineering data and assigns ownership for the remaining design decisions. It is not a procedure for operating or testing an unqualified reactor.

## Which equipment is intended?

| Reference | What is known | Decision |
|---|---|---|
| [OSCAR](https://ntrs.nasa.gov/citations/20220013937) | The cited KSC comparison identifies oxygen-enriched combustion. | If the goal is that particular reactor, obtain the exact heater or igniter interface and process controls. Do not assume a DC arc is appropriate. |
| [Plas-Gas and related research](https://ntrs.nasa.gov/citations/20210024444) | Plasma-driven waste conversion has been studied under controlled conditions. | A separately identified reactor is needed. Its gas environment and power requirements cannot be inferred from a project name. |
| [Cain, Tomovic and Bond](https://ntrs.nasa.gov/citations/20260008348) | Laboratory converter, resistive characterization and partial spark demonstration. | Use as a design reference. No validated strike-to-sustain handover, allowable input impulse or reactor duty cycle for PA300R follows from this report. |

## Minimum evidence for an electrical design decision

| Owner | Existing records requested | What the records decide |
|---|---|---|
| Reactor owner | Assembly number and revision, process name, electrode and feedthrough drawings, gap tolerances, insulation and protective bonding | Source family, permissible voltage stress and separation requirements |
| Process lead | Medium, contaminants and by-products, pressure and flow envelopes, cooling, duty, chamber limits and ventilation assessment | Whether the proposed installation can contain the process and reject heat |
| Instrumentation lead | Synchronized terminal voltage and current traces with units, timebase, polarity, calibration, uncertainty, bandwidth and measurement locations | Normal load range, dynamic impedance and whether the source remains controllable |
| Head manufacturer | Existing qualified start, transition, sustain, arc-loss and fault data, including reverse energy and allowed transients at the upstream source | Whether a matched commercial source is mandatory or a protected DC interface is feasible |
| Power and safety engineering | Signed limits on instantaneous, cycle-averaged and time-averaged power, stored energy, residual energy, shutdown time and restart conditions | Interruption, isolation, discharge, sensing independence and required diagnostic coverage |
| Equipment supplier | Exact instrument configuration, compatible loads, isolation and fault behavior, off-state and residual output data, response to loss of analog signal, input current and inrush | Whether the equipment bay is compatible with a standard 120 V branch circuit |

## Decision path

1. Identify the reactor and confirmed process. A combustion igniter and a sustained arc supply are separate engineering tasks.
2. Compare existing measured data against the complete source envelope. Account for transients, stored energy and stability. The static resistor calculation alone is insufficient.
3. If the source manufacturer cannot approve the load and pulse exposure, use a matched source and reactor assembly or redesign the conversion stage. Do not attach an ignition accessory to the proposed DC instrument.
4. Require independent energy interruption, enclosure protection, manual reset, discharge verification and process supervision. Loss or shorting of a command, loss of feedback and failure of either controller must have documented outcomes.
5. Close mechanical, insulation, thermal, EMC, process safety and supplier reviews on the actual design before any powered qualification. R0 provides no release for these steps.

**Most useful next document:** the reactor manufacturer's controlled interface drawing or the exact NASA experiment identifier, with its as-tested electrical load data. An assembly photograph or a nominal wattage cannot establish compatibility.
