#!/usr/bin/env python3
# Strict discriminator for table zones: fraction of u32 top bytes == 0.
# Also tries all 4 alignments. Prints best key per window.
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")


def strict_hi(d: np.ndarray) -> tuple[float, int]:
    best, ba = 0.0, 0
    for a in range(4):
        b3 = d[a + 3::4]
        s = float(np.count_nonzero(b3 == 0) / max(1, b3.size))
        if s > best:
            best, ba = s, a
    return best, ba


def main():
    lo, hi = int(sys.argv[1], 0), int(sys.argv[2], 0)
    W = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x1000
    data = np.fromfile(GMD, dtype=np.uint8)
    for f0 in range(lo, hi, W):
        enc = data[f0:f0 + W].astype(np.uint32)
        n = enc.size
        pos = np.arange(n, dtype=np.uint32) + f0
        best = (-1.0, 0, 0, 0)  # score, mode, k, align
        for mode, r in ((1, pos & 0xFF), (-1, (-pos.astype(np.int64)) & 0xFF)):
            for k in range(256):
                d = (enc ^ ((r + k) & 0xFF)).astype(np.uint8)
                s, a = strict_hi(d)
                if s > best[0]:
                    best = (s, mode, k, a)
        s, m, k, a = best
        print(f"0x{f0:08X} {'+' if m==1 else '-'}1 K=0x{k:02X} hi0={s:.2f}@a{a}")


if __name__ == '__main__':
    main()
