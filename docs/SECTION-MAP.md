# Section map — Dec-11 build (Unity 6000.0.67f1, il2cpp metadata v31)

File: `global-metadata.dat` — 41,451,940 bytes, EOF `0x27881A4`.
Scrambled header occupies `0x0–0x14F`; the rebuilt file overwrites `0x0–0xFF`
with a canonical 256-byte v31 header (`0xFAB11BAF` + version 31 + 31 pairs)
and leaves `0x100–0x14F` as padding.

All offsets/sizes below are the verified physical layout — every extent
exactly equals a u32 in the decrypted scrambled header.

| canonical section | offset | size | notes |
|---|---|---|---|
| stringLiteral | `0x150` | `0x6FA90` | s6 encrypted region; 57,170 × 8B |
| stringLiteralData | `0x6FBE0` | `0x1F6FD8` | s7 encrypted |
| string | `0x266BB8` | `0x87BD8C` | s1 encrypted; the string heap |
| events | `0xAE2944` | `0x6528` | 1,079 × 24B; declared anchor is −0x14 into rec[0] |
| properties | `0xAE8E6C` | `0xE9A5C` | s5 encrypted; 47,851 × 20B |
| methods | `0xBD28C8` | `0xBE91E8` | s3 encrypted; **346,922 × 36B exactly** |
| parameterDefaultValues | `0x17BBAB0` | `0x1BBB8` | 12B records |
| fieldDefaultValues | `0x17D7668` | `0x68778` | 12B records |
| fieldAndParameterDefaultValueData | `0x183FDE0` | `0x6F718` | raw byte blob |
| fieldMarshaledSizes | `0x18AF4F8` | `0x25110` | 12B `{typeIdx,size,fieldIdx}` |
| parameters | `0x18D4608` | `0x40FD40` | 354,928 × 12B; 0x08-token lane0 |
| fields | `0x1CE4348` | `0x1F776C` | s4 encrypted; 171,849 × 12B |
| genericParameters | `0x1EDBAB4` | `0x38080` | |
| genericParameterConstraints | `0x1F13B34` | `0x3410` | |
| genericContainers | `0x1F16F44` | `0x1FE50` | size == header u32[0] |
| nestedTypes | `0x1F36D94` | `0xE7B0` | |
| interfaces | `0x1F45544` | `0xFCDC` | |
| vtableMethods | `0x1F55220` | `0x1B340C` | 445,699 i32 indices |
| interfaceOffsets | `0x210862C` | `0x507E8` | |
| typeDefinitions | `0x2158E14` | `0x335C18` | **38,249 × 88B** |
| images | `0x248EA2C` | `0x2260` | 220 × 40B canonical Il2CppImageDefinition |
| assemblies | `0x2490C8C` | `0x3700` | s2 encrypted; 220 × 64B canonical asmDef (16B head + 48B AssemblyName, hash alg lane = 0x8004 CALG_SHA1) |
| fieldRefs | `0x249438C` | `0x5070` | 2,574 × 8B `{typeIndex,fieldIndex}` |
| referencedAssemblies | `0x24993FC` | `0x18A8` | 1,578 × i32; == Σ asm.refAsmCount |
| attributeData | `0x249ACA4` | `0x1DC9F0` | serialized blob |
| attributeDataRange | `0x2677694` | `0xC6BC8` | 101,753 × 8B `{token,offset}`, max offset = attrData size − 1 |
| unresolvedVirtualCallParameterTypes | `0x273E25C` | `0x294AC` | 42,283 × i32 == Σ ranges.count |
| unresolvedVirtualCallParameterRanges | `0x2767708` | `0x1D2B8` | 14,935 × 8B `{start,count}` cumulative |
| windowsRuntimeTypeNames | `0x27849C0` | `0` | empty |
| windowsRuntimeStrings | `0x27849C0` | `0` | empty |
| exportedTypeDefinitions | `0x27849C0` | `0x37E4` | 3,577 × i32 typeDefIndexes |

Beebyte extras (unreferenced dead space after rebuild):
- ~199 × 36B method-shaped alias records inside the tail of the methods region
- ~10 spare u32 fields in the scrambled header beyond the canonical 31 pairs

Sections absent by v31 spec (not breakage): rgctxEntries, metadataUsageLists,
metadataUsagePairs, attributesInfo, attributesTypes.
