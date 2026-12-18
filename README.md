# dearmetadata

Tools and notes for decrypting VRChat's Beebyte-scrambled `global-metadata.dat`
(Dec-11 build, Unity 6000.0.67f1, il2cpp metadata v31) back into a file that
stock LibCpp2IL/Cpp2IL parses cleanly.

**WRITEUP.md** is the full story. This README is the quickstart.

## Pipeline

```
encrypted global-metadata.dat
  -> tools/decrypt.py        (header ramp + 7 section ciphers)
  -> tools/tile_sections.py  (recover section boundaries)
  -> tools/rebuild.py        (write canonical v31 header)
  =  global-metadata.rebuilt.dat  (0xFAB11BAF, v31)
  -> validate/               (LibCpp2IL parse check)
```

```sh
pip install -r requirements.txt
python tools/scan_decryptor.py /path/to/GameAssembly.dll
python tools/decrypt.py encrypted.dat decrypted.dat
python tools/rebuild.py decrypted.dat rebuilt.dat
CPP2IL_DIR=/path/to/Cpp2IL dotnet run --project validate -- rebuilt.dat
```

## Layout

- `tools/` — the pipeline: decryptor, section tiler, canonical rebuild
- `tools/legacy/` — the empirical scanners used before the decryptor was
  recovered (per-chunk adaptive key search, K-maps, table probes)
- `research/` — earlier reverse-engineering scripts against the decrypt
  chain in GameAssembly.dll
- `validate/` — minimal LibCpp2IL parse harness (needs a source-built
  LibCpp2IL dev branch; NuGet caps at metadata v29)
- `docs/` — verified section map + the decryptor disassembly
- `WRITEUP.md` — the full writeup

## Verified results (this build)

38,249 type definitions · 346,922 methods · 354,928 parameters ·
171,849 fields · 220 images / assemblies · full LibCpp2IL parse, zero errors.

## Notes

- Per-build constant rotation is expected: header seed, section deltas,
  field offsets all rotate. The fingerprint scan + algorithm shape don't.
- Obfuscated identifier names (`ÌÌÍÎ`-style) are compile-time renames, not
  encryption — recovering them is a separate downstream problem.
