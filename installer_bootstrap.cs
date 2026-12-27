using System;
using System.IO;
using System.IO.Compression;
using System.Diagnostics;
using System.Reflection;
using System.Windows.Forms;

internal static class CueRoveSetup {
    [STAThread]
    private static int Main(string[] args) {
        bool extractOnly = args.Length == 2 && args[0] == "--extract-only";
        string folder = extractOnly ? Path.GetFullPath(args[1]) : Path.Combine(Path.GetTempPath(), "cuerove-setup-" + Guid.NewGuid().ToString("N"));
        try {
            if (Directory.Exists(folder) && Directory.GetFileSystemEntries(folder).Length != 0) throw new InvalidOperationException("Choose an empty extraction folder.");
            Directory.CreateDirectory(folder);
            using (Stream resource = Assembly.GetExecutingAssembly().GetManifestResourceStream("cuerove.payload"))
            using (ZipArchive archive = new ZipArchive(resource, ZipArchiveMode.Read)) {
                foreach (ZipArchiveEntry entry in archive.Entries) {
                    if (Array.IndexOf(new[]{"CueRove-Source.zip","Install-CueRove.ps1","release_install.py","CueRove-Python.zip","CueRove-Python.json","CueRove.ico","CueRove-Launcher.exe","CueRove-SetupWindow.exe"},entry.FullName)<0) throw new InvalidDataException("Unexpected setup file.");
                    using (Stream input = entry.Open())
                    using (FileStream output = File.Create(Path.Combine(folder, entry.FullName))) input.CopyTo(output);
                }
            }
            if (extractOnly) return 0;
            ProcessStartInfo start = new ProcessStartInfo(Path.Combine(folder,"CueRove-SetupWindow.exe"));
            start.WorkingDirectory = folder; start.UseShellExecute = false; start.CreateNoWindow = true;
            using (Process process = Process.Start(start)) { process.WaitForExit(); return process.ExitCode; }
        } catch (Exception error) {
            if (!extractOnly) MessageBox.Show(error.Message, "CueRove setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        } finally {
            if (!extractOnly && folder.StartsWith(Path.Combine(Path.GetTempPath(), "cuerove-setup-"), StringComparison.OrdinalIgnoreCase)) {
                try { Directory.Delete(folder, true); } catch { }
            }
        }
    }
}
