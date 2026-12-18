# Cracking VRChat's encrypted global-metadata.dat

*The December build ships a 41MB metadata blob with no magic, no version, a shuffled header, and seven XOR-encrypted sections. Here's how we got from that to a file LibCpp2IL parses without a single error, including the parts that didn't work, because that's most of what actually happened.*

---

## What we're even talking about

Quick context for anyone outside the il2cpp bubble. Unity's il2cpp backend compiles your C# all the way down to native x64. What's left of the managed world lives in two places: the machine code in `GameAssembly.dll`, and a metadata file, `global-metadata.dat`, that describes every type, method, field, and property as a set of binary tables. No IL bytecode survives anywhere. If you want to generate interop assemblies, dump the game's types, or do any static analysis at all, you need that metadata file.

VRChat's December build (Unity 6000.0.67f1, il2cpp metadata format v31) ships one protected with Beebyte's custom scheme:

- no `0xFAB11BAF` magic at offset 0; the first dword is `0x5b5da30e`, garbage
- no readable header at all, even after you get past the missing magic
- seven of the ~30 data sections XOR-encrypted, the rest plaintext
- most identifier names compile-time-renamed to garbage like `ÌÌÍÎ` on top of everything

Cpp2IL can't read it. Il2CppInspectorRedux can't read it; there's literally an issue in their tracker that amounts to "the metadata is encrypted, sorry." The last public crack of this scheme was for the June build, and VRChat rotates the constants every build, so every existing writeup is stale the moment it ships.

We cracked the December build. This is the writeup.

---

## Finding the decryptor in 13 megabytes of code

`GameAssembly.dll` is 257MB on disk. The section layout is worth internalizing if you ever do this yourself:

```
.text    12.7 MB    runtime infrastructure: loader, metadata init, VM
il2cpp   173 MB     generated game code, 346k methods of x64
.rdata   40 MB      constants, type structures
.data    12.7 MB    globals
```

The generated game code is a haystack you never want to scan. But the metadata decryptor is runtime infrastructure, not generated code, so it lives in the comparatively tiny `.text`. That's the first filter.

The second filter is the algorithm's shape. Whatever the constants rotate to, the old pseudocode said the header decryption is a SIMD loop, and certain instruction combinations barely exist in normal compiled code. We picked the `packuswb xmm0, xmm0` chain: three of them in a row, which is how you saturate-pack two qword lanes down to bytes. Its byte encoding is `66 0F 67 C0`.

Scanning 12.7MB of `.text` for three consecutive repetitions within a 12-byte window:

```
packuswb xmm0,xmm0 x3 consecutive hits in .text: 4
  rva 0xBFCD5C
  rva 0xBFCD97
  rva 0xBFCDD1
  rva 0xBFCE0F
```

Four hits in thirteen megabytes, and all four are within 0xB4 bytes of each other. They're not four different functions; they're the four unrolled blocks of one loop. The scan doesn't just find the decryptor, it finds it with zero noise. In practice this is the whole trick: you don't need to understand 13MB of code, you need one byte pattern that can't occur anywhere else.

The function containing those hits runs from RVA `0xBFCB60` to about `0xBFD1F0`, roughly 1.6KB. That's the entire decryptor: filename construction, file loading, header keystream loop, and seven alloc-copy-XOR blocks, one per encrypted section.

---

## The algorithm, verified against the silicon

### The header: all that SSE machinery for a subtraction

The header loop is a piece of work. Per iteration it processes 8 bytes as four 2-byte pairs, and for each pair:

```nasm
movq       xmm0, rax          ; byte position, as a 64-bit lane
punpcklqdq xmm0, xmm0         ; duplicate into both qwords:      (p, p)
paddq      xmm0, xmm2         ; add constant lanes {0, 1}:       (p+0, p+1)
andps      xmm0, xmm3         ; mask with 0xFF per qword
packuswb   xmm0, xmm0         ; \
packuswb   xmm0, xmm0         ;  | saturate-pack qwords down to 2 bytes
packuswb   xmm0, xmm0         ; /
psubb      xmm1, xmm0         ; subtract keystream bytes from seed
xorps      xmm1, xmm0         ; ...into the encrypted word
```

Constants out of `.rdata`: the paddq constant is qwords `{0, 1}`, the mask is `0xFF` per lane, and the seed is `0x5E` broadcast across all sixteen bytes, of which the code only ever reads the first two, because it processes a 2-byte pair at a time.

