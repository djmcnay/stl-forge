/*
    BEAD FLOWER - step 4: tripled petal fillets, stigma at width / 2.2
    ============================================================
    Flower bead whose petals come from the generator's unified star/flower
    radial profile (templates/bead_star.scad, reused UNMODIFIED via `use`)
    and carry the family's quarter-round face fillets as the erosion-slab
    stack (bottom fillet slabs, straight mid-body, mirrored top slabs, SAME
    n_fillet = 32), now at the TRIPLED petal fillet radius width / 4
    (30 mm at width 120; the family doubling history: 2x at width / 6 in
    step 3, 3x at width / 4 in step 4, both principal-ordered 22 Oct 2026,
    FLOWER-ONLY: the family default stays width / 12 in bead.scad,
    bead_heart.scad and bead_star.scad, none of which this step touches).
    At width / 4 the petal fillet radius equals height / 2 exactly
    (30 = 60 / 2), so the two fillet bands meet at mid-height and the
    petals stand fully half-round in silhouette: the straight mid band
    collapses (the legal equality case of the petal fillet <= height / 2
    assert). That inset is in PLAN, so at low and high z a large erosion
    inset may strand the petals from the stigma disc; the union is verified
    one connected solid by a components count on the render (CGAL arbiter
    on any split) and REPORTED, never tuned by radius changes.
    The central stigma cylinder (width / 2.2 = 54.545 mm at width 120; the
    step-3 width / 3 and the superseded width / 2.5 correction are both
    replaced by this consolidated step-4 order) now carries ITS OWN
    quarter-round face fillets from the SAME erosion-slab construction over
    the stigma circle outline at stigma_fillet_radius = width / 12
    (10 mm at 120: the ORDINARY family fillet on the stigma top, no dome
    construction: a flat top face of radius 54.545 / 2 - 10 = 17.27 mm
    tangent to the rounded edge), also built BEFORE the union in the same
    z band 0..height. flower_body() unions the whole filleted petal solid
    with the whole filleted stigma solid, and the shared v2 string hole
    from bead_common.scad is subtracted as before.
    No cluster, no preset wiring, no main.py changes.

    width         120  outline driver, mm; petals' enclosing circle diameter
    width_stigma 54.5  stigma cylinder diameter, mm (width / 2.2;
                       54.545 mm at width 120)
    roundness      20  petal roundness dial 1..20 (20 = full petals)
    points          6  petal count, integer >= 3, one tip points up
    petal_depth     8  valley depth dial 1..10
    hole_diameter  20  string hole throat diameter, mm (the family hole)
    height          60  extrusion height, mm = width / 2 (family rule)
    fillet_radius  30  PETAL face fillet radius, mm (width / 4; tripled
                       from the family width / 12, 2x at step 3 and 3x at
                       step 4, both principal-ordered 22 Oct 2026,
                       FLOWER-ONLY)
    stigma_fillet_radius 10  stigma face fillet radius, mm (width / 12,
                       the ordinary family fillet on the stigma top first,
                       boss order 22 Oct 2026; flat top face radius
                       width_stigma / 2 - 10 = 17.27 mm at the defaults)

    Shared mouth: the plain bore module in bead_common.scad (just a
    hole). Unlike bead_star.scad's swept ball fillet, this template
    keeps the plain bore. Local values (hole_entry_x, hole_len, ...)
    are computed here and forwarded to the call. Local rule:
    hole_entry_x is computed from
    THIS template's own UNION outline crossing at y = 0, never a
    pinned number, by scanning BOTH outlines (star polygon and the
    $fn-matched stigma circle) and taking the outermost interpolated
    crossing. At the defaults the petal valley on the +x axis dips
    inside the stigma, so the crossing is the stigma's own wall at
    width_stigma/2; on dial settings where the petal flank reaches
    past the stigma the crossing is the star's oblique flank.
*/

use <bead_star.scad>
use <bead_common.scad>

// ---- parameters --------------------------------------------------------
width = 120;              // outline driver, mm; petals' enclosing circle diameter
roundness = 20;           // petal roundness dial 1..20 (20 = full petals)
points = 6;               // petal count, integer >= 3
petal_depth = 8;          // valley depth dial 1..10
hole_diameter = 20;       // string hole throat diameter, mm
width_stigma = width / 2.2; // stigma cylinder diameter, mm (54.545 at 120;
                            // width / 2.5 correction superseded, step 4)
height = width / 2;       // extrusion height, mm (family rule)

// ---- string hole (ported family values) ---------------------------------
// Throat diameter at the centre plane (mm)
R_throat = hole_diameter / 2;
// Flare arc radius (mm), family rule width/8 (unused: the hole is plain)
bore_fillet_radius = width / 8;
// Smooth bore surfaces; the petal outline is polygonal and unaffected by $fn
$fn = 128;

// ---- face fillets (mirrored from templates/bead.scad) --------------------
// Quarter-round where each flat face meets the side wall (NOT a chamfer).
// Family default: fillet_radius = width / 12  ->  10 mm at width 120.

