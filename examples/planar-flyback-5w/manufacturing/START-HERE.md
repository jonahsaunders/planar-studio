# A11 • engineering review only

Use this package for review and prototype planning. It is not a fabrication release. No supplier has accepted the construction, assembly or component substitutions.

Ordering a prototype? Work through the [order checklist](ORDER-CHECKLIST.md).

1. Open the [revision overview](../README.md) and [validation results](../VALIDATION.md). Confirm the lower brownout threshold is suitable.
2. Compare the [placement review](PLACEMENT-REVIEW.md), [assembly drawing](assembly-top.svg) and [top view](../evidence/audit/board-3d-top.png). Check polarity and orientation in the fresh assembly preview, especially both LEDs.
3. Review the [Gerber and drill set](GERBERS-REVIEW-ONLY.zip), [BOM](BOM-JLCPCB.csv), [positions](CPL-JLCPCB.csv), [via list](via-fill.csv), [stack and DFM notes](FABRICATION.md) and [panel](PANEL.md) as one revision. Recheck all stock and process requirements.
4. Reuse the factory-gapped core halves. See the [core parts](CORE-BOM.csv) and [assembly sequence](CORE-ASSEMBLY.md). Confirm [mounting](MOUNTING.md) and clip retention.
5. Qualify one instrumented prototype using the [test plan](PROTOTYPE-TEST-PLAN.md). Record waveforms and temperature results before any release.