Unroll the lane math and the whole keystream collapses to:

```
key[q] = (0x5E - q) & 0xFF        for q in 0..335
```

A slope-−1 ramp seeded at 0x5E. Sixteen bytes of SIMD constants, four unrolled blocks, packed-lane arithmetic, all to compute a subtraction. Before anyone asks: yes, we tried brute-forcing simple position keys first, and it got nowhere, because the keys count *down* from 0x5E rather than up from a magic-anchored constant, and there are no magic bytes in this build to anchor on anyway (more on that in a minute). The loop bound in the binary is `cmp rax, 0x150`; the December header is **336 bytes**, up from 328 in June. Even the header size rotates.

Verification, because nothing in this writeup is unverified: applying that keystream to the raw file's first 336 bytes, the very first dword decrypts to `0x0001FE50`, a plausible size field, and the decrypted output is byte-for-byte identical to what we'd already produced through the empirical scanner. Two independent paths, same bytes.

### The seven sections: position ramps with a per-section twist

Each encrypted section gets the same treatment: allocate `size` bytes, memcpy out of the file image, then XOR in place. The XOR key loops come in exactly two flavors, and the compiler emitted visibly different code for each:

```nasm
; positive-slope sections:
lea   eax, [rcx - 0x6c]        ; i - 0x6C
add   al, byte [rdi + size]    ; + (size & 0xFF)
xor   [rcx + rsi], al

; negative-slope sections:
movzx eax, cl                  ; i (low byte)
sub   al, byte [rdi + size]    ; - (size & 0xFF)
add   al, 0x6c                 ; + 0x6C
xor   [rcx + rsi], al
```

So per byte `i` of a section:

```
positive:  key = (i + size_lo - 0x6C) & 0xFF
negative:  key = (i - size_lo + 0x6C) & 0xFF
```

The key depends on the section's own size (low byte), which is a cute self-referential touch: you can't even precompute the keystream until you've parsed the header correctly. The seven sections each use different header fields for their size and source offset, plus a small constant delta applied to the source:

```python
# (size field in header, offset field in header, src delta, slope)
SECTIONS = [
    (0x114, 0x18,  +0x2C, +1),   # string heap, biggest encrypted blob
    (0xC0,  0xE8,  -0x3C, -1),   # assemblies
    (0x64,  0xC8,  -0x3C, -1),   # methods, 12 megabytes of this one
    (0xEC,  0x7C,  -0x28, +1),   # fields
    (0x08,  0xF8,  -0x3C, +1),   # properties
    (0x38,  0x120, -0x2C, -1),   # stringLiteral table
    (0x11C, 0x6C,  +0x20, -1),   # stringLiteralData
]

def decrypt_section(buf, src, size, sign):
    size_lo = size & 0xFF
    for i in range(size):
        key = (i + sign * size_lo - sign * 0x6C) & 0xFF
        buf[src + i] ^= key
```

Everything else in the file, and that's most of it, around 30 of ~37MB of tables, is plaintext on disk. Never encrypted at all.

End-to-end verification: decrypting the methods section from the raw file using only this spec produces bytes identical to the empirical decrypt, and the first method record's token lane reads `0x06000001`, ECMA method token #1, exactly what should be sitting at the start of that table.

---

## The header is a puzzle box inside the puzzle box

Decrypting the header gives you 84 dwords. And then you stare at them for a while, because:

- **there is no magic.** Not at offset 0, not anywhere in the 336 bytes. The canonical `0xFAB11BAF` simply does not exist in this file.
- **there is no version field** either. June's build had them; December dropped both entirely.
- the field order is **shuffled**. In canonical v31 layout the sections are a fixed sequence of `{offset, size}` pairs; here, the first dword is `0x1FE50`, which we eventually proved is the *size of the genericContainers table*. A size field. At offset zero.

What we could prove, by disassembling the ~99 runtime sites that read the header through its global pointer: **size fields are stored exactly, but offsets are lies.** Every accessor reads a field, adds a small baked constant (each section has its own, magnitude up to about 0x40), and only then uses it as a file offset:

```
physical_start = declared_offset + delta_k
```

One section, events, is even weirder: its declared offset points into the *middle* of its first record, at the token lane, and records are indexed backwards from there with a −0x14 bias. Why? Presumably because making every automated parser wrong in a slightly different way is the point.

