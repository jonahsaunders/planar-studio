# A11 • BackplaneWorks KiStack review

Used [BackplaneWorks KiStack, commit 91834a1](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523/skills) for the schematic, layout, footprint, BOM, board, export and Gerber review. The bundled KiStack placement converter is identical to that upstream revision. Its license is included beside the script.

Backplane IPC and its live editor were unavailable. The existing Planar Studio generators and local KiCad 10.0.6 performed edits and native checks. The root configuration identifies the current project, schematic, board and mechanical assembly for Backplane. The configuration was checked against the packaged paths. No live Backplane session was tested.

1. Checked real wire continuity and pin identity for both indicator branches. Inspected the exported schematic and the top component view. D5 and D6 connect to different returns.
2. Used KiCad's standard LED_0603_1608Metric footprint and the existing 0603 resistor footprint, with project-local models. All original placements, track segments, vias, slots and T1 polygons are preserved.
3. Generated the BOM from the same component data used to generate the schematic. Checked the exported XML against the actual PCB and component fields. Applied original catalog-frame corrections before KiStack placement conversion. The assembler must confirm the two LED zero-angle conventions.
4. Generated review-only Gerbers after native checks. The winding verifier compares actual exported copper regions. A job-specific reader plots all six Gerber copper layers and checks every top track segment and all ten affected pad flashes in copper, mask and paste. It covers this KiCad job's specific apertures and operations. No PyGerber installation was available.
5. KiCad supplied the 3D views and STEP/GLB exports. See [scope and limitations](VALIDATION.md). No independent hardware certification or fabrication approval is implied.
