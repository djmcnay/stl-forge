/*
    DEFENDER FRONT BEAD - built from the approved trace
    ===================================================

    The geometry is not drawn here.  It comes from
    `references/defender/front-bead-sketch.json` - the clean sketch derived from
    the principal's trace - baked into `bead_defender_front_data.scad` by
    `tools/bead_scad.py`.  Re-run that tool after any change to the sketch and
    commit the regenerated data file with it.

    Faces
      top        the face that shows the car.  Carries the etches and the
                 raised detail.
      bottom     the build plate (z = 0).  NOTHING protrudes: flat apart from
                 etched grooves, so the bead sits on the plate and prints
                 without supports.  Every raised part is repeated there as an
                 etch outline - the faces mirror each other in line, not relief.

    Levels (as agreed on the part map)
      silhouette   the profile, extruded with a quarter-round edge fillet on the
                   top face only
      etch         one depth: windscreen frame, front-panel seams, and the
                   bonnet's centre pressing (cut on the bonnet's own top, not on
                   the face)
      grille       a recess with a rounded rim and a woven mesh on its floor
      raised       bonnet, bumper, six lamp lenses - each its own height,
                   rounded over at the top and filleted where it meets the face
      badge        an island on the grille floor, raised until it is flush with
                   the front panel: the badge is mounted on the grille, so it
                   must not stand proud of the wing
      tyres        the two front wheels hang below the bumper, so their tread
                   bands are recessed and crowned across their width.  A tyre
                   seen from the front is an upright rounded rectangle, not a
                   circle; it is round in section, so each one is a column that
                   leaves the wall vertically and swells to just under the face
                   on its centre line

    This bead is a squashed 3D model of the front of the car, so the height of
    each level is how far that part of the car is in front of the panel: the
    bumper is frontmost, the bonnet stands above the wing tops, the grille is an
    opening and therefore goes in, and the badge sits at panel level on it.
*/

include <bead_defender_front_data.scad>
use <bead_common.scad>       // the family mouth: bead_string_hole_well()

// ---- family parameters ------------------------------------------------
width = 120;
height = width / 2;                // family rule (60 mm at width 120)
hole_diameter = 20;
bore_fillet_radius = width / 8;    // retained family name; plain bore
fillet_radius = 1;                 // deliberately tight: keep the boxy read
detail_relief = 1.0;
$fn = 128;

// ---- etching ----------------------------------------------------------
etch_depth = 0.6 * detail_relief;  // family value for the Defender pair
etch_w = 1.0;                      // groove width (mm), not scaled by width

// ---- raised heights, as fractions of the bead thickness ---------------
bonnet_height = height / 30;       // the nose above the front panel
bumper_height = height / 24;       // the frontmost part of the car
bezel_height = height / 60;        // the chrome ring round the headlamp
lens_height = height / 30;         // the headlamp's glass bowl
side_lamp_height = height / 45;    // sidelight / indicator lenses

// ---- grille -----------------------------------------------------------
grille_recess = height / 40;       // how deep the grille sits; the badge is
                                   // raised by exactly this, so it is flush
grille_rim = min(fillet_radius, grille_recess);   // rounded lip into the recess
grille_rim_clear = 0.25;           // wall offset: never subtract a wall from itself
grille_groove = GRILLE_GROOVE;     // groove width across the mesh
grille_mesh_lip = 0.3;             // the mesh stops this far off the badge cove
badge_lift = height / 100;         // the badge stands slightly proud of the
                                   // panel: flush would not read as a badge

// ---- edge treatment ---------------------------------------------------
pad_fillet = min(fillet_radius, min(bonnet_height, bumper_height) / 2);
pad_cove = 0.2;                    // fillet at a pad's foot: the family's
                                   // approved 0.2 mm rim (letter beads use the
                                   // same).  At 1 mm it spread every lamp,
                                   // seam and the spare into a flat saucer.
bezel_fillet = min(pad_cove, etch_w / 2);   // the bezel ring is under 1 mm wide
cove_bite = 0.05;                  // how far a cove ring reaches into its pad
tread_low = height / 20;           // how far the tyres sit below the face
tread_join = height / 30;          // how far the tyre column reaches up the face
                                   // to weld the wheels to the body

