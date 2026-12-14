#!/usr/bin/env python3
"""stinker: one-command builder for the "Stinker" novelty statue.

A seated figure on a parametric Japandi toilet, standing on a bathroom-floor
plinth, with a separately printed traffic cone for its head (after Banksy's
"The Stinker", Soho 2015). The geometry lives in a SolidCraft design
(``solidcraft/<name>.sc``); this script re-exports it headlessly through
``solidcraft-cli`` at any print size and validates every STL it writes.

Writes into ``--save-to`` (default ``~/Downloads/stl-forge/stinker``):

    stinker-<preset>_statue.stl          figure + toilet + plinth, in place
    stinker-<preset>_cone.stl            the cone, stood upright on its base
    parts/stinker-<preset>_figure.stl    the three statue parts separately, in
    parts/stinker-<preset>_toilet.stl    place, for a multi-colour print (load
    parts/stinker-<preset>_plinth.stl    them together as ONE object in Bambu)

Stdlib only. Imports ``forge`` from ``utilities/`` via a ``sys.path`` shim so
it runs cleanly from any working directory. A rebuild takes about 1-2 minutes
(the scanned figure is a 50k-facet solid).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
REPO_ROOT = PROJECT_DIR.parent.parent
UTILITIES_DIR = REPO_ROOT / "utilities"
if str(UTILITIES_DIR) not in sys.path:
    sys.path.insert(0, str(UTILITIES_DIR))

import forge  # noqa: E402

PRESETS_FILE = PROJECT_DIR / "presets.json"
DEFAULT_PRESET = "thinker"
DEFAULT_SAVE_TO = Path.home() / "Downloads" / "stl-forge" / "stinker"
CLI_CANDIDATES = (
    "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli",
)


def find_cli(explicit: str | None = None) -> str | None:
    """Locate solidcraft-cli: --cli, $SOLIDCRAFT_CLI, PATH, then the app bundle."""
    for cand in (explicit, os.environ.get("SOLIDCRAFT_CLI"),
                 shutil.which("solidcraft-cli"), *CLI_CANDIDATES):
        if cand and Path(cand).is_file():
            return cand
    return None


def load_preset(name: str, presets_path: Path = PRESETS_FILE) -> dict:
    presets = json.loads(presets_path.read_text(encoding="utf-8"))["presets"]
    if name not in presets:
        raise KeyError(f"unknown preset {name!r}; available: {', '.join(sorted(presets))}")
    return presets[name]


def output_paths(preset: str, save_to: Path) -> dict[str, Path]:
    stem = f"stinker-{preset}"
    return {
        "statue": save_to / f"{stem}_statue.stl",
        "cone": save_to / f"{stem}_cone.stl",
        "figure": save_to / "parts" / f"{stem}_figure.stl",
        "toilet": save_to / "parts" / f"{stem}_toilet.stl",
        "plinth": save_to / "parts" / f"{stem}_plinth.stl",
    }


def export_script(bodies: dict, outs: dict[str, Path], quality: str) -> dict:
    """The solidcraft-cli command script run on the saved design.

    The cone is modelled leaning on the head; the two moves undo its leans
    (in reverse order) so it is written standing on its flat base plate.
    """
    def stl(key, names):
        return {"command": "file.export_stl",
                "params": {"path": str(outs[key]), "bodies": names, "quality": quality}}

    statue = [bodies["figure"], bodies["toilet"], bodies["plinth"]]
    return {"commands": [
        {"command": "solid.move", "params": {
            "bodies": [bodies["cone"]], "axis": [0, 1, 0], "angle": "cone_tilt_fwd",
            "origin": [0, 0, 0], "name": "Export: undo cone forward lean"}},
        {"command": "solid.move", "params": {
            "bodies": [bodies["cone"]], "axis": [1, 0, 0], "angle": "-cone_tilt_side",
            "origin": [0, 0, 0], "name": "Export: undo cone side lean"}},
        stl("statue", statue),
        stl("cone", [bodies["cone"]]),
        stl("figure", [bodies["figure"]]),
        stl("toilet", [bodies["toilet"]]),
        stl("plinth", [bodies["plinth"]]),
    ]}


def cli_command(cli: str, script: Path, design: Path, figure_h: float,
                cone_gap: float) -> list[str]:
    return [cli, "run", str(script), "--in", str(design), "--quiet",
            "--param", f"figure_h={figure_h:g} mm",
            "--param", f"cone_gap={cone_gap:g} mm"]


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Export the Stinker statue + traffic cone STLs from the "
                    "SolidCraft design at any print size.")
    p.add_argument("--preset", default=DEFAULT_PRESET,
                   help=f"Preset from presets.json (default {DEFAULT_PRESET})")
    p.add_argument("--figure-h", type=float, default=None,
                   help="Printed figure height in mm, floor to top of head (default: preset, 120)")
    p.add_argument("--cone-gap", type=float, default=None,
                   help="Print clearance between cone socket and head in mm (default: preset, 0.3)")
    p.add_argument("--quality", choices=("standard", "fine", "finest"), default="fine",
                   help="STL tessellation of curved faces (default fine)")
    p.add_argument("--save-to", default=None,
                   help=f"Output directory (default {DEFAULT_SAVE_TO})")
    p.add_argument("--cli", default=None,
                   help="Path to solidcraft-cli (default: $SOLIDCRAFT_CLI, PATH, app bundle)")
    p.add_argument("--dry-run", action="store_true",
                   help="Print the solidcraft-cli command and script, export nothing")
    return p.parse_args(argv)


def main(argv=None) -> int:
    ns = parse_args(argv)
    try:
        preset = load_preset(ns.preset)
    except KeyError as exc:
        print(f"stinker: {exc.args[0]}", file=sys.stderr)
        return 2

    figure_h = ns.figure_h if ns.figure_h is not None else float(preset["figure_h_mm"])
    cone_gap = ns.cone_gap if ns.cone_gap is not None else float(preset["cone_gap_mm"])
    for flag, val, lo, hi in (("--figure-h", figure_h, 30, 400),
                              ("--cone-gap", cone_gap, 0, 2)):
        if not math.isfinite(val) or not lo <= val <= hi:
            print(f"stinker: {flag} must be within {lo}..{hi} mm (got {val})", file=sys.stderr)
            return 2

    design = PROJECT_DIR / preset["design"]
    if not design.is_file():
        print(f"stinker: missing design {design}", file=sys.stderr)
        return 1

    save_to = Path(ns.save_to) if ns.save_to else DEFAULT_SAVE_TO
    outs = output_paths(ns.preset, save_to)
    script = export_script(preset["bodies"], outs, ns.quality)

    cli = find_cli(ns.cli)
    if ns.dry_run:
        cmd = cli_command(cli or "solidcraft-cli", Path("<script.json>"), design, figure_h, cone_gap)
        print(" ".join(cmd))
        print(json.dumps(script, indent=2))
        return 0
    if cli is None:
        print("stinker: solidcraft-cli not found (install SolidCraft or pass --cli)", file=sys.stderr)
        return 1

    (save_to / "parts").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="stinker-") as tmp:
        script_path = Path(tmp) / "export.json"
        script_path.write_text(json.dumps(script), encoding="utf-8")
        cmd = cli_command(cli, script_path, design, figure_h, cone_gap)
        print(f"stinker: rebuilding {design.name} at figure_h={figure_h:g} mm (1-2 min)...")
        proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stdout[-2000:], proc.stderr[-2000:], sep="\n", file=sys.stderr)
        print(f"stinker: solidcraft-cli failed ({proc.returncode})", file=sys.stderr)
        return 1

    for key, path in outs.items():
        err = forge.validate_binary_stl(path)
        if err is not None:
            print(f"stinker: {key}: {err}", file=sys.stderr)
            return 1
        print(f"STINKER {ns.preset} {key:<6} -> {path} facets {forge.count_facets(path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
