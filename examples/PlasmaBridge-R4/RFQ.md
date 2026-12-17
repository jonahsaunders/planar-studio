# PlasmaBridge R4M · request for pricing and process review

**Quotation only. Engineering hold.** Please return a written feasibility assessment and pricing. No material reservation, purchase, tooling, fabrication, assembly, programming, connection or powered test is authorized. No production CAM files are released.

## Requested quotation

Please price **5, 25, 100 and 1,000 converters** as alternative lot sizes using a copy of the [four-tier CSV](R4M/review/tier-inquiry.csv). For a five-board-only response use the [short form](R4M/review/vendor-response.csv). Identify the board revision and quote date in the accompanying offer.

- Keep each row, ID, description, need, unit, review note and HOLD status unchanged. Fill only the fields below. Leave unavailable lines blank and explain exclusions separately.
- Quote the [specified parts](R4M/review/R4M-partfinder-HOLD.csv). Include packaging, reel identity, availability, allocation, minimum quantities, feeder losses and any excess purchase. List proposed substitutions separately for engineering review.
- Include the 11 additional lines per tier. Separate nonrecurring costs from unit pricing. Itemize freight, duties and taxes and identify any delivery assumptions. Explain bundled costs without charging twice.
- Exclude the [separate unpowered witness](R4M/fit/README.md), external protection, reactor, instrumentation and heater equipment. Identify any separate witness estimate explicitly.

| Editable field | Requested value |
| --- | --- |
| `Supplier`, `Quote_ID` | Supplier name and traceable offer reference |
| `Quoted_quantity` | Whole chargeable units at least equal to `Need`. Respect the stated piece, board or lot basis. |
| `Unit_USD`, `One_time_USD` | Nonnegative USD decimal amounts without currency symbols or separators. Use zero for a charge that does not apply. Explain any zero-total line separately. |
| `Lead_days`, `Valid_until` | Whole days and expiry date in YYYY-MM-DD format |

## Placement coordinates

The [SMT review file](R4M/review/R4M-placement-review.csv) uses a bottom-edge Y datum. The [mechanical witness](R4M/fit/README.md) uses a top-edge Y datum. Compare against the [fiducial table](R4M/review/registration.csv), which shows both. Please return a first-article orientation preview and flag any rotation or datum corrections before further review.

## Process questions

Return the [12 factory questions](R4M/review/factory-review.csv) with supporting capability data, exceptions, drawings and report identifiers. Leave approval decisions to engineering.

| Area | Information requested |
| --- | --- |
| Construction | [390 × 370 mm profile](R4M/review/profile.csv), 2 mm thickness, four nominal 70 µm copper layers, ENIG, 15 cutouts and eight mounts. Confirm stack, finished widths, [hole and plating tolerances](R4M/review/drills.csv), registration and electrical test coverage. |
| Handling | Review single-board support, edge clearance at J3, bow, strain, tooling, carrier and depaneling. The 390 × 380 mm handling concept includes two provisional allowances. No rail or tab design is approved. |
| Fine pitch | Resolve [60 U4 lands](R4M/review/fine-pitch.csv) at 0.20 mm width and 0.40 mm pitch. A 0.25 mm land would leave 0.15 mm clearance. Report actual [mask capability](R4M/review/mask-limit.csv) and treatment of four shared J3 pairs. Do not modify artwork. |
| U4 exposed pad | Identify the process for [nine selective fill and cap locations](R4M/review/selective-fill.csv), microsection evidence, void limits and inspection. |
| Assembly | Review [305 SMT placements](R4M/review/R4M-placement-review.csv), 27 ordinary through-hole positions, L1 retention and five transformer assemblies. Confirm orientation, five fiducials, lot marking, traceability, inspection criteria and yield reporting. |
| Exclusions | Document independent [absence checks](R4M/review/inhibit-inspection.csv) for J7, R31–R34, R201 and R211. J123 and J124 must remain unterminated. No links or bypasses. |

For any separate witness assessment, only the full-size fit-only project has the intended 126 front paste openings and zero rear openings. Reject the converter FIT-HOLD export with 913 front openings. [Engineering review and response checks](PURCHASE.md) remain separate from the quotation.
