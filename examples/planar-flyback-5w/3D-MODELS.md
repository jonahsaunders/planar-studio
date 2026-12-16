# A11 assembly geometry

All 33 board instances reference local STEP files in kicad/3dmodels. The TDK ELP22 and clip geometry is the original A10 combined model, verified by SHA-256. A11 retains the original three slots, mounting pattern and board thickness. See [A11 comparison](evidence/audit/a11-checks.json) and the [prior A10 fit study](tests/A10/evidence/audit/core-fit-checks.json).

The KiCad 0603 LED models show body size and orientation. They do not indicate actual emitted colors. Verify the selected LEDs' dimensions, land patterns and package polarity in the supplier preview. The connector model and screw/standoff envelopes remain nominal. The displayed clip opening illustrates the installed position. It does not predict contact force.

The current clip shadow check includes 0.5 mm lateral motion and gives about 0.673 mm minimum projected copper clearance. Inspect clip engagement and retention on the first physical assembly. No new worst-case solid interference study was run. The archived A10 checks exclude the new LED components.

[Model index](kicad/3dmodels/model-index.json) · [KiCad view and export hashes](evidence/audit/3d-render-provenance.json) · [Primary assembly](mech/PS-FLYBACK-5W.step) · [Portable 3D](mech/PS-FLYBACK-5W.glb) · [A10 model sources](https://github.com/jonahsaunders/planar-studio/blob/552deade704d1364dca35fcd46548e169af528c3/examples/planar-flyback-5w/3D-MODELS.md)
