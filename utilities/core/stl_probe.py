#!/usr/bin/env python3
"""stl_probe.py - format-agnostic STL inspector for stl-forge verification.

Usage: stl_probe.py <file.stl> [--slice-z Z]

Prints format (ascii|binary), facet count, byte size and bbox for either
STL flavour. With --slice-z, reports the cross-section at that height
(segment count and endpoint y-range), auto-nudging 0.01 mm off any plane
that sits exactly on a tessellation vertex ring: a ring-aligned plane
makes strict crossing tests return nothing and falsely claim an internal
feature is absent. Stdlib only.
"""
import argparse
import re
import struct
import sys
from pathlib import Path


def validate_binary_stl(path: str | Path) -> str | None:
    """Return None if *path* is a well-formed binary STL, else an error string.

    Contract: file exists, has an 80-byte binary header (not an ASCII
    ``facet normal`` document), a positive uint32 facet count ``n`` at byte
    offset 80, and an exact file size of ``84 + 50 * n`` bytes.
    """
    p = Path(path)
    if not p.is_file():
        return f"missing STL {p}"
    data = p.read_bytes()
    if len(data) < 84:
        return f"{p}: too small ({len(data)} bytes) for a binary STL"
    if b"facet normal" in data[:2048]:
        return f"{p}: ASCII STL, not a binary STL"
    (n,) = struct.unpack_from("<I", data, 80)
    if n <= 0:
        return f"{p}: facet count at offset 80 is {n}"
    if len(data) != 84 + 50 * n:
        return f"{p}: size {len(data)} != 84 + 50*{n} (facet count {n})"
    return None


def probe_binary_header(path: str | Path) -> tuple[int, int]:
    """Return ``(facet_count, byte_size)`` for a validated binary STL.

    Raises ``ValueError`` if *path* fails ``validate_binary_stl``.
    """
    p = Path(path)
    err = validate_binary_stl(p)
    if err is not None:
        raise ValueError(err)
    data = p.read_bytes()
    (n,) = struct.unpack_from("<I", data, 80)
    return int(n), len(data)


def binary_stl_stats(path: str | Path) -> tuple[int, float, float, float, float]:
    """Return ``(facets, xmin, xmax, zmin, zmax)`` from a binary STL stream."""
    p = Path(path)
    data = p.read_bytes()
    if len(data) < 84:
        raise ValueError(f"{p}: too small for a binary STL")
    (n,) = struct.unpack_from("<I", data, 80)
    if len(data) < 84 + 50 * n:
        raise ValueError(f"{p}: truncated binary STL")
    xmin = xmax = zmin = zmax = None
    for j in range(n):
        off = 84 + j * 50
        v = struct.unpack_from("<12f", data, off)
        for k, zm in ((3, 5), (6, 8), (9, 11)):
            x = v[k]
            z = v[zm]
            if xmin is None:
                xmin = xmax = x
                zmin = zmax = z
            else:
                if x < xmin:
                    xmin = x
                if x > xmax:
                    xmax = x
                if z < zmin:
                    zmin = z
                if z > zmax:
                    zmax = z
    return n, xmin, xmax, zmin, zmax


def signed_volume(path: str | Path) -> tuple[int, float]:
    """Return ``(facet_count, signed_volume_mm3)`` of a binary STL."""
    p = Path(path)
    err = validate_binary_stl(p)
    if err is not None:
        raise ValueError(err)
    data = p.read_bytes()
    (n,) = struct.unpack_from("<I", data, 80)
    vol = 0.0
    for i in range(n):
        f = struct.unpack_from("<12f", data, 84 + 50 * i)
        v0, v1, v2 = f[3:6], f[6:9], f[9:12]
        vol += (
            v0[0] * (v1[1] * v2[2] - v1[2] * v2[1])
            + v0[1] * (v1[2] * v2[0] - v1[0] * v2[2])
            + v0[2] * (v1[0] * v2[1] - v1[1] * v2[0])
        ) / 6.0
    return int(n), vol


def load(path):
    data = Path(path).read_bytes()
    ascii_fmt = data[:5] == b"solid" and b"facet normal" in data[:4000]
    if ascii_fmt:
        verts = re.findall(
            rb"vertex\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)\s+(-?[\d.eE+-]+)", data)
        tris = [[tuple(map(float, v)) for v in verts[i:i + 3]]
                for i in range(0, len(verts), 3)]
        return "ascii", len(tris), len(data), tris
    n = struct.unpack_from("<I", data, 80)[0]
    need = 84 + 50 * n
    if len(data) < need:
        raise SystemExit(f"truncated binary STL: {len(data)} bytes < {need}")
    tris, off = [], 84
    for _ in range(n):
        vals = struct.unpack_from("<9f", data, off + 12)
        tris.append([(vals[0], vals[1], vals[2]),
                     (vals[3], vals[4], vals[5]),
                     (vals[6], vals[7], vals[8])])
        off += 50
    return "binary", n, len(data), tris


def bbox(tris):
    pts = [p for t in tris for p in t]
    xs, ys, zs = zip(*pts)
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def slice_at(tris, z):
    ends = []
    for tri in tris:
        for i in range(3):
            a, b = tri[i], tri[(i + 1) % 3]
            if (a[2] - z) * (b[2] - z) < 0:
                f = (z - a[2]) / (b[2] - a[2])
                ends.append((a[0] + f * (b[0] - a[0]),
                             a[1] + f * (b[1] - a[1])))
    return ends


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stl")
    ap.add_argument("--slice-z", type=float)
    ap.add_argument("--volume", action="store_true",
                    help="also compute signed volume (binary STL)")
    args = ap.parse_args()

    fmt, n, size, tris = load(args.stl)
    x, y, z = bbox(tris)
    print(f"format {fmt} | facets {n} | bytes {size}")
    print(f"bbox x {x:.3f} y {y:.3f} z {z:.3f}")
    if args.volume and fmt == "binary":
        _, vol = signed_volume(args.stl)
        print(f"volume {vol:.3f} mm^3")

    if args.slice_z is not None:
        ring = sorted({round(p[2], 6) for t in tris for p in t})
        zz, note = args.slice_z, ""
        if any(abs(v - args.slice_z) < 1e-6 for v in ring):
            zz = args.slice_z + 0.01
            note = f" (nudged off vertex ring at z={args.slice_z})"
        ends = slice_at(tris, zz)
        if ends:
            ys = [p[1] for p in ends]
            print(f"slice z={zz:.4f}{note}: segments {len(ends) // 2} "
                  f"| endpoints y {min(ys):.3f}..{max(ys):.3f}")
        else:
            print(f"slice z={zz:.4f}{note}: NO crossings - step 0.01 further "
                  "or corroborate with projection(cut=true) before claiming absence")
    return 0


if __name__ == "__main__":
    sys.exit(main())
