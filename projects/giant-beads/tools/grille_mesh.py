"""The criss-cross grille mesh, generated once for the sketch and for SCAD.

The principal's own Defender carries a woven mesh grille rather than the slat
grille in the reference photograph, so the front bead draws the mesh instead of
the traced slats.  That is a shape change and it is declared in `views/front.py`
(`GRILLE`), reported on every sheet, and generated here so the drawing and the
model cannot disagree.

Units are whatever the caller passes in: the sketch works in overlay pixels and
the SCAD data in millimetres, so the same relative pattern comes out of both.

The mesh is a family of evenly spaced straight grooves at +45 and -45 degrees,
clipped to a rounded rectangle inset by `margin`.  The inset is the land between
the mesh and the grille's rim; without it a groove would run into the rim's
quarter round and leave a knife edge.
"""
import math

ARC_STEP_DEG = 7.5


def _rounded_rect(box, radius):
    """A rounded rectangle as a closed polygon, corners sampled by angle."""
    x0, y0, x1, y1 = box
    lim = min(x1 - x0, y1 - y0) / 2.0
    r = min(max(radius, 0.0), lim)
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        n = max(2, int(math.ceil(90.0 / ARC_STEP_DEG)))
        for i in range(n + 1):
            a = math.radians(a0 + 90.0 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _clip_to_convex(p0, p1, poly):
    """Clip the segment p0-p1 to a convex polygon (Liang-Barsky), or None."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    t0, t1 = 0.0, 1.0
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        # inward is to the left of a counter-clockwise edge
        nx, ny = -(by - ay), (bx - ax)
        num = nx * (p0[0] - ax) + ny * (p0[1] - ay)
        den = nx * dx + ny * dy
        if abs(den) < 1e-12:
            if num < 0:
                return None
            continue
        t = -num / den
        # the constraint is num + t * den >= 0, so den > 0 bounds t below and
        # den < 0 bounds it above
        if den > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    if t1 - t0 < 1e-9:
        return None
    return [[p0[0] + t0 * dx, p0[1] + t0 * dy],
            [p0[0] + t1 * dx, p0[1] + t1 * dy]]


def segments(box, radius, pitch, margin, angle=45.0):
    """Grooves across a rounded rectangle, as two-point polylines.

    `pitch` is the spacing between parallel grooves; `margin` is how far inside
    the outline the mesh stops.  Half the grooves run at +angle and half at
    -angle, so the pattern is square when the two families are overlaid.
    """
    x0, y0, x1, y1 = box
    inner = [x0 + margin, y0 + margin, x1 - margin, y1 - margin]
    if inner[2] - inner[0] <= 0 or inner[3] - inner[1] <= 0:
        return []
    poly = _rounded_rect(inner, max(0.0, radius - margin))
    w, h = inner[2] - inner[0], inner[3] - inner[1]
    span = math.hypot(w, h)
    # lines are spaced along their normal; run enough to cover the diagonal
    count = int(math.ceil(span / pitch)) + 1
    cx, cy = (inner[0] + inner[2]) / 2.0, (inner[1] + inner[3]) / 2.0
    half = span / 2.0 + pitch
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)
    out = []
    for sign in (1.0, -1.0):
        # direction of the groove, and the normal the offsets run along
        dx, dy = sign * ca, sa
        nx, ny = -sign * sa, ca
        for k in range(-count, count + 1):
            ox, oy = cx + nx * k * pitch, cy + ny * k * pitch
            seg = _clip_to_convex([ox - dx * half, oy - dy * half],
                                  [ox + dx * half, oy + dy * half], poly)
            if seg:
                out.append([[round(seg[0][0], 3), round(seg[0][1], 3)],
                            [round(seg[1][0], 3), round(seg[1][1], 3)]])
    return out


def demo():
    """Self-check: a square grille comes back with square spacing."""
    segs = segments([0, 0, 20, 20], 2, 2.5, 1)
    assert segs, "no grooves"
    assert all(len(s) == 2 for s in segs)
    xs = [p[0] for s in segs for p in s]
    ys = [p[1] for s in segs for p in s]
    assert min(xs) >= 0.999 and max(xs) <= 19.001, (min(xs), max(xs))
    assert min(ys) >= 0.999 and max(ys) <= 19.001, (min(ys), max(ys))
    return "%d grooves in a 20 x 20 grille at 2.5 pitch" % len(segs)


if __name__ == "__main__":
    print(demo())