### Tiling 41 megabytes without knowing the field order

At this point we had a choice: reverse-engineer all ~40 distinct accessor sites to extract every section's delta (a week of careful capstone work, with the register-copying tricks the compiler plays), or find a shortcut. The shortcut fell out of the constraint structure:

1. the file is fully tiled: sections are contiguous, end to end, from `0x150` to EOF at `0x27881A4`
2. every section's byte-extent must exactly equal **some** dword in the header
3. every section boundary must be within ±0x40 of **some** header dword (the declared offset plus its delta)

Exact 4-byte equality against an 84-entry table is a harsh filter. Almost every gap admits exactly one tiling:

```python
def tile(start, end, hdr_vals, max_delta=0x40):
    """every extent must equal a header u32; every boundary must be
       within +/- max_delta of one."""
    sizes = set(hdr_vals) - {0}
    paths = [[start]]
    while paths:
        path = paths.pop()
        pos = path[-1]
        if pos == end:
            return path                      # complete tiling
        for u32 in hdr_vals:
            for d in range(-max_delta, max_delta + 1):
                nxt = u32 + d
                if pos < nxt <= end and (nxt - pos) in sizes:
                    paths.append(path + [nxt])
    return None
```

The whole file, `0x150` to `0x27881A4`, tiles into 30 contiguous regions with zero gaps and zero overlap. When a constraint solver returns a *unique* answer across 41MB, you stop worrying about whether it's the right answer.

### Naming the sections

Boundaries aren't identities. For that we used content signatures, each one mechanically verified:

**Token lanes.** ECMA-335 tables carry token fields: `0x06xxxxxx` for methods, `0x08` params, `0x04` fields, `0x14` events, `0x17` properties, `0x02` type definitions. They're periodic at the table's stride. Scan each u32 lane of a candidate region for token saturation:

```python
def token_lanes(buf, start, end, stride):
    lanes = {}
    for lane in range(stride // 4):
        vals = [u32(buf, r + lane*4) for r in range(start, end-stride, stride)]
        hits = sum(1 for v in vals if v >> 24 in TOKEN_TYPES)
        lanes[lane] = hits / len(vals)
    return lanes

# parameters region, stride 12:  lane0 -> 1.00   (0x08 token, every record)
# methods region,    stride 36:  lane6 -> 1.00   (0x06 token, every record)
```

When a lane reads 1.00 across hundreds of thousands of consecutive records, you don't really need more evidence. The parameters table alone is 354,928 consecutive records doing this.

**Cumulative cross-references.** Several tables reference each other in ways that must sum exactly. The `unresolvedVirtualCallParameterRanges` table is 14,935 `{start, count}` pairs where each start equals the previous start plus count, verified across all of them, and the type array it indexes into came out to *exactly* 42,283 entries. Not 42,282 or 42,284. The assembly table's `referencedAssemblyStart/Count` pairs sum to exactly 1,578, the length of the referencedAssemblies array. These aren't coincidences you can fake with a wrong layout.

**Strings.** The assembly records have a name index into the string heap. Read them: `Assembly-CSharp`, `VRC.Udon.Wrapper`, `__Generated`. Lane 7 of the same record reads `0x8004`, which is `CALG_SHA1` from the Win32 crypto constants, exactly where the canonical `Il2CppAssemblyNameDefinition` puts its hash algorithm field. When the obfuscator's own data confirms the spec layout, you're done guessing.

---

## The rebuild is almost insulting

After all that, producing the final file is the simplest step of the whole project. Every section body is already in canonical format; the encryption never touched record layouts, just bytes. So the rebuild is: write a correct 256-byte v31 header over the scrambled 336-byte one. Magic, version, 31 `{offset, size}` pairs in spec order. Done. No section moves a single byte.

```python
import struct

ORDER = [  # canonical il2cpp metadata v31 section order, 31 pairs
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

def rebuild(data: bytearray, sections: dict) -> bytes:
    hdr = struct.pack("<II", 0xFAB11BAF, 31)
    for name in ORDER:
        off, size = sections.get(name, (0, 0))
        hdr += struct.pack("<iI", off, size)
    assert len(hdr) == 0x100        # 8 + 31*8 = 256 bytes
    data[:len(hdr)] = hdr
    return bytes(data)
```

