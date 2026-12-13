using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;

namespace AIProstheticsLab;

public partial class MainWindow
{
    readonly StackPanel logList = new();
    ScrollViewer? logScroll;
    readonly ChartView practiceChart = new() { Title = "Practice: how far off each pose was", YLabel = "degrees off" };
    readonly ChartView grabChart = new() { Title = "Grab attempts: grip target (green held, amber slipped, red cracked)", YLabel = "target" };
    readonly TextBlock mapText = new() { TextWrapping = TextWrapping.Wrap, FontFamily = new FontFamily("Cascadia Mono, Consolas"), FontSize = 12 };
    readonly Dictionary<string, Border> phaseChips = new();
    ComboBox? objectBox;
    CheckBox? forceBox, scrambleBox;
    TextBox? seedBox;

    static readonly (string id, string name)[] Stages =
        [("meet", "1 Meet the body"), ("practice", "2 Practice"), ("watch", "3 Watch a demo"), ("grab", "4 Grab it"), ("assist", "5 Assist")];

    FrameworkElement LearnPage()
    {
        var grid = new Grid();
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.45, GridUnitType.Star) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(16) });
        grid.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star), MinWidth = 360 });
        grid.Children.Add(Stage());

        var side = new StackPanel();
        var chips = new WrapPanel { Margin = new Thickness(0, 0, 0, 6) };
        foreach (var (id, name) in Stages)
        {
            var chip = new Border { CornerRadius = new CornerRadius(12), Padding = new Thickness(10, 4, 10, 4), Margin = new Thickness(0, 0, 6, 6),
                Child = new TextBlock { Text = name, FontSize = 12 } };
            chip.SetResourceReference(Border.BackgroundProperty, "SubtleFillColorSecondaryBrush");
            phaseChips[id] = chip;
            chips.Children.Add(chip);
        }
        objectBox = new ComboBox { ItemsSource = new[] { "egg", "ball", "door handle" }, SelectedIndex = 0, MinWidth = 120, Margin = new Thickness(0, 8, 12, 0) };
        forceBox = new CheckBox { Content = "Fingertip force sensors", IsChecked = true, Margin = new Thickness(0, 12, 12, 0) };
        scrambleBox = new CheckBox { Content = "Scramble the wiring", IsChecked = true, Margin = new Thickness(0, 12, 12, 0),
            ToolTip = "Motor and sensor lines connected in a random order with random directions, so the AI must work it out" };
        seedBox = new TextBox { Text = "7", Width = 56, Margin = new Thickness(0, 8, 0, 0), ToolTip = "Each number builds a slightly different hand" };
        var speed = new Slider { Minimum = 0, Maximum = 4, Value = 1, Width = 150, TickFrequency = 1, IsSnapToTickEnabled = true, Margin = new Thickness(0, 12, 8, 0) };
        var speedText = new TextBlock { Text = "1x", Margin = new Thickness(0, 12, 0, 0) };
        double[] speeds = [0.5, 1, 2, 4, 0];
        speed.ValueChanged += (_, _) =>
        {
            var s = speeds[(int)speed.Value];
            speedText.Text = s == 0 ? "as fast as possible" : $"{s}x";
            engine.Send(new { cmd = "options", speed = s });
        };

        side.Children.Add(Card(
            H("Run the AI"),
            chips,
            Para("Stage 1 maps the unknown wiring, stage 2 learns how each finger responds, stage 3 watches a person, stage 4 learns the grip, stage 5 helps a person only when their intent is clear.", 2),
            Row(Btn("Run all five stages", (_, _) => RunStages(Stages.Select(s => s.id).ToArray()), primary: true, lockWhileBusy: true),
                Btn("Stop", (_, _) => engine.Send(new { cmd = "stop" }))),
            Row(Btn("1 Meet", (_, _) => RunStages("meet"), lockWhileBusy: true), Btn("2 Practice", (_, _) => RunStages("practice"), lockWhileBusy: true),
                Btn("3 Watch", (_, _) => RunStages("watch"), lockWhileBusy: true), Btn("4 Grab", (_, _) => RunStages("grab"), lockWhileBusy: true),
                Btn("5 Assist", (_, _) => RunStages("assist"), lockWhileBusy: true))));

        side.Children.Add(Card(H("The hand and the object"),
            Row(new TextBlock { Text = "Object", Margin = new Thickness(0, 12, 8, 0) }, objectBox, new TextBlock { Text = "Hand number", Margin = new Thickness(0, 12, 8, 0) }, seedBox),
            Row(forceBox, scrambleBox),
            Row(new TextBlock { Text = "Speed", Margin = new Thickness(0, 12, 8, 0) }, speed, speedText),
            Row(Btn("Build a new hand", (_, _) => NewHand(), lockWhileBusy: true)),
            Small("A new hand clears everything the AI learned. Settings apply to the simulated hand.")));

        logScroll = new ScrollViewer { Height = 240, VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Content = logList };
        side.Children.Add(Card(H("What the AI is thinking"), logScroll));
        side.Children.Add(Card(practiceChart, grabChart));
        side.Children.Add(Card(H("Wiring the AI worked out"), mapText));
        mapText.Text = "Run stage 1 to see it.";
        var scroll = Scroll(side);
        Grid.SetColumn(scroll, 2);
        grid.Children.Add(scroll);
        return grid;
    }

    string ObjectKind() => objectBox?.SelectedIndex switch { 1 => "ball", 2 => "handle", _ => "egg" };

    void RunStages(params string[] stages)
    {
        if (stages.Contains("meet")) { practiceChart.Points.Clear(); grabChart.Points.Clear(); practiceChart.Refresh(); grabChart.Refresh(); }
        if (stages.Contains("grab")) { grabChart.Points.Clear(); grabChart.Refresh(); }
        engine.Send(new { cmd = "run", stages, @object = ObjectKind() });
        Status.Text = "The AI is working. Watch the hand and its notes.";
    }

    void NewHand()
    {
        int.TryParse(seedBox?.Text, out var seed);
        engine.Send(new { cmd = "reset", seed, scramble = scrambleBox?.IsChecked == true, force_sensors = forceBox?.IsChecked == true });
        logList.Children.Clear();
        practiceChart.Points.Clear(); practiceChart.Refresh();
        grabChart.Points.Clear(); grabChart.Refresh();
        mapText.Text = "Run stage 1 to see it.";
        foreach (var c in phaseChips.Values) c.SetResourceReference(Border.BackgroundProperty, "SubtleFillColorSecondaryBrush");
        Status.Text = $"New simulated hand number {seed}.";
    }

    void AddLog(string text, bool warning)
    {
        var t = new TextBlock { Text = text, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 7), LineHeight = 19 };
        if (warning) t.Foreground = Draw.Red;
        else if (text.StartsWith("Stage ")) { t.FontWeight = FontWeights.SemiBold; t.Margin = new Thickness(0, 6, 0, 7); }
        else t.SetResourceReference(TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");
        logList.Children.Add(t);
        if (logList.Children.Count > 400) logList.Children.RemoveAt(0);
        logScroll?.ScrollToEnd();
        if (!text.StartsWith("Try ")) Status.Text = text;
    }

    void ShowPhase(string id)
    {
        foreach (var (k, chip) in phaseChips)
        {
            if (k == id) chip.Background = Draw.Brand;
            else chip.SetResourceReference(Border.BackgroundProperty, "SubtleFillColorSecondaryBrush");
        }
    }

    void OnMetric(string kind, JsonElement d)
    {
        if (kind == "practice")
        {
            practiceChart.Points.Add((d.GetProperty("trial").GetDouble(), d.GetProperty("error").GetDouble(), null));
            practiceChart.Refresh();
        }
        else if (kind == "grab")
        {
            var outcome = d.GetProperty("outcome").GetString();
            var mark = outcome == "held" ? Draw.Green : outcome == "dropped" ? Draw.Amber : Draw.Red;
            grabChart.Points.Add((d.GetProperty("attempt").GetDouble(), d.GetProperty("target").GetDouble(), mark));
            grabChart.Refresh();
            shotGrabSeen = grabChart.Points.Count >= 4;
        }
        else if (kind == "bodymap")
        {
            var motors = d.GetProperty("motor").EnumerateArray().Select(v => v.GetString()).ToArray();
            var senses = d.GetProperty("sense").EnumerateArray().Select(v => v.GetString()).ToArray();
            var fm = new string[5]; var fs = new string[5];
            for (int i = 0; i < 5; i++)
            {
                if (motors[i] is { } m && int.TryParse(m[1..], out var ml)) fm[ml - 1] = "→ " + Draw.Fingers[i];
                if (senses[i] is { } s && int.TryParse(s[1..], out var sl)) fs[sl - 1] = "← " + Draw.Fingers[i];
            }
            linesView.FingerOfMotor = fm;
            linesView.FingerOfSense = fs;
        }
    }

    void OnMap(JsonElement m)
    {
        var learned = m.GetProperty("learned");
        var motors = learned.GetProperty("motor").EnumerateArray().Select(v => v.GetString()).ToArray();
        var senses = learned.GetProperty("sense").EnumerateArray().Select(v => v.GetString()).ToArray();
        var signs = learned.GetProperty("sign").EnumerateArray().Select(v => v.GetInt32()).ToArray();
        var lines = new List<string> { "finger   motor  curls with   sensor   matches the hidden wiring?" };
        JsonElement truth = default;
        bool hasTruth = m.TryGetProperty("truth", out truth);
        for (int i = 0; i < 5; i++)
        {
            string check = "";
            if (hasTruth && motors[i] is { } mm && senses[i] is { } ss)
            {
                int ml = int.Parse(mm[1..]) - 1, sl = int.Parse(ss[1..]) - 1;
                bool ok = truth.GetProperty("motor_finger")[ml].GetString() == Draw.Fingers[i]
                          && truth.GetProperty("motor_sign")[ml].GetInt32() == signs[i]
                          && truth.GetProperty("sense_finger")[sl].GetString() == Draw.Fingers[i];
                check = ok ? "yes" : "NO";
            }
            lines.Add($"{Draw.Fingers[i],-8} {motors[i],-6} {(signs[i] > 0 ? "+ power" : "- power"),-12} {senses[i],-8} {check}");
        }
        mapText.Text = string.Join("\n", lines);
    }

    void OnDone(JsonElement m)
    {
        var name = m.TryGetProperty("name", out var n) ? n.GetString() : "";
        if (name == "learn" && m.GetProperty("ok").GetBoolean()) Status.Text = "Done. Try another object, switch off the force sensors, or build a new hand.";
        OnCalibrationDone(m);
    }
}
