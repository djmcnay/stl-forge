#!/usr/bin/env python3
"""Signed volume of a binary STL: sum dot(v0, cross(v1, v2)) / 6 over triangles."""
import argparse
import sys
from pathlib import Path

UTILITIES_DIR = Path(__file__).resolve().parents[3] / "utilities"
if str(UTILITIES_DIR) not in sys.path:
    sys.path.insert(0, str(UTILITIES_DIR))

from core.stl_probe import signed_volume  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stl", help="Path to binary STL file")
    args = ap.parse_args(argv)
    try:
        n, vol = signed_volume(args.stl)
    except ValueError as exc:
        print(f"stl_volume: {exc}", file=sys.stderr)
        return 1
    print(f"triangles: {n}  volume: {vol:.3f} mm^3")
    return 0


if __name__ == "__main__":
    sys.exit(main())
