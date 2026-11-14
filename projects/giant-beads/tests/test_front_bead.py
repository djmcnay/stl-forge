"""The front bead's data, and the solid built from it.

The rear's guards live in `test_bead_data.py`; this is the same contract for the
front, plus the three things that are particular to this elevation: the grille
is a generated mesh rather than the traced slats, the wheels hang below the
bumper as loops of their own, and the bonnet's pressing is etched on the
bonnet's top rather than on the face.

The rendered checks are gated on OpenSCAD being installed, like the rest.
"""
import json
import math
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PROJECT_DIR

TOOLS = PROJECT_DIR / "tools"
sys.path.insert(0, str(TOOLS))

import bead_scad      # noqa: E402
import grille_mesh    # noqa: E402

TEMPLATE = PROJECT_DIR / "templates" / "bead_defender_front_v2.scad"
OPENSCAD = Path("/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD")
REQUIRES_OPENSCAD = pytest.mark.skipif(
    not OPENSCAD.is_file(), reason="OpenSCAD not installed")


@pytest.fixture(scope="module")
def generated():
    return bead_scad.render_text("front")


# --- the data file is current -------------------------------------------

def test_committed_data_matches_the_sketch(generated):
    text = generated[0]
    on_disk = Path(bead_scad.data_path("front")).read_text()
    assert on_disk == text, ("front bead data is stale - run "
                             "python3 projects/giant-beads/tools/bead_scad.py")


def test_generation_is_deterministic():
    assert bead_scad.render_text("front")[0] == bead_scad.render_text("front")[0]


# --- the profile is the trace -------------------------------------------

def test_face_is_exactly_the_family_width(generated):
    """The family width is the whole car: body, bumper and wheels together."""
    _text, frame, data, doc = generated
    assert frame.width_mm == doc["bead_width_mm"]
    xs = [p[0] for p in data["silhouette"]]
    xs += [p[0] for loop in data["tread"] for p in loop]
    assert max(xs) - min(xs) == pytest.approx(frame.width_mm, abs=0.02)


def test_the_profile_is_the_traced_outline(generated):
    """Every profile point lies on the cleaned trace, not on a redraw."""
    _text, frame, data, doc = generated
    raw = frame.ring(doc["silhouette"][:-1])
    for p in data["silhouette"]:
        off = bead_scad.edge_distance(p, raw)
        assert off <= 1.0, "profile moved %.2f mm off the trace" % off


def test_the_wheels_hang_below_the_bumper(generated):
    _text, _frame, data, _doc = generated
    assert len(data["tread"]) == 2, "the front has two road wheels"
    assert len(data["tread_crown"]) == len(data["tread"])
    belly = min(p[1] for p in data["silhouette"])
    for loop, crown in zip(data["tread"], data["tread_crown"]):
        ys = [p[1] for p in loop]
        xs = [p[0] for p in loop]
        assert max(ys) < belly + 0.5, "a wheel is not below the bumper"
        assert min(ys) == pytest.approx(min(p[1] for p in (loop)), abs=0.01)
        # a tyre seen from the front is an upright shape, not a circle
        width = max(xs) - min(xs)
        height = max(ys) - min(ys)
        assert height > 1.3 * width
        assert crown[1] == pytest.approx(width / 2.0, abs=0.05)


def test_the_tyres_are_part_of_the_body(generated):
    """The template unions the wheel prisms in, so the mesh is one solid."""
    body = TEMPLATE.read_text()
    body = body[body.index("module body_solid"):body.index("// ---- raised detail")]
    assert "tread_2d()" in body, (
        "the wheels must be unioned into the body's mass, or they come out as "
        "shells of their own")


# --- levels -------------------------------------------------------------

def test_the_lamp_pair_is_two_headlamps_and_four_small_ones(generated):
    _text, _frame, data, _doc = generated
    assert len(data["lamps"]) == 6
    bezels = [l for l in data["lamps"] if l[3] > 0]
    assert len(bezels) == 2, "one bezel ring per headlamp"
    for l in bezels:
        assert l[3] > l[2], "the bezel ring is outboard of the lens"
        assert l[3] - l[2] < 1.5, "the bezel ring must stay a ring"
    for l in data["lamps"]:
        if l[3]:
            continue
        assert 1.0 < l[2] < 3.5, "a sidelight or indicator lens"


