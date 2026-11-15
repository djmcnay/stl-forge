/*
    BEAD HEART - fresh parametric start (16 Oct 2026)
    =================================================
    Heart cross-section bead: plain extruded outline, no letters. The
    string hole (bore with a rolling-ball rim fillet - see the "String
    hole" section below and the difference() at the bottom of the file)
    came later, so this file DOES carry a hole despite the original
    "no hole, no rim" plan.

    Geometry source: the supplied ChatGPT parametric heart generator (kept
    verbatim; provenance copy in parametric_heart_reference.scad): cubic Bezier
    profiles for a sharp and a bubble heart, linear control-point
    interpolation, fitted so the heart touches its enclosing circle at the
    bottom tip and at two symmetrical upper-lobe shoulder points.

    width      enclosing-circle diameter of the heart face (mm)
    roundness  dial 1..10 (default 5): 1 = sharp/elongated, 10 = full bubble.
               Mapped to the generator's 0..1 profile blend.
    height     extrusion height = width / 2 (computed)

    Shared mouth: the string hole and its rim treatment are local to this
    file (the heart's wall is not perpendicular to the bore axis, so the
    letter bead's revolved well does not fit). The heart outline below
    stays per-template.
*/
use <bead_common.scad>

// ---- parameters -------------------------------------------------------
width     = 120;
roundness = 5;                 // 1..10: 1 = sharp/elongated, 10 = full bubble
height    = width / 2;

// ---- string hole (common family block) ---------------------------------
// Throat diameter at the centre plane (mm)
hole_diameter = 20;
// Flare arc radius (mm): family rule width / 8; retained, unused by the mouth.
bore_fillet_radius = width / 8;
// Face fillet radius (mm): quarter-round where each flat face meets the
// side wall (NOT a chamfer); family rule width / 12.
fillet_radius = width / 12;
// Derived hole values
R_throat = hole_diameter / 2;
extra = 5;                     // mm bore overshoot past both walls
// Mouth radius: face-fillet-safe ceiling (height / 2.25) minus the face
// fillet and the throat radius, floored at 0.5 mm. 6.667 mm at defaults.
r_mouth_max = (height / 2.25) - (fillet_radius + R_throat);
r_mouth = max(0.5, min(0.5 * hole_diameter, r_mouth_max));

// Smooth bore surfaces; the heart outline is polygonal and unaffected by $fn.
$fn = 128;

// ---- mathematical helpers (verbatim from reference) --------------------
function clamp01(x) = max(0, min(1, x));

function lerp(a, b, t) = a * (1-t) + b*t;

function bezier(c, t) =
    c[0] * pow(1-t, 3) +
    c[1] * (3 * pow(1-t, 2) * t) +
    c[2] * (3 * (1-t) * t*t) +
    c[3] * pow(t, 3);

// ---- reference control points (RIGHT half, Y increases DOWNWARDS) ------
function sharp_controls() = [
    [[0.000, 0.130],[0.045, 0.035],[0.120, 0.000],[0.235, 0.000]],
    [[0.235, 0.000],[0.385, 0.000],[0.500, 0.095],[0.500, 0.275]],
    [[0.500, 0.275],[0.500, 0.435],[0.440, 0.490],[0.345, 0.585]],
    [[0.345, 0.585],[0.210, 0.710],[0.075, 0.830],[0.000, 0.930]]
];

function bubble_controls() = [
    [[0.000, 0.075],[0.060, 0.075],[0.125, 0.000],[0.235, 0.000]],
    [[0.235, 0.000],[0.405, 0.000],[0.500, 0.130],[0.500, 0.295]],
    [[0.500, 0.295],[0.500, 0.440],[0.440, 0.540],[0.345, 0.635]],
    [[0.345, 0.635],[0.170, 0.825],[0.090, 0.910],[0.000, 0.910]]
];

// ---- interpolation ------------------------------------------------------
function heart_controls(roundness) =
    let(a = sharp_controls(), b = bubble_controls(), q = clamp01(roundness))
    [for (i = [0:3]) [for (j = [0:3]) lerp(a[i][j], b[i][j], q)]];

function heart_side(t, controls) =
    let(segment = min(3, floor(t*4)), local_t = t*4 - segment)
    bezier(controls[segment], local_t);

