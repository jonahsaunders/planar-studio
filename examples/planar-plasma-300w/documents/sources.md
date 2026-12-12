# PA300 B2 references

## Baseline and design tools

- [NASA record 20260008348, KSC-14624](https://ntrs.nasa.gov/citations/20260008348) describes the laboratory plasma generator supply. Figures 1, 5 and 6 and the results on pages 7–8 informed the architecture. NASA's short demonstration does not establish continuous duty. The 130 kHz design, input range, component choices, protection proposals and one-board layout are project decisions.
- [Planar Studio](https://github.com/jonahsaunders/planar-studio) by Jonah Saunders supplied the magnetic calculations. B2 calls the physics module with lengths and layer positions from the artwork. The bundled engine is a subset. Only the four required physical constants are retained in coil.js. See analysis/PlanarStudio-LICENSE.txt.
- [BackplaneWorks KiStack](https://github.com/BackplaneWorks/kistack) by American Embedded, LLC supplied the placement converter in scripts/convert_position.py. The export wrapper adds footprint-specific centroid offsets. See scripts/KiStack-LICENSE.txt. The upstream blob ledger includes design study files beyond the runtime subset.
- [KiCad libraries](https://www.kicad.org/about/licenses/) supplied symbols and footprints. Adapted library parts, including TO-247 patterns, retain [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the KiCad library exception. The transformer and choke interfaces are project-specific.
- The [Alpha Data ADM-VA601](https://alpha-data.com/product/adm-va601/) was a visual reference for orderly component groups, restrained markings and hardware placement. No space qualification is implied.

## Component and fabrication inputs

| Item | Reference |
| --- | --- |
| T1 geometry and N87 data | [TDK ELP 102/20/38](https://www.tdk-electronics.tdk.com/inf/80/db/fer/elp_102_20_38.pdf) |
| Bridge and drive | [Infineon IRFP4868](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irfp4868-datasheet-en.pdf), [TI UCC27714](https://www.ti.com/lit/ds/symlink/ucc27714.pdf), [TI ISO6740](https://www.ti.com/lit/ds/symlink/iso6740.pdf) |
| SiC rectifiers | [Wolfspeed C6D10170H](https://assets.wolfspeed.com/uploads/2024/02/Wolfspeed_C6D10170H_data_sheet.pdf) |
| Output clamp | [Littelfuse 30KPA series](https://www.littelfuse.com/assetdocs/littelfuse_tvs_diode_30kpa_datasheet.pdf?assetguid=79942834-59ae-4f4e-978d-abfaf38dffcf) |
| Bus film capacitors | [KEMET PHE426](https://content.kemet.com/datasheets/KEM_F3132_PHE426.pdf) |
| PCB | [JLCPCB edge plating](https://jlcpcb.com/help/article/pcb-design-instructions-for-edge-plating), [four-layer process](https://jlcpcb.com/features/4-layer-pcb), [capabilities](https://jlcpcb.com/capabilities/Capabilities) |
| Assembly | [Standard PCBA capabilities](https://jlcpcb.com/capabilities/pcb-assembly-capabilities), [part matching](https://jlcpcb.com/help/article/component-matching-guidelines-for-pcba-orders), [consignment](https://jlcpcb.com/help/article/how-to-use-my-own-parts-for-pcb-assembly-order) |

## Insulation and laboratory equipment

Determine the applicable editions and scope with the responsible safety engineer. Consult [IEC 61010-1](https://webstore.iec.ch/en/publication/59769), [IEC 60664-1](https://webstore.iec.ch/en/publication/107319) and [IEC 60664-4](https://webstore.iec.ch/en/publication/2804). Review the chamber, ignition pulse and gas environment separately. The [NASA high-voltage handbook](https://standards.nasa.gov/node/1859) gives background on pressure, partial discharge and field concentrations. These references provide review inputs. B2 has no conformity assessment.

## B2 audit notes

- [JST XH drawing](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf), pages 1, 2 and 5. Check applicable board thickness, hole pitch, hole diameter and square posts. The B2 header tails and bodies are approximate mechanical representations.
- [JLCPCB drilling and edge requirements](https://jlcpcb.com/capabilities/Capabilities) informed the through-hole tolerance study and four added support gaps. The published average via plating thickness is an assumption in the loss model. No order-specific stack has been accepted.
- [TI UCC27714](https://www.ti.com/lit/ds/symlink/ucc27714.pdf), section 6.5. The bootstrap study compares the periodic low voltage to the maximum high-side turn-off threshold. The forward drop, available recharge window and effective capacitance are assumed. The driver has independent inputs.
- [Infineon IRFP4868](https://www.infineon.com/assets/row/public/documents/24/49/infineon-irfp4868-datasheet-en.pdf), electrical characteristics. The 180 and 270 nC values bound a sensitivity study for gate charge at the data sheet conditions. Recovery in the thermal model concerns the primary MOSFET body diode. Wolfspeed SiC diodes contribute capacitive charge.
- Catalog numbers are identifiers for review. Verify supplier status and order-time substitutions, especially [ES2J](https://www.lcsc.com/product-detail/C698728.html). Local models in design/PA300/models were generated with scripts/models.py. They are approximate project geometry and have no manufacturer certification.
