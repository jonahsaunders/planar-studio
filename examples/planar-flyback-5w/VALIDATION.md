# A11 design checks • 16 December 2026

The A11 source build and a second pass on the saved files used KiCad 10.0.6. The source was [experimental at 552deade](https://github.com/jonahsaunders/planar-studio/tree/552deade704d1364dca35fcd46548e169af528c3/examples/planar-flyback-5w). The packaged A8, A9 and A10 files are fixed comparison data. A8 is from 58b86796, A9 from 3b78238e.

| Check | Result | Evidence |
|---|---|---|
| Native connectivity | 0 ERC errors or warnings, 0 DRC violations with all board categories enabled, 0 unconnected items, 0 schematic mismatches | [ERC](evidence/erc.rpt) · [All board rules](evidence/audit/all-drc-checks.json) |
| Wires, labels, pad assignments | 68 logical pins and 69 numbered pads checked, no four-way schematic junctions, isolated return separate | [Independent checks](evidence/independent-checks.json) |
| Scope of changes | Original 29 footprint poses, all pads, 77 tracks, 61 vias, 32 edge elements, four winding polygons and the T1 STEP digest preserved. Four new 0.30 mm top traces | [A11 comparison](evidence/audit/a11-checks.json) |
| T1 and external copper | 410 item-layer checks, no violations. Tightest local turn gap 0.2887 mm. Lower bound 0.2857 mm versus 0.260 mm internal target. Four exported winding areas match | [Clearance](evidence/audit/winding-clearance-checks.json) · [Turn spacing and Gerbers](evidence/audit/winding-integrity-checks.json) |
| Failure detection | 14 regression cases passed, including intentionally disabled rules, historical failures, added and missing winding copper | [Regression summary](evidence/audit/regression-summary.json) |
| Mounts and clips | 5 mm radial copper exclusion. Minimum projected metal clearance 0.673 mm with 0.5 mm lateral allowance | [Mounts](evidence/audit/mounting-checks.json) · [Clips](evidence/audit/clip-copper-checks.json) |
| Board and assembly exports | 28 matching BOM/CPL references, 17 placement mutations rejected. 70 plated drills (66 filled/capped and four open), four NPTH. 33 local models and 33 reference meshes | [Manufacturing](evidence/manufacturing-checks.json) · [Placements](evidence/audit/placement-checks.json) · [3D](evidence/audit/3d-render-provenance.json) |
| Changed lands | All 66 front track segments match the board. Ten centers and sizes checked on each of front copper, solder mask and paste for D5, D6, R1, R9 and R10 | [Gerber checks](evidence/audit/indicator-gerbers.json) · [Layer plots](evidence/layers/) |

The [cycle model](evidence/cycle-model.json) covers 54 combinations of input, inductance, winding temperature and assumed frequency ceiling. It omits feedback dynamics, leakage ringing, core loss and burst control. The separate 75% efficiency stress worksheet estimates 2.077 A peak and 51.42 mV output ripple at its worst full-load points. No measured efficiency, startup, ripple or temperature data is available.

A10’s full solid, topology and independent clearance audits are archived in `tests/A10/evidence/audit`. This standalone A11 build did not repeat the CadQuery or Shapely/PyGerber analyses, including the full every-layer copper and mask comparison. It uses the native checks and targeted comparisons listed above. Neither the model nor the older evidence proves as-built fit. The raw KiCad BOM preset is not required for this package. The rebuild generates the JLCPCB BOM from the same component data as the schematic and checks the fields and pins independently.

Keep release on hold pending supplier DFM and polarity review, measurements of the actual clipped core and confirmation of startup, hot-plug, regulation, burst operation, switching stress and thermal performance. Follow the [test plan](manufacturing/PROTOTYPE-TEST-PLAN.md).
