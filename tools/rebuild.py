#!/usr/bin/env python3
"""rebuild.py — write a canonical il2cpp metadata v31 header over the
scrambled one, producing a file stock LibCpp2IL/Cpp2IL can parse.

Every section body is already canonical-format (encryption touched bytes,
not layouts), so nothing moves: we just overwrite the first 0x100 bytes.

The SECTION_MAP below is the verified physical layout of the Dec-11 build
(41,451,940 bytes). For other builds, re-derive offsets with
tile_sections.py + content identification, then update the map.

Usage:
    python rebuild.py <decrypted.dat> <rebuilt.dat>
"""
import struct
import sys

# canonical v31 section order — 31 (offset, size) pairs
ORDER = [
    "stringLiteral", "stringLiteralData", "string",
    "events", "properties", "methods",
    "parameterDefaultValues", "fieldDefaultValues",
    "fieldAndParameterDefaultValueData", "fieldMarshaledSizes",
    "parameters", "fields", "genericParameters",
    "genericParameterConstraints", "genericContainers",
    "nestedTypes", "interfaces", "vtableMethods", "interfaceOffsets",
    "typeDefinitions", "images", "assemblies", "fieldRefs",
    "referencedAssemblies", "attributeData", "attributeDataRange",
    "unresolvedVirtualCallParameterTypes",
    "unresolvedVirtualCallParameterRanges",
    "windowsRuntimeTypeNames", "windowsRuntimeStrings",
    "exportedTypeDefinitions",
]

# verified physical layout — Dec-11 build (see docs/SECTION-MAP.md)
SECTION_MAP = {
    "stringLiteral":                        (0x00000150, 0x0006FA90),
    "stringLiteralData":                    (0x0006FBE0, 0x001F6FD8),
    "string":                               (0x00266BB8, 0x0087BD8C),
    "events":                               (0x00AE2944, 0x00006528),
    "properties":                           (0x00AE8E6C, 0x000E9A5C),
    "methods":                              (0x00BD28C8, 0x00BE91E8),
    "parameterDefaultValues":               (0x017BBAB0, 0x0001BBB8),
    "fieldDefaultValues":                   (0x017D7668, 0x00068778),
    "fieldAndParameterDefaultValueData":    (0x0183FDE0, 0x0006F718),
    "fieldMarshaledSizes":                  (0x018AF4F8, 0x00025110),
    "parameters":                           (0x018D4608, 0x0040FD40),
    "fields":                               (0x01CE4348, 0x001F776C),
    "genericParameters":                    (0x01EDBAB4, 0x00038080),
    "genericParameterConstraints":          (0x01F13B34, 0x00003410),
    "genericContainers":                    (0x01F16F44, 0x0001FE50),
    "nestedTypes":                          (0x01F36D94, 0x0000E7B0),
    "interfaces":                           (0x01F45544, 0x0000FCDC),
    "vtableMethods":                        (0x01F55220, 0x001B340C),
    "interfaceOffsets":                     (0x0210862C, 0x000507E8),
    "typeDefinitions":                      (0x02158E14, 0x00335C18),
    "images":                               (0x0248EA2C, 0x00002260),
    "assemblies":                           (0x02490C8C, 0x00003700),
    "fieldRefs":                            (0x0249438C, 0x00005070),
    "referencedAssemblies":                 (0x024993FC, 0x000018A8),
    "attributeData":                        (0x0249ACA4, 0x001DC9F0),
    "attributeDataRange":                   (0x02677694, 0x000C6BC8),
    "unresolvedVirtualCallParameterTypes":  (0x0273E25C, 0x000294AC),
    "unresolvedVirtualCallParameterRanges": (0x02767708, 0x0001D2B8),
    "windowsRuntimeTypeNames":              (0x027849C0, 0x00000000),
    "windowsRuntimeStrings":                (0x027849C0, 0x00000000),
    "exportedTypeDefinitions":              (0x027849C0, 0x000037E4),
}


def rebuild(data: bytearray, sections: dict) -> bytes:
    hdr = struct.pack("<II", 0xFAB11BAF, 31)
    for name in ORDER:
        off, size = sections.get(name, (0, 0))
        hdr += struct.pack("<iI", off, size)
    assert len(hdr) == 0x100            # 8 + 31*8 = 256-byte header
    data[:len(hdr)] = hdr               # overwrite scrambled header in place
    return bytes(data)


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 1
    data = bytearray(open(sys.argv[1], "rb").read())
    out = rebuild(data, SECTION_MAP)
    open(sys.argv[2], "wb").write(out)
    # sanity: every declared extent must be in-bounds
    assert all(0x100 <= o and o + s <= len(out)
               for o, s in SECTION_MAP.values())
    print(f"wrote {sys.argv[2]} ({len(out)} bytes)")
    print("validate: dotnet run --project validate/CppCheck -- <rebuilt.dat>")
    return 0


if __name__ == "__main__":
    sys.exit(main())
