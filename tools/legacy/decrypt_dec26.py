#!/usr/bin/env python3
# language: Python, file: decrypt_dec26.py, target: VRChat global-metadata.dat (Dec-11 build)
# Per-chunk adaptive decryptor: tries plaintext / ramp+1 / ramp-1 x 256 K values
# per CHUNK bytes, scored by string-likelihood OR u32-table sanity (whichever fits).
import json
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")
OUT = Path(r"out")
CHUNK = 0x4000  # 16 KB

W = np.zeros(256, dtype=np.float32)
W[0x00] = 1.0
W[0x20:0x7F] = 1.0  # NUL + printable


def score_chunk(dec: np.ndarray) -> float:
    s_text = W[dec].mean()
    n4 = dec.size // 4 * 4
    dw = dec[:n4].reshape(-1, 4).astype(np.uint32)
    v = dw[:, 0] | (dw[:, 1] << 8) | (dw[:, 2] << 16) | (dw[:, 3] << 24)
    s_u32 = np.count_nonzero(v < 0x2800000) / dw.shape[0]
    return max(s_text, s_u32)


def main() -> None:
    data = np.fromfile(GMD, dtype=np.uint8)
    OUT.mkdir(parents=True, exist_ok=True)
    n = data.size
    out = np.empty(n, dtype=np.uint8)
    idx256 = np.arange(CHUNK, dtype=np.uint32)
    results = []

    for f0 in range(0, n, CHUNK):
        enc = data[f0:f0 + CHUNK].astype(np.uint32)
        sz = enc.size
        pos = (idx256[:sz] + f0)
        rp = pos & 0xFF
        rm = (-pos.astype(np.int64)) & 0xFF

        cands = [(W[enc.astype(np.uint8)].mean(), 'plain', 0)]
        for k in range(256):
            d1 = (enc ^ ((rp + k) & 0xFF)).astype(np.uint8)
            cands.append((score_chunk(d1), '+1', k))
            d2 = (enc ^ ((rm + k) & 0xFF)).astype(np.uint8)
            cands.append((score_chunk(d2), '-1', k))
        cands.sort(key=lambda c: -c[0])
        s, mode, k = cands[0]
        # runner-up for confidence margin
        s2, mode2, k2 = cands[1]
        if mode == 'plain':
            dec = enc.astype(np.uint8)
        elif mode == '+1':
            dec = (enc ^ ((rp + k) & 0xFF)).astype(np.uint8)
        else:
            dec = (enc ^ ((rm + k) & 0xFF)).astype(np.uint8)
        out[f0:f0 + sz] = dec
        results.append({'off': f0, 'mode': mode, 'k': k, 'score': round(float(s), 3),
                        'alt': [mode2, k2, round(float(s2), 3)]})
        if f0 % (CHUNK * 8) == 0:
            print(f'0x{f0:08X} {mode} K={k:#04x} s={s:.3f} (alt {mode2} {k2:#04x} {s2:.3f})')

    out.tofile(OUT / 'global-metadata.decrypted.dat')
    (OUT / 'chunk_map.json').write_text(json.dumps(results))
    lo = [r for r in results if r['score'] < 0.55]
    print(f'\nwrote {OUT / "global-metadata.decrypted.dat"}')
    print(f'low-confidence chunks (<0.55): {len(lo)} of {len(results)}')
    for r in lo[:20]:
        print(f"  0x{r['off']:08X} {r['mode']} K={r['k']:#04x} s={r['score']}")


if __name__ == '__main__':
    sys.exit(main())
