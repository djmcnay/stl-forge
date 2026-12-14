"""Contract tests for the stinker project.

The fast tests guard presets, param-defaults and the CLI builder's export
script without touching SolidCraft. The render test rebuilds the SolidCraft
design headlessly (about 1-2 minutes) and only runs when solidcraft-cli is
installed and STINKER_RENDER=1 is set.
"""

import json
import os
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import main as stinker  # noqa: E402


def load(name: str) -> dict:
    return json.loads((ROOT / name).read_text())


def test_preset_points_at_a_committed_design():
    preset = load("presets.json")["presets"]["thinker"]
    assert (ROOT / preset["design"]).is_file()
    assert preset["design"].startswith("solidcraft/")
    assert set(preset["bodies"]) == {"figure", "toilet", "plinth", "cone"}


def test_param_defaults_mirror_the_preset():
    preset = load("presets.json")["presets"]["thinker"]
    params = load("param-defaults.json")["stinker_thinker"]["parameters"]
    assert params["figure_h"]["expression"] == f"{preset['figure_h_mm']} mm"
    assert params["cone_gap"]["expression"] == f"{preset['cone_gap_mm']} mm"
    # the print scale is the figure height over the scan's own figure height
    assert params["k"]["expression"] == "figure_h / 1696.8 mm"
    # print-mm walls are written in print mm and divided by k
    assert params["cone_wall"]["expression"].endswith("/ k")
    assert params["cone_band"]["expression"].endswith("/ k")


def test_derived_print_numbers_follow_k():
    d = load("param-defaults.json")["stinker_thinker"]
    k = d["derived_print_mm"]["k"]
    assert k == pytest.approx(120 / 1696.8)
    seat = float(d["parameters"]["seat_h"]["expression"].split()[0])
    plinth = float(d["parameters"]["plinth_t"]["expression"].split()[0])
    assert d["derived_print_mm"]["seat_height_above_plinth"] == pytest.approx(seat * k, abs=0.01)
    assert d["derived_print_mm"]["plinth_thickness"] == pytest.approx(plinth * k, abs=0.01)


def test_head_follows_the_figure_turn():
    import math
    d = load("param-defaults.json")["stinker_thinker"]
    p = d["parameters"]
    turn = math.radians(float(p["figure_turn"]["expression"].split()[0]))
    sx = float(p["head_scan_x"]["expression"].split()[0])
    sy = float(p["head_scan_y"]["expression"].split()[0])
    # the cone is placed on head_x/y, which turn with the figure about the origin
    assert "figure_turn" in p["head_x"]["expression"] and "figure_turn" in p["head_y"]["expression"]
    assert d["derived_statue_mm"]["head_x"] == pytest.approx(sx * math.cos(turn) - sy * math.sin(turn), abs=0.01)
    assert d["derived_statue_mm"]["head_y"] == pytest.approx(sx * math.sin(turn) + sy * math.cos(turn), abs=0.01)


def test_export_script_writes_five_stls_and_stands_the_cone_up(tmp_path):
    preset = load("presets.json")["presets"]["thinker"]
    outs = stinker.output_paths("thinker", tmp_path)
    script = stinker.export_script(preset["bodies"], outs, "fine")["commands"]
    moves = [c for c in script if c["command"] == "solid.move"]
    exports = [c for c in script if c["command"] == "file.export_stl"]
    # the leans are undone in reverse order: forward lean first, then side lean
    assert [m["params"]["angle"] for m in moves] == ["cone_tilt_fwd", "-cone_tilt_side"]
    assert script.index(moves[-1]) < script.index(exports[0])
    assert {Path(e["params"]["path"]) for e in exports} == set(outs.values())
    statue = next(e for e in exports if e["params"]["path"] == str(outs["statue"]))
    assert "Cone" not in statue["params"]["bodies"]


def test_cli_command_passes_print_parameters(tmp_path):
    cmd = stinker.cli_command("solidcraft-cli", tmp_path / "s.json", tmp_path / "d.sc", 100, 0.4)
    assert cmd[:2] == ["solidcraft-cli", "run"]
    assert "figure_h=100 mm" in cmd and "cone_gap=0.4 mm" in cmd


def test_rejects_silly_sizes():
    assert stinker.main(["--figure-h", "5", "--dry-run"]) == 2
    assert stinker.main(["--preset", "nope", "--dry-run"]) == 2


@pytest.mark.skipif(os.environ.get("STINKER_RENDER") != "1" or stinker.find_cli() is None,
                    reason="set STINKER_RENDER=1 with SolidCraft installed (1-2 min rebuild)")
def test_render_at_100mm(tmp_path):
    assert stinker.main(["--figure-h", "100", "--save-to", str(tmp_path)]) == 0
    outs = stinker.output_paths("thinker", tmp_path)

    def zrange(p):
        b = p.read_bytes()
        n = struct.unpack_from("<I", b, 80)[0]
        zs = [z for i in range(n)
              for z in struct.unpack_from("<9f", b, 84 + 50 * i + 12)[2::3]]
        return min(zs), max(zs)

    # feet on Z=0 and the top of the head lands on figure_h
    lo, hi = zrange(outs["figure"])
    assert lo == pytest.approx(0, abs=0.01) and hi == pytest.approx(100, abs=0.05)
    # the cone is written upright (it keeps its place in the air above the
    # head; the slicer drops it onto the bed): 42.08 mm at 120 -> ~35 at 100
    lo, hi = zrange(outs["cone"])
    assert hi - lo == pytest.approx(35.07, abs=0.3)
