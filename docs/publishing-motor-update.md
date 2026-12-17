# Maintain the motor workspace gallery

The [motor families](motor-families.md), [coil shapes](motor-coils.md) and terminal options are part of the source tree. Start from the revision you intend to document. The original cumulative patch is obsolete.

## Capture application screenshots

Use Node.js 24 and a Python 3 environment with the [project requirements](../requirements.txt). From the repository root, run the following.

```sh
npm ci
npx playwright install chromium
npm run shots:motor
```

The [capture script](../tests/motor-shots.mjs) runs the rotary, stepper, linear, dual-rotor and two-axis planar workspaces with disposable settings. It updates the five views after the full capture succeeds. Use `PYTHON` to select an interpreter or `PLAYWRIGHT_CHROMIUM` for an existing compatible browser.

For the radial wave stator, loaded move and microstep calibration screenshots, run `npm run shots:motor-studies`. The calibration example uses synthetic data. See [all screenshot commands](development.md#screenshots) for the other galleries and README artwork.

## Check the change

```sh
npm run test:motor
npm run test:motor:dom
npm run test:ui
git status --short
git diff --check
```

Review the [gallery](gallery.md), [workspace tour](workspace-tour.md), image crops and capture records together. Verify that the revision, viewport and hashes correspond to the updated files. Screenshots show software behavior. Physical motor performance requires separate measurements.

Include the intended images, metadata and guide changes together in a review branch. For a local KiCad installer use the [package builder](development.md#build-an-installer). The version comes from `metadata.json`. Publishing an installer is a separate release action.
