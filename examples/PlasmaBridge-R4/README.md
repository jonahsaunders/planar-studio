# PlasmaBridge R4 · Commercial output choke

**[Open the release tracker](https://github.com/jonahsaunders/planar-studio/issues/38)** · [Remaining work and evidence](READINESS.md) · [Review ZIP](https://github.com/jonahsaunders/planar-studio/raw/refs/heads/plasmabridge-r4-wound/examples/PlasmaBridge-R4-HOLD.zip) · [Project](PlasmaBridge_R4.kicad_pro) · [Board](PlasmaBridge_R4.kicad_pcb) · [Schematic](PlasmaBridge_R4.kicad_sch)

> [!CAUTION]
> **Engineering hold. Do not order, assemble, program or energize.** The converter is unbuilt and inhibited. The schematic has no approved reactor connection, independent interruption system or live controller firmware. Keep J7, R31–R34, R201 and R211 unpopulated. Never connect mains to this card.

R4 now specifies **one finished Renco RL-1256-6-2200** on the only L1 pin pair. The 46 mm holes and alternate winding assembly have been retired. Five planar transformers remain. The [L1 selection](L1/README.md) and [transformer study](magnetics/README.md) describe the separate qualification tasks.

[![PlasmaBridge R4 with the finished Renco choke at the right of the main board](review/assembly.png)](review/assembly.png)

## Next decision

Resolve [stored energy after interruption](https://github.com/jonahsaunders/planar-studio/issues/39) and [define the reactor and lab boundary](https://github.com/jonahsaunders/planar-studio/issues/40) before considering a build. An offline comparison found that **108 of the 112 high-bank cases** that exceeded the 300 W cycle-average ceiling still exceeded it with zero bridge command. An independent passive model confirmed those 108 cases. The [readiness review](READINESS.md) separates modeled failures from untested hardware and defines the evidence needed for a sustained plasma claim.

## Five-board planning budget

The [priced BOM](BOM/priced-Renco-HOLD.csv) includes five Renco inductors at $25.25 each, or $126.25. The subtotal is **$2,317.71 for five boards**, or $463.54 each before open costs. The December 17, 2026 review carries forward prior panel and assembly estimates. The revised drill pattern still needs a supplier quote. Six unpriced lines include three spacer types, the T2 external secondary, mechanical fitting and magnetic qualification. External protection, instrumentation, enclosure, reactor, shipping and taxes are outside this subtotal.

[Population](BOM/Renco-population.csv) · [Secondary assembly](BOM/Renco-secondary-assembly-HOLD.csv) · [SMT BOM](BOM/SMT-BOM-HOLD.csv) · [Placement](BOM/SMT-CPL-HOLD.csv) · [21 sourcing positions](BOM/supplier-review.csv) · [Open RFQs](BOM/unquoted-HOLD.csv) · [DNP list](BOM/do-not-fit.csv) · [Summary](BOM/cost-summary.json)

## What changed in KiCad

The main board stays 390 × 370 × 2.0 mm with four nominal 2 oz layers, green solder mask and unplated edges. L1 has two 2.20 mm plated holes 35.56 mm apart and a separate 4.80 mm nonplated center hole. The RECT_P and OUT_P routes terminate on the new pair. The geometry comparison to R3 checks the other pads, 668 copper graphics, board profile and 63 zone outlines. The 290 front-side SMT positions match between BOM, placement file and population. No fabrication package is released.

[Geometry checks](review/checks.json) · [Saved board DRC](review/drc-saved.txt) · [Refilled DRC and schematic parity](review/drc.txt) · [ERC](review/erc.txt) · [Schematic export](review/schematic.csv) · [Reproduce](source/README.md) · [Notices](NOTICE.md) · [License](LICENSE)
