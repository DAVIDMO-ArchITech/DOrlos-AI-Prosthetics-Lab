using System.IO;
using System.Text.Json;
using System.Text.RegularExpressions;
using Microsoft.Win32;

namespace AIProstheticsLab;

/// <summary>A serial port Windows knows about, with the USB IDs of the device behind it.</summary>
public sealed record SerialPortInfo(string Port, string? Vid, string? Pid, string? Board, int Score)
{
    public string Label => Board is null
        ? (Vid is null ? $"{Port}  (serial port)" : $"{Port}  (USB {Vid}:{Pid}, not in the board list)")
        : $"{Port}  ({Board})";
}

/// <summary>Finds serial ports and guesses which ones are hand controllers, using boards.json.
/// The guess only orders the list; the firmware handshake decides.</summary>
public static class Usb
{
    sealed record Rule(string Name, Regex Vid, Regex Pid, int Score);
    static List<Rule>? rules;
    static readonly Regex Ids = new(@"VID_([0-9A-F]{4}).PID_([0-9A-F]{4})", RegexOptions.IgnoreCase);

    static List<Rule> Rules()
    {
        if (rules != null) return rules;
        rules = new();
        try
        {
            var path = Path.Combine(AppContext.BaseDirectory, "boards.json");
            using var doc = JsonDocument.Parse(File.ReadAllText(path));
            foreach (var b in doc.RootElement.GetProperty("boards").EnumerateArray())
                rules.Add(new Rule(b.GetProperty("name").GetString() ?? "board",
                    new Regex(b.GetProperty("vid").GetString() ?? "^$", RegexOptions.IgnoreCase),
                    new Regex(b.GetProperty("pid").GetString() ?? ".*", RegexOptions.IgnoreCase),
                    b.TryGetProperty("score", out var s) ? s.GetInt32() : 1));
        }
        catch { /* no list: every port is still offered */ }
        return rules;
    }

    public static void ReloadRules() => rules = null;

    /// <summary>Ports present right now, likeliest hand controllers first.</summary>
    public static List<SerialPortInfo> Ports()
    {
        var present = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        using (var comm = Registry.LocalMachine.OpenSubKey(@"HARDWARE\DEVICEMAP\SERIALCOMM"))
            if (comm != null)
                foreach (var name in comm.GetValueNames())
                    if (comm.GetValue(name) is string port) present.Add(port);

        var ids = new Dictionary<string, (string vid, string pid)>(StringComparer.OrdinalIgnoreCase);
        foreach (var bus in new[] { "USB", "FTDIBUS" })
        {
            using var root = Registry.LocalMachine.OpenSubKey($@"SYSTEM\CurrentControlSet\Enum\{bus}");
            if (root == null) continue;
            foreach (var dev in root.GetSubKeyNames())
            {
                var m = Ids.Match(dev);
                if (!m.Success) continue;
                using var devKey = root.OpenSubKey(dev);
                if (devKey == null) continue;
                foreach (var inst in devKey.GetSubKeyNames())
                {
                    using var p = devKey.OpenSubKey($@"{inst}\Device Parameters");
                    if (p?.GetValue("PortName") is string port && present.Contains(port))
                        ids[port] = (m.Groups[1].Value.ToUpperInvariant(), m.Groups[2].Value.ToUpperInvariant());
                }
            }
        }

        var list = new List<SerialPortInfo>();
        foreach (var port in present)
        {
            if (ids.TryGetValue(port, out var id))
            {
                var rule = Rules().Where(r => r.Vid.IsMatch(id.vid) && r.Pid.IsMatch(id.pid)).OrderByDescending(r => r.Score).FirstOrDefault();
                list.Add(new SerialPortInfo(port, id.vid, id.pid, rule?.Name, rule?.Score ?? 0));
            }
            else list.Add(new SerialPortInfo(port, null, null, null, -1));   // built-in or Bluetooth port
        }
        return list.OrderByDescending(p => p.Score).ThenBy(p => p.Port.Length).ThenBy(p => p.Port).ToList();
    }
}
