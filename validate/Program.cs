// CppCheck — parse a rebuilt global-metadata.dat with LibCpp2IL dev.
//
//   dotnet run -p . -- /path/to/global-metadata.rebuilt.dat
//
// Note: convenience properties like assembly .Name require LibCpp2IL's
// internal context init — use raw index fields (nameIndex etc.) and
// md.GetStringFromIndex() instead, or the property will throw
// "OwningContext has not been initialized" (that's an API detail, not
// corrupt data).
using System;
using System.IO;
using System.Linq;
using LibCpp2IL.Metadata;
using AssetRipper.Primitives;

class P {
    static string S(Il2CppMetadata md, int idx) => md.GetStringFromIndex(idx);

    static int Main(string[] args) {
        var path = args.Length > 0 ? args[0] : "global-metadata.rebuilt.dat";
        var bytes = File.ReadAllBytes(path);
        var md = Il2CppMetadata.ReadFrom(bytes, new UnityVersion(6000, 0, 67));

        Console.WriteLine("== counts ==");
        Console.WriteLine($"  assemblies {md.AssemblyDefinitions.Length}");
        Console.WriteLine($"  images     {md.imageDefinitions.Length}");
        Console.WriteLine($"  typeDefs   {md.typeDefs.Length}");
        Console.WriteLine($"  methods    {md.methodDefs.Length}");
        Console.WriteLine($"  fields     {md.fieldDefs.Length}");
        Console.WriteLine($"  params     {md.parameterDefs.Length}");
        Console.WriteLine($"  props      {md.propertyDefs.Length}");
        Console.WriteLine($"  events     {md.eventDefs.Length}");
        Console.WriteLine($"  strLits    {md.stringLiterals.Length}");
        Console.WriteLine($"  fieldRefs  {md.fieldRefs.Length}");
        Console.WriteLine($"  refAsm     {md.referencedAssemblies.Length}");
        Console.WriteLine($"  exported   {md.exportedTypeDefinitions.Length}");

        Console.WriteLine("== assemblies (raw nameIndex) ==");
        foreach (var a in md.AssemblyDefinitions.Take(12))
            Console.WriteLine($"  [{a.ImageIndex}] {S(md, a.AssemblyName.nameIndex)} refs={a.ReferencedAssemblyCount}");

        Console.WriteLine("== images ==");
        foreach (var im in md.imageDefinitions.Take(6))
            Console.WriteLine($"  {S(md, im.nameIndex)} asm={im.assemblyIndex} types={im.typeCount}");

        Console.WriteLine("== typedefs (shallow + deep) ==");
        foreach (var t in md.typeDefs.Take(8))
            Console.WriteLine($"  {S(md, t.NamespaceIndex)}.{S(md, t.NameIndex)}");
        foreach (var t in md.typeDefs.Skip(30000).Take(4))
            Console.WriteLine($"  {S(md, t.NamespaceIndex)}.{S(md, t.NameIndex)}");

        return 0;
    }
}
