# Reproduce the review

Use a full checkout with the sibling PA300ONE-S2 and PA300FULL directories. Keep previous revisions unmodified. This work used the GitHub API to inspect the repository tree and retrieve relevant source files and fixtures. A direct local Git clone was unavailable. See [baseline hashes](BASELINE.md). The board generator accepts LF or CRLF and verifies normalized S2 content.

Use KiCad 10.0.6 with its matching pcbnew Python and kicad-cli on PATH. The [KiStack reference revision](https://github.com/BackplaneWorks/kistack/tree/91834a1b11c71c28939be9d23f670f174557a523) informed layout, circuit and export review. Its [position converter](tools/convert_position.py) ran in the placement export. [Backplane project settings](.backplane.json) point at all three S3 files. Backplane Desktop and its live viewer were unavailable. No desktop session or automatic history validation is claimed.

The ordinary Python commands require NumPy, SciPy, Matplotlib and PyMuPDF. Set NGSPICE_LIBRARY to the ngspice 46 shared library if necessary. Use a current Node.js runtime for the dependency-free ES modules. The review was run with Windows KiCad Python, Python 3.13, ngspice 46 and a JavaScript runtime. The ES modules run the same calculation bodies used for the published data with local file adapters.

### CAD

In the S3 directory, use KiCad Python in place of python-kicad. The optional generator overwrites the S3 CAD and local libraries. Run it only in a disposable clean checkout with no unsaved edits. Skip the first line to check the committed files directly. Generated object identifiers, timestamps, line endings and archive metadata may vary.

```sh
python-kicad tools/build.py
python-kicad tools/review.py
python-kicad tools/cam_check.py
python-kicad tools/check.py
python-kicad tools/routing_audit.py
python-kicad tools/cost.py
python tools/copper_views.py
python tools/render.py
```

The pin ledger compares the XML netlist with PCB pads and retained S2 assignments. The artwork check matches individual paste flashes and hole coordinates and validates profile topology. The original rule set is retained and augmented with flyback rules. DRC is a CAD consistency check. It cannot certify voltage rating, isolation, emissions or supplier acceptance.

### Offline tests

```sh
python control/test_hold.py
python control/supervisor.py
python simulation/request.py
python simulation/options.py
python simulation/sweep.py
python simulation/stress.py
python simulation/sensing.py
python simulation/lowbank.py
python simulation/transfer.py
python simulation/coupled.py
node simulation/screens.mjs
node tools/views.mjs
python-kicad magnetics/audit.py
python-kicad tools/regression.py
```

The [MicroPython source](control/main.py) requests pulled-down inputs for the five command pins. The host mock checks API intent only. The [host supervisor](control/supervisor.py) is separate, requests 230 W in its simulation and never drives hardware. The Python pulse studies use ngspice. The JavaScript follow-up takes coupled states from that run and checks the averaged plant's one-step and eight-substep transition matrices. A passing regression preserves the failed performance cases.

The saved schematic PDF and original CAD reports precede a text-only cleanup of three revision labels in the native schematic. Its electrical definitions and the PCB are unchanged by the cleanup. Regenerating the review updates the PDF. The archived CAD outputs are for engineering inspection only. No manufacturer upload, approval or order has been made.
