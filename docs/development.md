# Development

[Documentation](README.md) · [Back to Planar Studio](../README.md) · [Test workflow](../.github/workflows/tests.yml)

## Run without KiCad

From the repository root, create a Python 3 virtual environment. On Linux and macOS use the following commands.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python ipc_entry.py --browser --verbose
```

On Windows, activate the environment with `.venv\Scripts\Activate.ps1` in PowerShell. Stop the local server when finished.

The commands below use `python` or `python3` for the selected Python 3 interpreter. Design, analysis and file exports work without KiCad. Editing an open board requires a KiCad connection. The optional native-window backend is described in
[requirements.txt](../requirements.txt).

## Build the offline demo

Use Node 24 and a local install of the build tools. The commands below leave
the package manifest and lockfile unchanged.

```sh
npm ci
npm install --no-save --package-lock=false esbuild@0.25.12 typescript@5.9.3
npm run test:types
npm run demo
npx playwright install chromium
node tests/demo.mjs
```

Open `dist/planar-studio-demo.html` in a browser. The styles, JavaScript
and worker travel together in this file. The browser test rejects HTTP
requests and exercises generation, comparison, heat maps and JSON export.
The TypeScript check covers the engineering interfaces and annotated model
modules. The rest of the runtime remains JavaScript.

## Build an installer

```sh
python3 scripts/build_package.py
```

The cross-platform builder reads the version from `metadata.json`, checks the
release notes and writes `dist/planar-studio-<version>.zip`. It validates the
archive's Plugin and Content Manager layout before finishing. Install that ZIP
using the [README instructions](../README.md#install).

For the 2.0.0 preview the default filename is `dist/planar-studio-2.0.0.zip`. Use `--output` to select a different archive path. The Python builder includes the full `docs/` directory. The shell alternative, `npm run build` or `./build.sh`, needs Python 3 and `zip` and copies a subset of the documentation. The hardware examples live in the source repository. Building a local installer does not publish a release.

## Checks

Use Node.js 24 and the Python environment above. Run these commands at the repository root. Set `PYTHON` to the virtual environment interpreter if it is not selected automatically.

```sh
npm ci
npm test
npm run test:dom
npm run test:creators:dom
npm run test:design-layout:dom
npm run test:motor:dom
```

The main suite covers engine calculations, geometry, exports and Python integration. The four DOM suites exercise interactions with simulated browser APIs. For quick checks use `npm run test:numerics`, `npm run test:plugin` or `npm run test:transformer`. See [package.json](../package.json) for individual commands.

### Rendered browser checks

```sh
npx playwright install chromium
npm run test:studio
npm run test:ui
npm run test:creators:browser
npm run test:design-layout:browser
npm run test:browser
npm run test:filter:browser
```

### Continuous integration

The [test workflow](../.github/workflows/tests.yml) runs on pushes to `experimental` and pull requests targeting `main` or `experimental`. The [merged R4M snapshot](https://github.com/jonahsaunders/planar-studio/actions/runs/50134824977) passed all 11 jobs. Check the [workflow history](https://github.com/jonahsaunders/planar-studio/actions/workflows/tests.yml) for the revision you are reviewing.

| Jobs | Coverage |
| --- | --- |
| Engines and interactions | Core and DOM checks, measurement comparisons, validation matrix and coupon regeneration check |
| Browser and offline demo | Type checks, benchmark, optional WebAssembly build and offline HTML test. The `planar-studio-demo-<SHA>` artifact includes the HTML and `performance.json`. |
| Six Chromium jobs | The six rendered browser suites above |
| Two live KiCad jobs | KiCad 9 and 10, disposable boards, replacement, Undo, Redo, exported board opening and selected DRC tests. Installers are attached as `planar-studio-kicad-<major>-<SHA>`. |
| openEMS | A generated 2.45 GHz patch solved with an external FDTD engine |

To repeat the live plugin check, install KiCad, build the ZIP and run `python tests/live-kicad.py dist/planar-studio-2.0.0.zip --major 10`. Use `--major 9` for KiCad 9. Adjust the archive path to match your build. Use `--pcbnew` if PCB Editor is outside the executable search path.

These jobs cover selected software paths. Check each destination board independently. Run the [PlasmaBridge checks](../examples/PlasmaBridge-R4/source/README.md) separately for the hardware examples.

## Screenshots

```sh
npm run shots
npm run shots:motor
npm run shots:experimental
npm run shots:motor-studies
node scripts/render-workspace-gallery.mjs
```

These commands require the Playwright Chromium installation above. `shots`
regenerates the vector cover and captures the 15 original gallery views.
`shots:motor` refreshes those five motor-family views. `shots:experimental`
captures all planar constructions, both crossed-stage drives and every
antenna type in the [feature gallery](gallery.md). `shots:motor-studies`
captures the radial wave stator and both stepper studies, using a synthetic
phase torque CSV for the calibration example. The final command refreshes the
README overview and workspace illustrations. See [motor capture guidance](publishing-motor-update.md).

Captures use disposable settings and a local application server. Images are
published only after every requested view succeeds; source revision, viewport,
capture date and image hashes are recorded beside them. Set `PYTHON` to your
Python executable if needed, or `PLAYWRIGHT_CHROMIUM` to an existing compatible
Chromium executable. Screenshots retain the real interface and model readouts;
the separately labeled cover is a vector illustration.

## KiCad integration

The plugin runs in its own Python process and communicates with KiCad through
the IPC API. It serves the interface on loopback, using a native window when
available and a browser otherwise.

It reads the open board's stack and uses its copper layers. Placement is a
single undoable operation; replacing a previously placed design updates the
generated items without replacing unrelated board content.

Create destination nets in the schematic before placing copper into a live
board. For footprint terminals, use **Library** to write a `.kicad_mod` into the
project-local `planar-studio.pretty` library. Direct board placement uses vias
where the IPC API cannot create standalone pads.

## Export formats

Placing into the open board is the normal path. The other formats exist for
what it does not cover:

- **`.kicad_mod`** — copper as footprint graphics with through-hole terminals.
  **Library** writes it into the project and registers it; **Export** saves it
  wherever you like.
- **`.kicad_pcb`** — real tracks, vias and nets with a full layer table. *File →
  Open*, or *File → Append Board*. Take this one if you want the design as a
  standalone board.
- **SVG** and **DXF R12** — documentation, mechanical CAD, and FEA meshing
  (FEMM, Ansys).
- **JSON** — every parameter and the computed results. Reload it, or diff two
  revisions.
- **Specification sheet** — a Markdown table of every quantity, with the models
  and their limits named.

The export tolerance is a real distance: no copper edge moves further than it
when a path is simplified. The status bar shows the segment count before you
commit, because a board editor gets unpleasant above about 20,000 track
segments and it is better to know first.

## Repository layout

| Area | Files |
| --- | --- |
| Plugin and packaging | [KiCad manifest](../plugin.json) · [Entrypoint](../ipc_entry.py) · [Dependencies](../requirements.txt) · [Metadata](../metadata.json) · [Package builder](../scripts/build_package.py) · [Release notes](releases/) |
| Host and persistence | [Python package](../planar_studio/) · [RPC](../planar_studio/app.py) · [KiCad link](../planar_studio/kicad_link.py) · [Saved designs](../planar_studio/store.py) |
| Verification and solvers | [DRC](../planar_studio/drc.py) · [Solver jobs](../planar_studio/solvers.py) · [Patch solver](../planar_studio/patch_solver.py) |
| Interface | [Shell](../web/index.html) · [UI](../web/js/ui/) · [Workspaces](../web/js/ws/) · [Additional instruments](../web/js/ws/instruments.js) |
| Computation | [Engine](../web/js/engine/) · [Type definitions](../types/) · [Optional Rust acceleration](../accelerator/) |
| Tests and examples | [Software tests](../tests/) · [Measurement cases](../examples/validation/README.md) · [Flyback scripts](../examples/planar-flyback-5w/scripts/) · [PlasmaBridge guide](../examples/PlasmaBridge-R4/source/README.md) |

## Local server security

The plugin serves its page on loopback only, and every request carries a
per-session token — as a header for the page's own calls, as a cookie for
stylesheets and modules. Without it, any page open in another tab could POST
geometry into your board. The page's Content-Security-Policy forbids inline
script and every external origin, so nothing it loads comes from the network.
