#!/usr/bin/env python3
# Table-zone probe: 1KB windows, strict byte3==0 rate (best dword alignment)
# under both slope+1 and slope-1, all K. Prints winner per window.
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")


def strict_hi(d: np.ndarray) -> float:
    best = 0.0
    for a in range(4):
        s = np.count_nonzero(d[a + 3::4] == 0) / max(1, len(d[a + 3::4]))
        best = max(best, s)
    return float(best)


def main():
    lo, hi = int(sys.argv[1], 0), int(sys.argv[2], 0)
    W = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x1000
    data = np.fromfile(GMD, dtype=np.uint8)
    pos_cache = {}
    for f0 in range(lo, min(hi, data.size), W):
        enc = data[f0:f0 + W].astype(np.uint32)
        n = enc.size
        pos = np.arange(n, dtype=np.uint32) + f0
        best = (0.0, 1, 0)
        for mode, r in ((1, pos & 0xFF), (-1, (-pos.astype(np.int64)) & 0xFF)):
            ramp = r.astype(np.uint32)
            for k in range(256):
                d = (enc ^ ((ramp + k) & 0xFF)).astype(np.uint8)
                s = strict_hi(d)
                if s > best[0]:
                    best = (s, mode, k)
        tag = '+' if best[1] == 1 else '-'
        print(f"0x{f0:08X} {tag}1 K=0x{best[2]:02X} h={best[0]:.2f}")


if __name__ == '__main__':
    main()
