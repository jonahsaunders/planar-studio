# PlasmaBridge manufacturing plan

**Decision on 17 December 2026** · Seek engineering review and budget quotes. Hold material purchase, tooling, fabrication, assembly and power. There is no firm cost or ship date. The [R4Q converter](../R4Q/README.md) and [R4R limiter](../R4R/README.md) remain separate. The first proposed product is a laboratory research supply for one specified load. The simulation target is 230 W with a 300 W ceiling. No continuous power rating or end-use approval has been demonstrated.

## Start with two independent requests

1. **Process feasibility.** Use [the C01 request](supplier/REQUEST.txt) and the isolated [coupon PCB](C01/C01-DFM-ONLY.kicad_pcb). Request written review of the 0.20 mm lands, 0.20 mm mask gaps, nine selectively filled holes, copper construction and larger-board handling. Ask [JLCPCB engineering](https://jlcpcb.com/help/article/contact-jlcpcb) and [AdvancedPCB](https://www.advancedpcb.com/en-us/contact-us/) for independent responses. No supplier has accepted the job. Request a human review before committing to an automated order.
2. **Budgetary pricing.** Send [the separate request](BUDGET-REQUEST.txt) to a contract manufacturer with in-house or partner magnetics capability. Its [five-unit response](../R4Q/review/vendor-response.csv) includes 102 exact material groups plus 11 goods and service lines. It contains no converter CAM. Request a separate protection, enclosure, harness, fixture, reactor, laboratory and compliance budget. Keep those additional costs visible outside the board subtotal.

The [published fabrication table](https://jlcpcb.com/capabilities/Capabilities?type=1) lists a 0.25 mm general minimum SMD pad dimension, while U4 uses 0.20 mm width at 0.40 mm pitch. Widening to 0.25 mm leaves a 0.15 mm gap, below the 0.20 mm spacing listed for a 2 oz mask bridge. Get a written process exception or move this layout to a qualified supplier. If neither works, evaluate separating the fine-pitch logic onto a lighter-copper board with revised isolation, pinout and mechanical reviews. Do not change copper weights on the planar windings as a shortcut. The [single-board assembly size range](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) includes the converter dimensions. Panelization, carrier, board support and handling require a separate decision.

## Proposed build sequence

Quantities are planning choices. Agree the minimum lot and acceptance limits before buying anything. No stage below is authorized by the presence of its files.

| Stage | Owner and proposed quantity | Evidence to proceed | Stop or rework |
| --- | --- | --- | --- |
| 0 · Define the load | System lead and qualified lab, one intended use | #40 approved interface and measured envelope for ignition, sustain, extinction and faults. Define duty, duration, cooling, isolation, uncertainty, intended market and test criteria. | No actual load specification means no converter freeze. C01 quotation can proceed independently. |
| 1 · Prove the process | Fabricator and assembler, 5 C01 coupons, 3 fitted | Approve stack, panel and stencil drawings, quote and inspection criteria before a separate coupon release. Retain 01, section 02, inspect 03 before 04–05. Obtain microscopy, print inspection, AOI, U4 X-ray and lot traceability. | Reject silent land edits, missing caps, unintended merged openings, unreviewed deviations and incorrect orientation. |
| 2 · Fit and support | Mechanical lead and assembler, start with 1 full-size fit witness | After process acceptance and mechanical drawing review, verify the [390 × 370 mm fit-only project](../R4Q/fit/summary.json), 15 cutouts, 8 mounts, offsets and cable access. Use a separate fixture or representative masses to check support for L1 and magnetics. | C01 establishes no full-size warpage, thermal, insulation or magnetic performance. The fit witness has no installed power stage. |
| 3 · Freeze one candidate | Electrical, magnetics, controls and lab leads | Resolve the design gates below. Freeze one coordinated drawing set, BOM, approved suppliers, test procedure, markings and revision. Re-run manufacturing checks and obtain written supplier sign-off and a fresh price. | Hold if any protection device or load is still an ideal placeholder. Revisit affected coupon and fit checks after changes. |
| 4 · Engineering build | Contract manufacturer, 5 inhibited assemblies proposed | Approve one first article before the other four. Review as-built records and unpowered inspection. Preserve all specified inhibits and retain one reference board. | Quarantine defects. A passed inspection grants no energized test permission. |
| 5 · Design verification | Independent reviewer and qualified laboratory | Separate written lab approval, isolated controls evidence, protection and shutdown captures, thermal and insulation results, sustained operation under the declared load and duty, fault outcomes and #45 review. | Stop on any gate violation. Resolve root cause and repeat affected verification. No home testing. |
| 6 · Production validation | Quality and manufacturing leads, 25 units proposed | Freeze accepted changes, supplier lots, work instructions, end-of-line fixture limits, calibration, serial records, rework policy and change control. Agree yield and defect thresholds before the run. Confirm applicable market requirements with the compliance lab. | Review every failure and process change. Repeat failed stages before a controlled production release. |

## Electrical work in parallel with the coupon

| Owner | Required design evidence |
| --- | --- |
| Power systems · [#39](https://github.com/jonahsaunders/planar-studio/issues/39) | Implement and review independent protection, interruption and energy handling. 216 of 648 forced cold transfers still fail with capacitance. The 256–260 W true trip range and 4.5 µs total delay are [conditional model assumptions](../R4R/review/budget.json). Preserve failed cases and prove exclusions. |
| Safety and controls · [#41](https://github.com/jonahsaunders/planar-studio/issues/41) | Eliminate the [six remaining short failures](../R4Q/review/stop-summary.csv). Show that fault detection, latch, reset and stored-energy control work through loss of power, faulty feedback and shared failures. |
| Power and magnetics · [#42](https://github.com/jonahsaunders/planar-studio/issues/42) | Revise the 5.2 V supply. The T321 comparison misses 512 of 1,024 corners. Obtain transformer and external secondary drawings, gap and insulation evidence, loss measurements and L1 support review. |
| Embedded controls · [#43](https://github.com/jonahsaunders/planar-studio/issues/43) | Verify safe default startup, watchdog, loss of supervision, fault and reset behavior on the target under an approved isolated test plan. Host tests alone do not qualify firmware. |

## File and cost controls

- [C01](C01/checks.json) is an 80 × 80 mm isolated coupon. It preserves the R4Q U4 and J3 footprint geometry, edge position, local targets and all 80 associated front paste apertures. Twenty disconnected 0.16 mm lines on each copper layer permit local etch inspection. The sparse copper differs from the converter, and all coupon plated holes are the nine U4 drills. The fabricator must separately demonstrate selective hole identification on the full design.
- The full-size fit study has ten placements with **126** front openings. The R4Q converter has **919**. Reject interchangeable stencils or placement lists. Never bridge J123 and J124. Leave J7, R31–R34, R201 and R211 empty. The quotation for the current R4Q baseline does not cover R4R.
- [Assembly review](../R4Q/review/summary.json) shows 308 SMT placements per converter and 1,735 material units for five, including separate core halves. Prior sourcing observations leave [three shortages and 16 unknowns](../R4Q/review/volume.csv). Recheck ES1J, TPS3809I50DBVR and IPW65R019C7 first, then the [20 priority inquiries](../R4Q/review/priority-queries.csv) and all other lines. The earlier $2,317.71 estimate belongs to a different revision.
- Compare landed cost as the sum of charged units times unit prices plus one-time charges and any separately documented exclusions. Divide by accepted units only after losses and rework are accounted for. Do not interpret a blank quote as zero cost. The five-board quote is provisional until the revised drawings are accepted.

## Reproduce and compare

Run these offline commands in the PlasmaBridge-R4 directory with the KiCad 10.0.8 Python environment. Use new output paths outside the checkout. The C01 generator checks the coupon against both its isolated parent and the R4Q converter. The [tests](../source/test_c01.py) inspect both archives and challenge the pricing checks.

```sh
/usr/bin/python3 -B source/test_c01.py
/usr/bin/python3 -B source/c01.py --rfq /path/to/PlasmaBridge-C01-RFQ.zip
/usr/bin/python3 -B source/r4q_estimate.py /path/to/PlasmaBridge-R4Q-Budget.zip
/usr/bin/python3 -B source/quote_check.py --c01 /path/to/returned-pricing.csv
/usr/bin/python3 -B source/quote_check.py --r4q /path/to/returned-vendor-response.csv
```

The coupon ZIP packages X2 layers, separate plated and nonplated drill files, a drawing, part and coordinate lists, inspection records and supplier forms. Its PCB-only project has no schematic or functional circuit. The second ZIP includes only pricing and feasibility material. Neither archive authorizes a build. Check dates, quoted quantity, bundled fees, exceptions and evidence independently. The checker rejects missing prices, underquotes and expired offers. Its result is a completeness check only.
