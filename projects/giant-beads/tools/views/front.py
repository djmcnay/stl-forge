"""Front elevation of the Defender 90/110 - every per-view number lives here.

Same contract as `views/rear.py`: the principal's trace is the geometry, this
module only says which ink pixel belongs to which part and how each part is
drawn once the ink has been resolved into single strokes.  Coordinates are
overlay pixels (origin top-left, y down) in the frame of `OVERLAY`, which is
`front.png` at 2x with no offset - the sketch lands on the photo with no
fitting.

The one deliberate departure from the ink is the grille: the reference photo has
a slat grille, the principal's own Defender has a woven mesh one, so the mesh is
generated (`GRILLE`, `tools/grille_mesh.py`) instead of the traced slats.  It is
declared here, printed on every sheet, and confined to the grille - nothing else
in the trace is redrawn.

What the front carries, and why:

* bonnet    a raised pad.  In a front elevation the bonnet is the top of the
            nose: it stands proud of the front panel and its centre pressing is
            a step in that pad, so it is etched on the pad's own top surface.
* bumper    the frontmost part of the car, so the highest pad on the face.
* grille    recessed, with the mesh etched into the recess floor - an opening
            reads as dark, a raised grille would read as a badge.
* lamps     six round lamps.  The headlamp's two traced circles are its bezel's
            outer edge (an etch ring) and its lens rim (the dome's own foot), so
            the bezel becomes real geometry rather than one dropped circle.
* windscreen, front-panel seams, bonnet pressing - etched, one depth.
* tyres     the two road wheels hang below the bumper, exactly as they do below
            the chassis line on the rear, so they get the same treatment: part
            of the profile, recessed and crowned across their width.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REFDIR = os.path.normpath(os.path.join(HERE, "..", "..", "references", "defender"))

NAME = "front"
TITLE = "DEFENDER FRONT"
OVERLAY = os.path.join(REFDIR, "front-sketch-overlay.png")   # the trace, pink ink
PHOTO = os.path.join(REFDIR, "front.png")
STEM = "front"                     # prefix for every output file

ART_W, ART_H = 1280, 1560          # drawing area (overlay canvas is 1280x1560)
PHOTO_H = 1560                     # overlay canvas height
CX = 640                           # body centre line
BEAD_WIDTH_MM = 120

# The photograph crops the arch flares at the canvas edge, so the bead width is
# the canvas width - the same call the rear made.
BODY_LEFT, BODY_RIGHT = 0, 1280

# The bumper's underside is the bottom of the body; the two tyres hang below it.
# Cutting there gives the two tyre loops, exactly as the chassis line did on the
# rear.  Read off the trace: the bumper's bottom edge is at y = 1148.
TREAD_TOP_PX = 1148

# One smoothing pass, not the usual three: this outline has square corners at
# the bumper's ends, and a second and third pass chamfer them by more than 2 mm,
# which is a shape change the trace did not ask for.
SMOOTH_PASSES = 1

# ---- the grille mesh (the principal's own grille) ----------------------
# Pitch and groove are properties of the pattern, in overlay pixels here and
# converted to millimetres with the rest of the sketch.  2.4 mm pitch with a
# 0.9 mm groove leaves a 1.5 mm bar: a mesh at bead size, not a solid patch.
GRILLE = dict(pitch_mm=2.4, groove_mm=0.9,
              mesh_margin_mm=0.6)   # land between mesh and grille rim


def mirror_x(pts, cx=CX):
    return [[2 * cx - x, y] for x, y in pts]


def mirror_box(box, cx=CX):
    x0, y0, x1, y1 = box
    return [2 * cx - x1, y0, 2 * cx - x0, y1]


# ---- the outline the probes follow -------------------------------------
# The left flank, read off the trace top to bottom: roof corner, A-pillar, body
# side, the wing's leading edge, the front panel's outer edge, the arch flare
# (which runs off the canvas), then the bumper's end.
BODY_LEFT_EDGE = [
    [306, 243], [268, 252], [238, 264], [222, 276], [212, 290], [204, 304],
    [196, 330], [190, 380], [184, 440], [178, 490], [172, 530], [166, 580],
    [160, 620], [156, 660], [156, 690], [130, 699], [104, 705], [80, 714],
    [62, 726], [48, 742], [40, 760], [38, 790], [38, 836],
]
BODY_LEFT_FLARE = [
    [38, 836], [30, 840], [22, 848], [14, 856], [8, 866], [3, 876], [1, 890],
    [0, 920], [0, 1046], [20, 1054], [40, 1058], [40, 1068], [20, 1072],
    [6, 1076], [4, 1090], [4, 1146],
]
BODY_RIGHT_EDGE = [
    [975, 243], [1012, 252], [1042, 264], [1058, 276], [1068, 290],
    [1076, 304], [1084, 330], [1090, 380], [1096, 440], [1102, 490],
    [1108, 530], [1114, 580], [1120, 620], [1121, 660], [1121, 690],
    [1147, 699], [1173, 705], [1197, 714], [1215, 726], [1229, 742],
    [1237, 760], [1241, 790], [1241, 836],
]
BODY_RIGHT_FLARE = [
    [1241, 836], [1249, 840], [1257, 848], [1265, 856], [1271, 866],
    [1276, 876], [1278, 890], [1279, 920], [1279, 1046], [1259, 1054],
    [1241, 1058], [1241, 1068], [1259, 1072], [1273, 1076], [1275, 1090],
    [1275, 1146],
]
BODY_EDGE = BODY_LEFT_EDGE + BODY_LEFT_FLARE + BODY_RIGHT_EDGE + BODY_RIGHT_FLARE
BODY_SIDE = []                     # the front has no one flank to follow

# Interior lines that belong to the outline family: the front panel's top edge
# (the bonnet's leading edge) and the panel's outer edge where the arch flares
# take over from it.
BODY_INNER = [
    [[60, 721], [640, 721], [1220, 721]],
    [[38, 838], [38, 1068]],
    [[1239, 838], [1239, 1068]],
]

# The trace draws three closed shapes: the body, the bumper and the two tyres.
# The bumper sits 4 px below the front panel, which is too far for the mask's own
# closing to bridge, so the bumper's own rectangle is filled explicitly.  The
# tyres need no wedge: they are separate loops and the template unions them into
# the body's mass (`TREAD_SIL`), the way the rear's trace drew its wheels inside
# the outline.
FLARE_WEDGES = [
    [[4, 1072], [1267, 1072], [1267, 1148], [4, 1148]],          # the bumper
]

# ---- ink edits requested by the principal ------------------------------
# "on the real thing i'd like the grille of the landrover to be a very close
# criss-cross etch (which matches my actual Defender grill not the one that came
# in the photo)".  The grille is therefore redrawn as a mesh; its traced slats
# are replaced, and nothing else changes.
REMOVE_SEEDS = []
REMOVE_RECTS = []
REMOVE_ANNULI = []

ADDED = []

EDITS_REMOVED = [
    "grille slats (8 traced bars) replaced by the criss-cross mesh",
]
EDITS_ADDED = [
    "grille mesh: %g mm pitch, %g mm groove, %g mm land to the rim"
    % (GRILLE["pitch_mm"], GRILLE["groove_mm"], GRILLE["mesh_margin_mm"]),
]
EDITS_NOTES = [
    "Edits to your trace",
    " -  the grille is drawn as your car's woven mesh, not the photo's slats",
    " -  wipers, wing mirrors and the badge lettering are absent",
    " -  nothing else in the trace is redrawn",
    "",
    "Levels",
    " -  every purple etch is one depth, both faces",
    " -  raised, each its own height: bonnet, bumper, lamp lenses",
    " -  the badge sits on the grille's floor, level with the front panel",
    " -  the bonnet's centre pressing is etched into the bonnet's own top",
    " -  the bumper pad stops short of the wings: its foot must land on the",
    "    flat face, and the face has already rounded off at the car's edge",
    " -  tyres hang below the bumper and are recessed and crowned",
]


# ---- probe regions (recolour pass) -------------------------------------
# role: silhouette -> the bead profile itself
#       etch       -> engraved line on the face
#       grille     -> the mesh, generated (replaces the traced slats)
#       lights     -> raised domes
#       raised_*   -> its own extrusion level
#       delete     -> proposed removal
#       omit       -> agreed omission
# bias: an ink pixel belongs here when its distance to these probes is smaller
#       than to any other part's, so a probe keeps the stroke it sits on even
#       when a neighbouring probe is closer.
PARTS = [
    # -- silhouette ------------------------------------------------------
    dict(id="body", name="Body outline (roof, pillars, wings)", role="silhouette",
         bias=4, probes=[
             dict(type="lines", lines=[
                 [[306, 243], [975, 243]],
                 BODY_LEFT_EDGE, BODY_LEFT_FLARE,
                 BODY_RIGHT_EDGE, BODY_RIGHT_FLARE] + BODY_INNER)]),
    dict(id="bumper_bar", name="Bumper (full width)", role="silhouette",
         bias=2, probes=[
             dict(type="lines", lines=[
                 [[4, 1072], [1267, 1072]], [[4, 1146], [1267, 1146]],
                 [[4, 1072], [4, 1146]], [[1267, 1072], [1267, 1146]]])]),
    dict(id="tyres", name="Front tyres (L + R)", role="silhouette",
         bias=0, probes=[
             dict(type="rounded_rects", radius=[100, 100, 70, 70], boxes=[
                 [10, 1152, 209, 1483], [1068, 1152, 1267, 1483]])]),

    # -- etched ----------------------------------------------------------
    # the probe reaches up to the roof gutter: the trace draws the frame and the
    # gutter as two lines 1 mm apart, which is one groove at bead size
    dict(id="windscreen", name="Windscreen frame", role="etch",
         bias=2, probes=[
             dict(type="rounded_rect", box=[224, 292, 1054, 526], radius=34),
             dict(type="lines", lines=[[[206, 300], [200, 400], [196, 520]],
                                       [[1072, 300], [1076, 400], [1070, 520]]])]),
    dict(id="panel_seam_L", name="Front panel seam, left", role="etch",
         bias=2, probes=[
             dict(type="lines", lines=[[[65, 730], [65, 1070]]])]),
    dict(id="panel_seam_R", name="Front panel seam, right", role="etch",
         bias=2, probes=[
             dict(type="lines", lines=[[[1210, 730], [1210, 1070]]])]),

    # -- the grille ------------------------------------------------------
    dict(id="grille", name="Grille (mesh, replaces slats)", role="grille",
         bias=4, probes=[
             dict(type="rounded_rect", box=[359, 779, 918, 1012], radius=30),
             dict(type="lines", lines=[
                 [[x, 779], [x, 1012]]
                 for x in (456, 510, 584, 686, 751, 796, 861)])]),

    # -- raised, each its own height -------------------------------------
    dict(id="bonnet", name="Bonnet + wing tops", role="raised_bonnet",
         bias=2, probes=[
             dict(type="rounded_rect", box=[185, 552, 1090, 722], radius=40),
             dict(type="lines", lines=[
                 [[185, 600], [1090, 600]], [[185, 690], [1090, 690]],
                 [[202, 628], [1090, 628]],
                 [[202, 632], [281, 632], [281, 668], [202, 668]],
                 [[966, 632], [1073, 632], [1073, 668], [966, 668]]])]),
    dict(id="grille_surround", name="Grille panel shut lines (L + R)",
         role="omit", bias=0, probes=[
             dict(type="lines", lines=[[[340, 739], [340, 1055]],
                                       [[940, 739], [940, 1055]]])]),
    dict(id="bonnet_pressing", name="Bonnet centre pressing", role="etch_raised",
         bias=4, probes=[
             dict(type="rounded_rect", box=[375, 592, 888, 695], radius=30)]),
    dict(id="badge", name="Badge oval", role="raised_badge",
         bias=6, probes=[
             dict(type="ellipse", c=[638, 862], rx=72, ry=20)]),
    dict(id="lights", name="Round lamps (6, L + R)", role="lights",
         bias=4, probes=[
             dict(type="circles", radius=72, centres=[[236, 870], [1040, 870]]),
             dict(type="circles", radius=28, centres=[[113, 802], [1162, 801],
                                                      [113, 914], [1162, 914]])]),

    # -- proposed deletions ----------------------------------------------
    dict(id="wipers", name="Windscreen wipers (2)", role="omit",
         bias=0, probes=[
             dict(type="lines", lines=[
                 [[252, 496], [330, 492], [400, 486], [434, 484], [470, 500],
                  [520, 516]],
                 [[616, 484], [660, 478], [740, 480], [790, 490], [844, 505],
                  [860, 512], [900, 520]]])]),
]


# ---- clean sketch model ------------------------------------------------
# One stroke per feature.  "kind" is the primitive; "level" says how the template
# cuts it.  Anything whose geometry is already inside the silhouette polygon
# uses kind="none" so it is named on the sheet without being drawn twice.
def build_parts():
    return [
        # -- silhouette (the polygon comes from the trace) ----------------
        dict(id="outline", name="Body + tyres", level="silhouette",
             kind="polygon", points="SIL"),
        dict(id="tyres", name="Front tyres (below the bumper)", level="silhouette",
             kind="tread"),

        # -- etched, one stroke each -------------------------------------
        dict(id="windscreen", name="Windscreen frame", level="etch",
             kind="round_rect", box=[224, 306, 1056, 520], radius=34),
        dict(id="panel_seam_L", name="Front panel seam, left", level="etch",
             kind="polyline", points=[[65, 730], [65, 1070]]),
        dict(id="panel_seam_R", name="Front panel seam, right", level="etch",
             kind="polyline", points=[[1210, 730], [1210, 1070]]),

        # -- the grille: recessed, mesh on its floor ---------------------
        dict(id="grille", name="Grille: mesh, %g mm pitch" % GRILLE["pitch_mm"],
             level="grille", kind="grille", box=[359, 779, 918, 1012],
             radius=30, pitch_mm=GRILLE["pitch_mm"],
             groove_mm=GRILLE["groove_mm"],
             margin_mm=GRILLE["mesh_margin_mm"]),

        # -- raised, each its own height ---------------------------------
        dict(id="bonnet", name="Bonnet", level="raised_bonnet",
             kind="pad", box=[185, 552, 1090, 722], radius=40),
        # the pad is the bumper's face, inset until its foot sits on the flat
        # face rather than on the rounded shoulder.  The trace's bumper runs to
        # the edge of the car, where the face has already turned over, so the
        # raised bar stops clear of it: the wings' leading edges carry the
        # corners instead.  Its lower edge also stands clear of the wheels'
        # recess rim, which flares 1.25 mm out of the tyre's top edge.
        dict(id="bumper", name="Bumper", level="raised_bumper",
             kind="pad", box=[48, 1072, 1232, 1120], radius=12),
        dict(id="bonnet_pressing", name="Bonnet centre pressing", level="etch_raised",
             kind="round_rect", box=[375, 592, 888, 695], radius=30),
        dict(id="badge", name="Badge", level="raised_badge",
             kind="ellipse", c=[638, 862], rx=72, ry=20),
        dict(id="lights", name="Round lamps (6, L + R)", level="lights",
             kind="lamps",
             lamps=[dict(c=[236, 870], r=63, ring=72),
                    dict(c=[1040, 870], r=63, ring=72),
                    dict(c=[113, 802], r=28, ring=0),
                    dict(c=[1162, 801], r=28, ring=0),
                    dict(c=[113, 914], r=28, ring=0),
                    dict(c=[1162, 914], r=28, ring=0)]),
    ]
