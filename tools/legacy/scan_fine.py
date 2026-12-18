#!/usr/bin/env python3
# Fine-grained keystream scanner for ambiguous zones.
# For each small window: try slope+1 and slope-1 ramps over all 256 K.
# Metrics: text (printable+NUL) and u32 (dword < filesize bound).
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")
OUT = Path(r"out")

Wt = np.zeros(256, dtype=np.float32)
Wt[0x00] = 1.0
Wt[0x20:0x7F] = 1.0


def metrics(d: np.ndarray):
    ts = float(Wt[d].mean())
    n4 = d.size // 4 * 4
    a = d[:n4].reshape(-1, 4).astype(np.uint32)
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16) | (a[:, 3] << 24)
    us = float(np.count_nonzero(v < 0x2800000) / v.size)
    return ts, us


def main():
    lo = int(sys.argv[1], 0)
    hi = int(sys.argv[2], 0)
    W = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x1000
    data = np.fromfile(GMD, dtype=np.uint8)
    for f0 in range(lo, hi, W):
        enc = data[f0:f0 + W].astype(np.uint32)
        nn = enc.size
        pos = np.arange(nn, dtype=np.uint32) + f0
        rows = []
        for mode, r in (('+1', pos & 0xFF), ('-1', (-pos.astype(np.int64)) & 0xFF)):
            for k in range(256):
                d = (enc ^ ((r + k) & 0xFF)).astype(np.uint8)
                ts, us = text_score(d), u32_score(d)
                res = ts if ts > 0.85 else us
                res2 = max(ts if ts > 0.85 else 0.0, us)
                rows = None
                cands = getattr(evaluate, '_x', None)
                # composite: strong text wins; else u32
                comp = ts if ts > 0.85 else us
                res_row = (comp, ts, us, mode, k)
                # keep best by composite
                if len(res) == 0 or comp > res[0]:
                    pass
        # simpler: recompute best via full list
        best = None
        for mode, r in (('+1', rp), ('-1', rm)):
            for k in range(256):
                d = (enc ^ ((r + k) & 0xFF)).astype(np.uint8)
                ts, us = text_score(d), u32_score(d)
                comp = ts if ts > 0.85 else us
                if best is None or comp > best[0]:
                    best = (comp, ts, us, mode, k)
        s, ts, us, mode, k = best
        results.append({'off': f0, 'mode': mode, 'k': k, 'score': round(s, 3),
                        'text': round(ts, 3), 'u32': round(us, 3)})
        print(f'0x{f0:08X} {mode} K={k:#04x} t={ts:.2f} u={us:.2f}')


if __name__ == '__main__':
    main()
