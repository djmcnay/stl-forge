// bead_common.scad - shared geometry primitives for the giant-bead family:
//   1. String-hole mouths:
//      - bead_string_hole_plain(): straight bore along X (flower, bear,
//        first-pass Defender, and vertical-rotated wide spacer).
//      - bead_string_hole_well(): revolved quarter-round G1 fillet-well crater
//        + straight bore (letter bead bead.scad, Defender rear_v2 & front_v2).
//      - bead_string_hole_swept_ball(): rolling-ball fillet swept along an
//        oblique 2D outline wall + straight bore (heart bead_heart.scad and
//        star bead_star.scad).
//   2. Outline crossing & span helpers:
//      - bead_outline_crossing_x(pts): scale-invariant +x crossing at y = 0.
//      - bead_outline_span_x(pts, half_band_y): max +x extent within a y band.
//   3. Non-circular face-filleted body extrusion:
//      - bead_extrude_filleted(height, fillet_radius, n_fillet, slice_overlap):
//        quarter-round top and bottom fillets carried as erosion z-slabs.
//
// Coordinate frame: the hole axis is X, the bead centre sits at the origin
// and the bore is centred on x = 0. The caller supplies the z lift (each
// template centres the hole on its own face plane, e.g. z = height / 2).
// The caller also supplies every local value (hole_entry_x, hole_len, ...)
// exactly as that template derives it; the per-template derivation rules
// stay in the templates - only the geometry construction is shared here.

// ---- bead_string_hole_plain(): just a hole ---------------------------------
//
// A straight throat bore along X and nothing else — no scoop, no ball,
// no fillet, no well. The caller passes the bore radius and a
// half-length that clears both walls; everything else about the mouth
// belongs to templates that opt into a fancier cut.
module bead_string_hole_plain(
    R_throat,      // throat bore radius = hole_diameter / 2
    hole_len       // straight-bore half-length: clears both walls
) {
    rotate([0, 90, 0])
        cylinder(h = 2 * hole_len, r = R_throat, center = true);
}

// ---- bead_string_hole_well(): the fillet-well mouth (shared) ----------------
//
// PROVENANCE - SolidCraft rebuild (6 Nov 2026): David settled the definition
// of a correct mouth there - the wall should run tangentially into the bore
// like a QUARTER-ROUND FILLET, not a sphere bowl - and this module ports that
// construction to OpenSCAD. Target of record for the call from bead.scad at
// family defaults: volume 610,079.46 mm3 / 243 faces (SolidCraft rebuild,
// replicated by the steady-state OpenSCAD render up to tessellation). Dial
// rule that fixed the well radius (empirical, family-wide):
//     r_mouth_max = (H / 2.25) - (r_fillet + R_throat)  (safe ceiling)
//     r_mouth     = min(0.5 * d_throat, r_mouth_max)     (softness floor)
// giving 6.667 at H=60, r_fillet=W/12=10, d_throat=20.
//
// Wall-normal constraint (read before calling from a new template):
// 1. This cut is only valid where the local wall normal at the mouth is
//    exactly the hole axis direction, i.e. [1, 0] in the template frame.
// 2. The plain cylinder bead (bead.scad) is that case: its wall at
//    x = +/- width/2, y = 0 is a plane perpendicular to the hole axis, so the
//    revolved crater meets it in a full circle of radius R_throat + r_mouth.
// 3. On an oblique or curved wall (star/heart/flower flanks) the revolved
//    crater would touch the wall at a grazing point and wedge a fin - those
//    templates use the plain bore and must NOT switch to this one
//    (tried 6 Nov 2026: the revolved well leaves a vertical fin on the star
//    flank, exactly as predicted).
// 4. The caller also passes hole_entry_x as the exact axial position of the
//    wall plane itself, not of a slanted crossing halfway up the flank.
//
// Geometry contract (the union of, in the caller's frame):
//   1. a quarter-round well crater at the +x mouth, revolved about the hole
//      axis: profile arc of radius r_mouth centred at (R_throat + r_mouth,
//      hole_entry_x - r_mouth) in the (radial r, axial t) half-plane, sampled
//      from -90 deg to 0 deg inclusive so it runs from the bore wall
//      (R_throat, hole_entry_x - r_mouth) with slope 0 (G1 into the bore) to
//      the flat wall plane (R_throat + r_mouth, hole_entry_x) with vertical
//      slope (G1 into the wall), then closed outward through the wall plane
//      (hole_entry_x + extra) and down the axis to r = 0, so the subtraction
//      passes cleanly through the face; extra (default 2 mm) only overshoots,
//      it adds nothing inside the bead, exactly like the old bore overshoot,
//   2. the mirrored crater at the -x mouth: one call cuts both entrances
//      (same convention as bead_string_hole, whose -x mouth was the y-mirror
//      of its +x one),
//   3. the straight throat bore along X, radius R_throat, centred on the
//      caller's hole axis and longer than 2 * hole_entry_x (hole_entry_x +
//      extra each way) so it overshoots both walls as before.
module bead_string_hole_well(hole_entry_x, R_throat, r_mouth, extra = 2) {
    assert(r_mouth > 0, "fillet-well radius must be positive (dial r_mouth_max = (H / 2.25) - (r_fillet + R_throat) collapsed)");
    assert(hole_entry_x > r_mouth, "hole_entry_x must exceed r_mouth so the crater arc fits inside the wall");

