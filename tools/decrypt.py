#!/usr/bin/env python3
"""decrypt.py — full decryptor for the Beebyte-scrambled global-metadata.dat
(Dec-11 build, Unity 6000.0.67f1, metadata v31).

Algorithm recovered from the decryptor at GameAssembly.dll RVA 0xBFCB60:

  header (336 bytes):
      key[q] = (0x5E - q) & 0xFF          slope-1 position ramp

  seven data sections:
      positive-slope:  key[i] = (i + size_lo - 0x6C) & 0xFF
      negative-slope:  key[i] = (i - size_lo + 0x6C) & 0xFF

  where size_lo is the low byte of the section's own size field in the
  (decrypted, shuffled) header, and each section's bytes are stored at
  `declared_offset + delta` — the runtime applies the same delta at every
  access site.

Everything outside these eight regions is already plaintext on disk.

Usage:
    python decrypt.py <encrypted.dat> <decrypted.dat>
"""
import sys

HEADER_SIZE = 0x150  # 336 bytes on this build (was 0x148 in June — rotates)

# (size field offset in header, offset field in header, src delta, slope sign)
SECTIONS = [
    (0x114, 0x18,  +0x2C, +1),   # s1  string heap
    (0xC0,  0xE8,  -0x3C, -1),   # s2  assemblies (220 x 64B records)
    (0x64,  0xC8,  -0x3C, -1),   # s3  methods
    (0xEC,  0x7C,  -0x28, +1),   # s4  fields
    (0x08,  0xF8,  -0x3C, +1),   # s5  properties
    (0x38,  0x120, -0x2C, -1),   # s6  stringLiteral table
    (0x11C, 0x6C,  +0x20, -1),   # s7  stringLiteralData
]


def decrypt(data: bytearray) -> bytearray:
    # header: slope-(-1) ramp seeded at 0x5E
    for q in range(HEADER_SIZE):
        data[q] ^= (0x5E - q) & 0xFF

    def hdr_u32(ofs: int) -> int:
        return int.from_bytes(data[ofs:ofs + 4], "little")

    for size_ofs, src_ofs, delta, sign in SECTIONS:
        size = hdr_u32(size_ofs)
        src = hdr_u32(src_ofs) + delta          # physical = declared + delta
        size_lo = size & 0xFF
        for i in range(size):
            data[src + i] ^= (i + sign * size_lo - sign * 0x6C) & 0xFF
    return data


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    data = bytearray(open(sys.argv[1], "rb").read())
    decrypt(data)
    open(sys.argv[2], "wb").write(bytes(data))
    print(f"wrote {sys.argv[2]} ({len(data)} bytes)")
    print("next: python rebuild.py <decrypted.dat> <rebuilt.dat>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