// ---- derived ----------------------------------------------------------
R_throat = hole_diameter / 2;
// Family mouth: same dial as bead.scad, so the six beads share one well.
r_mouth_max = (height / 2.25) - (fillet_radius + R_throat);
r_mouth = max(0.5, min(0.5 * hole_diameter, r_mouth_max));
extra = 5;
H = height;
c = fillet_radius;
S = width / DATA_WIDTH;            // face-plane scale from the sketch frame
n_fillet = 16;                     // slices used by every rounded rim
n_round = 2 * n_fillet;
n_wheel = 6 * n_fillet;            // fine enough that the steps never read as
                                   // terraces where the crown is steepest

assert(width > 0 && height > 0);
assert(hole_diameter > 0 && hole_diameter < width, "string hole must fit");
assert(fillet_radius > 0 && fillet_radius < H / 2,
       "edge fillet must be under half the thickness");
assert(etch_depth > 0 && etch_depth < c,
       "etch must be shallower than the edge fillet");
assert(0 < pad_fillet && pad_fillet < min(bonnet_height, bumper_height),
       "pad roundover must fit inside the shallowest raised level");
assert(0 < grille_recess && grille_recess < H / 4);
assert(0 < grille_rim && grille_rim <= grille_recess);
assert(0 < grille_groove && grille_groove < GRILLE_PITCH,
       "the mesh groove must be narrower than its pitch");
assert(0 < tread_low && tread_low < H / 2);
assert(len(TYRE_TREAD) == len(TREAD_CROWN),
       "every road wheel needs a crown centre line");
assert(len(SILHOUETTE) >= 3, "no silhouette in the data file");
assert(len(GRILLE_MESH) > 0, "no grille mesh in the data file");

// ---- face plane -------------------------------------------------------
function sc(pts) = [for (p = pts) [p[0] * S, p[1] * S]];

module sil_2d() polygon(points = sc(SILHOUETTE));

module tread_2d() {
    for (t = TYRE_TREAD) polygon(points = sc(t));
}

module tread_one_2d(k) polygon(points = sc(TYRE_TREAD[k]));

module pad_2d(pad) polygon(points = sc(pad));

// A rounded rectangle from the data file: x0, y0, x1, y1, corner radius.
module rrect_2d(box, r) {
    hull() {
        for (p = [[box[0] + r, box[1] + r], [box[2] - r, box[1] + r],
                  [box[2] - r, box[3] - r], [box[0] + r, box[3] - r]])
            translate([p[0] * S, p[1] * S]) circle(r = r * S);
    }
}

module grille_2d() rrect_2d(GRILLE, GRILLE[4]);

// A stroked polyline: a capsule per segment, which keeps the ends round.
module stroke(pts, w = etch_w) {
    for (i = [0 : len(pts) - 2]) {
        p0 = [pts[i][0] * S, pts[i][1] * S];
        p1 = [pts[i + 1][0] * S, pts[i + 1][1] * S];
        hull() {
            translate(p0) circle(r = w / 2);
            translate(p1) circle(r = w / 2);
        }
    }
}

// The same stroke for points that are already in millimetres.
module stroke_mm(pts, w = etch_w) {
    for (i = [0 : len(pts) - 2]) {
        p0 = [pts[i][0], pts[i][1]];
        p1 = [pts[i + 1][0], pts[i + 1][1]];
        hull() {
            translate(p0) circle(r = w / 2);
            translate(p1) circle(r = w / 2);
        }
    }
}

module stroke_loop(pts, w = etch_w) {
    stroke(concat(pts, [pts[0]]), w);
}

module stroke_loop_mm(pts, w = etch_w) {
    stroke_mm(concat(pts, [pts[0]]), w);
}

// t = [cx, cy, r] in sketch millimetres
module ring_2d(t, w = etch_w) {
    translate([t[0] * S, t[1] * S]) difference() {
        circle(r = t[2] * S + w / 2);
        circle(r = max(t[2] * S - w / 2, 0.1));
    }
}

module etch_face_2d() {
    union() {
        for (pts = ETCH_STROKES) stroke_loop(pts);
        for (t = ETCH_RINGS) ring_2d(t);
    }
}

