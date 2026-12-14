# AGENTS.md — stl-forge layout, tidiness & documentation contract

This file is the authoritative, agent-facing enforcement contract for the
repository structure, tidiness, and documentation hygiene.
- **Human overview**: `README.md`
- **Agent technical & pipeline contract**: `SKILL.md`
- **Shared utilities detail**: `utilities/README.md`
- **Learnings vault rules**: `vault/README.md`

---

## Core Mandates for Every Agent

1. **Keep the Repository Immaculate (Zero Clutter Tolerance)**
   - **Never commit generated meshes or scratch files**: `*.stl`, `*.3mf`, `*.bak`, `*.log`, `**/.tmp/`, `**/.render-scratch/`, `regr-*/`, and `stl-forge-*/` are strictly gitignored. If a render or archive ever appears in `git status --short`, fix `.gitignore` and remove the file — never stage or commit it.
   - **Clean up after yourself before finishing**: Purge temporary renders, scratch folders, and ad-hoc test artifacts at the end of every task. Never create nested virtualenvs (e.g. `.trace-venv`) inside `.render-scratch/` or `.tmp/`.
   - **No stray files at repo root or project root**: Do not drop `.scad`, `.py`, `.json`, or markdown notes outside their designated directories. Investigation notes and findings belong exclusively in `vault/YYYYMMDD_topic.md` with YAML frontmatter.
   - **Never touch `solidcraft/`**: `projects/*/solidcraft/` holds long-lived CAD model state (`.sc`, `.step`). Never delete, move, or "tidy" files inside `solidcraft/`.

2. **Keep Documentation Synchronized ("Code + Docs Ship Together")**
   - **Outdated documentation is a bug**: Treat every sentence in `README.md`, `AGENTS.md`, `SKILL.md`, `utilities/README.md`, and `projects/*/README.md` as part of your change's blast radius. When a geometry rule, mouth construction, CLI flag, or shared helper changes, update every doc describing it in the **same commit**.
   - **Template defaults & `param-defaults.json` lockstep**: Any change to a `.scad` parameter or default value **must** be accompanied by a matching update to `projects/<project>/param-defaults.json`, `presets.json` (if affected), and the parameter table in `projects/<project>/README.md` in the **same commit**.
   - **Template & project registration**: Adding a new `.scad` template requires registering it in `param-defaults.json`, `tests/test_spec_and_naming.py` (`TEMPLATE_DEFAULTS`), and the project `README.md`. Adding a new project under `projects/<name>/` requires updating root `README.md`, `AGENTS.md`, and `SKILL.md` in the same commit.
   - **Bump `SKILL.md` version**: Whenever `SKILL.md`, `utilities/forge.py`, or shared template rules change, increment the `version:` field in `SKILL.md` frontmatter in the same commit.

---

## Root Layout

No other top-level files or directories are permitted (tool-managed directories `.agents/` and `.opencode/` are owned by their tools; do not hand-edit):

```text
.
├── README.md        # Human-readable overview & quick-start guide (keep current!)
├── AGENTS.md        # This layout, tidiness & documentation contract
├── SKILL.md         # Agent skill contract (OpenSCAD pipeline, geometry & verification rules)
├── .gitignore       # Ignores *.stl, *.3mf, *.bak, **/.tmp/, **/.render-scratch/, **/.venv/
├── LICENSE          # MIT license
├── utilities/       # Shared headless pipeline, STL probe & core helpers
├── projects/        # Self-contained part families (giant-beads, cards, stinker)
├── vault/           # Obsidian vault for dated learnings (YYYYMMDD_topic.md + YAML frontmatter)
└── archive/         # Out-of-scope historical research (not imported or built)
```

---

## `utilities/` — Shared Pipeline & Helpers

Code used by more than one project (or generic pipeline tooling) lives here.
Rule: **anything used by two projects goes in `utilities/`, never copied per project.**

- `forge.py` — Generic headless renderer, row-layout merger, and Bambu `.3mf` packager. Run from repo root (`python3 utilities/forge.py --out <dir>`). Resolves templates under `utilities/templates/` first, then `projects/*/templates/`. Also exposes shared helpers (`validate_binary_stl`, `normalise_word`, `dedupe_letters`, `merge_row_stls`, `verify_merged_row_stl`, `render_word_previews`, `d_args_for_params`, `build_bead_3mf`, `validate_bead_3mf`).
- `core/stl_probe.py` — Format-agnostic STL inspector (`validate_binary_stl`, `probe_binary_header`, `binary_stl_stats`, `signed_volume`, `load`, `bbox`, `slice_at`; supports `--slice-z Z` and `--volume`).
- `core/annotate_preview.py` — Delivery verification overlay (draws spec circle, centre cross, and letter/object bounding box; requires Pillow).
- `templates/box.scad` + `presets.json` — Open-top parametric storage box example family.
- `references/` — Generic CAD route comparisons (`alt-cad-routes.md`), Bambu `.3mf` specification (`bambu-3mf.md`), and silhouette acceptance metrics (`shape-acceptance.md`).
- `scripts/` — One-off maintenance scripts (`.gitkeep` if empty).

