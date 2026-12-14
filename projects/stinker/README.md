# stinker — a Thinker on the loo, with a traffic cone

A novelty statue after Banksy's **"The Stinker"**: the bronze "Drinker" (a
parody of Rodin's *The Thinker* with a traffic cone on its head) came back to
its Soho square in December 2015 with a toilet seat and a flush added. This
project puts Rodin's Thinker on a parametric Japandi-style toilet, stands the
whole thing on a bathroom-floor plinth, and gives him a **separately printed
traffic cone** that drops onto his head, so it can be printed in its own
colour.

Version 1 is the Thinker (`thinker` preset). The model is built so the
**figure can be swapped**, for example for a Lord of the Rings character
(see "Swapping the figure" below).

## Quick start

```bash
# Re-export every STL at the default print size (figure 120 mm tall), ~1-2 min
python3 projects/stinker/main.py

# A smaller statue, and a looser cone fit
python3 projects/stinker/main.py --figure-h 90 --cone-gap 0.4 --save-to /tmp/stinker
```

`main.py` reopens `solidcraft/stinker-thinker.sc` headlessly with
`solidcraft-cli run --in … --param figure_h=…`, rebuilds the timeline and
writes (default `~/Downloads/stl-forge/stinker/`):

| File | What | Print |
|---|---|---|
| `stinker-thinker_statue.stl` | figure + toilet + plinth, in place | plinth down, one colour |
| `stinker-thinker_cone.stl` | traffic cone, standing on its base plate | base down, orange |
| `parts/stinker-thinker_{figure,toilet,plinth}.stl` | the three statue parts, in place, non-overlapping | load all three at once in Bambu Studio and answer **Yes** to "load as a single object with multiple parts", then give each part its own filament |

At `figure_h = 120 mm` the statue is 99.7 × 65.1 mm on the plate and 125 mm
tall (plinth 4.95 mm). The cone is 30.7 mm square and 42 mm tall.

### Printing notes

- The thighs, forearms and bowed head overhang: use **tree supports** for the statue.
- The cone is hollow (2.0 mm wall at any size) with a socket shaped to the head
  inside its base, lifted `cone_gap` (0.3 mm) clear of it. Print it base-down. Its
  two **raised bands** (0.7 mm proud) are at fixed heights, so a layer-height
  colour change gives white reflective stripes.
- Every exported part is a closed 2-manifold. The combined statue STL has
  shared edges where the parts touch (feet and toilet on the plinth); slicers
  merge these without trouble.

## The SolidCraft model (`solidcraft/stinker-thinker.sc`)

Open it in SolidCraft to edit by hand. The timeline is grouped into folders:

| Folder | Contents |
|---|---|
| **1 · Figure — Rodin Thinker scan (rock removed)** | mesh import (`Thinker scan`), *Thinker → solid*, soles trimmed flat, *Remove the rock (keep the man)*, then *put feet on floor (Z0), backside over seat centre* |
| ↳ **1a · Rock cutters** | nine named boxes, one per bit of rock (behind seat, under thighs, behind/above left calf, behind left heel, between shins, sliver in front of pedestal, skirts beside the seat). They are in **scan coordinates** (before the move), so resize one and the cut follows |
| **2 · Toilet — parametric Japandi** | four oval sketches lofted into bowl + pedestal, seat ring, rear pedestal, hinge bar, cistern with rounded corners and flush button, raised lid leaning on the cistern |
| **3 · Plinth — bathroom floor slab** | rounded slab under feet and toilet |
| **4 · Traffic cone** | square base plate, cone, two raised bands, hollow inside, leans, onto the head, head-shaped socket (cut by the figure), lift by `cone_gap` |
| **5 · Print prep** | toilet trimmed around the figure (clean separate parts), bowl-front sliver kept with the toilet, **scale statue → print size** by `k` |

Everything before the last feature is at **statue scale**: the scan's own size,
a figure 1696.8 mm tall. The last feature scales every body by
`k = figure_h / 1696.8 mm`. Roll the history marker back before it to edit at
full size, where the toilet parameters read like a real (1.6× life-size) toilet.

