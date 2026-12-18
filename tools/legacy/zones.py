#!/usr/bin/env python3
# Zone classifier: for each 4KB window, evaluate all (slope, K) candidates.
# Metric = u32-sanity + sortedness for tables; printable+NUL for text.
# Output: per-window best candidate list for boundary mapping.
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")

Wt = np.zeros(256, dtype=np.float32)
Wt[0x00] = 1.0
Wt[0x20:0x7F] = 1.0


def metrics(d: np.ndarray):
    ts = float(Wt[d].mean())
    n4 = d.size // 4 * 4
    a = d[:n4].reshape(-1, 4).astype(np.uint32)
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16) | (a[:, 3] << 24)
    us = float(np.count_nonzero(v < 0x2800000) / v.size)
    hi = float(np.count_nonzero(a[:, 3] == 0) / a.shape[0])
    return ts, us, hi


def main():
    lo, hi = int(sys.argv[1], 0), int(sys.argv[2], 0)
    W = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x1000
    data = np.fromfile(GMD, dtype=np.uint8)
    for f0 in range(lo, min(hi, data.size), W):
        enc = data[f0:f0 + W].astype(np.uint32)
        n = enc.size
        pos = np.arange(n, dtype=np.uint32) + f0
        results = []
        for mode, r in ((1, pos & 0xFF), (-1, (-pos.astype(np.int64)) & 0xFF)):
            for k in range(256):
                d = (enc ^ ((r + k) & 0xFF)).astype(np.uint8)
                ts, us, hs = metrics(d)
                # composite: prefer u32-table fit, then text
                comp = max(us, ts)
                results_row = (comp, ts, us, hs, mode, k)
                results.append(results_row) if False else None
                if comp > best[0] if (best := getattr(sys.modules[__name__], '_b', (-1,))) else False:
                    pass
        # simple argmax
        best = (-1, 0, 0, 0, 0, 0)
        for mode, r in ((1, pos & 0xFF), (-1, (-pos.astype(np.int64)) & 0xFF)):
            for k in range(256):
                d = (enc ^ ((r + k) & 0xFF)).astype(np.uint8)
                ts, us, hs = metrics(d)
                comp = max(us, ts)
                if comp > best[0]:
                    best = (comp, ts, us, hs, mode, k)
        comp, ts, us, hs, m, k = best
        print(f"0x{f0:08X} {'+' if m==1 else '-'}1 K=0x{k:02X} t={ts:.2f} u={us:.2f} h={hs:.2f}")


if __name__ == '__main__':
    main()