    // Arc centre in the (r, t) profile half-plane: r radial from the hole
    // axis, t axial (polygon y; it lands on the +X axis after the rotate).
    ac_r = R_throat + r_mouth;    // radial component
    ac_t = hole_entry_x - r_mouth; // axial component

    // Crater profile polygon (CCW, non-self-intersecting). The arc is
    // sampled BY ANGLE with the sin/cos swapped parametrisation
    //     r = ac_r + r_mouth * sin(a), t = ac_t + r_mouth * cos(a),
    // walking a = -90 .. 0 inclusive so the points run monotonically from
    // (R_throat, ac_t) to (ac_r, hole_entry_x) with no wrap-around kink;
    // the closing legs then punch out through the wall plane (hole_entry_x +
    // extra) and drop down the axis (r = 0) and back across to the arc start,
    // so the loop closes cleanly with the two bracket legs.
    crater_profile = concat(
        [for (a = [-90 : 2 : 0])
            [ac_r + r_mouth * sin(a), ac_t + r_mouth * cos(a)]],
        [
            [R_throat + r_mouth, hole_entry_x + extra],
            [0, hole_entry_x + extra],
            [0, hole_entry_x - r_mouth]
        ]
    );

    union() {
        // straight throat bore along X through both walls (the old call's
        // hole_len folded into hole_entry_x + extra)
        rotate([0, 90, 0])
            cylinder(h = 2 * (hole_entry_x + extra), r = R_throat, center = true);
        // quarter-round well crater at the +x mouth, revolved about the hole axis
        rotate([0, 90, 0])
            rotate_extrude(angle = 360)
                polygon(crater_profile);
        // mirrored well crater at the -x mouth (axial mirror, t -> -t)
        rotate([0, 90, 0])
            mirror([0, 0, 1])
                rotate_extrude(angle = 360)
                    polygon(crater_profile);
    }
}

// ---- Outline crossing & span helpers (scale-invariant) ---------------------
//
// Exact +x crossing of a closed 2D polygon `pts` across the y = 0 bore axis,
// found by linear interpolation between consecutive straddling vertices.
function bead_outline_crossing_x(pts) =
    max([
        for (i = [0 : len(pts) - 1])
            let(p0 = pts[i], p1 = pts[(i + 1) % len(pts)])
            if (p0[0] > 0 && p1[0] > 0 && p0[1] * p1[1] <= 0
                && !(p0[1] == 0 && p1[1] == 0))
                p0[1] == 0 ? p0[0]
                           : p0[0] + (p1[0] - p0[0]) * (0 - p0[1]) / (p1[1] - p0[1])
    ]);

// Maximum +x extent of `pts` within |y| <= half_band_y, used to size hole_len
// so the straight bore clears oblique flanks that poke past the y = 0 crossing.
function bead_outline_span_x(pts, half_band_y) =
    max([for (p = pts) if (abs(p[1]) <= half_band_y) p[0]]);

// Interpolated +x wall coordinate of outline `pts` at height `y`.
function bead_wall_x_at(pts, y) =
    let(L = len(pts))
    max([for (i = [0 : L - 1])
        let(p0 = pts[i], p1 = pts[(i + 1) % L])
        if (p0[0] > 0 && p1[0] > 0 && p0[1] != p1[1] &&
            (p0[1] - y) * (p1[1] - y) <= 0)
            p0[0] + (p1[0] - p0[0]) * (y - p0[1]) / (p1[1] - p0[1])]);

// Outward 3D unit normal of the extruded +x wall at height `y` (finite
// difference of the 2D outline; smoother than a single polygon facet).
function bead_wall_n_at(pts, y, e = 0.5) =
    let(p0 = [bead_wall_x_at(pts, y - e), y - e],
        p1 = [bead_wall_x_at(pts, y + e), y + e],
        tx = p1[0] - p0[0],
        ty = p1[1] - p0[1],
        m = sqrt(tx * tx + ty * ty))
    [ty / m, -tx / m, 0];

