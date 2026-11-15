#!/usr/bin/env python3
"""cards: one-command builder for parametric playing-card deck boxes.

Renders the requested preset (default ``uno-junior-box``) or a card-format
override from ``card-sizes.json`` (``uno-junior``, ``poker``, ``bridge``) into
``--save-to`` (default ``$HOME/Downloads``), validating the output binary STL
against the ``84 + 50*n`` contract.

Stdlib only. Imports ``forge`` from ``utilities/`` via a ``sys.path`` shim so
it runs cleanly from any working directory.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
REPO_ROOT = PROJECT_DIR.parent.parent
UTILITIES_DIR = REPO_ROOT / "utilities"
if str(UTILITIES_DIR) not in sys.path:
    sys.path.insert(0, str(UTILITIES_DIR))

import forge  # noqa: E402

PRESETS_FILE = PROJECT_DIR / "presets.json"
CARD_SIZES_FILE = PROJECT_DIR / "card-sizes.json"
PARAM_DEFAULTS_FILE = PROJECT_DIR / "param-defaults.json"
DEFAULT_PRESET = "uno-junior-box"


def load_card_sizes() -> dict:
    return json.loads(CARD_SIZES_FILE.read_text(encoding="utf-8"))["cards"]


def resolve_save_to(value: str | Path | None) -> Path:
    return Path.home() / "Downloads" if value is None else Path(value)


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Render parametric card deck-box STLs into --save-to "
                    "(default $HOME/Downloads)."
    )
    p.add_argument("--preset", default=DEFAULT_PRESET,
                   help=f"Preset name from presets.json (default {DEFAULT_PRESET})")
    p.add_argument("--presets", default=None,
                   help="Alternate presets JSON file (default: project presets.json)")
    p.add_argument("--card", default=None,
                   help="Card format key from card-sizes.json "
                        "(e.g. uno-junior, poker, bridge)")
    p.add_argument("--deck-t", type=float, default=None,
                   help="Override deck thickness in mm")
    p.add_argument("--wall", type=float, default=None,
                   help="Override wall/floor thickness in mm")
    p.add_argument("--fit", type=float, default=None,
                   help="Override total card clearance in mm")
    p.add_argument("--save-to", default=None,
                   help="Output directory (default $HOME/Downloads)")
    p.add_argument("--previews", action="store_true",
                   help="Also render 5 preview PNGs into <save-to>/previews/")
    return p.parse_args(argv)


def build_overrides(ns, cards: dict) -> dict:
    overrides = {}
    if ns.card is not None:
        if ns.card not in cards:
            avail = ", ".join(sorted(cards))
            raise ValueError(f"unknown --card {ns.card!r}; available: {avail}")
        card = cards[ns.card]
        overrides["card_w"] = card["width_mm"]
        overrides["card_h"] = card["height_mm"]
    for flag, key in (("--deck-t", "deck_t"),
                      ("--wall", "wall"),
                      ("--fit", "fit")):
        val = getattr(ns, key, None)
        if val is not None:
            if not math.isfinite(val) or val <= 0:
                raise ValueError(f"{flag} must be a positive finite number (got {val})")
            overrides[key] = val
    return overrides


def main(argv=None) -> int:
    ns = parse_args(argv)
    presets_path = Path(ns.presets) if ns.presets else PRESETS_FILE
    if not presets_path.is_file():
        print(f"cards: missing presets file: {presets_path}", file=sys.stderr)
        return 1

    presets = json.loads(presets_path.read_text(encoding="utf-8")).get("presets", {})
    if ns.preset not in presets:
        avail = ", ".join(sorted(presets))
        print(f"cards: unknown preset {ns.preset!r}; available: {avail}",
              file=sys.stderr)
        return 2

    cards = load_card_sizes()
    try:
        overrides = build_overrides(ns, cards)
    except ValueError as exc:
        print(f"cards: {exc}", file=sys.stderr)
        return 2

    params = dict(presets[ns.preset])
    template_name = params.get("template", "uno_junior_box.scad")
    template_path = PROJECT_DIR / "templates" / template_name
    if not template_path.is_file():
        template_path = forge.resolve_template(template_name)
    if not template_path.is_file():
        print(f"cards: missing template {template_path}", file=sys.stderr)
        return 1

    save_to = resolve_save_to(ns.save_to)
    save_to.mkdir(parents=True, exist_ok=True)
    out_stem = f"{ns.card}-box" if ns.card and ns.card != "uno-junior" else ns.preset
    stl_path = save_to / f"{out_stem}.stl"

    d_args = forge.d_args_for_params(params, overrides)
    proc = forge.run_openscad(
        ["--export-format=binstl", "-o", str(stl_path), str(template_path)] + d_args,
        f"cards:{out_stem} stl",
    )
    if proc.returncode != 0:
        return 1

    err = forge.validate_binary_stl(stl_path)
    if err is not None:
        print(f"cards: {err}", file=sys.stderr)
        return 1

    if ns.previews:
        preview_dir = save_to / "previews"
        preview_dir.mkdir(parents=True, exist_ok=True)
        for view, cam in forge.CAMERAS.items():
            png = preview_dir / f"{out_stem}_{view}.png"
            pproc = forge.run_openscad(
                ["-o", str(png), "--imgsize=640,480", "--autocenter",
                 "--viewall", "--camera", cam, str(template_path)] + d_args,
                f"cards:{out_stem} preview {view}",
            )
            if pproc.returncode != 0 or not png.is_file() \
                    or png.stat().st_size <= forge.PNG_MIN_BYTES:
                print(f"cards: preview {view} failed", file=sys.stderr)
                return 1

    facets = forge.count_facets(stl_path)
    print(f"CARDS {out_stem} -> {stl_path} facets {facets} bytes {stl_path.stat().st_size}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
