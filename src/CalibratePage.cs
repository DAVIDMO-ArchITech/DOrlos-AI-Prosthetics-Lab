using System.IO;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using Microsoft.Win32;

namespace AIProstheticsLab;

public sealed class FingerCal
{
    public string Name { get; set; } = "";
    public int? Sense { get; set; }
    public int? Motor { get; set; }
    public int Sign { get; set; } = 1;
    public int? Open { get; set; }
    public int? Closed { get; set; }
}

public partial class MainWindow
{
    FingerCal[] cal = Draw.Fingers.Select(n => new FingerCal { Name = n }).ToArray();
    int[]?[] openSnap = new int[]?[5];
    readonly TextBlock[] fingerState = new TextBlock[5];
    readonly TextBlock[] motorState = new TextBlock[5];
    readonly ComboBox[] motorPick = new ComboBox[5];
    readonly Slider[] sliders = new Slider[5];
    readonly TextBlock[] nowText = new TextBlock[5];
    readonly StackPanel poseList = new();
    readonly TextBlock memoryResult = new() { TextWrapping = TextWrapping.Wrap, FontFamily = new FontFamily("Cascadia Mono, Consolas"), FontSize = 12, Margin = new Thickness(0, 8, 0, 0) };
    readonly List<double[]> savedPoses = new();
    TextBlock? profileState;
    bool settingSliders;
    DateTime lastTargetSent;

