"""Export an editable Crossover project to a new directory with KiCad 10 and KiStack."""
import argparse
from pathlib import Path
import subprocess
import sys
import zipfile


def cli(*args):
    subprocess.run(["kicad-cli", *map(str, args)], check=True)


def build(kistack, dest):
    project = Path(__file__).resolve().parent / "kicad" / "Crossover"
    sch = project.with_suffix(".kicad_sch")
    pcb = project.with_suffix(".kicad_pcb")
    converter = kistack / "skills/export/scripts/convert_position.py"
    if not converter.is_file():
        raise FileNotFoundError(converter)
    dest.mkdir(parents=True, exist_ok=False)
    out, review, fab = (dest / name for name in ["manufacturing", "review", "fab"])
    for folder in (out, review, fab):
        folder.mkdir()

    cli("version")
    cli("sch", "erc", "--exit-code-violations", "-o", review / "ERC.txt", sch)
    cli("pcb", "drc", "--schematic-parity", "--all-track-errors", "--refill-zones",
        "--exit-code-violations", "-o", review / "DRC.txt", pcb)
    cli("sch", "export", "pdf", "-o", review / "Schematic.pdf", sch)
    cli("sch", "export", "bom", "--fields", "Value,Reference,Footprint,LCSC,Manufacturer,MPN,QUANTITY",
        "--labels", "Comment,Designator,Footprint,LCSC Part #,Manufacturer,MPN,Quantity",
        "--group-by", "Value,Footprint,MPN,LCSC", "--ref-range-delimiter", "",
        "--exclude-dnp", "-o", out / "BOM.csv", sch)
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front",
        "--use-drill-file-origin", "--smd-only", "--exclude-dnp", "-o", dest / "raw.csv", pcb)
    subprocess.run([sys.executable, str(converter), str(dest / "raw.csv"), str(out / "CPL.csv")],
                   check=True)
    cli("pcb", "export", "gerbers", "-o", fab.as_posix() + "/", "--layers",
        "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,Edge.Cuts", "--check-zones",
        "--subtract-soldermask", "--no-protel-ext", "--use-drill-file-origin", pcb)
    cli("pcb", "export", "drill", "-o", fab.as_posix() + "/", "--format", "excellon",
        "--drill-origin", "plot", "--excellon-separate-th", "--excellon-units", "mm", pcb)
    with zipfile.ZipFile(out / "Crossover-Gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(fab.iterdir()):
            if f.suffix != ".gbrjob":
                z.write(f, f.name)
    cli("pcb", "export", "pdf", "--layers", "F.Cu,B.Cu", "--common-layers", "Edge.Cuts",
        "--mode-multipage", "--scale", "0", "-o", review / "Copper.pdf", pcb)
    cli("pcb", "export", "step", "--force", "--drill-origin", "--no-dnp", "-o", review / "Crossover.step", pcb)
    cli("pcb", "export", "glb", "--force", "--drill-origin", "--no-dnp", "-o", review / "Crossover.glb", pcb)
    for side in ["top", "bottom"]:
        cli("pcb", "render", "--side", side, "--width", "1240", "--height", "1680",
            "--quality", "basic", "--zoom", ".90", "--output", review / (side + ".png"), pcb)
    cli("pcb", "render", "--width", "1480", "--height", "760", "--zoom", "6.35",
        "--pivot", "-2.53,1.86,0", "--rotate", "-40,0,0", "--quality", "high",
        "-o", review / "detail.png", pcb)
    subprocess.run([sys.executable, str(project.parents[1] / "verify.py"), str(dest)],
                   check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kistack", type=Path, help="KiStack checkout")
    parser.add_argument("output", type=Path, help="New directory to create")
    args = parser.parse_args()
    build(args.kistack, args.output)