// ---- Swept rolling-ball mouth fillet (oblique walls: heart, star) ----------
//
// On non-circular outlines (heart, star) the wall is oblique to the X bore
// axis, so a revolved crater would graze the flank and leave a fin. Instead,
// a ball of radius `r_mouth` is rolled along the 3D bore-wall intersection
// curve and the 2D corner sliver (edge point + tangent ball arc) is swept
// into a closed polyhedron cutter at both mouths (+x and mirrored -x).
function _vsub3(a, b) = [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
function _vadd3(a, b) = [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
function _vmul3(a, s) = [a[0] * s, a[1] * s, a[2] * s];
function _vdot3(a, b) = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

function _swept_ball_sec(E_i, nb_i, nw_i, c0, s0, e2_i, mf_r, mf_arc) =
    let(th = acos(max(-1, min(1, c0))),
        b_c = -mf_r * (1 + c0) / s0)
    concat(
        [E_i],
        [for (k = [0 : mf_arc])
            let(phi = 180 - (180 - th) * k / mf_arc)
                _vadd3(E_i,
                       _vadd3(_vmul3(nb_i, mf_r * (1 + cos(phi))),
                              _vmul3(e2_i, b_c + mf_r * sin(phi))))]
    );

module bead_swept_ball_mouth_one(pts, height, R_throat, r_mouth, mf_n = 240, mf_arc = 16) {
    mf_th = [for (i = [0 : mf_n - 1]) 360 * i / mf_n];
    mf_E = [for (a = mf_th)
        [bead_wall_x_at(pts, R_throat * cos(a)),
         R_throat * cos(a),
         height / 2 + R_throat * sin(a)]];
    mf_nb = [for (a = mf_th) [0, cos(a), sin(a)]];
    mf_nw = [for (a = mf_th) bead_wall_n_at(pts, R_throat * cos(a))];
    mf_c0 = [for (i = [0 : mf_n - 1]) _vdot3(mf_nb[i], mf_nw[i])];
    mf_s0 = [for (i = [0 : mf_n - 1]) sqrt(max(1e-9, 1 - mf_c0[i] * mf_c0[i]))];
    mf_e2 = [for (i = [0 : mf_n - 1])
        _vmul3(_vsub3(mf_nw[i], _vmul3(mf_nb[i], mf_c0[i])), 1 / mf_s0[i])];
    mf_w = mf_arc + 2;
    mf_pts = [for (i = [0 : mf_n - 1])
        each _swept_ball_sec(mf_E[i], mf_nb[i], mf_nw[i],
                             mf_c0[i], mf_s0[i], mf_e2[i], r_mouth, mf_arc)];
    mf_faces = [for (i = [0 : mf_n - 1])
        for (j = [0 : mf_w - 1])
            let(a = i * mf_w + j,
                b = i * mf_w + (j + 1) % mf_w,
                c = ((i + 1) % mf_n) * mf_w + (j + 1) % mf_w,
                d = ((i + 1) % mf_n) * mf_w + j)
            each [[a, b, c], [a, c, d]]];
    polyhedron(points = mf_pts, faces = mf_faces, convexity = 10);
}

module bead_string_hole_swept_ball(pts, height, R_throat, r_mouth, hole_len, mf_n = 240, mf_arc = 16) {
    translate([0, 0, height / 2])
        bead_string_hole_plain(R_throat = R_throat, hole_len = hole_len);
    bead_swept_ball_mouth_one(pts, height, R_throat, r_mouth, mf_n, mf_arc);
    mirror([1, 0, 0])
        bead_swept_ball_mouth_one(pts, height, R_throat, r_mouth, mf_n, mf_arc);
}

// ---- Non-circular face-filleted extrusion (erosion z-slabs) ----------------
//
// Carries bead.scad's quarter-round face fillet arc as uniform `offset(r=-u)`
// erosion slices over any 2D outline passed as `children()`. Each slab takes
// its base point's inset (inscribed-chord convention). `slice_overlap` adds an
// optional extra height per slab (e.g. 0.005 mm on broad-face templates).
module bead_extrude_filleted(height, fillet_radius, n_fillet = 32, slice_overlap = 0) {
    c = fillet_radius;
    side_len = height - 2 * c;
    fillet_u = [for (i = [0 : n_fillet]) c - c * cos(-90 + 90 * i / n_fillet)];
    fillet_z = [for (i = [0 : n_fillet]) c + c * sin(-90 + 90 * i / n_fillet)];
    union() {
        for (i = [0 : n_fillet - 1])
            translate([0, 0, fillet_z[i]])
                linear_extrude(height = fillet_z[i + 1] - fillet_z[i] + slice_overlap)
                    offset(r = -fillet_u[i])
                        children();
        if (side_len > 0.001)
            translate([0, 0, c])
                linear_extrude(height = side_len)
                    children();
        for (k = [0 : n_fillet - 1])
            translate([0, 0, height - fillet_z[k + 1]])
                linear_extrude(height = fillet_z[k + 1] - fillet_z[k] + slice_overlap)
                    offset(r = -fillet_u[k])
                        children();
    }
}
