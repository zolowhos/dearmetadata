#!/usr/bin/env python3
"""tile_sections.py — recover section boundaries from the scrambled header.

The scrambled header stores section SIZES exactly, but OFFSETS are shifted:
every physical section starts at `declared_offset + delta_k` where each delta
is a small constant (|delta| <= ~0x40) baked into the runtime accessors.

Constraint solver: the file is fully tiled, so every section extent must
equal some header u32, and every boundary must sit within +/-max_delta of
some header u32. BFS over those candidates produces a unique tiling on this
build — 30 contiguous regions, zero gaps, 0x150..0x27881A4.

Usage:
    python tile_sections.py <decrypted.dat>
"""
import struct
import sys


def load_u32s(data: bytes, count: int = 84) -> list:
    return list(struct.unpack_from(f"<{count}I", data, 0))


def tile(start: int, end: int, hdr_vals: list, max_delta: int = 0x40):
    """BFS: every extent must equal a header u32."""
    sizes = set(hdr_vals) - {0}
    paths = [[start]]
    while paths:
        path = paths.pop()
        pos = path[-1]
        if pos == end:
            return path
        for u32 in hdr_vals:
            for d in range(-max_delta, max_delta + 1):
                nxt = u32 + d
                if pos < nxt <= end and (nxt - pos) in sizes:
                    paths.append(path + [nxt])
    return None


TOKEN_TYPES = {0x06, 0x08, 0x04, 0x14, 0x17, 0x02, 0x0A, 0x11, 0x1B, 0x20, 0x26}


def token_lanes(data: bytes, start: int, end: int, stride: int) -> dict:
    """fraction of records carrying an ECMA token, per u32 lane — identifies
    the table type and confirms the stride."""
    lanes = {}
    for lane in range(stride // 4):
        vals = [struct.unpack_from("<I", data, r + lane * 4)[0]
                for r in range(start, end - stride, stride)]
        hits = sum(1 for v in vals if v >> 24 in TOKEN_TYPES)
        lanes[lane] = hits / len(vals) if vals else 0.0
    return lanes


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    data = open(sys.argv[1], "rb").read()
    hdr = load_u32s(data)
    print(f"file size: 0x{len(data):X}")
    print("header u32[0] = 0x%X (no magic — field order is shuffled)" % hdr[0])

    path = tile(0x150, len(data), hdr)
    if not path:
        print("no complete tiling at max_delta=0x40 — widen or check candidates")
        return 1
    print(f"\ntiling: {len(path) - 1} regions, 0x{path[0]:X}..0x{path[-1]:X}")
    for a, b in zip(path, path[1:]):
        mark = " <-- matches hdr u32" if (b - a) in hdr else ""
        print(f"  0x{a:08X} .. 0x{b:08X}  size=0x{b - a:X}{mark}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
