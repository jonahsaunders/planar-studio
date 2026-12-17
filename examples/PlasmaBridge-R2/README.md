# PlasmaBridge R2

PlasmaBridge R2 is a green, four-layer planar plasma power supply study. JLCPCB priced five bare boards at **$491.28**, down $117.30 from [R1](https://github.com/jonahsaunders/planar-studio/tree/9460f7648805bee6705e087fb3cfadecd57d6518/examples/PlasmaBridge-R1). The changes remove sidewall plating and the black solder mask surcharge.

> [!CAUTION]
> **Engineering hold. Do not order, fabricate, assemble, program or energize.** This is an unbuilt design. The enclosure can no longer contact the board through plated edges. [See open issues](#engineering-hold).

[Download the R2 review ZIP](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/main/examples/PlasmaBridge-R2-HOLD.zip) · [Cost and engineering review](PlasmaBridge-R2-review.pdf) · [PCB](PlasmaBridge_R2.kicad_pcb) · [Schematic](PlasmaBridge_R2.kicad_sch) · [Schematic PDF](review/schematic.pdf)

[![PlasmaBridge R2 with green solder mask, two inset chassis rails and eight exposed stud lands](review/assembly/top.png)](review/assembly/top.png)

[Perspective](review/assembly/perspective.png) · [Underside](review/assembly/bottom.png) · [Front copper](review/layers/PlasmaBridge_R2-F_Cu.svg) · [Inner 1](review/layers/PlasmaBridge_R2-In1_Cu.svg) · [Inner 2](review/layers/PlasmaBridge_R2-In2_Cu.svg) · [Back copper](review/layers/PlasmaBridge_R2-B_Cu.svg)

## What changed

Both faces now use green solder mask and white silkscreen. The board retains the 390 × 370 mm profile, 2.0 mm thickness, nominal 2 oz copper on every layer, ENIG finish and original windings.

R2 removes the twelve edge mask openings, six plating markers and the project’s edge-plating flag. Each long side has a continuous 4.00 mm rail on each outer layer with 1.15 mm minimum clearance to the routed edge. The design applies a 1.00 mm minimum copper-to-profile rule to all nets. **Leave every sidewall unplated**, including the bevels and internal cutouts. The existing plated bores, vias and exposed mounting lands stay in the design. The old R1 edge map does not apply.

| Chassis net | Plated studs | Retained stitching vias | Rail center from top |
| --- | --- | ---: | ---: |
| CASE_N | H1–H4 | 37 | 3.15 mm |
| CASE_S | H5–H8 | 37 | 366.85 mm |

The [edge checks](review/edge-check.json) verify all 28 chassis segments in the outer Gerbers. The other 192 routed nets, all 1,004 pin assignments, 381 footprints, inner-layer traces and zone outlines match R1. The [76-net coverage screen](review/routing.json) remains at 55.10 mm without assigned reference copper. The [winding comparison](review/winding-cam.json) matches 630 auxiliary winding strokes. These are CAD checks. Electrical and thermal performance remain unmeasured.

## JLCPCB prices

The [online calculator](https://cart.jlcpcb.com/quote) detected four layers and 370 × 390 mm from the R2 Gerbers. The following USD estimates use the standard build time on 16 December 2026, US UPS Express Saver DDP shipping, no coupon, green FR-4, 2.0 mm, 2 oz outer and inner copper, 1 µin ENIG, epoxy filling and capping, and no edge plating. Supplier review, tax and destination-specific adjustments may change the result.

| Bare boards | Fabrication | Shipping estimate | Combined | Per board with shipping |
| ---: | ---: | ---: | ---: | ---: |
| 5 | $491.28 | $52.87 | $544.15 | $108.83 |
| 10 | $760.38 | $87.49 | $847.87 | $84.79 |
| 20 | $1,298.48 | $145.33 | $1,443.81 | $72.19 |

Removing edge plating saves $109.30 for five boards. Green saves another $8.00. For ten qualified boards, one lot costs $240.43 less with shipping than two five-board orders at these rates. The site also displayed a desktop offer starting at $486.28 for five, excluded from this comparison.

[Charge breakdown](review/jlcpcb-fees.csv) · [Quantity and option comparisons](review/jlcpcb-quote.csv) · [Assembly budget assumptions](review/assembly-estimate.json)

### Other cost options

- OSP reduces the five-board estimate to $457.98. R2 keeps ENIG because stud and test contact surfaces and the assembly sequence need review before changing the finish. See [JLCPCB’s finish comparison](https://jlcpcb.com/blog/pcb-manufacturing-process-step-by-step).
- Changing only the inner layers to 1 oz prices at $427.00. This changes the winding and plane resistance. Recalculate losses and thermal margin before considering it.
- Ordinary plugged vias price at $451.74. This option does not resolve U4’s nine plated thermal holes. R2 retains the fill-and-cap allowance. These comparisons are independent.

### Assembly

JLCPCB’s Standard top-side option added two 5 mm handling rails for a 390 × 380 mm panel and priced the five PCBs at **$502.27**. Parts and assembly charges were blank. An illustrative [fee model](tools/quote_check.py) using the [published rates](https://jlcpcb.com/help/article/pcb-assembly-price) gives $752.73 including the panels and estimated top-side processing, before components, shipping, tax, through-hole assembly and custom magnetics. No order was placed.

All 290 SMT placements, 21 through-hole parts and six custom magnetics are unchanged. The [historical parts model](review/cost-scenarios.csv) compares inherited selections with S6. There is no R1-to-R2 BOM saving.

[SMT BOM](review/assembly/SMT-BOM-HOLD.csv) · [SMT placements](review/assembly/SMT-CPL-HOLD.csv) · [Other assembly](review/assembly/secondary-assembly-HOLD.csv) · [Unresolved SMT items](review/assembly/quotes-SMT.csv) · [Do not fit](review/assembly/do-not-fit.csv)

## Engineering hold

- Validate mounting and chassis bonding with no edge contact. Check fault-current capacity and shielding. Keep the two chassis nets separate from one another and from signal returns.
- Confirm the actual stack. The five stock choices reviewed showed 61 µm inner copper and none matched the specified 0.24 / 1.24 / 0.24 mm dielectric gaps. Pricing uses the nominal 2 oz option.
- Confirm the [nine U4 thermal holes](review/U4-selective-fill.csv) with JLCPCB. CAM identifies them as component drills. Verify selective fill, capping, the 0.20 mm lands, mask webs and [oversize via exclusions](review/assembly/no-blanket-fill.csv). The CAM archive is for inspection only.
- Confirm 19 SMT and two through-hole sourcing positions, harness retention and connector polarity. The [prior electrical issues](https://github.com/jonahsaunders/planar-studio/blob/6fe4a4bf061bf68bdb2dced7cd38892cdd4d4ad0/examples/PA300ONE-S6/VERIFICATION.md) include power overshoots, pulse shortfalls and sense-rail excursions. Keep J7, R31–R34, R201 and R211 unpopulated. No mains connection is approved.

## Open and verify

Extract the ZIP with its libraries and open the folder in Backplane or [PlasmaBridge_R2.kicad_pro](PlasmaBridge_R2.kicad_pro) in KiCad 10. The [Backplane configuration](.backplane.json) points to R2. Some 3D bodies are simplified.

[DRC](review/drc.rpt) · [ERC](review/erc.rpt) · [Assembly checks](review/validation.json) · [Pour checks](review/planecheck.json) · [Rail coordinates](review/chassis-rails.csv)

Use a disposable copy, the KiCad 10.0.6 Python interpreter, matching kicad-cli on PATH and standard libraries and 3D models. Run `python tools/verify.py --views` to regenerate checks and renders. To rebuild the native files first, run `python tools/build_r2.py /path/to/PlasmaBridge-R1` in the extracted R2 directory. The rebuild overwrites R2 files. The PDF and web quotes are snapshots. SHA256SUMS.txt covers the original distribution.

[Source notices](NOTICE.md) · [License](LICENSE) · [KiStack notice](tools/KiStack-MIT.txt)