    static string ProfilePath => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "DOrlos-AI-Prosthetics-Lab", "hand-profile.json");

    bool CanBendForYou => mode is "sim" or "emulator";

    FrameworkElement CalibratePage()
    {
        LoadProfile(ProfilePath, quiet: true);
        var grid = new Grid();
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.2, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(16) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star), MinWidth = 420 });
        grid.Children.Add(Stage());
        var side = new StackPanel();

        // step 1: sensors
        var rows = new StackPanel();
        for (int i = 0; i < 5; i++)
        {
            int f = i;
            fingerState[f] = new TextBlock { VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(4, 8, 0, 0), TextWrapping = TextWrapping.Wrap };
            fingerState[f].SetResourceReference(TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");
            var name = new TextBlock { Text = Draw.Fingers[f], Width = 56, FontWeight = FontWeights.SemiBold, VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(0, 8, 0, 0) };
            var row = new DockPanel();
            var buttons = Row(name, Chip("Open", (_, _) => Capture(f, open: true), "#19C2D1"), Chip("Closed", (_, _) => Capture(f, open: false), "#E5A50A"));
            DockPanel.SetDock(buttons, Dock.Left);
            row.Children.Add(buttons);
            row.Children.Add(fingerState[f]);
            rows.Children.Add(row);
        }
        side.Children.Add(StepCard("#19C2D1", Step(1, "Register each finger's sensor", "#19C2D1"),
            Para("Hold a finger straight and click Open, then bend it all the way and click Closed. The app finds which sense line moved and remembers both readings.", 2),
            Small("Simulated and emulated hands: the app bends the finger for you."),
            rows));

        // step 2: motors
        var mrows = new StackPanel();
        for (int n = 0; n < 5; n++)
        {
            int line = n;
            motorState[line] = new TextBlock { VerticalAlignment = VerticalAlignment.Center, Margin = new Thickness(8, 8, 0, 0), TextWrapping = TextWrapping.Wrap };
            motorState[line].SetResourceReference(TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");
            motorPick[line] = new ComboBox { ItemsSource = new[] { "not used" }.Concat(Draw.Fingers.Select(x => "moves " + x)).ToArray(), SelectedIndex = 0, Width = 128, Margin = new Thickness(0, 8, 8, 0) };
            motorPick[line].SelectionChanged += (_, _) => { if (!settingSliders) AssignMotor(line, motorPick[line].SelectedIndex - 1, null); };
            var lab = new TextBlock { Text = $"M{line + 1}", Width = 30, FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 8, 0, 0), VerticalAlignment = VerticalAlignment.Center };
            var row = new DockPanel();
            var left = Row(lab, Chip("Pulse", (_, _) => engine.Send(new { cmd = "pulse", line, power = 0.4, seconds = 0.3 }), "#F47230", lockWhileBusy: true),
                Chip("Reverse", (_, _) => ReverseMotor(line), "#9887EF"), motorPick[line]);
            DockPanel.SetDock(left, Dock.Left);
            row.Children.Add(left);
            row.Children.Add(motorState[line]);
            mrows.Children.Add(row);
        }
        profileState = Small("");
        side.Children.Add(StepCard("#F47230", Step(2, "Assign the motors", "#F47230"),
            Para("Pulse a motor line: the app watches the sensors and picks the finger that moved, and which way. Change it in the list if it guessed wrong. Use Reverse if a finger straightens when it should curl.", 2),
            mrows,
            Row(Btn("Save profile and use it", (_, _) => SaveProfile(), primary: true), Chip("Start over", (_, _) => ClearProfile(), "#8A8F98")),
            profileState));

        // step 3: drive
        var srows = new StackPanel();
        for (int i = 0; i < 5; i++)
        {
            int f = i;
            sliders[f] = new Slider { Minimum = 0, Maximum = 100, Width = 220, Margin = new Thickness(0, 10, 10, 0), ToolTip = "0 % open, 100 % closed" };
            sliders[f].Foreground = Hex("#338CED");
            sliders[f].ValueChanged += (_, _) => SliderMoved();
            nowText[f] = new TextBlock { Margin = new Thickness(0, 10, 0, 0), Width = 120 };
            nowText[f].SetResourceReference(TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");
            srows.Children.Add(Row(new TextBlock { Text = Draw.Fingers[f], Width = 56, Margin = new Thickness(0, 10, 0, 0) }, sliders[f], nowText[f]));
        }
        var presets = Row(new[] { "Open hand", "Relaxed", "Fist", "Point", "Pinch", "Thumbs up", "Peace sign" }
            .Select(p => (UIElement)Chip(p, (_, _) => Preset(p), "#338CED", lockWhileBusy: true)).ToArray());
        var sequences = Row(new[] { "Finger roll", "Open-close x3", "Count to five", "Wave" }
            .Select(s => (UIElement)Chip("▶ " + s, (_, _) => engine.Send(new { cmd = "sequence", name = s }), "#9887EF", lockWhileBusy: true)).ToArray());
        side.Children.Add(StepCard("#338CED", Step(3, "Drive each finger", "#338CED"),
            Para("Drag a slider and the finger follows. The hand holds the pose until you relax it.", 2),
            srows,
            Row(Chip("Relax (motors off)", (_, _) => { engine.Send(new { cmd = "stop" }); Status.Text = "Relaxed: motors off."; }, "#E5484D")),
            Label("Poses", "#338CED"), presets,
            Label("Motions", "#9887EF"), sequences));

        // step 4: memory
        side.Children.Add(StepCard("#27B89C", Step(4, "Position memory", "#27B89C"),
            Para("Save the pose the hand is in now, then test whether it can find it again: for each saved pose the hand moves to the opposite extreme and back, and the app measures how close it gets.", 2),
            Row(Chip("Save current pose", (_, _) => SavePose(), "#27B89C"), Btn("Test memory", (_, _) => TestMemory(), primary: true, lockWhileBusy: true),
                Chip("Clear poses", (_, _) => { savedPoses.Clear(); RefreshPoses(); memoryResult.Text = ""; }, "#8A8F98")),
            poseList, memoryResult));

        var scroll = Scroll(side);
        Grid.SetColumn(scroll, 2);
        grid.Children.Add(scroll);
        RefreshCalibration();
        RefreshPoses();
        return grid;
    }

    // ----- step 1
    async void Capture(int f, bool open)
    {
        if (CanBendForYou)
        {
            engine.Send(new { cmd = "push", finger = f, curl = open ? (object)0 : "max" });
            await Task.Delay(450);
        }
        if (lastFrame == null) return;
        var snap = (int[])lastFrame.S.Clone();
        if (CanBendForYou) engine.Send(new { cmd = "push", finger = f, curl = (object?)null });
        if (open) { openSnap[f] = snap; fingerState[f].Text = "open recorded; now bend it and click Closed"; return; }
        if (openSnap[f] is not { } o) { fingerState[f].Text = "click Open first"; return; }
        int line = Enumerable.Range(0, 5).OrderByDescending(n => Math.Abs(snap[n] - o[n])).First();
        int moved = Math.Abs(snap[line] - o[line]);
        if (moved < 40) { fingerState[f].Text = $"no sensor moved (largest change {moved} counts). Check the wiring."; return; }
        var other = cal.FirstOrDefault(c => c.Sense == line && c.Name != cal[f].Name);
        if (other != null) other.Sense = null;
        cal[f].Sense = line;
        cal[f].Open = o[line];
        cal[f].Closed = snap[line];
        RefreshCalibration();
        Status.Text = $"The {Draw.Fingers[f]} is on S{line + 1}." + (other != null ? $" (S{line + 1} was assigned to the {other.Name}; register that finger again.)" : "");
    }

    // ----- step 2
    void OnPulsed(JsonElement m)
    {
        int line = m.GetProperty("line").GetInt32();
        var before = m.GetProperty("before").EnumerateArray().Select(v => v.GetInt32()).ToArray();
        var after = m.GetProperty("after").EnumerateArray().Select(v => v.GetInt32()).ToArray();
        int n = Enumerable.Range(0, 5).OrderByDescending(k => Math.Abs(after[k] - before[k])).First();
        int delta = after[n] - before[n];
        if (Math.Abs(delta) < 15) { motorState[line].Text = "nothing moved. Check the motor, driver and power."; return; }
        int finger = Array.FindIndex(cal, c => c.Sense == n);
        if (finger < 0) { motorState[line].Text = $"S{n + 1} moved, but no finger is registered on S{n + 1} yet (step 1)."; return; }
        var c = cal[finger];
        bool towardClosed = (c.Closed - c.Open) is int span && delta * span > 0;
        AssignMotor(line, finger, towardClosed ? 1 : -1);
    }

    void AssignMotor(int line, int finger, int? sign)
    {
        foreach (var c in cal) if (c.Motor == line) c.Motor = null;
        if (finger >= 0)
        {
            cal[finger].Motor = line;
            if (sign != null) cal[finger].Sign = sign.Value;
        }
        RefreshCalibration();
    }

    void ReverseMotor(int line)
    {
        var c = cal.FirstOrDefault(x => x.Motor == line);
        if (c == null) return;
        c.Sign = -c.Sign;
        RefreshCalibration();
    }

    void RefreshCalibration()
    {
        for (int f = 0; f < 5; f++)
            if (fingerState[f] != null && cal[f].Sense is int s)
                fingerState[f].Text = $"S{s + 1}: open {cal[f].Open}, closed {cal[f].Closed}";
            else if (fingerState[f] != null && openSnap[f] == null) fingerState[f].Text = "not registered";
        for (int n = 0; n < 5; n++)
        {
            if (motorPick[n] == null) continue;
            int f = Array.FindIndex(cal, c => c.Motor == n);
            if (motorPick[n].SelectedIndex != f + 1)
            {
                settingSliders = true;
                motorPick[n].SelectedIndex = f + 1;
                settingSliders = false;
            }
            motorState[n].Text = f < 0 ? "" : cal[f].Sign > 0 ? "+ curls" : "− curls";
        }
        var fm = new string[5]; var fs = new string[5];
        foreach (var c in cal)
        {
            if (c.Motor is int m) fm[m] = "→ " + c.Name;
            if (c.Sense is int s) fs[s] = "← " + c.Name;
        }
        linesView.FingerOfMotor = fm;
        linesView.FingerOfSense = fs;
        if (profileState != null)
        {
            int ready = cal.Count(c => c.Sense != null && c.Motor != null);
            profileState.Text = ready == 5 ? "All five fingers have a sensor and a motor." : $"{ready} of 5 fingers have both a sensor and a motor.";
        }
    }

    JsonObject ProfileJson() => new()
    {
        ["fingers"] = new JsonArray(cal.Select(c => (JsonNode)new JsonObject
        {
            ["name"] = c.Name, ["sense"] = c.Sense, ["motor"] = c.Motor, ["sign"] = c.Sign, ["open"] = c.Open, ["closed"] = c.Closed
        }).ToArray())
    };

    void SaveProfile(string? path = null)
    {
        path ??= ProfilePath;
        Directory.CreateDirectory(Path.GetDirectoryName(path)!);
        File.WriteAllText(path, ProfileJson().ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
        engine.Send(new { cmd = "profile", profile = ProfileJson() });
        Status.Text = $"Profile saved and in use ({path}).";
    }

    void LoadProfile(string path, bool quiet = false)
    {
        try
        {
            var doc = JsonNode.Parse(File.ReadAllText(path))!;
            var list = doc["fingers"]!.AsArray().Select(n => n!.Deserialize<FingerCal>(new JsonSerializerOptions { PropertyNameCaseInsensitive = true })!).ToArray();
            if (list.Length == 5) cal = list;
            engine.Send(new { cmd = "profile", profile = ProfileJson() });
            if (!quiet) Status.Text = "Profile loaded.";
        }
        catch (Exception e) { if (!quiet) Status.Text = "Could not read that profile: " + e.Message; }
        RefreshCalibration();
    }

    void ClearProfile()
    {
        cal = Draw.Fingers.Select(n => new FingerCal { Name = n }).ToArray();
        openSnap = new int[]?[5];
        RefreshCalibration();
    }

    void OpenProfile(object sender, RoutedEventArgs e)
    {
        var d = new OpenFileDialog { Filter = "Hand profile (*.json)|*.json" };
        if (d.ShowDialog(this) == true) LoadProfile(d.FileName);
    }

    void SaveProfileAs(object sender, RoutedEventArgs e)
    {
        var d = new SaveFileDialog { Filter = "Hand profile (*.json)|*.json", FileName = "hand-profile.json" };
        if (d.ShowDialog(this) == true) SaveProfile(d.FileName);
    }

    // ----- step 3
    void SliderMoved()
    {
        if (settingSliders || DateTime.Now - lastTargetSent < TimeSpan.FromMilliseconds(60)) return;
        lastTargetSent = DateTime.Now;
        engine.Send(new { cmd = "target", targets = sliders.Select(s => (double?)Math.Round(s.Value)).ToArray() });
    }

    void Preset(string name)
    {
        double[] values = name switch
        {
            "Open hand" => [0, 0, 0, 0, 0], "Relaxed" => [20, 25, 25, 25, 25], "Fist" => [80, 85, 85, 85, 85], "Point" => [80, 0, 85, 85, 85],
            "Pinch" => [60, 55, 10, 10, 10], "Thumbs up" => [0, 85, 85, 85, 85], _ => [80, 0, 0, 85, 85]
        };
        settingSliders = true;
        for (int i = 0; i < 5; i++) sliders[i].Value = values[i];
        settingSliders = false;
        engine.Send(new { cmd = "preset", name });
    }

    void OnFrameForCalibration(Frame f)
    {
        if (f.Percent == null || nowText[0] == null) return;
        for (int i = 0; i < 5; i++) nowText[i].Text = f.Percent[i] is double p ? $"now {p:0} %" : "not calibrated";
    }

    // ----- step 4
    void SavePose()
    {
        if (lastFrame?.Percent is not { } p || p.Any(v => v == null)) { Status.Text = "Calibrate all five fingers and save the profile first."; return; }
        savedPoses.Add(p.Select(v => Math.Round(v!.Value)).ToArray());
        RefreshPoses();
    }

    void RefreshPoses()
    {
        poseList.Children.Clear();
        for (int k = 0; k < savedPoses.Count; k++)
        {
            int idx = k;
            poseList.Children.Add(Row(new TextBlock { Text = $"Pose {k + 1}:  " + string.Join("  ", savedPoses[k].Select(v => $"{v,3:0}%")), Margin = new Thickness(0, 12, 10, 0),
                FontFamily = new FontFamily("Cascadia Mono, Consolas") }, Chip("Go", (_, _) => GoPose(idx), "#27B89C", lockWhileBusy: true)));
        }
        if (savedPoses.Count == 0) poseList.Children.Add(Small("No poses saved yet."));
    }

    void GoPose(int k)
    {
        settingSliders = true;
        for (int i = 0; i < 5; i++) sliders[i].Value = savedPoses[k][i];
        settingSliders = false;
        engine.Send(new { cmd = "goto", targets = savedPoses[k] });
    }

    void TestMemory()
    {
        if (savedPoses.Count == 0) { Status.Text = "Save at least one pose first."; return; }
        memoryResult.Text = "Testing…";
        engine.Send(new { cmd = "memory", poses = savedPoses });
    }

    void OnCalibrationDone(JsonElement m)
    {
        if (m.TryGetProperty("name", out var n) && n.GetString() == "memory" && m.TryGetProperty("result", out var rows) && rows.ValueKind == JsonValueKind.Array)
        {
            var lines = new List<string> { "how far off, in % of each finger's range", "pose   thumb index middle ring pinky" };
            var all = new List<double>();
            int k = 1;
            foreach (var row in rows.EnumerateArray())
            {
                var v = row.EnumerateArray().Select(x => x.ValueKind == JsonValueKind.Number ? x.GetDouble() : double.NaN).ToArray();
                all.AddRange(v.Where(x => !double.IsNaN(x)).Select(Math.Abs));
                lines.Add($"{k++,-6} " + string.Join(" ", v.Select(x => $"{x,5:+0.0;-0.0}")));
            }
            if (all.Count > 0) lines.Add($"average {all.Average():0.0} %, worst {all.Max():0.0} %");
            memoryResult.Text = string.Join("\n", lines);
            Status.Text = all.Count > 0 ? $"Memory test: average error {all.Average():0.0} % of range." : "Memory test finished.";
        }
    }

    async Task AutoCalibrateForShots()
    {
        for (int f = 0; f < 5; f++) { Capture(f, true); await Task.Delay(700); Capture(f, false); await Task.Delay(1100); }
        for (int n = 0; n < 5; n++) { engine.Send(new { cmd = "pulse", line = n, power = 0.4, seconds = 0.3 }); await Task.Delay(1500); }
        SaveProfile(Path.Combine(Path.GetTempPath(), "hand-profile-shots.json"));
        await Task.Delay(400);
        Preset("Point");
        await Task.Delay(2200);
        SavePose();
        Preset("Pinch");
        await Task.Delay(2200);
        SavePose();
        TestMemory();
        while (busy || memoryResult.Text == "Testing…") await Task.Delay(200);
    }

    // ----- colour helpers for this page: each step has its own accent, options are tinted chips
    static SolidColorBrush Hex(string hex, byte alpha = 255)
    {
        var c = (Color)ColorConverter.ConvertFromString(hex);
        var b = new SolidColorBrush(Color.FromArgb(alpha, c.R, c.G, c.B));
        b.Freeze();
        return b;
    }

    Button Chip(string text, RoutedEventHandler click, string hex, bool lockWhileBusy = false)
    {
        var b = new Button
        {
            Content = new StackPanel
            {
                Orientation = Orientation.Horizontal,
                Children = { new System.Windows.Shapes.Ellipse { Width = 8, Height = 8, Fill = Hex(hex), Margin = new Thickness(0, 0, 7, 0), VerticalAlignment = VerticalAlignment.Center },
                             new TextBlock { Text = text } }
            },
            Style = (Style)FindResource("SubtleButton"), Background = Hex(hex, 0x40), Margin = new Thickness(0, 8, 8, 0), Padding = new Thickness(11, 7, 13, 7)
        };
        b.Click += click;
        if (lockWhileBusy) { busyButtons.Add(b); b.IsEnabled = !busy; }
        return b;
    }

    static StackPanel Step(int n, string title, string hex) => new()
    {
        Orientation = Orientation.Horizontal, Margin = new Thickness(0, 0, 0, 4),
        Children =
        {
            new Border { Width = 26, Height = 26, CornerRadius = new CornerRadius(13), Background = Hex(hex), Margin = new Thickness(0, 0, 10, 0),
                Child = new TextBlock { Text = n.ToString(), Foreground = Brushes.White, FontWeight = FontWeights.Bold, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center } },
            new TextBlock { Text = title, FontSize = 16, FontWeight = FontWeights.SemiBold, VerticalAlignment = VerticalAlignment.Center }
        }
    };

    Border StepCard(string hex, params UIElement[] children)
    {
        var card = Card(children);
        card.BorderBrush = Hex(hex, 0xB0);
        card.BorderThickness = new Thickness(4, 1, 1, 1);
        card.Background = Hex(hex, 0x10);
        return card;
    }

    static TextBlock Label(string text, string hex) => new() { Text = text, Foreground = Hex(hex), FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 14, 0, 0) };
}
