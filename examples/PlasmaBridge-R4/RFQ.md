# Budgetary quotation request · PlasmaBridge R4 · RFQ-HOLD

**Quantity 5 · USD · quotation and feasibility only.** No permission to order material, fabricate, assemble, program, test or energize hardware. No CAM files are issued for manufacture. Keep substitutions in a separate proposal with the maker, exact ordering suffix, package, supporting data and reason.

Please identify quotation number, date, validity, lead time, MOQ, packaging multiple, attrition, unit price, nonrecurring charges and any exceptions. State whether pricing is for a supplied component, consignment or part included in assembly. Show freight, duties and tax separately. Quote partial scope where necessary and identify all omissions.

## PCB and assembly questions

- Quote five finished 390 × 370 mm boards. Confirm additional handling rails, panel efficiency and removal method. The KiCad job's stroked extents are 390.1 × 370.1 mm. The [profile table](review/purchase/profile.csv) lists centreline bounds and 15 internal cutouts. Confirm corner radii and finished tolerances against the actual outline before release.
- Price 2.0 mm FR-4, four nominal 70 µm finished copper layers, green mask, ENIG, white legend, unplated edges. Return proposed stack, laminate, dielectric tolerances, copper and plating tolerances. Flag any deviation.
- Confirm [drill categories](review/purchase/drills.csv) and the nine [selective fill and copper cap locations](review/purchase/selective-fill.csv). Do not select by diameter alone. Distinguish the other 176 vias with 0.30 mm bores. Report proposed treatment, planarization, acceptance criteria and inspection evidence.
- Confirm 0.16 mm design floor and [0.20 mm front mask gaps](review/purchase/mask-limit.csv) at U4 and J3. Explain any changes needed for dams, drill tolerance or stencil. Quote U4 inspection, first-article orientation review and rework policy.
- Estimate 290 front SMT and 21 conventional through-hole placements per unit. Separately quote one finished Renco choke and five transformer assemblies per unit. Verify lead forming, access, fixture clearance, polarity, mating connectors, magnetic retention and billed joint counts. Do not fit J7, R31–R34, R201 or R211.

## Commercial scope

Use the [quote basket](review/purchase/quote-bom-HOLD.csv) and [response form](review/purchase/vendor-response.csv). The basket describes proposed identities for pricing only. A listed stock observation carries no supply commitment. Include exact lead times for all constrained lines and document alternate reel quantities separately.

The six special items cover 10 S100, 5 S130 and 5 S175 separators, five external T2 secondary assemblies, 30 magnetic retention and fitting operations, and a separately priced qualification lot. Identify specifications and approvals still required to quote secondary and qualification work. Leave the description of any proposed qualification methods for independent engineering review. No physical work is requested.

Please keep component pricing separate from FAB, SMT, THT, QA and FREIGHT. In the consolidated response use the full chargeable quantity, decimal USD unit price, explicit one-time USD fee (zero if waived), lead time in days and ISO expiry date. Do not assign a zero cost to unknown items.
