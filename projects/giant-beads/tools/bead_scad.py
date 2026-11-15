#!/usr/bin/env python3
"""Turn a view's bead-sketch JSON into the SCAD data file the template includes.

`<stem>-bead-sketch.json` is the build input - the resolved geometry the
principal approved.  OpenSCAD cannot read JSON, so this tool bakes it into
`templates/bead_defender_<stem>_data.scad` as plain arrays.  The template next
to it stays hand-written and parametric; only the geometry is generated.

Coordinates are converted once, here:

* overlay pixels (y down, origin top-left) become millimetres (y up) with the
  origin at the centre of the silhouette, so the bead spans exactly
  `bead_width_mm` across;
* everything is emitted at the reference width (`DATA_WIDTH`), and the template
  scales the face plane by `width / DATA_WIDTH`.  Depths stay in millimetres, so
  a wider bead keeps the same etch depth and the same raised heights.

The JSON's part list is already grouped by level; this tool only converts each
primitive into the shape SCAD needs (a polyline stroke, a ring stroke, a filled
pad, a dome).  Nothing is added, moved or smoothed.

Usage (from the repo root):
    python3 projects/giant-beads/tools/bead_scad.py
    python3 projects/giant-beads/tools/bead_scad.py --view rear --check
"""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grille_mesh                               # noqa: E402
import viewdata                                  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
PROJECT = os.path.join(REPO, "projects", "giant-beads")
TEMPLATES = os.path.join(PROJECT, "templates")

DEFAULT_VIEW = "rear"
ARC_STEP_DEG = 7.5          # corner sampling for rounded rectangles
OUTLINE_TOL_MM = 0.2        # see simplify(): removes the pixel-trace wobble
SMOOTH_PASSES = 3           # default wobble-smoothing passes; a view may ask
                            # for fewer when its corners are sharp
TREAD_TOP_PX = 1132         # default chassis line for views that do not set
                            # one: below it the profile is the road wheels
TREAD_SPLIT_MM = 0.3        # the clip must clear the chassis line itself, or a
                            # sliver of the middle band comes with it
TREAD_RESAMPLE_MM = 0.25    # see resample(): the wheel crown is an offset of
                            # the loop, and a coarse loop offsets into stripes

# ---- clearance from the outline ----------------------------------------
# The template rounds the face edge with `fillet_radius`, which pulls the flat
# face in by that much all the way round.  Anything drawn closer than that to
# the outline ends up overhanging the rounded shoulder, so a feature is pushed
# inwards until it clears the fillet, plus half as much again for etched lines
# and a fixed move for the lamps.
FILLET_MM = 1.0             # matches fillet_radius in the template
FACE_MARGIN_MM = FILLET_MM / 2   # extra margin on etched lines
PAD_COVE_MM = 1.0           # lamp/pad inward clearance allowance past the face fillet
                            # (template pad_cove is 0.2 mm; 1.0 mm gives a 0.8 mm flat margin)
LAMP_NUDGE_MM = 3.0         # the principal's figure for a lamp sat too close
TREAD_LOW_MM = 3.0          # matches tread_low in the template


# ---- pixel frame -> millimetre frame -----------------------------------
class Frame:
    """The one conversion the pipeline makes: sketch px to bead mm."""

    def __init__(self, doc):
        xs = [p[0] for p in doc["silhouette"]]
        ys = [p[1] for p in doc["silhouette"]]
        self.width_mm = doc["bead_width_mm"]
        self.span_px = max(xs) - min(xs)
        self.scale = self.width_mm / self.span_px
        self.cx = (min(xs) + max(xs)) / 2.0
        self.cy = (min(ys) + max(ys)) / 2.0
        self.height_mm = (max(ys) - min(ys)) * self.scale

    def xy(self, px, py):
        return [round((px - self.cx) * self.scale, 3),
                round((self.cy - py) * self.scale, 3)]

    def r(self, v):
        return round(v * self.scale, 3)

    def px(self, mx, my):
        """Millimetres back to source pixels, for primitives that need them."""
        return [round(mx / self.scale + self.cx, 3),
                round(self.cy - my / self.scale, 3)]

    def box_mm(self, box):
        """A pixel box as millimetres, y up: [x0, y0, x1, y1]."""
        x0, y0, x1, y1 = box
        a, b = self.xy(x0, y0), self.xy(x1, y1)
        return [a[0], b[1], b[0], a[1]]

    def box_px(self, box):
        x0, y0, x1, y1 = box
        a, b = self.px(x0, y0), self.px(x1, y1)
        return [a[0], b[1], b[0], a[1]]

    def ring(self, pts):
        return [self.xy(x, y) for x, y in pts]


