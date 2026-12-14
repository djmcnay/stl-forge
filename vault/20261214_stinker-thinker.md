---
title: Stinker (Thinker on a toilet) - building a scanned figure into a SolidCraft part
date: 2026-12-14
tags: [stinker, solidcraft, mesh, scan, figure, traffic-cone]
---

# Stinker: a scanned statue in a parametric SolidCraft build

What worked and what to know before the next figure (the LOTR version).

## Pipeline

1. `file.insert_mesh` (OBJ, `units: m`), unground the occurrence, turn it +90° about X (OBJ is Y up).
2. `mesh.convert` on the 50,974-triangle scan: 9 s, one closed faceted solid (50,783 planar faces).
3. Booleans against that solid take **40-55 s each**. Make every cutter a separate box body first and remove
   them all with ONE `solid.combine` cut, instead of one cut per box.
4. A full rebuild of the timeline from the `.sc` takes about 70 s, in the app or in `solidcraft-cli run --in`.
   So `--param figure_h=…` re-exports at any size headlessly (`projects/stinker/main.py`).
5. Build everything at the scan's own scale and apply one `solid.scale` by `k` as the LAST feature. Print-mm
   quantities (cone wall, band, gap) are written as `2 mm / k` so they stay right at any size.

## Finding the figure inside the rock

The Thinker scan has its rock fused to his feet, calves and backside. What decided the cuts:

- **Horizontal and vertical sections of the mesh**, drawn with numpy + Pillow (segments of triangles that
  cross the plane). Drawing the candidate cutter rectangles over the slices turned the design into a few
  minutes of iteration, before any slow boolean.
- After a cut, **colour the bodies** (figure bronze, toilet white) and look again: flat cut faces left on the
  figure stand out at once in a coloured render, and not in the default grey with mesh edges.
- Remaining remnants: re-export the figure STL and slice it again with the toilet's outline overlaid.

Mistakes to avoid:

- The cutters live in **scan coordinates** (before the move to the floor). Mixing world and scan Y by 50 mm
  left a 20 mm wall of rock between two cutters.
- `body.rename` on the body that `mesh.convert` made broke every earlier feature that named it. Keep the
  converter's body name.

## Cone on the head

- Sphere fit (least squares) to cranium vertices: centre (−746.5, −417.3, 1534.7) statue mm, R 167, mean
  residual 10 mm. The cone axis leans 12° sideways and 8° forward. Its base plane sits `cone_seat` above the centre.
- `solid.combine` cut of the cone by the figure (`keep_tools`) gives a socket shaped to the head. That
  cut was fast (3 s), unlike cuts of the figure. Then lift the cone by `cone_gap / k` along its axis.
- Measured after the lift: 0.14 mm³ of overlap is left on a steep side of the socket. It is negligible,
  but a lift along the axis is not a true offset. `solid.combine offset` would be one, but it has not
  been tried on a 36k-face tool.

## SolidCraft session gotchas

- The MCP server here was started without `--allow-path`. It could read and write only its own temp folder
  (`…/T/solidcraft-mcp-<pid>-…`), so sources were staged there and the `.sc` was copied into the repo after
  each save. Screenshots run in a different process with a different allowed folder.
- `body.print_face` marks are reported `saved_with_design: false`, so they are lost on reopen.
  `main.py` stands the cone up by undoing its two leans instead of relying on the mark.
- Timeline folders must be one contiguous run of features: nest a subfolder (`parent`) for the cutters.
- The `.sc` holds the whole B-rep of the scan: about 23 MB.

## Numbers at figure_h = 120 mm

k = 0.07072. Statue 99.7 × 65.1 × 125 mm. Volumes: figure 156,183, toilet 79,142, plinth 31,663 and cone
5,173 mm³. Every part STL is 2-manifold. Re-export at 100 mm: statue 154,507 mm³, which is (100/120)³ of
the 120 mm statue's 266,988 mm³.