// Mouth: JUST A HOLE (bead_string_hole_plain, bead_common.scad).
// PETAL fillet TRIPLED to width / 4 (30 mm at 120): 2x at width / 6 in
// step 3, 3x at width / 4 in step 4, principal-ordered 22 Oct 2026,
// FLOWER-ONLY; the family default stays width / 12 in bead.scad /
// bead_heart.scad / bead_star.scad (do NOT touch those). 30 = height / 2:
// the two fillet bands meet at mid-height, so the petal silhouette is
// fully half-round (the legal equality case of the fillet <= height / 2
// assert; note the large plan insets this carries, verified below).
// STIGMA fillet STAYS at the family default width / 12 (10 mm at 120:
// "normal fillet on the stigma top first", boss order 22 Oct 2026), so the
// enlarged 54.545 mm disc ends in a 17.27 mm flat top face, NOT a dome.
fillet_radius = width / 4;           // petals: tripled (3x), principal order 22 Oct 2026
stigma_fillet_radius = width / 12;   // stigma: family default, ordinary top fillet
// No r_mouth dial: this template's mouth is a plain bore.

// ---- geometry gates -----------------------------------------------------
assert(width > 0, "width must be positive");
assert(points >= 3 && points == floor(points), "points must be an integer >= 3");
assert(roundness >= 1 && roundness <= 20, "roundness must be 1..20");
assert(petal_depth >= 1 && petal_depth <= 10, "petal_depth must be 1..10");
assert(height == width / 2, "height must compute to width / 2 exactly");
assert(width_stigma > 0, "width_stigma must be positive");
assert(width_stigma < width, "width_stigma must be < width");
assert(hole_diameter > 0, "hole_diameter must be positive");
assert(width_stigma > hole_diameter, "stigma must clear the throat bore");
assert(fillet_radius > 0, "fillet_radius must be positive");
assert(fillet_radius <= height / 2, "fillet_radius must be <= height/2 so fillets never overlap");
assert(stigma_fillet_radius > 0, "stigma_fillet_radius must be positive");
assert(stigma_fillet_radius <= width_stigma / 2, "stigma_fillet_radius must be <= width_stigma/2");
assert(stigma_fillet_radius <= height / 2, "stigma_fillet_radius must be <= height/2 so the stigma fillets never overlap");

// ---- union outline y=0 (+x) crossing: outermost of both outlines wins ----
extra = 5;   // mm bore overshoot past both walls (family value)
R_stigma = width_stigma / 2;

// petals: the generator's outline vertices, reused verbatim
star_pts = star_vertices(width, points, roundness, petal_depth);
L_star = len(star_pts);

// stigma: the $fn-matched circle points (the cylinder's own tessellation),
// included in the polygon scan so the wall crossing is interpolated the
// same way the star's is
circle_pts = [for (i = [0 : $fn - 1])
              let(a = 360 * i / $fn) [R_stigma * cos(a), R_stigma * sin(a)]];
L_circ = len(circle_pts);

cross_star = bead_outline_crossing_x(star_pts);
cross_circ = bead_outline_crossing_x(circle_pts);
// the union's crossing is the outermost of the two:
hole_entry_x = max(cross_star, cross_circ);
assert(hole_entry_x > 0, "hole_entry_x must be positive: no +x union crossing of y=0 found");

// the straight bore must clear every wall it can reach
wall_span_x = max(
    bead_outline_span_x(star_pts, R_throat),
    bead_outline_span_x(circle_pts, R_throat));
hole_len = wall_span_x + extra;
echo(flower_hole_entry_x = hole_entry_x, flower_cross_star = cross_star,
     flower_cross_stigma = cross_circ, flower_hole_len = hole_len);

// ---- fillet geometry: bead.scad's quarter arc, carried in z-slices -------
n_fillet = 32;

// ---- body: filleted petals, THEN the filleted stigma cylinder (one solid) -
module petal_body() {
    bead_extrude_filleted(height = height, fillet_radius = fillet_radius,
                          n_fillet = n_fillet)
        star_2d(diameter = width, points = points,
                roundness = roundness, depth = petal_depth);
}

module stigma_body() {
    bead_extrude_filleted(height = height, fillet_radius = stigma_fillet_radius,
                          n_fillet = n_fillet)
        circle(r = R_stigma);
}

module flower_body() {
    // step-4 union order unchanged in KIND: the whole (tripled-fillet)
    // petal solid first, then the whole filleted stigma solid joins it;
    // each solid is fully built with its own z band 0..height before the
    // union. The enlarged stigma wall (r = 27.27 at defaults) stands
    // proud of the petal valley (crossing 14.28), but the petals' 30 mm
    // plan insets may strand their low/high z bands from the disc: the
    // union connection is NOT assumed any more, it is verified by a
    // components count on the defaults render (CGAL arbiter on a split)
    // and reported.
    union() {
        petal_body();
        stigma_body();
    }
}

// ---- shared mouth, just a hole ---------------------------------------------
module string_hole() {
    translate([0, 0, height / 2])
        bead_string_hole_plain(
            R_throat = R_throat,
            hole_len = hole_len);
}

// ---- deliverable: the flower bead with the string hole, z = 0 base ------
difference() {
    flower_body();
    string_hole();
}