// The badge: an ellipse on the grille's floor.
module badge_2d() {
    translate([BADGE[0] * S, BADGE[1] * S])
        scale([BADGE[2] * S, BADGE[3] * S]) circle(r = 1, $fn = 96);
}

// The mesh.  The grooves are generated (`tools/grille_mesh.py`) so the sheet and
// the model cannot disagree about the pattern, and they are already clipped to
// the grille's land.
module grille_ring_2d(w = etch_w) {
    difference() {
        offset(r = w / 2) grille_2d();
        offset(r = -w / 2) grille_2d();
    }
}

module grille_mesh_2d() {
    for (seg = GRILLE_MESH) stroke_mm(seg, grille_groove);
}

// The face etch as it would be seen from the other side.  Nothing raised hides
// a face etch on this view - the bonnet sits above the windscreen, the bumper
// below the seams - so the plate repeat needs no mask.  It carries no texture:
// the build plate gets outlines, not the mesh.
module plate_etch_2d() {
    union() {
        etch_face_2d();
        for (pts = ETCH_ON_RAISED) stroke_loop(pts);
    }
}

// The raised levels drawn flat: their outlines as grooves.  Used on the build
// plate, where nothing may stand up.  The grille is an opening, so it gets its
// rim as a groove and not its mesh - the plate carries line, not texture.  The
// headlamp is drawn as its two circles, which is what the trace says it is.
module outline_raised_2d() {
    union() {
        for (pad = RAISED_BONNET) stroke_loop(pad);
        for (pad = RAISED_BUMPER) stroke_loop(pad);
        grille_ring_2d();
        for (l = LAMPS) {
            if (l[3] > 0) {
                ring_2d([l[0], l[1], l[3]]);
                ring_2d([l[0], l[1], l[2]]);
            } else {
                ring_2d(l);
            }
        }
    }
}

// ---- body -------------------------------------------------------------
// Quarter-round edge fillet on the top face only; the bottom is the build
// plate and stays flat.  Stacked erosion slices, the family method.
function fillet_u(i) = c - c * cos(-90 + 90 * i / n_fillet);
function fillet_z(i) = c + c * sin(-90 + 90 * i / n_fillet);

module body_solid() {
    union() {
        linear_extrude(height = H - c) sil_2d();
        for (i = [0 : n_fillet - 1])
            translate([0, 0, H - fillet_z(i + 1)])
                linear_extrude(height = fillet_z(i + 1) - fillet_z(i) + 0.005)
                    offset(r = -fillet_u(i)) sil_2d();
        // The road wheels are part of the body's mass, not a pad stuck on it.
        // The profile's outline ends at the bumper, so a column of the tyre's
        // own footprint is unioned in here; the pocket below cuts it back to
        // the crowned tread and the tyre solid fills that.
        //
        // The column is drawn twice, the second copy `tread_join` up the face:
        // the trace leaves a pixel between each tyre's loop and the bumper's
        // underside, and two prisms that meet along a line stay two shells.
        // The raised copy is buried inside the body - the silhouette covers it -
        // so it only ever exists to make the join solid.
        linear_extrude(height = H - c) {
            tread_2d();
            translate([0, tread_join, 0]) tread_2d();
        }
    }
}

// ---- raised detail ----------------------------------------------------
// A pad runs from `base` straight up to pad_fillet below its top, rounds over
// there, and grows a concave cove where it meets the surface it stands on.  The
// cove is added material: rings spread wider the lower they sit.
function round_h(f, i) = f * i / n_round;
function round_inset(f, i) = f - sqrt(max(0.0001, f * f
                                          - round_h(f, i) * round_h(f, i)));
function cove_h(i) = pad_cove * i / n_round;
// Widest on the face and vanishing at the pad's top: the arc is a quarter
// round tangent to the face at its foot.  The old form had it the other way up,
// which built a saucer standing off the face round every lamp and pad.
function cove_out(i) = pad_cove - sqrt(max(0.0001, pad_cove * pad_cove
                                           - (pad_cove - cove_h(i))
                                             * (pad_cove - cove_h(i))));

