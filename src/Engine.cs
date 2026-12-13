using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.Json;
using System.Windows;

namespace AIProstheticsLab;

/// <summary>Runs engine/hand_lab.py --serve and exchanges JSON lines with it.</summary>
public sealed class Engine : IDisposable
{
    Process? proc;
    public event Action<JsonElement>? Message;
    public event Action<string>? Exited;
    public string? Python { get; private set; }
    public string? PythonVersion { get; private set; }
    public bool Running => proc is { HasExited: false };

    /// <summary>The folder the exe sits in. A single-file release unpacks itself to a temp folder, so AppContext.BaseDirectory
    /// is not where the engine and boards.json were shipped.</summary>
    public static string AppDir => Path.GetDirectoryName(Environment.ProcessPath) ?? AppContext.BaseDirectory;

    public static string EngineDir
    {
        get
        {
            var here = Path.Combine(AppDir, "engine");
            if (File.Exists(Path.Combine(here, "hand_lab.py"))) return here;
            // running from the source tree
            var dir = new DirectoryInfo(AppDir);
            while (dir != null && !File.Exists(Path.Combine(dir.FullName, "engine", "hand_lab.py"))) dir = dir.Parent;
            return dir == null ? here : Path.Combine(dir.FullName, "engine");
        }
    }

    /// <summary>Finds Python 3.10 or newer: the py launcher first, then python on PATH.</summary>
    public static (string exe, string prefix, string version)? FindPython()
    {
        foreach (var (exe, prefix) in new[] { ("py", "-3 "), ("python", ""), ("python3", "") })
        {
            try
            {
                var psi = new ProcessStartInfo(exe, prefix + "-c \"import sys;print('%d.%d.%d'%sys.version_info[:3])\"")
                { RedirectStandardOutput = true, RedirectStandardError = true, UseShellExecute = false, CreateNoWindow = true };
                using var p = Process.Start(psi)!;
                var v = p.StandardOutput.ReadToEnd().Trim();
                if (!p.WaitForExit(8000) || p.ExitCode != 0) continue;
                var parts = v.Split('.');
                if (parts.Length >= 2 && int.Parse(parts[0]) == 3 && int.Parse(parts[1]) >= 10) return (exe, prefix, v);
            }
            catch { }
        }
        return null;
    }

    public static bool HasModule(string exe, string prefix, string module)
    {
        try
        {
            var psi = new ProcessStartInfo(exe, prefix + $"-c \"import {module}\"") { UseShellExecute = false, CreateNoWindow = true, RedirectStandardError = true };
            using var p = Process.Start(psi)!;
            p.StandardError.ReadToEnd();
            return p.WaitForExit(15000) && p.ExitCode == 0;
        }
        catch { return false; }
    }

    public bool Start(out string error)
    {
        error = "";
        var py = FindPython();
        if (py == null) { error = "Python 3.10 or newer was not found. Install it from python.org, then restart the app."; return false; }
        Python = py.Value.exe + (py.Value.prefix.Length > 0 ? " " + py.Value.prefix.Trim() : "");
        PythonVersion = py.Value.version;
        var psi = new ProcessStartInfo(py.Value.exe, py.Value.prefix + "-u hand_lab.py --serve")
        {
            WorkingDirectory = EngineDir, UseShellExecute = false, CreateNoWindow = true,
            RedirectStandardInput = true, RedirectStandardOutput = true, RedirectStandardError = true,
            StandardOutputEncoding = Encoding.UTF8, StandardInputEncoding = new UTF8Encoding(false)
        };
        psi.Environment["PYTHONIOENCODING"] = "utf-8";
        try { proc = Process.Start(psi); }
        catch (Exception e) { error = e.Message; return false; }
        if (proc == null) { error = "The engine did not start."; return false; }
        var p = proc;
        var errors = new StringBuilder();
        new Thread(() =>
        {
            string? line;
            while ((line = p.StandardOutput.ReadLine()) != null)
            {
                JsonElement msg;
                try { msg = JsonDocument.Parse(line).RootElement.Clone(); }
                catch { continue; }
                Application.Current?.Dispatcher.BeginInvoke(() => Message?.Invoke(msg));
            }
            p.WaitForExit();
            var text = errors.ToString().Trim();
            Application.Current?.Dispatcher.BeginInvoke(() => Exited?.Invoke(text.Length > 600 ? text[^600..] : text));
        }) { IsBackground = true, Name = "engine-out" }.Start();
        new Thread(() =>
        {
            string? line;
            while ((line = p.StandardError.ReadLine()) != null) lock (errors) errors.AppendLine(line);
        }) { IsBackground = true, Name = "engine-err" }.Start();
        return true;
    }

    public void Send(object command)
    {
        if (!Running) return;
        try
        {
            proc!.StandardInput.WriteLine(JsonSerializer.Serialize(command));
            proc.StandardInput.Flush();
        }
        catch (IOException) { }
    }

    public void Dispose()
    {
        if (!Running) return;
        Send(new { cmd = "quit" });
        if (!proc!.WaitForExit(1500)) try { proc.Kill(true); } catch { }
    }
}
