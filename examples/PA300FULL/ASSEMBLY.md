# PA300FULL · JLCPCB feasibility review

**HOLD · No order or supplier upload.** This is a mixed SMT and through-hole design for three separate Standard PCBA feasibility reviews. Each job has independent reference numbering, Gerbers, Excellon drill files, BOM and placement list. No combined board panel is defined. [System constraints](SYSTEM.md) take precedence over the nominal manufacturing checks.

| Board | Candidate jobs | SMT + THT | Catalog candidates | Unmatched | Paste · top | Plated / unplated drill hits |
|---|---|---:|---:|---:|---:|---:|
| M | [BOM](01-Main/review/BOM-HOLD.csv) · [CPL](01-Main/review/CPL-HOLD.csv) · [CAM](01-Main/review/CAM-HOLD.zip) | 95 + 21 | 104 | 12 | 340 | 353 / 2 |
| G | [BOM](02-Guard/review/BOM-HOLD.csv) · [CPL](02-Guard/review/CPL-HOLD.csv) · [CAM](02-Guard/review/CAM-HOLD.zip) | 71 + 4 | 75 | 0 | 203 | 132 / 6 |
| H | [BOM](03-Head/review/BOM-HOLD.csv) · [CPL](03-Head/review/CPL-HOLD.csv) · [CAM](03-Head/review/CAM-HOLD.zip) | 7 + 4 | 10 | 1 | 16 | 20 / 4 |

The 202 placements exclude 61 features such as harness lands, probes, fiducials, chassis holes, DNP parts and custom magnetics. See the population ledgers for [M](01-Main/review/population.csv), [G](02-Guard/review/population.csv) and [H](03-Head/review/population.csv). Never merge the three BOMs by designator. **G.R31–R34 are fitted. Only M.R31–R34 and M.J7 are DNP.**

## Sourcing

[189 placements have candidate codes](tools/catalog.csv). The [remaining 13](sourcing-gaps.csv) comprise M.C4/C8, M.C35/C36, M.D1/D2, M.R41–R46 and H.U2. Codes inherited from the earlier [catalog](../pa300-c3-dfm3/manufacturing/catalog.csv) were reused by exact MPN, except for the removed ES2J and legacy USB entries. Additional matches use linked JLCPCB or LCSC listings. The unconfirmed C90110 mapping for C4/C8 was cleared in A0. Use only Taiwan Semiconductor for the current M.D1/D2 ES2J candidate, pending the exact ordering suffix. H.U2 needs the wide lead-form option, not a generic DIP-4. Quotes, stock, lead times, lifecycle and packaging remain unverified.

JLCPCB's [assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), [BOM guidance](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly), [CPL guidance](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) and [matching process](https://jlcpcb.com/help/article/component-matching-guidelines-for-pcba-orders) inform this review. A listed part or a filled CSV field does not mean procurement or assembly was accepted. The [equipment list](equipment.csv) requires separate sourcing, mechanical integration and qualification.

## A1 artwork

All boards now call for black mask, white front and rear legends and ENIG. The guard and head explicitly record the same copper and dielectric thicknesses KiCad exported in A0. These nominal stackups still require supplier review. The main board retains its four original gold markings, including the C3 family marking. Identify each assembly revision by the white A1 marking and project title block. No new copper or mask openings were added for decoration.

The [scale drawing](PA300FULL-A1.pdf) compares relative board dimensions. Use the outlines in the KiCad projects for actual dimensions. The orbital emblem, tick marks, corner brackets and split rings are printed identification graphics. They are not metrology features or assembly fiducials.

## CAM and assembly actions

