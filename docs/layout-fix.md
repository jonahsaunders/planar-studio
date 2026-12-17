# Lumped-filter layout correction

## Corrected behavior

- Reserve each ladder element's full copper width, including coil leads and vias,
  and center its artwork and connection points together. Large parallel shunt
  capacitors now stay inside their own slots instead of overlapping later stages.
- Position coils using their full copper height so terminal escapes clear the
  signal spine. Route shunt returns around the left side, away from the other
  terminal. Route parallel series-arm capacitors from outside their bodies.
- Place the ground rail below all component copper, including series capacitors.
- Preserve the modeled interdigitated overlap while reserving physical end gaps
  for the rounded finger tips.
- Bring the second plate-capacitor electrode to the signal layer using an escape
  lead and a via outside both plates. A via inside a plate would short it.

## Validation performed

The original 1.0.1 review recorded 45 checks across 20 physical layout cases,
22 design-tool checks and three mock-board tests. The fifth-order 90–110 MHz
Butterworth band-pass case fell from 378 perpendicular capacitor-finger
centerline crossings to zero. The comparison used exported artwork.

The [current checks](development.md#checks) include the geometry regression,
rendered filter interactions and separate live KiCad tests. Review the actual
destination board for connectivity and DRC after placing or replacing copper.

## Scope and remaining limits

This is a copper-layout repair, not a full electromagnetic or connectivity
certification. The circuit response still uses the intended lumped network;
it does not extract routing parasitics, unintended coupling, or shorts from
copper. Net assignment and full board-rule validation are outside this fix.
Interdigitated and plate capacitor models retain their existing approximations.
Odd-layer coils can still have an enclosed terminal, as noted by the original
solver; use even inductor layer counts for the tested automatic routing path.
The regression cases use two layers. Recheck other layer counts and unusual
process settings in KiCad. A large synthesized capacitor can remain physically
large after the overlap is fixed.

Saved designs regenerate their geometry. Previously exported or already placed
copper is unchanged until you regenerate/export or replace it.

## Source checkout

The correction is included in the repository. Run the [layout regression](../tests/lumped-layout.mjs) directly or as part of `npm test`.

```sh
node tests/lumped-layout.mjs
npm run test:filter:browser
```

The second command needs [Playwright Chromium](development.md#rendered-browser-checks).