App panels (e.g. Gradio workbenches) are per-project (`projects/<project>/app/`), not master utilities, and must write renders only to their own gitignored `.render-scratch/`.

---

## `projects/<project>/` — Finished Part Families

Each finished family owns its templates, parameters, tools, and tests. Required skeleton (create all directories even if empty, with `.gitkeep` where needed):

```text
projects/<project>/
├── README.md           # Plain-language project overview + parameter story (for humans & Customizer users)
├── main.py             # One-command CLI builder (Python stdlib only; works from any cwd)
├── presets.json        # Named presets consumed by main.py and utilities/forge.py
├── param-defaults.json # Canonical parameter defaults snapshot (tested against templates/*.scad)
├── templates/          # Committed, reviewed .scad templates and shared family modules
├── references/         # Optional project-specific reference docs, traces, and checklists
├── assets/             # Optional source vector/image assets (e.g. SVG logos)
├── tests/              # Project pytest suite (contract, naming, and gated render tests)
├── tools/              # Project-specific CLI helpers and generators
├── app/                # Optional per-project interactive app (e.g. Gradio; renders to .render-scratch/)
├── solidcraft/         # SolidCraft B-rep models & STEP exports (DO NOT DELETE OR CLEAN)
├── stl/                # Local STL output directory, GITIGNORED (never commit .stl)
└── .tmp/               # WIP / scratch directory, GITIGNORED and purged regularly
```

### Project Rules

- **`templates/`**: Committed, reviewed geometry only. No `.tmp` or `.bak` copies in `templates/`, and no stray `.scad` files at the project root. Shared project-level OpenSCAD modules belong in `<family>_common.scad` (such as `bead_common.scad` and `bead_defender_common.scad` in `projects/giant-beads/templates/`).
- **`main.py`**: Must run cleanly from any working directory (resolve paths via `Path(__file__).resolve().parent`) and import `forge` from `utilities/` via `sys.path`.
- **`param-defaults.json`**: Mirrors the literal and derived defaults in `templates/*.scad` and `presets.json` so agents and tests can inspect defaults without parsing SCAD. Update it in the same commit as any template default change.
- **`solidcraft/`**: Permanent CAD model state. Never delete, move to `.tmp/`, or empty it.
- **`stl/` and `.tmp/`**: Always gitignored. Regression archives (`regr-*`, probe STLs/PNGs/logs) belong in `.tmp/` until purged — never at repo or project root, and never tracked.

---

## `vault/` — Obsidian Vault for Learnings

See `vault/README.md` for full details:
- Flat directory only (no subfolders).
- Every note is named `YYYYMMDD_topic.md` (using the date the work occurred) and begins with YAML frontmatter (`title`, `date`, `tags`).
- Any stray `FINDINGS_*.md` or investigation note must be moved into `vault/` (`git mv`), given frontmatter, and kept byte-identical in body.

---

## Placement Rules (Anti-Proliferation Summary)

| Artifact Type | Where It Belongs |
|---|---|
| Investigation note / learning / findings | `vault/YYYYMMDD_topic.md` (with YAML frontmatter) |
| Generic CAD / slicer / verification reference | `utilities/references/` |
| Project-specific reference / trace / checklist | `projects/<project>/references/` |
| Shared Python pipeline / STL probe helper | `utilities/forge.py` or `utilities/core/` |
| Shared `.scad` module within a project | `projects/<project>/templates/<family>_common.scad` |
| Generic example `.scad` template | `utilities/templates/` |
| New part family project | `projects/<name>/` (full skeleton + update `README.md`, `AGENTS.md`, `SKILL.md`) |
| Deliverable / draft STLs for the principal | `~/Downloads/stl-forge/` (never inside the git repo) |

---

## Mandatory Pre-Commit & Pre-Completion Checklist

Run these checks before every commit and before marking any task complete:

```bash
# 1. Verify the generic box pipeline renders and validates cleanly
python3 utilities/forge.py --out /tmp/stl-forge-check

# 2. Run all project test suites
python3 -m pytest projects/giant-beads/tests projects/cards/tests -q
python3 -m pytest projects/stinker/tests -q   # separate run: each project has its own main.py

# 3. Clean up any temporary scratch directories created during verification
rm -rf /tmp/stl-forge-check

# 4. Inspect git status: ONLY source, tests, and documentation may be staged
git status --short
```

- **Never run `git add -A` blindly**: Always inspect `git status --short` first and stage explicit paths so generated `.stl`, `.3mf`, `.png`, `.log`, or scratch directories never enter git history.
- **Byte-identity gate for template refactors**: When refactoring `.scad` code without an intended geometry change, render binary STLs before and after and verify `cmp` byte-identity before committing.
- **Verify documentation sync**: Confirm `README.md`, `AGENTS.md`, `SKILL.md`, `param-defaults.json`, and project `README.md` files reflect all code or parameter changes made in the session.
