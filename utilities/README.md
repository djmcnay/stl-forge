# utilities/ — shared pipeline

Everything used by more than one project lives here. Projects import or
shell out to these paths; projects must not copy them.

| Path | What |
|---|---|
| `forge.py` | Generic headless renderer, word-row merger, and Bambu `.3mf` packager. Reads `presets.json` beside it (or `--presets PATH`), resolves each preset's `template` under `utilities/templates/` then `projects/*/templates/`, renders binary STLs + preview PNGs, validates, and emits Bambu `.3mf` for multi-part presets. |
| `templates/box.scad` | Open-top storage-box family (example generic template). |
| `presets.json` | Box-family presets only (`drawer_organiser`, `cable_tidy`, `screw_tray`, `pencil_cup`). Project presets live with their project. |
| `core/stl_probe.py` | Format-agnostic STL inspector (`validate_binary_stl`, `probe_binary_header`, `binary_stl_stats`, `signed_volume`, `bbox`, `--slice-z`, `--volume`; reads binary and ASCII). |
| `core/annotate_preview.py` | Delivery verification overlay (needs Pillow). |
| `references/` | `alt-cad-routes.md`, `bambu-3mf.md`, `shape-acceptance.md` (generic CAD / Bambu / shape notes). |
| `scripts/` | One-off maintenance scripts. |

Project-specific apps (e.g. a Gradio panel) live under
`projects/<project>/app/` — see `projects/giant-beads/app/`.

## Run from the repo root

```bash
python3 utilities/forge.py --out <scratch>/stl-check          # all box presets
python3 utilities/forge.py --only drawer_organiser --out <dir>
python3 utilities/forge.py --presets projects/giant-beads/presets.json --out <dir>
```

`forge.py` base is the `utilities/` directory (`HERE`), project templates
resolve via `REPO_ROOT/projects`. See root `README.md` for the full CLI
and validation rules, and `AGENTS.md` for placement rules.
