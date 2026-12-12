# B2 • supplier feasibility review only

**Do not order, assemble or energize from this directory.** The 11-file CAM archive, placement table and BOM support design review. The plating instructions are separate. The manufacturing status and electrical faults are in [VALIDATION.md](../VALIDATION.md).

- Review the [EP-01 drawing](EP-01.pdf) with the CAM files. Use the two long edges only at x = 10–105, 121–355 and 371–474 mm from the lower-left datum. Leave short ends, corner cuts, internal windows and support breaks unplated. Keep both chassis rails electrically separate on the PCB.
- Confirm a 484 × 160 mm, four-layer, 2.0 mm board with 2 oz on every layer, green mask and selective ENIG. Obtain confirmation of laminate, finished dielectric dimensions, cutout radii, support tabs, via wall thickness, flatness and solderability. Check machine size with the actual panel or carrier.
- Require explicit review of the JST XH header thickness, 1.00 mm nominal bores, 2.50 mm pitch and solder-tail projection. Standard fabrication tolerances alone do not ensure fit. Inspect the 1.8 mm bores for TO-247 leads, lead shoulders and rotation. Check every SMT and THT orientation against actual stock.
- Confirm the two intentional winding ties on the bare-board electrical test fixture. Preserve winding lengths. No automatic net optimization. The three unplated core cutouts are defined on the routed profile. The unused NPTH file has zero drill hits.
- [Additional parts](post-assembly.csv) are outside the 44 catalog placements. J7 must remain empty at this review stage. No approved source exists for L1 or the T1 support. Validate the heatsink, insulation and safety system with qualified engineering personnel.
