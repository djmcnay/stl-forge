# stl-forge

A headless, code-first parametric 3D-printing workshop built around the
OpenSCAD CLI and Python's standard library. Give it parameters or named
presets, and it outputs validated binary `.stl` meshes, multi-part
Bambu Studio `.3mf` projects (with filament slots pre-assigned per part),
and five-angle shaded preview `.png` images — with no GUI required.

Every `.scad` template is also written with a clean top-level parameter
block so non-coders can open it directly in the OpenSCAD Customizer (or
use a project's Gradio workbench) and adjust dimensions with sliders.

---

## Repository Layout

```text
.
├── README.md        # Human overview & quick-start guide (this file)
├── AGENTS.md        # Agent layout, repo tidiness & doc-sync contract
├── SKILL.md         # Technical pipeline & geometry guide for coding agents
├── utilities/       # Shared rendering pipeline & STL inspection tools
│   ├── forge.py                 # Generic headless renderer, word-row merger & .3mf packager
│   ├── core/stl_probe.py        # Format-agnostic STL inspector (bbox, z-slice, signed volume)
│   ├── core/annotate_preview.py # Delivery verification overlay (requires Pillow)
│   ├── templates/box.scad       # Open-top parametric storage box family
│   ├── presets.json             # Box-family presets
│   └── references/              # CAD route comparisons, Bambu .3mf spec, shape acceptance
├── projects/        # Self-contained parametric part families
│   ├── giant-beads/             # Giant friendship-bracelet beads + Gradio workbench + trace tools
│   ├── cards/                   # Playing-card deck boxes (UNO Junior, Poker, Bridge)
│   └── stinker/                 # "The Stinker" novelty statue: Thinker on a toilet + traffic cone (SolidCraft)
├── vault/           # Obsidian vault for dated engineering notes (YYYYMMDD_topic.md)
└── archive/         # Archived out-of-scope research (kept for provenance)
```

---

## Prerequisites

- **OpenSCAD 2021.01+** on `PATH` (`openscad --version`).
  - macOS: `brew install openscad@snapshot`
- **Python 3.10+** (the core pipeline and project CLI builders use the Python standard library only).
- **Optional**:
  - `pytest` and `numpy` for running the project test suites and mesh checker (`projects/giant-beads/tools/stl_check.py`).
  - `Pillow` for annotated delivery overlays (`utilities/core/annotate_preview.py`).
  - A local virtualenv under `projects/giant-beads/app/.venv` with `gradio` for the interactive 3D workbench.
  - The SolidCraft app (its `solidcraft-cli`) for `projects/stinker/` and for editing the `.sc` models.

---

## Quick Start

### 1. Giant Beads (`projects/giant-beads/`)

Generate giant friendship-bracelet beads — two-colour letter beads, merged word rows, character/vehicle beads (Bear, Land Rover Defender 90 profile/rear/front), Heart, Star/Flower, and vertical-bore Spacers (Doughnut and Shallot):

```bash
# Render a merged word row (unique letters C, A, M, I, L) + shapes into ~/Downloads
python3 projects/giant-beads/main.py \
    --width 120 --letters "C A M I L A" \
    --parts heart,star,flower,spacer_wide,spacer_small

# Render a single two-part letter preset (body + letter + assembly STLs + Bambu .3mf)
python3 projects/giant-beads/main.py --preset bead_default --save-to /tmp/beads-out
```

**Interactive 3D Workbench (Gradio):**

```bash
projects/giant-beads/app/.venv/bin/python projects/giant-beads/app/app.py
```

Opens at `http://127.0.0.1:7863` with live 3D orbit preview, global family width & string-hole sliders, per-bead shape controls, single-bead STL download, and one-click full-family `.zip` export. See `projects/giant-beads/README.md` and `projects/giant-beads/app/README.md` for full details.

### 2. Playing-Card Accessories (`projects/cards/`)

Generate parametric vertical deck holders with a flared entry chamfer, thumb-push arch, and engraved front-face emblem:

```bash
# Render the default UNO Junior deck box (56 x 87 mm cards, 15 mm deck)
python3 projects/cards/main.py --save-to /tmp/cards-out --previews

# Render a box sized for standard Poker cards (63.5 x 88.9 mm) with a 20 mm deck
python3 projects/cards/main.py --card poker --deck-t 20 --save-to /tmp/cards-out
```

Validated card dimensions (`uno-junior`, `poker`, `bridge`) live in `projects/cards/card-sizes.json`. Both the SolidCraft B-rep source (`projects/cards/solidcraft/uno-junior-box.sc`) and the dimensionally identical OpenSCAD template (`projects/cards/templates/uno_junior_box.scad`) are maintained in lockstep. See `projects/cards/README.md`.

### 3. The Stinker Statue (`projects/stinker/`)

A novelty statue after Banksy's "The Stinker": a 3D-scanned Rodin *Thinker* on a parametric Japandi toilet and bathroom-floor plinth, with a separately printed traffic cone for his head. The model lives in SolidCraft (`projects/stinker/solidcraft/stinker-thinker.sc`); the builder re-exports it headlessly through `solidcraft-cli` at any size (about 1-2 minutes):

```bash
# Statue + cone + per-part STLs at the default 120 mm figure height
python3 projects/stinker/main.py

# Smaller, with a looser cone fit
python3 projects/stinker/main.py --figure-h 90 --cone-gap 0.4 --save-to /tmp/stinker
```

Requires the SolidCraft app (for `solidcraft-cli`). See `projects/stinker/README.md`.

### 4. Generic Storage Boxes & Preset Suites (`utilities/forge.py`)

Run the generic renderer against the built-in open-top box presets (`drawer_organiser`, `cable_tidy`, `screw_tray`, `pencil_cup`) or any project's `presets.json`:

```bash
# Render all four storage box presets + 5-angle preview PNGs
python3 utilities/forge.py --out /tmp/stl-check

# Render a single preset
python3 utilities/forge.py --only drawer_organiser --out /tmp/boxes

# Render all presets defined in a project's presets.json
python3 utilities/forge.py --presets projects/giant-beads/presets.json --out /tmp/beads-suite
```

---

## Verification & Inspection Tools

All exported meshes are **binary STL by design** (`--export-format=binstl`: 80-byte header + `uint32` facet count `n` at byte offset 80 + 50 bytes per triangle, file size strictly `84 + 50 * n`). Geometry is verified from the vertex stream rather than visual renders alone:

```bash
# Run all unit, contract, and OpenSCAD render tests across projects
python3 -m pytest projects/giant-beads/tests projects/cards/tests -q
python3 -m pytest projects/stinker/tests -q   # separate run (each project has its own main.py)

# Inspect STL format, facet count, bounding box, signed volume, and Z-plane cross-section
python3 utilities/core/stl_probe.py /path/to/model.stl --volume --slice-z 30

# Check shell count (must be 1), degenerate slivers, and horizontal face bands
python3 projects/giant-beads/tools/stl_check.py /path/to/model.stl --band 56.9:57.1
```

---

## Keeping the Repository Tidy & Documented

This repository enforces a strict cleanliness and documentation contract (full rules in `AGENTS.md` and `SKILL.md`):

1. **No generated meshes in git**: `*.stl`, `*.3mf`, `**/.tmp/`, and `**/.render-scratch/` are gitignored. Never commit rendered meshes or temporary test outputs. Deliverable STLs go to `~/Downloads/stl-forge/`.
2. **Shared code lives in one place**: Pipeline and STL probing logic shared across projects lives in `utilities/`. Shared OpenSCAD modules within a family live in `projects/<project>/templates/<family>_common.scad`.
3. **Code and documentation ship together**: Any change to a template parameter or default value must update `param-defaults.json`, `presets.json`, `README.md`, and `SKILL.md` in the same commit.
4. **Learnings go in `vault/`**: Engineering findings and investigation notes are stored as flat `vault/YYYYMMDD_topic.md` files with YAML frontmatter — never scattered across the repo.
