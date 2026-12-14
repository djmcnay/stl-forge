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

## Rework the same day: rock that was left, and a figure 25° off

Feedback on version 1: brown rock still round the feet, calves and backside, and he sat at an angle.

- **The angle.** The scan's own front is 25° off its X axis: renders from azimuths 160-240° in 7° steps
  showed him square-on at ~205°. A `figure_turn` (−25° about Z, right after the floor move) fixes it, and
  `head_x/y` are now expressions of the pre-turn `head_scan_x/y`, so the cone follows the turn.
- **Rock removal by "blocks minus keep shapes"** instead of nine boxes in scan coordinates. Rock blocks
  cover everything below the seat (and a rim behind the bottom); eight capsules (cylinder + balls) along the
  shins, heels and feet are subtracted from the blocks first, so the legs survive. Designed in a numpy +
  manifold3d preview (seconds per try), then rebuilt in SolidCraft with the same numbers.
- **Union trap:** a cylinder's end circle lying exactly on its end ball (same radius) failed the SMLib union
  ("more than two faces meet ... wrong sector"). Balls 1 mm larger than the cylinder fixed it.
- **`body_name` on `solid.combine` is ignored:** the result keeps the target's name, so name the first
  primitive what the combined body should be called.
- **Contact with the seat:** the rock block's top is `seat_h`, so the cut leaves his backside flat exactly on
  the seat plane: toilet and figure touch, no gap.
- The old *keep the bowl-front sliver* join had nothing left to join and was deleted.
- New numbers: figure 139,468 mm³, toilet 90,855, plinth 31,664, cone 5,126 (print mm³ at 120 mm).

## Second rework: boots and slippers

- Visual review of the first rock cut found the keep capsules about twice the real leg radius: calves looked like boots, heels like balls, feet like slippers on slabs.
- Fix: fit a circle to each leg's scan slice every 20 mm, chain tapered capsules (cone + end balls) through the fits at Z 130–530 with radius fit + 8 mm, and trace a foot outline per foot from slices (Z 5–130), extruded as a prism. Low rock block lowered to Z 140.
- Make each cone band tangent to its end balls (shorten and shrink it by the slope); a cone ending at the ball's equator leaves a visible ridge.
- Figure print volume 137,777 mm³; toilet 90,404 mm³ (the toilet is trimmed round the figure, so it moves too).