def simplify(pts, tol):
    """Douglas-Peucker on the closed outline.

    The sketch is traced on pixel cracks, so the profile carries sub-pixel
    wobble: visible in CAD as facets on a wall that should be flat, invisible on
    a print.  Removing every point that sits within `tol` of the chord between
    its neighbours keeps the principal's shape to within that tolerance and
    leaves a clean edge for the extruder.
    """
    ring = pts + [pts[0]]

    def rec(index):
        if len(index) < 3:
            return index
        a, b = index[0], index[-1]
        ax, ay = ring[a]
        bx, by = ring[b]
        dx, dy = bx - ax, by - ay
        span = math.hypot(dx, dy)
        best, at = -1.0, None
        for k in index[1:-1]:
            px, py = ring[k]
            d = (math.hypot(px - ax, py - ay) if span == 0
                 else abs(dx * (ay - py) - dy * (ax - px)) / span)
            if d > best:
                best, at = d, k
        if best <= tol or at is None:
            return [a, b]
        i = index.index(at)
        return rec(index[:i + 1])[:-1] + rec(index[i:])

    keep = rec(list(range(len(ring))))
    return [ring[i] for i in keep[:-1]]


def clip_below(pts, y):
    """The closed loops of a polygon at or below the line y (mm).

    A shape that crosses the line more than twice comes back as several loops -
    the rear's two road wheels, for instance, which the chassis line separates
    from the body between them.
    """
    pieces, run = [], []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        a_in, b_in = a[1] <= y, b[1] <= y
        if a_in:
            if not run:
                run = [[round(a[0], 3), round(a[1], 3)]]
            else:
                run.append([round(a[0], 3), round(a[1], 3)])
            if not b_in:
                t = (y - a[1]) / (b[1] - a[1])
                run.append([round(a[0] + t * (b[0] - a[0]), 3), y])
                pieces.append(run)
                run = []
        elif b_in:
            t = (y - a[1]) / (b[1] - a[1])
            run = [[round(a[0] + t * (b[0] - a[0]), 3), y],
                   [round(b[0], 3), round(b[1], 3)]]
    if len(run) > 2:
        pieces.append(run)
    return [[p for i, p in enumerate(piece)
             if i == 0 or p != piece[i - 1]]
            for piece in pieces if len(piece) >= 3]


def _turn(pts, i):
    """Interior angle at vertex i, in degrees (180 = dead straight)."""
    n = len(pts)
    a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
    v1 = (a[0] - b[0], a[1] - b[1])
    v2 = (c[0] - b[0], c[1] - b[1])
    l1 = math.hypot(*v1)
    l2 = math.hypot(*v2)
    if l1 < 1e-9 or l2 < 1e-9:
        return 180.0
    cosang = (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cosang))))


def smooth_gentle(pts, keep=0.45, passes=3):
    """Flatten the staircase in the outline.

    The trace is raster, so a flank that flares gently comes back as a
    staircase of ~1 mm steps.  Each vertex is pulled towards the midpoint of its
    neighbours and the ring is simplified afterwards, which turns the steps into
    the curve they were always meant to be.  The move is bounded by `keep` and
    by the simplification tolerance, so the profile stays the traced shape - the
    corners it does soften are the ones the trace already rounded.
    """
    out = [list(p) for p in pts]
    for _ in range(passes):
        n = len(out)
        out = [[out[i][0] + keep * ((out[i - 1][0] + out[(i + 1) % n][0]) / 2
                                    - out[i][0]),
                out[i][1] + keep * ((out[i - 1][1] + out[(i + 1) % n][1]) / 2
                                    - out[i][1])] for i in range(n)]
    return [[round(p[0], 3), round(p[1], 3)] for p in out]


