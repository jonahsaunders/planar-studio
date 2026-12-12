# Field Buck · JLCPCB assembly review

One rectangular PCB with four chamfered corners. All research structures stay attached. Submit **only** the three files below to the appropriate fabrication and assembly fields. The review archive also contains design sources and is unsuitable as a Gerber upload.

| File | Purpose |
|---|---|
| [FieldBuck-Gerbers.zip](manufacturing/FieldBuck-Gerbers.zip?raw=true) | Seven Gerbers and two metric Excellon files, plated and non-plated separately |
| [BOM.csv](manufacturing/BOM.csv?raw=true) | 11 order codes covering 32 fitted parts |
| [CPL.csv](manufacturing/CPL.csv?raw=true) | 32 top-side placements, millimeters, same origin as the plots |

## Quote settings

- Request one 144 × 196 mm design, two-layer FR-4, 1.6 mm finished thickness, 1 oz both sides, green solder mask, white top legend. ENIG is preferred for the exposed test contacts. Confirm price and finish availability.
- Request single-sided **top** SMT assembly. Check [assembly capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) and [tooling requirements](https://jlcpcb.com/help/article/how-to-add-tooling-holes-for-pcb-assembly-order). Let the factory propose tooling and production rails. Keep their holes, order number and fiducials away from the coils, probe marks, test pads and other functional features. H1–H4 are 3.2 mm mounting holes.
- Confirm that the factory will **preserve all six floating 2 mm wide back-copper patterns**. KiCad marks the artwork with a NonConductor aperture attribute. The two B and two C patterns must close. Each D pattern has one deliberate gap. Reject copper cleanup, thieving or extra ground fills in the magnetic test areas. Review the [copper plots](review/Copper.pdf) against the factory preview.
- L1–L8 use a two-pad copper net tie at each coil exit to give the schematic two terminals. Preserve those copper bridges. No L, TP or H references belong in the placement file. No components go on the bottom.
- Verify the relative alignment of the CPL and Gerbers. The origin is the upper-left corner of the bounding rectangle. Y is negative moving down in the CPL. U1 is at (53.250, −26.875) mm. Confirm all seven IC orientations against pin 1 in the [native PCB](kicad/FieldBuck.kicad_pcb) and data sheets. The CPL carries KiCad rotations. Vendor-specific rotations have yet to be checked in the assembly preview.

## Parts screen

The JLCPCB product pages below list each MPN for Economic and Standard assembly. Catalog eligibility can change. Confirm live quantities, minimum purchases, attrition, quote, part matches and lead time. No parts have been reserved. Do not accept a change to the forced-PWM variant or an automatic pinout, dielectric or footprint substitution.

| Fitted references | Manufacturer part number | JLCPCB listing |
|---|---|---|
| C1, C3, C5, C7, C9, C10 | CL31B106KAHNNNE | [C14860](https://jlcpcb.com/partdetail/CL31B106KAHNNNE/C14860) |
| C2, C4, C6, C8 | CL31A226KOHNNNE | [C90146](https://jlcpcb.com/partdetail/CL31A226KOHNNNE/C90146) |
| C11, C12, C14, C15 | CL10A105KB8NNNC | [C15849](https://jlcpcb.com/partdetail/C15849) |
| C13 | GCM1885C1H102JA16D | [C126544](https://jlcpcb.com/partdetail/137824-GCM1885C1H102JA16D/C126544) |
| R1, R3, R5, R7 | 0603WAF2002T5E | [C4184](https://jlcpcb.com/partdetail/0603WAF2002T5E/C4184) |
| R2, R4, R6, R8, R10 | 0603WAF1002T5E | [C25804](https://jlcpcb.com/partdetail/0603WAF1002T5E/C25804) |
| R9 | 0603WAF470JT5E | [C23182](https://jlcpcb.com/partdetail/0603WAF470JT5E/C23182) |
| U1–U4 | TPS62A01ADRLR | [C5181455](https://jlcpcb.com/partdetail/TexasInstruments-TPS62A01ADRLR/C5181455) |
| U5 | TLV75518PDBVR | [C2877863](https://jlcpcb.com/partdetail/TexasInstruments-TLV75518PDBVR/C2877863) |
| U6 | ADS7042IDCUR | [C701641](https://jlcpcb.com/partdetail/TexasInstruments-ADS7042IDCUR/C701641) |
| U7 | REF3312AIDBZRG4 | [C2157471](https://jlcpcb.com/partdetail/TexasInstruments-REF3312AIDBZRG4/C2157471) |

Check U1–U4 against the [TPS62A01A DRL](https://www.ti.com/lit/ds/symlink/tps62a01a.pdf), U5 against the [TLV755P DBV](https://www.ti.com/lit/ds/symlink/tlv755p.pdf), U6 against the [ADS7042 DCU](https://www.ti.com/lit/ds/symlink/ads7042.pdf) and U7 against the [REF3312 DBZ](https://www.ti.com/lit/ds/symlink/ref33.pdf). Review effective capacitance under bias, switching transients and the experimental winding impedance before authorizing a larger run.

## Source and rebuild

Open [FieldBuck.kicad_pro](kicad/FieldBuck.kicad_pro) in KiCad 10 with the included symbol table and project-local library together. The source of truth is the editable schematic and routed PCB. Changes to the model do not automatically alter PCB traces.

The handoff uses KiCad 10.0.6 CLI and the [KiStack position converter](https://github.com/BackplaneWorks/kistack/blob/c42eda61158cc935b06098b94a542763be0ef804/skills/export/scripts/convert_position.py). With kicad-cli on PATH, run the following from this example directory. Supply the actual KiStack checkout path. The output directory must be new.

```sh
python export.py /path/to/kistack build
```

The [export script](export.py) runs ERC and DRC with zone refill and schematic parity, then generates the fabrication, BOM, placement, PDF and render files. After the [model reproduction steps](README.md#reproduce-the-results), run the following from the results directory to check a fresh export.

```sh
python ../model/check_cam.py ../build/manufacturing
```

The [recorded checks](review/CAM.txt) test this specific plot format. KiCad reports list the checks ignored by the project. These checks cannot establish assembly yield, stability, efficiency or compliance. Inspect a first article and follow the [test procedure](TEST.md).
