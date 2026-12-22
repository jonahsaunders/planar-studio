# PlasmaBridge 600 W · Can two planar inductors do the job?

**Research decision · 17 December 2026.** For one laboratory prototype, study an isolated commercial 48 V supply and a custom current-regulated DC converter. Compare a new **12-turn planar winding** with a catalog choke before spending money on a board. The earlier T321 copper pattern would dissipate about **75.5 W per phase** at the proposed current. The entire boost converter has only **33.2 W** of loss allowance at the assumed efficiency.

> [!CAUTION]
> **Concept only.** This page contains estimates. No converter, load, ignition system or protection hardware has been qualified. The [R4 engineering hold](../PlasmaBridge-R4/READINESS.md) remains in effect. No order, fabrication, connection or powered testing is authorized.

[Architecture](#which-reactor-can-it-power) · [Perreault research](#what-david-j-perreault-and-colleagues-established) · [Planar comparison](#can-the-windings-fit-the-loss-budget) · [Cost](#what-to-price-for-one-prototype) · [Reproduce](#reproduce-the-numbers)

![Power path from an isolated 48 V supply through two interleaved planar boost phases, a 280 V link, a buck regulator and a protected DC port](architecture.svg)

## Which reactor can it power?

First obtain the reactor's measured **sustaining voltage and current after ignition**, operating duration and permitted fault energy. These decide whether this architecture is worth pursuing.

| Proposed use | What 600 W would require | Decision |
| --- | --- | --- |
| DC discharge sustaining at 240 V | 2.50 A, equivalent to 96 Ω at that one operating point | Study a 280 V intermediate link and current regulator. Check the available 40 V for ripple, drops and dynamic control. |
| Earlier 270 Ω resistive comparison | 402.5 V from √(600 × 270) | Reject the 280 V link for this load. Even an ideal 280 V source delivers only 290.4 W into 270 Ω. |
| Inductively coupled RF plasma | Frequency, matching network and a measured impedance range | Use an RF generator study. The DC port cannot directly drive an RF coil. |

A plasma can change impedance abruptly. The 96 Ω figure describes one point, and the ignition transient needs its own specification. R4's [stored-energy study](../PlasmaBridge-R4/R4R/README.md) used a 300 W ceiling and a 325 V cutoff. Its protection thresholds and timing proof do **not** carry over to a 600 W design.

### Why split the conversion?

- **Buy the mains stage.** A commercial AC/DC supply handles power factor correction and mains isolation. The 48 V bus shares the hazardous converter return in this proposal. Establish enclosure, earthing and control-interface isolation with the lab.
- **Use two equal boost phases.** Each carries about 6.93 A average at full output. A common clock offsets the phases by half a period. Each phase still needs current sensing and a response to a failed partner.
- **Regulate the discharge separately.** A buck stage provides a fast current loop and a slower power limit. Keep bulk storage upstream of that regulator. Evaluate a stock output choke separately from the two planar boost inductors.
- **Block and discharge independently.** An ordinary boost retains a [conductive path when switching stops](https://www.ti.com/lit/an/snva731/snva731.pdf). Require a separate means to interrupt delivery, divert inductive energy, verify decay on both sides of the cable and latch out restart. At 280 V, every 1 µF stores **39.2 mJ**. Measure actual fault energy at the load as the integral of voltage times current, including energy delivered after a trip. [Pankratz and Hoffman](https://www.advancedenergy.com/getmedia/51796b0a-e922-433d-be1b-d9bcf09a835a/2022-svc-summer-ae-article-reprint.pdf) explain why the two cable ends can give different results.

## What David J. Perreault and colleagues established

These are primary papers from the [MIT Power Electronics Research Group](https://per.mit.edu/publications/). The proposed 48 V to 280 V conversion chain and winding comparisons come from the independent calculations on this page. The authors did not test or endorse PlasmaBridge.

| Paper and evidence | How to use it here |
| --- | --- |
| **Perreault & Kassakian, 1997** · [Distributed Interleaving of Paralleled Power Converters](https://per.mit.edu/wp-content/uploads/2024/02/JPtcasaug97p728.pdf). They compared clocking methods on a three-cell, 50 kHz prototype. | Use phase displacement to reduce input ripple. With two fixed phases, start with a single clock. Their distributed synchronization method solves a more general problem. |
| **Chen et al., 2016** · [Modeling current distribution in planar magnetics](https://per.mit.edu/wp-content/uploads/2015/11/MinjieChen_PlanarMagneticsModel-TPEL-preprint-online-post2.pdf). Their modular layer model accounts for copper layers, vias, gaps and frequency-dependent current sharing. | Evaluate the proposed stack and transition impedances at the ripple harmonics. Equal copper area alone cannot establish equal AC current. |
| **Yang et al., 2019** · [Low-loss inductor structures](https://per.mit.edu/wp-content/uploads/2019/04/JPtpel_2019_HFinductor_structure-Yang-online-post.pdf). Their high-frequency demonstrator used field shaping and multiple small gaps. | Compare gap placement and local copper heating. Their 3 MHz quality factor cannot predict the loss of a DC-biased boost choke. |
| **Ranjram, Acosta & Perreault, 2019** · [Planar magnetic terminations](https://per.mit.edu/wp-content/uploads/2026/08/CONF_Design_Considerations_for_Planar_Magnetic_Terminations.pdf). Their transformer study isolated losses outside the winding window. | Include the end turns, transitions, current crowding and terminal spreading in the resistance budget. The straight copper estimate below omits all four. |
| **Joisher et al., 2025** · [High-power inductor design](https://per.mit.edu/wp-content/uploads/2026/08/JOUR_High-Performance_High-Power_Inductor_Design_for_High-Frequency_Applications.pdf). They demonstrated a shielded 570 nH inductor at 13.56 MHz. | Check the effect of nearby conductors and stray fields. Its 155 kVA reactive rating does not establish real DC output power or DC bias capacity. |
| **Santiago-González et al., 2023** · [Universal-input PFC conversion](https://per.mit.edu/wp-content/uploads/2023/10/jpJESTIEoct23_Santiago_Otten_HFPFC.pdf). Their 250 W prototype integrated isolation, line harmonics and hold-up design. | Keep a custom mains converter out of the first prototype. Revisit integration only if the savings cover compliance and development costs. |
| **Al Bastami et al., 2018** · [Dynamic matching for RF plasma](https://per.mit.edu/wp-content/uploads/2018/03/jpTPEL_March2018_AlBastamiRCNPlasma-online-post.pdf). The team demonstrated matching for 13.56 MHz inductively coupled plasma up to 250 W. | Record the load across its operating states. Reserve impedance-matching techniques for a separate RF design. |

## Power from a 120 V outlet

The assumptions are 90% AC/DC efficiency, 95% per DC stage, 10 W of auxiliary load on the 48 V bus and 0.98 input power factor. These are steady-state estimates. Ignition, inrush, cooling equipment beyond the auxiliary allowance and reactor services are outside the calculation.

| DC load | 48 V demand | AC input | Line current | Input minus load |
| ---: | ---: | ---: | ---: | ---: |
| 300 W | 342.4 W | 380.5 W | 3.24 A | 80.5 W |
| 450 W | 508.6 W | 565.1 W | 4.81 A | 115.1 W |
| 600 W | 674.8 W | 749.8 W | 6.38 A | 149.8 W |

The [MEAN WELL NSP-750-48 data sheet](https://medical.meanwell.com/Upload/PDF/NSP-750/NSP-750-spec.pdf) gives 753.6 W nominal. Check line and temperature derating on page 4. At the assumed efficiencies there is **78.8 W of nominal margin**. If both DC stages manage only 90%, demand rises to **750.7 W**, leaving just **2.9 W**. At 89% each it exceeds the rating by **13.9 W**. Keep the front-end choice open until a loss budget and derating check support it.

At 600 W the modeled overhead consists of 75.0 W in the AC/DC unit, 33.2 W in the boost, 31.6 W in the buck and 10 W in auxiliaries. The two-stage DC path needs about 80.69% combined efficiency at break-even to deliver 600 W from the nominal source with that auxiliary allowance. Allow extra margin for tolerances, line sag and temperature.

## Can the windings fit the loss budget?

**Reject the old winding.** The [T321 primary](../PlasmaBridge-R4/magnetics/planars.json) is an auxiliary transformer winding. Summing its [144 copper segments](../PlasmaBridge-R4/magnetics/planars.csv) gives 2.173 m of 0.34 mm wide copper. The archived 20 °C resistance estimate is 1.57434 Ω. At the new phase current, the DC term alone is 6.925² × 1.57434 ≈ **75.5 W**. This calculation tests the idea of reusing an old trace pattern. There is no measured R4 loss here.

**Compare two new geometries.** The [TDK EELP 43 data, pp. 2–3](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_43_10_28.pdf) supply a convenient reference. The example N87 gapped part B66291G1000X187 and an ungapped B66291G0000X187 mating half give a nominal 355 nH per turn squared. See [TDK's pairing and bias conventions, pp. 6–7](https://www.tdk-electronics.tdk.com/download/540150/f119bbe0ab3d6dd73ae31c6fa9dcf6b9/pdf-ecoresgeneralinformation.pdf). This is a paper comparison. The existing R4 spacer stack is different.

| Turns | Nominal L | Phase frequency | Phase ripple, peak to peak | Phase peak | Combined input ripple, peak to peak | Minimum straight copper loss per phase |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 51.12 µH | 200 kHz | 3.89 A | 8.87 A | 3.09 A | 1.74 W |
| 12 | 51.12 µH | 300 kHz | 2.59 A | 8.22 A | 2.06 A | 1.74 W |
| 16 | 90.88 µH | 200 kHz | 2.19 A | 8.02 A | 1.74 A | 3.09 W |
| 16 | 90.88 µH | 300 kHz | 1.46 A | 7.65 A | 1.16 A | 3.09 W |

For a provisional **3 W copper allocation per phase** (6 W of the 33.2 W boost allowance), the 16-turn layout spends the entire allowance inside the nominal window. The 12-turn case leaves at most 1.26 W for the remaining copper losses. Core loss requires its own allowance. Increasing frequency reduces ripple but can raise core and switching losses. At 300 kHz, with 10% lower inductance and 10% higher phase current, the 12-turn peak rises to **9.06 A**. This sample leaves other combinations of temperature, bias and imbalance untested. Neither winding has passed a thermal or saturation review.

<details>
<summary>Check the assumptions and arithmetic</summary>

- Source demand is output power divided by both DC efficiencies, plus the auxiliary load. AC current is wall power divided by RMS voltage and power factor. Phase current excludes the auxiliary branch.
- For uncoupled, matched boost phases in continuous conduction, use ideal duty D = 1 − 48/280 = 82.86%. The triangular ripple in each winding is ΔI = 48D/(Lf). The current average includes the efficiency estimate while the slopes neglect switch drops.
- With 180° displacement, the summed peak-to-peak ripple relative to one phase is |2D − 1| / max(D, 1 − D). This gives **79.3% of one phase's ripple**, or 39.7% of the ripple of two identical phases switching together. Complete cancellation occurs only at 50% duty. See [TI's interleaving discussion, p. 17](https://www.ti.com/lit/ds/symlink/ucc28070.pdf). No cancellation credit is assigned to the imbalance cases.
- For N turns over four 70 µm copper layers, assume every turn passes twice through a 27.9 mm deep window. Allow the full nominal (35.4 − 8.1)/2 = 13.65 mm window width, with zero spacing. The optimistic resistance of those straight lengths is R = 2ρ × depth × N² / (4 × foil thickness × window width). Use [annealed copper at 20 °C](https://nvlpubs.nist.gov/nistpubs/Legacy/hb/nbshandbook100.pdf#page=17), ρ ≈ 1.724 × 10⁻⁸ Ω m.
- Report only the average-current term I²R for that geometry. Real traces need spacing and returns. Evaluate temperature-dependent resistance, harmonic currents, fringing and core loss separately. [N87 material curves](https://www.tdk-electronics.tdk.com/blob/528882/download/3/pdf-n87.pdf) require matching frequency, temperature, bias and flux conditions.

</details>

### Which winding deserves a layout?

Start with the 12-turn geometry in the CAD model. At 6.925 A, a 3 W copper allowance limits the entire winding to **62.6 mΩ DC** even if AC loss were zero. The optimistic straight sections already use **36.2 mΩ** at room temperature. That leaves about **26.3 mΩ** for returns, terminals and heating before charging any ripple loss. Reject the geometry early if the extracted path consumes that margin. Compare 200 and 300 kHz on total stage loss before selecting a frequency.

## What to price for one prototype

A [TRC listing](https://www.trcelectronics.com/collections/48-volt-medical-power-supplies/products/mean-well-nsp-750-48) showed **USD 228.83** for one example supply. An illustrative USD 400 ceiling would leave **USD 171.17** for everything else. No complete quote supports that target. A documented compatible supply already available to the lab could change the economics more than a small difference in core cost.

Ask for the same single finished unit in each alternative. Use [JLCPCB's published minimum-lot example](https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) of five bare boards and two SMT assemblies as a pricing assumption. Confirm actual minimums and finish one unit with the specialist parts.

| Compare | Include in the quote | Reason to reject |
| --- | --- | --- |
| Two identical planar windings on the power board | Entire heavy-copper lot, custom magnetic cutouts, two core sets, retention and assembly | Full board premium or winding temperature exceeds budget |
| Separate winding boards | Second minimum lot, contacts, support, labor and extra termination loss | Small boards save less than their extra fabrication and fitting costs |
| Catalog choke benchmark | Two bias-rated parts, mechanical support, loss data and stock | Fails the same electrical, thermal or fit constraints |

Count the output choke, semiconductors, sensing, interruption, cooling, housing, cables, ignition interface, freight and test costs in all alternatives. Price only interchangeable scopes. The [R4Q coupon](../PlasmaBridge-R4/manufacturing/README.md) cannot qualify this new stack.

## What to do before layout

1. **Specify the load.** Obtain a lab-approved record of ignition handoff, sustaining voltage and current, extinction, restrike, cable behavior, cooling, duration and maximum fault energy. Stop if the required voltage exceeds the proposed link's usable range.
2. **Compare one winding first.** Use the [Planar Studio layer and winding workflow](../../docs/transformer-design.md) to extract actual path lengths, cross-sections, transitions and clearances. Compare the 12-turn cases against a catalog choke under the same bias and ripple. Require independent bias, field, loss and thermal review. Keep the [model limitations](../../docs/engineering-models.md) visible.
3. **Close the protection design.** Review phase loss, open output, short, ignition coupling, false readings, loss of auxiliary power and residual energy. Use verified interruption and discharge evidence at the load. An ideal shutdown signal cannot certify those functions.
4. **Decide whether to spend.** Obtain comparable quotes, a derated source budget and an independent safety review. Only then decide whether this architecture warrants a dedicated schematic and board.

## Reproduce the numbers

Run from the repository root with Python 3.10 or newer. The check reads the R4 winding records and needs no external packages, network or hardware.

```sh
python3 examples/PlasmaBridge-600W/screen.py
```

[Calculation source](screen.py) · [Five power budgets](power.csv) · [Twelve magnetic cases](magnetics.csv) · [MIT publication index](https://per.mit.edu/publications/)

The script checks the power balance, ripple against the extrema of two ideal triangular waves at 99 duty ratios, the archived copper estimate and the source margin. Use `--write` to regenerate the CSVs after changing assumptions. These checks cover arithmetic only. They do not model control stability, plasma behavior, physical ignition, EMC or hardware safety.