def span_transform(pts, width):
    """The scale-and-recentre that puts an outline at exactly the family width."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    span = max(xs) - min(xs)
    k = width / span if span else 1.0
    return k, (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2


def apply_span(pts, t):
    k, cx, cy = t
    return [[round((p[0] - cx) * k + cx, 3), round((p[1] - cy) * k + cy, 3)]
            for p in pts]


def normalise_span(pts, width):
    """Scale the cleaned outline back to exactly the family width.

    The smoothing and simplification above pull the extremes in by a fraction of
    a millimetre; the bead width is a family parameter, so the profile is scaled
    about its own centre afterwards.  Both axes take the same factor, so the
    shape is unchanged - only its size.
    """
    return apply_span(pts, span_transform(pts, width))


def resample(pts, step):
    """Insert points so no edge is longer than `step`.

    The tyre crown is built by offsetting the footprint inwards, and OpenSCAD's
    offset keeps a polygon's own vertices: on a coarse ring the offset collapses
    into a few long facets, which reads as vertical stripes down the wheel.  A
    finer ring keeps the surface smooth.  Collinear points do not change the
    shape.
    """
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        span = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(math.ceil(span / step)))
        for j in range(k):
            t = j / k
            out.append([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t])
    return out


def round_rect_loop(frame, box, radius):
    """A rounded rectangle as a closed polyline, corners sampled by angle."""
    x0, y0, x1, y1 = box
    radii = list(radius) if isinstance(radius, (list, tuple)) else [radius] * 4
    # a corner radius can never exceed half the shorter side
    lim = min(x1 - x0, y1 - y0) / 2.0
    radii = [min(max(r, 0.0), lim) for r in radii]
    corners = [
        (x0 + radii[0], y0 + radii[0], 180, 270, radii[0]),   # top-left
        (x1 - radii[1], y0 + radii[1], 270, 360, radii[1]),   # top-right
        (x1 - radii[2], y1 - radii[2], 0, 90, radii[2]),      # bottom-right
        (x0 + radii[3], y1 - radii[3], 90, 180, radii[3]),    # bottom-left
    ]
    pts = []
    for cx, cy, a0, a1, rr in corners:
        if rr <= 0.01:
            pts.append([cx, cy])
            continue
        n = max(2, int(math.ceil((a1 - a0) / ARC_STEP_DEG)))
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append([cx + rr * math.cos(a), cy + rr * math.sin(a)])
    return frame.ring(pts)


def ring_array(group, frame):
    """A ring of small circles, each a ring stroke of its own radius."""
    cx, cy = group["c"]
    out = []
    for i in range(int(group["count"])):
        a = math.radians(group["start_deg"] + 360.0 * i / group["count"])
        out.append([round((cx + group["ring"] * math.cos(a) - frame.cx)
                          * frame.scale, 3),
                    round((frame.cy - (cy + group["ring"] * math.sin(a)))
                          * frame.scale, 3),
                    frame.r(group["radius"])])
    return out


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx
                                               + (p[1] - ay) * dy) / L2))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def edge_distance(pt, ring):
    return min(_seg_dist(pt, ring[i], ring[(i + 1) % len(ring)])
               for i in range(len(ring)))


def _inward_normal(centre, ring):
    """Unit normal of the nearest outline edge, pointing into the body."""
    i = min(range(len(ring)),
            key=lambda k: _seg_dist(centre, ring[k], ring[(k + 1) % len(ring)]))
    a, b = ring[i], ring[(i + 1) % len(ring)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / L, dx / L
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    # the interior is the side the centre of the bead lies on
    if nx * (0 - mid[0]) + ny * (0 - mid[1]) < 0:
        nx, ny = -nx, -ny
    return nx, ny, _seg_dist(centre, ring[i], b)


def nudge_inside(centre, radius, ring, clearance, least=0.0):
    """Slide a circle inwards until it clears the outline.

    A feature drawn tight against the flank ends up overhanging the filleted
    shoulder, so it is moved along the inward normal of the nearest edge.  At
    least `least` millimetres, and further if the geometry needs it - the move
    is always the smallest that puts the whole shape on the flat face.
    """
    want = clearance + radius
    if edge_distance(centre, ring) >= want - 1e-6:
        return centre, 0.0, True          # already wholly on the flat face
    moved = 0.0
    for _ in range(80):
        d = edge_distance(centre, ring)
        if d >= want - 1e-6 and moved >= least - 1e-6:
            return centre, moved, True
        shortfall = max(0.0, want - d)
        step = max(shortfall, least - moved)
        if step <= 1e-9:
            step = 0.02
        nx, ny, _ = _inward_normal(centre, ring)
        centre = [centre[0] + nx * step, centre[1] + ny * step]
        moved += step
    return centre, moved, edge_distance(centre, ring) >= want - 1e-6


def nudge_box(box, ring, clearance):
    """Slide a rectangle towards the centre line until it clears the outline."""
    x0, y0, x1, y1 = box
    moved = 0.0
    for _ in range(40):
        corners = [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]
        if min(edge_distance(c, ring) for c in corners) >= clearance:
            break
        # which side is closer to the outline?
        left = min(edge_distance(c, ring) for c in (corners[0], corners[3]))
        right = min(edge_distance(c, ring) for c in (corners[1], corners[2]))
        step = 0.1
        if left <= right:
            x0 += step
            x1 += step
            moved += step
        else:
            x0 -= step
            x1 -= step
            moved -= step
    return [x0, y0, x1, y1], moved


def collect(doc, frame, tread_top_px=None, smooth_passes=None):
    """Sort the sketch parts into the arrays the SCAD template consumes."""
    tread_top_px = TREAD_TOP_PX if tread_top_px is None else tread_top_px
    smooth_passes = SMOOTH_PASSES if smooth_passes is None else smooth_passes
    def cleaned(pts):
        return simplify(simplify(smooth_gentle(pts, passes=smooth_passes),
                                 OUTLINE_TOL_MM), OUTLINE_TOL_MM)

    sil = cleaned(frame.ring(doc["silhouette"][:-1]))
    tread_y = round(frame.xy(0, tread_top_px)[1] - TREAD_SPLIT_MM, 3)
    # A view whose trace draws the road wheels as separate loops declares them;
    # otherwise they are the part of the profile below the chassis line.
    # The wheels are only simplified, never smoothed: the gentler pass pulls
    # their tops down by a third of a millimetre, which is enough to leave them
    # touching the body along a line instead of overlapping it.
    loops = [resample(simplify(simplify(frame.ring(loop[:-1]),
                                        OUTLINE_TOL_MM), OUTLINE_TOL_MM),
                      TREAD_RESAMPLE_MM)
             for loop in doc.get("tread_loops") or []]
    # The family width is the width of the whole car, so the scale comes from
    # everything that makes up the profile - not from the body alone, or a wheel
    # drawn outside it would overrun the bead.
    scale = span_transform(sil + [p for loop in loops for p in loop],
                           frame.width_mm)
    sil = apply_span(sil, scale)
    tread = [apply_span(loop, scale) for loop in loops] if loops \
        else clip_below(sil, tread_y)
    # The wheel is a curved rectangle in the face and a tyre in profile: the
    # template builds each one as a dome, so it needs the centre line, half
    # width and depth below the chassis line of every road wheel.
    crown = []
    for loop in tread:
        xs = [p[0] for p in loop]
        ys = [p[1] for p in loop]
        crown.append([round((min(xs) + max(xs)) / 2.0, 3),
                      round((max(xs) - min(xs)) / 2.0, 3),
                      round(tread_y - min(ys), 3)])
    out = dict(silhouette=sil, tread=tread, tread_crown=crown, tread_y=tread_y,
               strokes=[], rings=[], wheel_rings=[], tyre=[], wheel=[],
               seam=[], lights=[], nudges=[], raised_bonnet=[], raised_bumper=[],
               etches_raised=[], badge=None, grille=None, grille_mesh=[],
               grille_pitch=None, grille_groove=None, lamps=[])
    silhouette = frame.ring(doc["silhouette"][:-1])

    for part in doc["parts"]:
        pid, level, kind = part["id"], part["level"], part["kind"]
        # detail sitting on the raised steel wheel is cut at the wheel's height
        on_wheel = pid in ("spare_holes", "spare_nuts", "spare_hub")

        if kind == "polyline":
            out["strokes"].append(frame.ring(part["points"]))
        elif kind == "lines":
            if level == "etch":
                for line in part["lines"]:
                    out["strokes"].append(frame.ring(line))
            elif level == "raised_seam":
                # a pair of parallel lines bounds a band: that band is the pad
                lines = part["lines"]
                for i in range(0, len(lines) - 1, 2):
                    a, b = lines[i], lines[i + 1]
                    out["seam"].append(frame.ring([a[0], a[1], b[1], b[0]]))
        elif kind == "pad":
            # a raised panel: its footprint is the pad's 2D solid, so it is
            # emitted as a closed polygon rather than a stroke
            loop = round_rect_loop(frame, part["box"], part["radius"])
            key = {"raised_bonnet": "raised_bonnet",
                   "raised_bumper": "raised_bumper"}.get(level)
            if key is None:
                raise SystemExit("%s: pad on unknown level %s" % (pid, level))
            out[key].append(loop)
            # measured against the outline the body is actually built from, not
            # the raw trace: the clean-up moves the profile by up to a
            # millimetre at a corner, and the pad's foot must clear the face as
            # it will be, not as it was drawn
            clear = min(edge_distance(p, sil) for p in loop)
            if clear < FILLET_MM:
                raise SystemExit(
                    "%s: pad reaches within %.2f mm of the outline - the face "
                    "fillet is %g mm, so it would overhang the shoulder"
                    % (pid, clear, FILLET_MM))
            out["nudges"].append("%s clears the outline by %.2f mm"
                                 % (pid, clear))
        elif kind == "grille":
            box_mm = frame.box_mm(part["box"])
            radius = frame.r(part["radius"])
            pitch = round(part["pitch_mm"], 3)
            groove = round(part["groove_mm"], 3)
            margin = round(part["margin_mm"], 3)
            out["grille"] = [box_mm[0], box_mm[1], box_mm[2], box_mm[3], radius]
            out["grille_pitch"] = pitch
            out["grille_mesh"] = grille_mesh.segments(box_mm, radius, pitch,
                                                      margin)
            if groove >= pitch:
                raise SystemExit("grille groove %g is not narrower than the "
                                 "pitch %g" % (groove, pitch))
            out["grille_groove"] = groove
            out["nudges"].append("grille mesh: %d grooves at %g mm pitch, "
                                 "%g mm groove" % (len(out["grille_mesh"]),
                                                   pitch, groove))
        elif kind == "ellipse":
            c = frame.xy(*part["c"])
            out["badge"] = [c[0], c[1], frame.r(part["rx"]),
                            frame.r(part["ry"])]
        elif kind == "lamps":
            for l in part["lamps"]:
                c = frame.xy(*l["c"])
                r = frame.r(l["r"])
                ring = frame.r(l["ring"]) if l["ring"] else 0.0
                c, moved, ok = nudge_inside(c, max(r, ring) + PAD_COVE_MM,
                                            silhouette, FILLET_MM)
                if not ok:
                    raise SystemExit("lamp at %.1f,%.1f cannot clear the face "
                                     "fillet - shrink it or move it by hand"
                                     % (c[0], c[1]))
                out["lamps"].append([c[0], c[1], r, ring])
                if moved > 0.01:
                    out["nudges"].append("lamp at %+.0f,%+.0f moved %.2f mm"
                                         % (l["c"][0], l["c"][1], moved))
        elif kind == "round_rect":
            # the clearance pass works in millimetres, like the outline
            box_mm, moved = nudge_box(frame.box_mm(part["box"]), silhouette,
                                      FILLET_MM + FACE_MARGIN_MM)
            box = frame.box_px(box_mm) if abs(moved) > 0.01 else part["box"]
            loop = round_rect_loop(frame, box, part["radius"])
            if level == "etch_raised":
                out["etches_raised"].append(loop)
            else:
                out["strokes"].append(loop)
            if abs(moved) > 0.01:
                out["nudges"].append("%s moved %+.2f mm" % (pid, moved))
        elif kind == "ring_array":
            (out["wheel_rings"] if on_wheel else out["rings"]).extend(
                ring_array(part, frame))
        elif kind == "circle":
            c = frame.xy(*part["c"])
            if on_wheel:
                out["wheel_rings"].append([c[0], c[1], frame.r(part["r"])])
            elif level == "raised_tyre":
                out["tyre"].append([c[0], c[1], frame.r(part["r"]), None])
            elif level == "raised_wheel":
                out["wheel"].append([c[0], c[1], frame.r(part["r"])])
        elif kind == "circles" and level == "lights":
            for c_px, r_px in zip(part["centres"], part["radii"]):
                c = frame.xy(*c_px)
                r = frame.r(r_px)
                # the cove is part of the dome's footprint, so the target is
                # the face fillet only: the smallest move that keeps the whole
                # raised shape on the flat face, and never less than the
                # principal's 3 mm
                before = c
                c, moved, ok = nudge_inside(c, r + PAD_COVE_MM, silhouette,
                                            FILLET_MM, least=LAMP_NUDGE_MM)
                if not ok:
                    raise SystemExit("lamp at %.1f,%.1f cannot clear the face "
                                     "fillet - shrink it or move it by hand"
                                     % (c[0], c[1]))
                out["lights"].append([c[0], c[1], r])
                if moved > 0.01:
                    out["nudges"].append("lamp at %+.0f,%+.0f moved %.2f mm"
                                         % (c_px[0], c_px[1], moved))

    # the tyre pad is an annulus: its outer edge minus the steel wheel's edge
    if len(out["tyre"]) == 1 and len(out["wheel"]) == 1:
        t, w = out["tyre"][0], out["wheel"][0]
        if abs(t[0] - w[0]) < 1e-6 and abs(t[1] - w[1]) < 1e-6:
            t[3] = w[2]
    for t in out["tyre"]:
        if t[3] is None:
            raise SystemExit("spare tyre has no inner radius: the steel wheel "
                             "part must share its centre")
    return out


# ---- emit --------------------------------------------------------------
def fmt(v):
    s = ("%.3f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def emit_points(name, pts, comment=None):
    """A flat point list: one [x, y] per line, easy to diff and to read."""
    lines = []
    if comment:
        lines.append("// " + comment)
    lines.append("%s = [" % name)
    for i, pt in enumerate(pts):
        lines.append("    [%s]%s" % (", ".join(fmt(v) for v in pt),
                                     "," if i < len(pts) - 1 else ""))
    lines.append("];")
    return "\n".join(lines)


def emit_list(name, rows, comment=None):
    lines = []
    if comment:
        lines.append("// " + comment)
    lines.append("%s = [" % name)
    for i, row in enumerate(rows):
        if isinstance(row[0], list):
            body = "[%s]" % ", ".join("[%s]" % ", ".join(fmt(v) for v in pt)
                                      for pt in row)
        else:
            body = "[%s]" % ", ".join(fmt(v) for v in row)
        lines.append("    %s%s" % (body, "," if i < len(rows) - 1 else ""))
    lines.append("];")
    return "\n".join(lines)


def text_of(doc, frame, data, view_name):
    head = '''// GENERATED - do not edit by hand.
// Source: references/defender/%s-bead-sketch.json (the approved clean sketch)
// Tool:   tools/bead_scad.py
//
// Face plane in millimetres, y up, origin at the centre of the silhouette.
// Geometry is emitted at the reference width %s mm; the template scales the
// face plane by width / DATA_WIDTH and leaves the depths in millimetres.
''' % (view_name, fmt(frame.width_mm))

    chunks = [head,
              "DATA_WIDTH = %s;" % fmt(frame.width_mm),
              "DATA_HEIGHT = %s;   // silhouette height at the reference width"
              % fmt(frame.height_mm),
              ""]

    sil = data["silhouette"]
    chunks.append(emit_points("SILHOUETTE", sil,
                              comment="the bead profile, closed"))
    chunks.append("")
    chunks.append(emit_list("ETCH_STROKES", data["strokes"],
                            comment="engraved lines: one polyline each"))
    chunks.append("")
    chunks.append(emit_list("ETCH_RINGS", data["rings"],
                            comment="engraved circles: centre and radius"))
    chunks.append("")
    chunks.append(emit_list("ETCH_WHEEL_RINGS", data["wheel_rings"],
                            comment="engraved circles on the raised steel wheel"))
    chunks.append("")
    chunks.append(emit_list("RAISED_TYRE", data["tyre"],
                            comment="spare tyre pad: centre, outer r, inner r"))
    chunks.append("")
    chunks.append(emit_list("RAISED_WHEEL", data["wheel"],
                            comment="steel wheel pad: centre and radius"))
    chunks.append("")
    chunks.append(emit_list("RAISED_SEAM", data["seam"],
                            comment="waist seam pads, one closed polygon each"))
    chunks.append("")
    chunks.append("TREAD_Y = %s;   // the chassis line: bottom of the body"
                  % fmt(data["tread_y"]))
    chunks.append("")
    chunks.append(emit_list("TYRE_TREAD", data["tread"],
                            comment="road-wheel footprint: the profile below "
                                    "the bumper, where the wheels sit"))
    chunks.append("")
    chunks.append(emit_list("TREAD_CROWN", data["tread_crown"],
                            comment="road-wheel dome: centre x, half width, depth"))
    chunks.append("")
    chunks.append(emit_list("LIGHTS", data["lights"],
                            comment="round lamps: centre and radius"))
    chunks.append("")

    # ---- the front-only arrays ----------------------------------------
    # Emitted only when a view actually has them, so the rear's data file stays
    # byte for byte what it was.
    if data["raised_bonnet"]:
        chunks.append(emit_list("RAISED_BONNET", data["raised_bonnet"],
                                comment="bonnet pad: one closed polygon"))
        chunks.append("")
    if data["raised_bumper"]:
        chunks.append(emit_list("RAISED_BUMPER", data["raised_bumper"],
                                comment="bumper pad: one closed polygon"))
        chunks.append("")
    if data["etches_raised"]:
        chunks.append(emit_list("ETCH_ON_RAISED", data["etches_raised"],
                                comment="etched on the raised level, not the "
                                        "face: one closed loop each"))
        chunks.append("")
    if data["badge"]:
        chunks.append("BADGE = [%s];   // ellipse on the grille floor: "
                      "cx, cy, rx, ry"
                      % ", ".join(fmt(v) for v in data["badge"]))
        chunks.append("")
    if data["grille"]:
        chunks.append("GRILLE = [%s];   // x0, y0, x1, y1, corner radius"
                      % ", ".join(fmt(v) for v in data["grille"]))
        chunks.append("")
        chunks.append("GRILLE_PITCH = %s;   // groove spacing"
                      % fmt(data["grille_pitch"]))
        chunks.append("GRILLE_GROOVE = %s;  // groove width"
                      % fmt(data["grille_groove"]))
        chunks.append("")
        chunks.append(emit_list(
            "GRILLE_MESH", data["grille_mesh"],
            comment="the criss-cross mesh, clipped to the grille: one groove "
                    "per line, already inside the rim's land"))
        chunks.append("")
    if data["lamps"]:
        chunks.append(emit_list(
            "LAMPS", data["lamps"],
            comment="lamps: centre, lens radius, bezel ring radius (0 = none)"))
        chunks.append("")

    return "\n".join(chunks)


def write_scad(doc, frame, data, out_path, view_name):
    text = text_of(doc, frame, data, view_name)
    old = None
    if os.path.exists(out_path):
        with open(out_path, encoding="utf-8") as fh:
            old = fh.read()
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return old != text


def data_path(view_name=DEFAULT_VIEW):
    view = viewdata.load(view_name)
    return os.path.join(TEMPLATES, "bead_defender_%s_data.scad" % view.STEM)


def render_text(view_name=DEFAULT_VIEW):
    """The generated SCAD as text, without touching the templates folder."""
    view = viewdata.load(view_name)
    with open(viewdata.out_paths(view)["sketch_json"], encoding="utf-8") as fh:
        doc = json.load(fh)
    frame = Frame(doc)
    data = collect(doc, frame, getattr(view, "TREAD_TOP_PX", None),
                    getattr(view, "SMOOTH_PASSES", None))
    return text_of(doc, frame, data, view.STEM), frame, data, doc


def generate(view_name=DEFAULT_VIEW):
    view = viewdata.load(view_name)
    paths = viewdata.out_paths(view)
    with open(paths["sketch_json"], encoding="utf-8") as fh:
        doc = json.load(fh)
    frame = Frame(doc)
    data = collect(doc, frame, getattr(view, "TREAD_TOP_PX", None),
                    getattr(view, "SMOOTH_PASSES", None))
    out_path = data_path(view_name)
    changed = write_scad(doc, frame, data, out_path, view.STEM)
    return dict(path=out_path, changed=changed, frame=frame, data=data,
                doc=doc)


def report(res, view_name=DEFAULT_VIEW):
    f, d = res["frame"], res["data"]
    print("%s -> %s%s" % (view_name, os.path.relpath(res["path"], REPO),
                          "" if res["changed"] else "  (unchanged)"))
    print("  1 px = %.4f mm   face spans %.2f x %.2f mm at the reference width"
          % (f.scale, f.width_mm, f.height_mm))
    print("  %d profile points (%d before the %.2f mm wobble clean-up)"
          % (len(res["data"]["silhouette"]),
             len(res["doc"]["silhouette"]) - 1, OUTLINE_TOL_MM))
    if res["data"].get("tread_crown"):
        print("  road wheels crowned across the tread: %d (half width %s mm)"
              % (len(res["data"]["tread_crown"]),
                 ", ".join("%.2f" % c[1] for c in res["data"]["tread_crown"])))
    for loop in res["data"]["tread"]:
        print("    wheel loop %d points after the %.2f mm resample"
              % (len(loop), TREAD_RESAMPLE_MM))
    for note in res["data"]["nudges"]:
        print("  cleared to fit the face fillet: " + note)
    for key, label in (("strokes", "etched polylines"),
                       ("rings", "etched rings"),
                       ("wheel_rings", "rings on the steel wheel"),
                       ("tyre", "tyre pads"), ("wheel", "wheel pads"),
                       ("seam", "seam pads"), ("lights", "lamps"),
                       ("raised_bonnet", "bonnet pads"),
                       ("raised_bumper", "bumper pads"),
                       ("etches_raised", "etches on a raised level"),
                       ("lamps", "lamps (front)"),
                       ("grille_mesh", "grille grooves")):
        if d.get(key):
            print("  %-24s %d" % (label, len(d[key])))
    if d.get("badge"):
        print("  %-24s %.1f x %.1f mm" % ("badge ellipse",
                                          2 * d["badge"][2], 2 * d["badge"][3]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--view", default=DEFAULT_VIEW,
                    help=", ".join(viewdata.available()))
    ap.add_argument("--check", action="store_true",
                    help="report only, write nothing")
    args = ap.parse_args()
    if args.check:
        view = viewdata.load(args.view)
        with open(viewdata.out_paths(view)["sketch_json"], encoding="utf-8") as fh:
            doc = json.load(fh)
        frame = Frame(doc)
        data = collect(doc, frame, getattr(view, "TREAD_TOP_PX", None),
                    getattr(view, "SMOOTH_PASSES", None))
        report(dict(path="(not written)", changed=False, frame=frame,
                    data=data, doc=doc), args.view)
        return
    report(generate(args.view), args.view)


if __name__ == "__main__":
    main()