The empty windowsRuntime tables get size zero, exactly how Unity itself represents absent tail tables. The sections that don't exist at v31 at all (rgctx entries, metadataUsage pairs, the pre-v29 attributes info) simply aren't in the format, so there's nothing to fake. And the two Beebyte inventions, a 199-record method-alias table pasted after the methods section plus ten-ish spare header fields we never needed to identify, become unreferenced dead space. Nothing that reads the file canonically will ever look at them.

---

## Validation: the moment of truth

The rebuilt file, fed to LibCpp2IL dev with `UnityVersion(6000, 0, 67)`:

```csharp
var bytes = File.ReadAllBytes("global-metadata.rebuilt.dat");
var md = Il2CppMetadata.ReadFrom(bytes, new UnityVersion(6000, 0, 67));

foreach (var t in md.typeDefs.Take(12))
    Console.WriteLine($"{md.GetStringFromIndex(t.NamespaceIndex)}." +
                      $"{md.GetStringFromIndex(t.NameIndex)}");
```

Full read log:

```
Reading image definitions...OK            (220)
Reading assembly definitions...OK         (220)
Reading type definitions...38249 OK
Reading method definitions...OK           (346,922)
Reading method parameter definitions...OK (354,928)
Reading field definitions...OK            (171,849)
Reading property definitions...OK
Reading event definitions...OK
Reading generic containers/parameters/constraints...OK
Reading referenced assemblies...OK        (1,578)
Reading string definitions...OK
Reading exported types...OK               (3,577)
Reading field references...OK             (2,574)
Reading attribute data...OK
PARSED OK, zero errors
```

And the semantic spot check, because a file can parse structurally and still be garbage, resolves real names end to end: `Assembly-CSharp.dll`, `VRCCore-Standalone.dll`, `VRC.SDKBase.VRC_ObjectApi`, constructors with plausible parameter counts, deep type definitions at index 30,000+ all coherent. The `ÌÌÍÎ`-style names you'll see all over the type list are Beebyte's compile-time renames; they're supposed to look like that, and recovering readable names is a separate downstream problem that has nothing to do with the encryption.

The final scorecard, all counts verified against at least two independent constraints each:

| Section | Count × stride |
|---|---|
| methods | 346,922 × 36B |
| parameters | 354,928 × 12B |
| fields | 171,849 × 12B |
| typeDefinitions | 38,249 × 88B |
| properties / events | 47,851 × 20B / 1,079 × 24B |
| images / assemblies | 220 × 40B / 220 × 64B |
| stringLiterals | 57,170 × 8B |
| fieldRefs / referencedAssemblies | 2,574 × 8B / 1,578 × 4B |
| attributeData ranges | 101,753 × 8B |
| uvrParamTypes / Ranges | 42,283 / 14,935 × 8B |
| exportedTypeDefinitions | 3,577 × 4B |
| string heap | ~8.8MB |

---

## What the next build looks like

VRChat will rotate the constants again; they always do. What they can't rotate without real engineering cost:

- the **shape** of the decryptor (SIMD keystream loop + seven alloc-copy-XOR blocks), because it's generated by the protection tool, not hand-written per build
- the **byte pattern** `66 0F 67 C0` ×3 that finds it in one scan
- the **ramp family** of the section ciphers, position XOR with size-seeded keys
- the **tiling constraint**: sizes exact, offsets within ±0x40, everything contiguous

So the per-build cost is: re-scan for the pattern (minutes), re-read the constants out of the disassembly (an hour, maybe), re-run the tiler and validator. The scheme's security margin is basically the effort of the first crack, amortized poorly across builds.

The pipeline end to end:

```
global-metadata.dat          encrypted, scrambled header, no magic
        |
        |  header:  key[q] = (0x5E - q) & 0xFF       (336 bytes)
        |  sections: key[i] = (i +/- size_lo -/+ 0x6C)   (7 sections)
        v
decrypted sections           canonical-format tables, tiled 0x150..EOF
        |
        |  overwrite first 256 bytes with canonical v31 header:
        |  magic 0xFAB11BAF, version 31, 31 offset/size pairs
        v
global-metadata.rebuilt.dat  parses clean in stock LibCpp2IL
        |
        v
Cpp2IL / Il2CppInterop / dumpers: everything downstream just works
```

---

*All numbers in this post were re-verified against the shipped binaries while writing: the scan hit counts, the keystream reproduction, the section sizes, the parse counts. If you find a discrepancy, check your build timestamp; the constants rotate.*