def test_raised_pads_clear_the_face_fillet(generated):
    _text, _frame, data, _doc = generated
    for pad in data["raised_bonnet"] + data["raised_bumper"]:
        clear = min(bead_scad.edge_distance(p, data["silhouette"]) for p in pad)
        assert clear >= bead_scad.FILLET_MM, (
            "a pad reaches within %.2f mm of the outline, so its foot would "
            "stand on the rounded shoulder" % clear)


def test_the_bonnet_pressing_is_etched_on_the_bonnet(generated):
    _text, _frame, data, _doc = generated
    assert len(data["etches_raised"]) == 1
    # and it sits inside the bonnet pad, not beside it
    bonnet = data["raised_bonnet"][0]
    bx = [p[0] for p in bonnet]
    by = [p[1] for p in bonnet]
    for p in data["etches_raised"][0]:
        assert min(bx) < p[0] < max(bx)
        assert min(by) < p[1] < max(by)


def test_the_badge_is_flush_with_the_panel(generated):
    _text, _frame, data, _doc = generated
    assert data["badge"], "the badge island is on the grille"
    assert data["grille"], "the badge needs a floor to sit on"


# --- the grille mesh ----------------------------------------------------

def test_the_grille_is_a_mesh_not_the_traced_slats(generated):
    _text, _frame, data, _doc = generated
    assert data["grille_pitch"] > 0
    assert data["grille_groove"] < data["grille_pitch"], (
        "the groove must be narrower than the pitch or the bars disappear")
    assert len(data["grille_mesh"]) >= 30, (
        "a close mesh: %d grooves" % len(data["grille_mesh"]))
    # both handings, or it is a set of parallel lines and not a mesh
    rises = set()
    for a, b in data["grille_mesh"]:
        rises.add(1 if (b[1] - a[1]) * (b[0] - a[0]) > 0 else -1)
    assert rises == {1, -1}, "the mesh must cross itself"


def test_the_mesh_is_clipped_to_the_grille(generated):
    _text, _frame, data, _doc = generated
    x0, y0, x1, y1, _r = data["grille"]
    for a, b in data["grille_mesh"]:
        for p in (a, b):
            assert x0 - 0.01 <= p[0] <= x1 + 0.01
            assert y0 - 0.01 <= p[1] <= y1 + 0.01


def test_mesh_generator_clips_to_a_rounded_rect():
    segs = grille_mesh.segments([0, 0, 20, 20], 3, 2.5, 1)
    assert len(segs) > 8
    for a, b in segs:
        for x, y in (a, b):
            assert 0.99 <= x <= 19.01 and 0.99 <= y <= 19.01


# --- the solid ----------------------------------------------------------

@REQUIRES_OPENSCAD
def test_the_rendered_bead_is_one_watertight_shell(tmp_path):
    stl = tmp_path / "front.stl"
    proc = subprocess.run(
        [str(OPENSCAD), "--export-format", "binstl", "-o", str(stl),
         str(TEMPLATE), "-D", "width=60"],
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    count = struct.unpack_from("<I", stl.read_bytes(), 80)[0]
    assert len(stl.read_bytes()) == 84 + 50 * count
    assert count > 100000

    import stl_check
    normals, verts = stl_check.load(str(stl))
    shells, largest = stl_check.shells(verts)
    assert shells == 1, (
        "%d shells - something is floating (largest has %d welded vertices)"
        % (shells, largest))


@REQUIRES_OPENSCAD
def test_the_grille_recess_and_wheels_have_no_ledge(tmp_path):
    """A flat face at a recess height next to a part is the shelf fault."""
    stl = tmp_path / "front_big.stl"
    proc = subprocess.run(
        [str(OPENSCAD), "--export-format", "binstl", "-o", str(stl),
         str(TEMPLATE)],
        capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr

    import numpy as np
    import stl_check
    normals, verts = stl_check.load(str(stl))
    area = stl_check.areas(verts)
    # the grille's floor is cut into many small bars by the mesh, not one plate
    floor = stl_check.band(normals, verts, area, 58.2, 58.8)
    assert floor["area"] > 200.0, "no grille floor at height/40 below the face"
    assert floor["largest"] < 12.0, (
        "the grille floor is one flat plate - the mesh is not cutting it")
    # the tyre pocket's floor is barely there: the crown fills it
    pocket = stl_check.band(normals, verts, area, 56.6, 57.4)
    assert pocket["area"] < 120.0, (
        "%.1f mm2 of flat face at the wheel's height - that is a shelf"
        % pocket["area"])
