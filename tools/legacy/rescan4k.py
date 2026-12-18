#!/usr/bin/env python3
# language: Python, file: rescan4k.py — 4KB re-scan with dual-metric scoring.
# text metric: printable+NUL density; table metric: u32<filesize at best alignment.
# Picks per-chunk decode; splices final decrypted file.
import json
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")
OUT = Path(r"out")
CHUNK = 0x1000
SCAN_END = 0x1EE0000  # everything after is confirmed plaintext

Wt = np.zeros(256, dtype=np.float32)
Wt[0x00] = 1.0
Wt[0x20:0x7F] = 1.0


def text_score(d):
    return float(Wt[d].mean())


def u32_score(d):
    n4 = d.size // 4 * 4
    a = d[:n4].reshape(-1, 4).astype(np.uint32)
    v = a[:, 0] | (a[:, 1] << 8) | (a[:, 2] << 16) | (a[:, 3] << 24)
    return float(np.count_nonzero(v < 0x2800000) / v.size)


def evaluate(enc, f0):
    pos = np.arange(enc.size, dtype=np.uint32) + f0
    rp = pos & 0xFF
    rm = (-pos.astype(np.int64)) & 0xFF
    cands = []
    for mode in ('+1', '-1'):
        r = rp if mode == '+1' else rm
        for k in range(256):
            d = (enc ^ ((r + k) & 0xFF)).astype(np.uint8)
            ts, us = text_score(d), u32_score(d)
            cands.append((max(ts, us), ts, us, mode, k, d))
    # plaintext too
    cands.append((max(text_score(enc.astype(np.uint8)), u32_score(enc.astype(np.uint8))),
                  text_score(enc.astype(np.uint8)), u32_score(enc.astype(np.uint8)),
                  'plain', 0, enc.astype(np.uint8)))
    cands.sort(key=lambda c: -c[0])
    return cands


def main():
    data = np.fromfile(GMD, dtype=np.uint8)
    n = data.size
    out = bytearray(data.tobytes())
    results = []
    for f0 in range(0, min(SCAN_END, n), CHUNK):
        enc = data[f0:f0 + CHUNK].astype(np.uint32)
        c = evaluate(enc, f0)
        s, ts, us, mode, k, d = c[0]
        out[f0:f0 + enc.size] = d.tobytes()
        results.append({'off': f0, 'mode': mode, 'k': k, 'score': round(s, 3),
                        'text': round(ts, 3), 'u32': round(us, 3),
                        'alt': f'{c[1][3]}:{c[1][4]:#x}:{c[1][0]:.3f}'})
        if f0 % (CHUNK * 16) == 0:
            print(f'0x{f0:08X} {mode} {k:#04x} s={s:.2f} t={ts:.2f} u={us:.2f} alt={c[1][3]}:{c[1][4]:#x}:{c[1][0]:.2f}')
    Path(OUT / 'global-metadata.decrypted.dat').write_bytes(bytes(out))
    Path(OUT / 'chunk_map4k.json').write_text(json.dumps(results))
    print('done ->', OUT / 'global-metadata.decrypted.dat')


if __name__ == '__main__':
    sys.exit(main())