module pad(h, f = pad_fillet, base = H) {
    top = base + h;
    // the prism starts at the plate and runs up through the body, so no pad
    // ever meets the face in a coincident face - CGAL leaves slivers there
    linear_extrude(height = top - f) children();
    for (i = [0 : n_round - 1])
        translate([0, 0, top - f + round_h(f, i)])
            linear_extrude(height = round_h(f, i + 1) - round_h(f, i) + 0.005)
                offset(r = -round_inset(f, i + 1)) children();
    // from i = 1: the first slice's ring would be a micron wide, and CGAL
    // leaves those as slivers on the face
    for (i = [1 : n_round - 1])
        translate([0, 0, base + cove_h(i)])
            linear_extrude(height = cove_h(i + 1) - cove_h(i) + 0.005)
                difference() {
                    offset(r = cove_out(i) + 0.001) children();
                    // swallowed 0.05 mm into the pad: the ring's inner wall
                    // must not be coincident with the pad's own wall, or CGAL
                    // leaves a hairline sliver there
                    offset(r = -cove_bite) children();
                }
}

module bonnet() {
    pad(bonnet_height) for (p = RAISED_BONNET) pad_2d(p);
}

module bumper() {
    pad(bumper_height) for (p = RAISED_BUMPER) pad_2d(p);
}

// The badge is an island on the grille floor: it starts at the floor and stops
// at the panel plane, so the cove at its foot runs on the floor, not on air.
module badge() {
    pad(grille_recess + badge_lift, min(pad_fillet, grille_recess / 2),
        H - grille_recess) badge_2d();
}

// A lamp is a half-ellipsoid: in-plane radius as sketched, height as
// specified, with the same cove at its foot.  The headlamp's second traced
// circle is its chrome bezel's outer edge, so the ring between the two circles
// is a shallow pad of its own and the lens is the dome inside it - a lens in a
// bezel rather than a plain boss.  A sidelight or indicator has one circle only.
module lamps() {
    for (l = LAMPS) {
        lens = l[2] * S;
        bezel = l[3] * S;
        h = (bezel > 0) ? lens_height : side_lamp_height;
        if (bezel > 0)
            pad(bezel_height, bezel_fillet) difference() {
                circle(r = bezel);
                // 0.2 mm inside the lens, so the ring's inner wall is not
                // coincident with the dome's foot
                circle(r = max(lens - 0.2, 0.1));
            }
        translate([l[0] * S, l[1] * S, H - 0.1])
            scale([1, 1, h / lens]) sphere(r = lens);
        for (i = [0 : n_round - 1])
            translate([l[0] * S, l[1] * S, H + cove_h(i)])
                linear_extrude(height = cove_h(i + 1) - cove_h(i) + 0.005)
                    difference() {
                        circle(r = lens + cove_out(i));
                        circle(r = lens);
                    }
    }
}

module raised_detail() {
    bonnet();
    bumper();
    badge();
    lamps();
}

// ---- road wheels ------------------------------------------------------
// The bumper's underside is the bottom of the body.  The two front tyres hang
// below it, so each is a form of its own: the body is cut back over the tyre
// footprint and the tyre is what fills it.
//
// Straight on a tyre is a rounded upright rectangle - a sidewall seen from the
// front, not a circle.  Its surface leaves the leg's side wall *vertically* and
// rounds over into the arch, which is the contour the principal drew, and it
// keeps rounding all the way to its own centre: a quarter-ellipse in the
// distance from the tyre's edge, never a flat pad and never a step.
//
// Everything here is a stack of the footprint's own inward offsets, so there is
// no horizontal face anywhere except the shoulder's shallow terraces, and in
// particular none sitting against the leg's wall.
wheel_top = H - tread_low;         // where the surface leaves the side wall
wheel_rise = tread_low - 0.2;      // how far it swells back out, under the face

// Removes the body over the tyre footprint, so the tyre is what is left.  The
// cut flares out as it reaches the face, rounding the edge between the body's
// face and the tyre's recess: nothing on this bead is allowed a hard line.
module tread_cutout() {
    h0 = wheel_top - 0.05;
    translate([0, 0, h0])
        linear_extrude(height = H - fillet_radius - h0)
            offset(r = 0.25) tread_2d();
    for (i = [0 : n_fillet - 1])
        translate([0, 0, H - fillet_radius + tread_h(i)])
            linear_extrude(height = tread_h(i + 1) - tread_h(i) + 0.005)
                offset(r = rim_inset(i)) tread_2d();
}

