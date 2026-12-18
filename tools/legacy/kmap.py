#!/usr/bin/env python3
# language: Python, file: kmap.py, target: VRChat global-metadata.dat (Dec-11 build)
# Ramp-key scanner: per window, try K in 0..255 for plain[f]=enc[f]^((f+K)&0xFF),
# score by plaintext likelihood. Outputs K-map JSON + best-K preview.
import json
import sys
from pathlib import Path

import numpy as np

GMD = Path(r"C:\Program Files (x86)\Steam\steamapps\common\VRChat\VRChat_Data\il2cpp_data\Metadata\global-metadata.dat")
OUT = Path(r"out")

WINDOW = 0x10000          # 64 KB
PREVIEW = 96              # bytes of best-K decode shown per window


def score_block(dec: np.ndarray) -> float:
    # plaintext likelihood: printable ASCII or NUL-heavy struct data
    printable = np.count_nonzero((dec >= 0x20) & (dec < 0x7F))
    zeros = np.count_nonzero(dec == 0)
    return (printable + zeros) / dec.size


def best_k_for_window(enc: np.ndarray, f0: int) -> tuple[int, float, np.ndarray]:
    n = enc.size
    pos = (np.arange(n, dtype=np.uint32) + f0) & 0xFF  # (f) low byte
    best_k, best_s, best_d = 0, -1.0, None
    for k in range(256):
        key = ((pos + k) & 0xFF).astype(np.uint8)
        dec = enc ^ key
        s = score_block(dec)
        if s > best_s:
            best_s, best_k, best_d = s, k, dec
    return best_k, best_s, best_d


def main() -> None:
    data = np.fromfile(GMD, dtype=np.uint8)
    OUT.mkdir(parents=True, exist_ok=True)
    kmap = []
    print(f"file {len(data):,} bytes, window {WINDOW:#x}")
    for f0 in range(0, len(data), WINDOW):
        enc = data[f0:f0 + WINDOW]
        k, s, dec = best_k_for_window(enc, f0)
        prev = bytes(dec[:PREVIEW])
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in prev)
        kmap.append({"off": f0, "k": k, "score": round(s, 4)})
        if f0 % (WINDOW * 4) == 0 or s > 0.75:
            print(f"0x{f0:08X}  K=0x{k:02X}  score={s:.3f}  |{asc[:64]}|")
    (OUT / "kmap.json").write_text(json.dumps(kmap, indent=1))
    print(f"wrote {OUT/'kmap.json'} ({len(kmap)} windows)")


if __name__ == "__main__":
    sys.exit(main())