function heart_raw(roundness = 0, resolution = 512) =
    let(controls = heart_controls(roundness), n = max(256, floor(resolution)))
    concat(
        [for (i = [0:n]) heart_side(i/n, controls)],
        [for (i = [n-1:-1:1]) let(p = heart_side(i/n, controls)) [-p[0], p[1]]]
    );

// ---- enclosing-circle fit: bottom tip + both upper lobes touch ---------
function heart_circle_center_y(raw, bottom_y) =
    min([
        for (p = raw)
            if (p[1] < bottom_y - 1e-9)
                (bottom_y*bottom_y - p[0]*p[0] - p[1]*p[1]) / (2 * (bottom_y-p[1]))
    ]);

function heart_points(r = 25, roundness = 0, resolution = 512) =
    let(
        raw = heart_raw(roundness, resolution),
        bottom_y = max([for (p = raw) p[1]]),
        centre_y = heart_circle_center_y(raw, bottom_y),
        raw_radius = bottom_y - centre_y,
        scale_factor = r / raw_radius
    )
    [for (p = raw) [p[0] * scale_factor, (centre_y-p[1]) * scale_factor]];

// ---- user-facing modules -----------------------------------------------
module heart_2d(r = 25, roundness = 0, resolution = 512) {
    assert(r > 0, "Heart radius must be positive")
        polygon(points = heart_points(r, roundness, resolution));
}

module heart_in_circle(w = 50, roundness = 0, resolution = 512) {
    heart_2d(r = w/2, roundness = roundness, resolution = resolution);
}

// ---- roundness dial: 1..10 -> generator 0..1 -----------------------------
roundness01 = clamp01((roundness - 1) / 9);

assert(width > 0, "width must be positive");
assert(hole_diameter < width, "hole throat must fit within the face");
assert(fillet_radius > 0, "fillet_radius must be positive");
assert(fillet_radius <= height / 2, "fillet_radius must be <= height/2 so fillets never overlap");

// ---- String hole: bore + rolling-ball rim fillet --------------------------
// The heart wall at the mouth is the vertical extrusion of the heart
// outline, so the correct G1 mouth is a ball of radius r_mouth
// rolled along the bore/wall edge. The cut is the sweep of the 2D corner
// sliver (edge point + ball arc) along that edge, which keeps the fillet
// tangent to BOTH surfaces all the way round. This replaces the revolved
// well: the well only stays tangent where the wall is perpendicular to
// the bore axis, and the heart's flank moves ~7 mm in x across the mouth
// (wall x is 49.1 at y = -13 but 56.4 at y = +13), which is exactly
// what produced the teardrop lip and the fin.
// bore_fillet_radius is retained as a bead-family parameter, unused.

// crossing + local wall frame from the outline vertices (recomputed per
// roundness dial) via the shared scale-invariant helpers in bead_common.scad:
hz_pts = heart_points(width / 2, roundness01);
hole_entry_x = bead_outline_crossing_x(hz_pts);
assert(hole_entry_x > 0, "hole_entry_x must be positive: no +x outline crossing of y=0 found");
assert(r_mouth > 0, "mouth fillet collapsed: height too small for this hole");
// the straight bore must clear every wall it can reach (the
// oblique flank pokes beyond the centre-line crossing):
hz_wall_span_x = bead_outline_span_x(hz_pts, R_throat + r_mouth);
hole_len = hz_wall_span_x + extra;
echo(bead_heart_entry_x = hole_entry_x, bead_heart_r_mouth = r_mouth, bead_heart_hole_len = hole_len);

// Shared mouth: straight bore + the swept rolling-ball fillet at both mouths
// (bead_string_hole_swept_ball from bead_common.scad; the heart is symmetric about x = 0).
module string_hole() {
    bead_string_hole_swept_ball(
        pts = hz_pts, height = height, R_throat = R_throat,
        r_mouth = r_mouth, hole_len = hole_entry_x + extra);
}

// ---- Fillet geometry: bead.scad's quarter arc, carried in z-slices -------
n_fillet = 32;

module heart_body() {
    bead_extrude_filleted(height = height, fillet_radius = fillet_radius,
                          n_fillet = n_fillet)
        heart_in_circle(w = width, roundness = roundness01);
}

// ---- deliverable: the heart-face cylinder with the string hole ------------
difference() {
    heart_body();
    string_hole();
}