// Quarter round from the vertical pocket wall (0.25 mm proud of the footprint,
// so the wall is never subtracted from itself) out to the face.
function tread_h(i) = fillet_radius * i / n_fillet;
function rim_inset(i) = 0.25 + fillet_radius
                        - sqrt(max(0.0001, fillet_radius * fillet_radius
                                     - tread_h(i) * tread_h(i)));

// The surface, sampled by angle so the slices near the wall - where the curve
// is steepest - stay thin.  d is the inward offset, z the height reached there.
module tread_solid() {
    for (k = [0 : len(TYRE_TREAD) - 1]) {
        dmax = TREAD_CROWN[k][1] * S;
        for (i = [0 : n_wheel - 1]) {
            th = 90 * i / n_wheel;
            d = dmax * (1 - cos(th));
            z = wheel_top + wheel_rise * sin(th);
            linear_extrude(height = z) offset(r = -d) tread_one_2d(k);
        }
    }
}

// ---- grille -----------------------------------------------------------
// The recess: a vertical wall up to the rim's start, then a quarter round that
// opens out to the face.  Sampling by angle keeps the slices thin where the
// lip turns over.
function grille_rim_h(i) = grille_rim * i / n_fillet;
function grille_rim_out(i) = grille_rim_clear + grille_rim
                            - sqrt(max(0.0001, grille_rim * grille_rim
                                      - grille_rim_h(i) * grille_rim_h(i)));

module grille_cutout() {
    floor = H - grille_recess;
    wall_top = H - grille_rim;
    translate([0, 0, floor])
        linear_extrude(height = wall_top - floor + 0.01)
            offset(r = grille_rim_clear) grille_2d();
    for (i = [0 : n_fillet - 1])
        translate([0, 0, wall_top + grille_rim_h(i)])
            linear_extrude(height = grille_rim_h(i + 1) - grille_rim_h(i)
                                  + 0.005)
                offset(r = grille_rim_out(i + 1)) grille_2d();
}

// The mesh is cut into the floor, so the grooves are the shadow between the
// bars; the bars themselves are what the floor leaves standing.
module grille_mesh_cut() {
    floor = H - grille_recess;
    translate([0, 0, floor - etch_depth])
        linear_extrude(height = etch_depth + 0.1)
            difference() {
                grille_mesh_2d();
                offset(r = pad_cove + grille_mesh_lip) badge_2d();
            }
}

// ---- cuts -------------------------------------------------------------
module etch_cuts() {
    // top face: down from the face
    translate([0, 0, H - etch_depth])
        linear_extrude(height = etch_depth + 0.1) etch_face_2d();
    // the bonnet's centre pressing is cut on the bonnet's own top, not on the
    // face, or it would be buried under the raised pad
    translate([0, 0, H + bonnet_height - etch_depth])
        linear_extrude(height = etch_depth + 0.1) {
            for (pts = ETCH_ON_RAISED) stroke_loop(pts);
        }
    // build plate: up from the bottom.  Mirrored in x: turn the bead over and
    // you are looking at the car from the other side, so a mark on one hand of
    // the face must be on the other hand of the plate.
    translate([0, 0, -0.1])
        linear_extrude(height = etch_depth + 0.1)
            mirror([1, 0, 0]) plate_etch_2d();
}

// The raised levels are repeated on the build plate as grooves, so the two
// faces carry the same map: turn the bead over and the bonnet, the bumper, the
// grille and every lamp are outlined in the same places.
module plate_raised_outlines() {
    translate([0, 0, -0.1])
        linear_extrude(height = etch_depth + 0.1)
            mirror([1, 0, 0]) outline_raised_2d();
}

module bead() {
    difference() {
        union() {
            difference() {
                body_solid();
                tread_cutout();
                grille_cutout();
            }
            tread_solid();
            raised_detail();
        }
        grille_mesh_cut();
        etch_cuts();
        plate_raised_outlines();
        // String hole: through the width at mid-thickness, with the family's
        // quarter-round fillet well at both mouths - the gravitational well the
        // rope sits in - rather than a plain bore with sharp rims.
        translate([0, 0, H / 2])
            bead_string_hole_well(hole_entry_x = width / 2, R_throat = R_throat,
                                  r_mouth = r_mouth, extra = extra);
    }
}

bead();
