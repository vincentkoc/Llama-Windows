using LlamaApp.Llama;

foreach (var scenario in new[] { "broken-main", "broken-sidecar", "locked-main", "locked-sidecar" })
{
    var root = Path.Combine(Path.GetTempPath(), "import-probe-" + Guid.NewGuid().ToString("N"));
    var sourceDir = Path.Combine(root, "source");
    var models = Path.Combine(root, "models");
    var main = Path.Combine(sourceDir, "model.gguf");
    var sidecar = Path.Combine(sourceDir, "mmproj-model.gguf");
    var directory = scenario.EndsWith("sidecar");
    var oldMain = directory ? Path.Combine(models, "model", "model.gguf") : Path.Combine(models, "model.gguf");
    var oldBytes = new byte[] { 1, 2, 3, 4 };
    FileStream? locked = null;
    try
    {
        Directory.CreateDirectory(sourceDir);
        Directory.CreateDirectory(Path.GetDirectoryName(oldMain)!);
        File.WriteAllBytes(oldMain, oldBytes);
        File.WriteAllBytes(main, new byte[512]);
        if (directory) File.WriteAllBytes(sidecar, new byte[256]);
        var damaged = directory ? sidecar : main;
        if (scenario.StartsWith("broken"))
        {
            File.Delete(damaged);
            File.CreateSymbolicLink(damaged, Path.Combine(root, "missing.gguf"));
        }
        else
        {
            locked = new FileStream(damaged, FileMode.Open, FileAccess.ReadWrite, FileShare.None);
        }
        var outcome = "success";
        try { LocalModelImport.Import(main, models); }
        catch (Exception ex) { outcome = ex.GetType().Name; }
        locked?.Dispose();
        locked = null;
        Console.WriteLine($"PROBE {scenario} sourceExists={File.Exists(damaged)} outcome={outcome} oldExists={File.Exists(oldMain)} oldUnchanged={(File.Exists(oldMain) && File.ReadAllBytes(oldMain).SequenceEqual(oldBytes))}");
    }
    finally
    {
        locked?.Dispose();
        Directory.Delete(root, true);
    }
}