1. **Profile and stack.** M is 484 × 160 mm and needs the 484 mm dimension along the 500 mm machine axis. Confirm rail allowance, panel support and flatness before assuming fit. Nominal M construction is 2.00 mm with four 70 µm copper layers, 0.24 / 1.24 / 0.24 mm FR-4 dielectrics, ENIG, black mask and white legend. Confirm the actual pressed stack, minimum etched features, isolation and USB geometry. G and H have nominal 1.60 mm thickness. Confirm their stackups independently.
2. **Transformer and edges.** Keep all three T1 internal routes unplated and the four printed winding sections intact. The previous [edge treatment proposal](../pa300-c3-dfm3/manufacturing/CAM-REVIEW.md) covers only X = 10–105, 121–355 and 371–474 mm on each long edge of M. Do not infer continuous plating from Edge.Cuts. Confirm the six spans, support tabs, gap isolation and separation of CASE_N and CASE_S in a supplier drawing. L1, core, clamp, insulation, live-tab heat sinking and thermal restraints require dedicated drawings.
3. **Main controller.** Confirm U4's 0.4 mm pitch and 0.20 × 0.875 mm lands on heavy copper, centre stencil windowing, void criterion, local fill, copper cap and X-ray inspection. The [nine proposed treatment locations](01-Main/review/U4-selective-fill.csv) use pad 61 drill positions. Do not apply this request to every 0.25 mm via. Check shifted GCT USB4110 contacts, shell retention, alignment holes, mask registration and edge overhang. Obtain approval for J8 lead protrusion through a 2 mm board and verify harness clearance beside the USB-C port.
4. **Connectors.** The ADC input uses JST XH 3-position, the guard pilot driver uses VH 3-position, and the stop/arm header uses PH 4-position. H.J3 uses XH 4-position. Separate keying helps prevent accidental interchange. J18 and J19 are XH 6- and 2-position. These are internal board contacts only. None is specified for exposed chamber or electrode wiring. Require keyed external connectors, ratings for the actual common-mode voltage, segregation, strain relief, pilot timing and a controlled cable drawing. J14–J16 on G are monitor lands only.
5. **Placement.** Millimetres, lower-left datum, X right, Y up, counterclockwise positive, top side. SMT uses KiCad footprint origins and THT uses estimated lead centres, including through-hole parts omitted by the previous position export. Confirm pickup centroids, J3 body offset, rotations, polarity, lead forming and process compatibility in supplier review. A1 renders illustrate placement only. G.U7 and G.J21 now include simplified local VRML models based on the [TI DWW0016A](https://www.ti.com/lit/ml/mpds567a/mpds567a.pdf) and [JST VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) package drawings. These are visual approximations. Use supplier models and toleranced drawings for interference checks.
6. **Power and shutdown.** Resolve all [release conditions](SYSTEM.md#energy-and-interruption) before any order. Panel approval or clean KiCad results cannot resolve an unsafe load transition.

## Reproducing the review

Start in this directory in a full repository checkout with KiCad 10, the matching pcbnew Python environment, standard symbols, footprints and 3D models. The checked revision used KiCad 10.0.6 on Windows. Put the matching kicad-cli on PATH. The first command replaces the per-board review exports. Run in a working copy. [views.py](tools/views.py) regenerates the three individual views for each assembly with KiCad 10.0.6 and the standard 3D models. The overview PDF is a separate drawing.

```sh
python tools/review.py
python tools/cam_check.py
python tools/inheritance.py
python tools/system_check.py
python tools/views.py
```

- [review.py](tools/review.py) runs ERC and DRC with refill and parity, exports and compares netlists, checks DNP status and sides, reconciles BOM/CPL and writes review-only CAM ZIPs, reports and schematic PDFs. Refill and save the edited board in KiCad before regeneration. The three projects retain their rule settings. Review skipped checks listed in individual reports. No new per-item DRC exclusions were used to clear these layouts.
- [cam_check.py](tools/cam_check.py) checks closed profile loop counts, all stencil flash references and coordinates, and plated versus non-plated hole diameter and position, allowing 0.5 µm per axis for Excellon rounding. It checks the U4 list and rejects DNP paste. It does not verify etch compensation, aperture area, finished plating or supplier processes.
- [inheritance.py](tools/inheritance.py) compares footprint references, origins, rotations, pad geometry and track/via records to the DFM4C and G1 projects in this checkout. It does not equate the regenerated zones or the new guard outline to the older artwork.
- [system_check.py](tools/system_check.py) checks the three exported pin maps and evaluates the two guard latches using nominal Boolean input states. It assumes settled external health signals, ideal contacts, valid logic levels and working components. The three listed bypass and welded faults are known coverage gaps. This is neither a timing simulation nor an independent safety validation.
- [KiStack](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) supplied the export workflow and [position conversion script](tools/convert_position.py) under its [MIT license](tools/KiStack-MIT.txt). Each project includes its own Backplane entry. The desktop viewer and live IPC session were unavailable during creation.

Base revision [552deade](https://github.com/jonahsaunders/planar-studio/commit/552deade704d1364dca35fcd46548e169af528c3). No legacy Gerber, drill, stencil or placement package is interchangeable with this revision.
