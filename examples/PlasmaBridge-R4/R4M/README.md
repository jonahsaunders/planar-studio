# PlasmaBridge R4M · Ground reference and production review

[Two-node discharge study and isolated optical test](protection/dual/README.md) · [Generate Glow Bench](../source/README.md#two-node-discharge-and-home-optical-exercise)

[Independent protection study for #39–41](protection/README.md) · [Reactor interface and evidence requirements](protection/interface.md). The external circuit is a simulation only. The board and its seven inhibits are unchanged.

**Engineering hold. No order, fabrication, assembly, mains or USB connection, programming or energization.** Keep J7, R31 through R34, R201 and R211 empty. Leave J123 and J124 unterminated. The separate witness is also unapproved.

[Offline dashboard](review/index.html) · [OSCAR research and integration boundary](oscar/README.md) · [KiCad project](PlasmaBridge_R4M.kicad_pro) · [Board](PlasmaBridge_R4M.kicad_pcb) · [Schematic](PlasmaBridge_R4M.kicad_sch) · [Full-size fit study](fit/R4M-Fit-Only-HOLD.kicad_pro) · [Reproduction](../source/README.md#r4m-reproduction)

[Get the full project tree](../README.md#get-the-project) · [Open evidence](../READINESS.md) · [Fit project guide](fit/README.md) · [Pricing scope](../PURCHASE.md) · [Supplier brief](../RFQ.md)

Open this directory in KiStack Backplane with its parent libraries intact. The [settings](.backplane.json) select R4M. The [unpowered mechanical layout](fit/) is a separate PCB-only project.

## 3D view

[![PlasmaBridge R4M with five planar transformers, the Renco choke and the split capacitor bank](review/assembly.png)](review/assembly.png)

**[Download the self-contained KiCad 10 model (ZIP)](review/PlasmaBridge-R4M-3D-HOLD.zip?raw=true)**. Extract the entire folder, open `PlasmaBridge-R4M-3D-HOLD.kicad_pcb` in PCB Editor and press **Alt+3**. Keep the `models` and `kicad` folders beside the board. Use the default variant for the full assembly. The model is for visual review only.

If parts are missing in the source project, keep the complete [PlasmaBridge-R4 directory](../) and install the KiCad 10 3D library. The board uses the parent [models](../models/) and [USB connector](../USB4110-envelope.step), the [R4M models](models/) and `${KICAD10_3DMODEL_DIR}`. The ZIP includes local copies of all 65 model files.

### Controller detail

![Controller area in KiCad with local targets and marking field](review/registration.png)

## What this revision addresses

The OSCAR flight reference uses thermal ignition. A qualified heater branch would need a separately engineered supply, load definition, sensors and protection. No NASA equipment is connected or emulated electrically. The [offline viewer](review/index.html) reads already recorded measurements and the [interface record](oscar/interface-review.csv) separates those requirements from plasma power research.

R4M retains the electrical behavior and open hazards of [R4P](../R4P/README.md). Its simulated reduction in interruption power relies on independent external actions absent from the hardware. The 4 µs assumption is shorter than the modeled worst input delay of 4.80 µs. The separated positive output still shares its return. There is no approval for heater drive, plasma operation or an energized fixture. The [R4P evidence register](../R4P/review/evidence.csv) remains open.

| Physical change | Verification |
| --- | --- |
| Two local optical targets near U4 | FID4 and FID5 supplement the three global targets. Each has a 1 mm copper disc and a 3 mm mask opening. See [coordinates](review/registration.csv). |
| Lot and serial field | A 10.5 × 30 mm front outline sits at x 52–62.5, y 40–70 mm from the upper left. The check excludes via and footprint boxes within 0.5 mm. No applied label, adhesive or marking process is qualified. |
| Connector orientation | The silk adds pin-one numbers at J118 and J120–J122. Checks locate the corresponding signal terminals. The R51 legend moved clear of FID4. |
| Inspection | Additional outlines identify the four command inhibits and the two shot inhibits. The output area carries a no-link reminder. The [inspection sheet](review/inhibit-inspection.csv) covers 14 empty pads. |

[Electrical and manufacturing summary](review/summary.json) · [ERC](review/erc.json) · [DRC](review/drc.json) · [Refill and parity](review/drc-refill.json)

R4M has 406 footprints. All 404 earlier locations, 1,066 exported pin assignments, track and via geometry and zone boundaries match R4P. Refilled copper can change around new fiducials. The native checks found zero reported violations. IPC-D-356 comparison matched 1,826 records on the revised PCB, with 203 named test nets. The process also compares default and RFQ-HOLD plots, pad flashes, 668 winding segments, profile, drill data, SMT positions and DNP populations. No as-built measurements were made.

## Three different assembly scopes

| Scope | Purpose | Constraints |
| --- | --- | --- |
| R4M default and RFQ-HOLD | Full-design cost and layout comparison | 338 active placements across 305 SMT, 27 ordinary through-hole, one L1 and five transformer positions. Seven mandatory inhibits. The [placement list](review/R4M-placement-review.csv) is for comparison. |
| R4M FIT-HOLD | Ten-position unpowered fit comparison with five fiducials | **Reject the native full-board paste export.** KiCad retained 913 front openings in this check. Only 126 belong to the fit selection. |
| [R4M-Fit-Only-HOLD](fit/R4M-Fit-Only-HOLD.kicad_pcb) | Full-size unrouted witness | Ten placements, five fiducials, eight mounting holes, 15 cutouts and zero tracks or zones. Its native front paste matches the 126 selected openings by reference, coordinate and aperture geometry. No rear paste. |

![Full-size, unrouted mechanical witness from KiCad](fit/full-size.png)

The [witness check](fit/summary.json) confirms the profile and exact positions. Use the [fit-only list](review/fit-only.csv) and [trace form](review/fit-trace.csv) for this scope. It omits the converter, other components and board drilling unrelated to the selected parts and mounts. It cannot demonstrate full-board bow, copper balance, solder thermal behavior, actual assembly yield, insulation or power performance. The older [80 × 55 mm witness](../witness/) has different coordinates. The native isolated witness does not fix the main board's FIT-HOLD plot behavior.

## Factory review

[12 questions for the manufacturer](review/factory-review.csv) · [60 narrow U4 lands](review/fine-pitch.csv) · [Mask pairs](review/mask-limit.csv) · [Fill locations](review/selective-fill.csv) · [Profile](review/profile.csv) · [Holes](review/drills.csv)

- **Fine pitch.** U4's 60 perimeter pads measure 0.20 × 0.875 mm at 0.40 mm pitch. JLCPCB's [general capability table](https://jlcpcb.com/capabilities/Capabilities) lists a 0.25 mm minimum SMD land dimension and 0.20 mm pad spacing for 2 oz mask bridges. Widening a 0.20 mm pad to 0.25 mm would leave just 0.15 mm. Obtain a written fine-pitch process determination or redesign the controller packaging and recheck the land pattern. No exception is presumed. U4 has nine 0.30 mm plated features under the exposed pad. Confirm selective fill, cap, registration and inspection criteria. J3 has four intentionally shared land pairs.
- **Board handling.** The board is 390 × 370 mm, 2 mm thick, four layers, nominally 70 µm copper per layer with ENIG. Seek [Standard single-PCB review](https://jlcpcb.com/capabilities/pcb-assembly-capabilities). The published 250 × 250 mm panel entry is smaller than this board. A planning allowance of 5 mm along each long edge gives 390 × 380 mm. The left edge contains J3. The allowance is based on [JLCPCB process guidance](https://jlcpcb.com/help/article/specifications-for-adding-process-edges-and-positioning-holes). There is no approved carrier, rail, tab, tooling or depaneling design.
- **Manufacturing controls.** Require a controlled stack, hole and plating tolerances, support review, orientation proof, identification, lot traceability and inspection criteria. The component annular minimum is a nominal 0.26 mm, close to the project's 0.254 mm floor. Confirm manufacturing capability from actual samples. A clean KiCad report does not resolve those questions.

## Volume comparison

[PartFinder input](review/R4M-partfinder-HOLD.csv) · [Demand by part](review/demand.csv) · [Priority list by scale](review/source-actions.csv) · [Volume inquiry](review/tier-inquiry.csv) · [Quote status](review/quote-status.csv)

| Boards | Component units | SMT placements | Archive covered | Short groups | Unknown groups | Known unit gap |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 5 | 1,715 | 1,525 | 83 | 3 | 16 | 24 |
| 25 | 8,575 | 7,625 | 79 | 7 | 16 | 298 |
| 100 | 34,300 | 30,500 | 74 | 12 | 16 | 2,728 |
| 1,000 | 343,000 | 305,000 | 62 | 24 | 16 | 59,244 |

These are independent lot scenarios using historical observations. No stock or allocation is confirmed. There are 343 purchased units per comparison board because each of five magnetic positions requires two core halves. The [sensitivity column](review/volume.csv) separately adds 2% rounded up plus five units per SMT group to illustrate feeder allowances. The table and blank inquiry use exact quantities with no buffer. The inquiry has 102 part groups and 11 service rows per tier. Per-lot lines stay at one. All 452 rows remain unpriced. Quote each tier separately and confirm packaging, feeder allowance, setup charges, delivery, stepping, lot and traceability. The [external equipment scopes](../R4P/review/equipment-inquiry.csv) are excluded.

No supplier was contacted. No native CAM package is released. Ground integration, manufacture, testing and any flight program require separate decisions.