Body names: `Rodin_Thinker` (the figure; the converter's name is kept because
renaming it breaks the features that refer to it), `Toilet`, `Plinth`, `Cone`.

### Parameters

Statue mm unless marked **print**. The canonical list, with every comment, is
`param-defaults.json`.

| Parameter | Default | Meaning |
|---|---|---|
| `figure_h` | 120 mm (**print**) | figure height, floor to top of head: drives the whole print scale |
| `k` | `figure_h / 1696.8 mm` | print scale (0.0707 at the default) |
| `seat_h` | 665 mm | floor to top of seat: matched to where his backside sat on the rock |
| `seat_l`, `seat_w`, `seat_t`, `seat_cx` | 700, 600, 40, −70 mm | seat/bowl oval and its centre (he faces −X) |
| `hole_l`, `hole_w` | 420, 330 mm | seat opening |
| `foot_l`, `foot_w`, `foot_cx` | 470, 390, 60 mm | pedestal footprint |
| `cis_x0`, `cis_d`, `cis_w`, `cis_z0`, `cis_h`, `cis_r` | 330, 250, 620, 540, 560, 70 mm | cistern front face, depth, width, bottom, height, corner radius |
| `lid_t` | 35 mm | raised lid thickness |
| `plinth_t`, `plinth_x0/x1`, `plinth_y0/y1`, `plinth_r` | 70, −650/760, −500/420, 120 mm | floor slab |
| `cone_h`, `cone_d0`, `cone_d1` | 560, 340, 80 mm | cone height, base and tip diameters |
| `cone_base`, `cone_base_t` | 430, 35 mm | square base plate |
| `cone_wall` | `2 mm / k` (**print** 2 mm) | wall |
| `cone_band` | `0.7 mm / k` (**print** 0.7 mm) | how far the bands stand proud |
| `cone_gap` | 0.3 mm (**print**) | socket clearance over the head |
| `head_x`, `head_y`, `head_z` | −746.5, −417.3, 1534.7 mm | **figure-specific**: cranium centre (sphere fit of the scan) |
| `cone_seat` | 45 mm | cone base plane above the cranium centre, along its axis |
| `cone_tilt_side`, `cone_tilt_fwd` | 12°, 8° | jaunty lean |

## Swapping the figure (the LOTR version)

Only folder 1 and the three `head_*` parameters belong to the Thinker. For a new figure:

1. **Get a closed mesh** (OBJ/STL/3MF). Import it, run *Convert Mesh*, and stand it on Z = 0 with the
   backside over the origin, facing −X.
2. **Remove whatever it sits on** with named cutter boxes in a "rock cutters" folder, as here. Horizontal
   and vertical sections of the mesh show where the figure ends.
3. **Set `seat_h`** to the height of the underside of the backside, and the seat and pedestal sizes to suit
   the hips and legs.
4. **Fit a sphere to the cranium** (least squares on the vertices of the top of the head) and enter its
   centre as `head_x/y/z`. The cone then seats itself, and the socket cut takes the new head's shape.
5. **Set `k`** to `figure_h / <figure's own height>` and add a preset to `presets.json`.

A standing or crouching character (Gollum on the loo, for instance) only changes steps 2 and 3.

## Provenance

- Figure: *Thinker Rodin – 3D scan by Rigsters* (`Rodin_Thinker.obj`, 50,974 triangles, metres, Y up),
  kept outside the repo at `~/Documents/3d Models/Rodin_Thinker.obj`. The SolidCraft file embeds it.
- Toilet: modelled from scratch in SolidCraft after the look of the MakerWorld "Mini Japandi Toilet"
  (model 2093630, a 300k-triangle mesh), which is not used or redistributed.
- Build log and lessons: `vault/20261214_stinker-thinker.md`.

## Tests

```bash
python3 -m pytest projects/stinker/tests -q                       # contract tests (fast)
STINKER_RENDER=1 python3 -m pytest projects/stinker/tests -q     # + full SolidCraft rebuild at 100 mm
```
