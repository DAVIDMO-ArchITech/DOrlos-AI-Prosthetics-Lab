using System.IO;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;

namespace AIProstheticsLab;

public partial class MainWindow : Window
{
    readonly Engine engine = new();
    readonly Dictionary<int, FrameworkElement> pages = new();
    readonly HandView handView = new();
    readonly CameraView cameraView = new();
    readonly LinesView linesView = new();
    Grid? stage;
    Frame? lastFrame;
    bool busy;
    string mode = "sim";          // sim, emulator or a COM port name
    readonly string[] titles = ["Start here", "Watch it learn", "Calibrate & drive", "Connect a hand", "Wiring", "Parts & boards",
        "Toward a prosthetic", "Testing status", "Research", "Environment"];
    readonly string[] subs = [
        "An AI that learns to control a robot body by itself, with almost no training from you. First body: a robotic hand for people who have lost one.",
        "The AI meets a hand it knows nothing about, practices, watches a person grab something, then learns the right grip.",
        "The simple way: register each finger by moving it yourself, assign the motors, then drive, play motions and test position memory.",
        "Simulated hand, an emulated USB controller, or the real hand on a USB port. The app watches for the board and checks it with a handshake.",
        "Breadboard view and schematic, drawn from the same wiring list as the firmware's pin file.",
        "What to buy, which microcontroller and camera, and why.",
        "Where this is heading: a hand that sees what you reach for and helps, without surgery.",
        "What is finished and how each part was tested. The same list as TESTING.md in the repository.",
        "The studies this design leans on, with honest caveats.",
        "Python, the engine and optional packages on this PC."];

    public MainWindow()
    {
        InitializeComponent();
        engine.Message += OnMessage;
        engine.Exited += err =>
        {
            EngineState.Text = "Engine stopped";
            Status.Text = "The engine stopped. " + (string.IsNullOrEmpty(err) ? "" : err.Split('\n').Last());
        };
        Loaded += (_, _) =>
        {
            if (engine.Start(out var error)) { EngineState.Text = $"Engine running · Python {engine.PythonVersion}"; Status.Text = "Ready"; }
            else { EngineState.Text = "Engine not running"; Status.Text = error; }
            N0.IsChecked = true;
            StartUsbWatch();
            var args = Environment.GetCommandLineArgs();
            int shots = Array.IndexOf(args, "--shots");
            if (shots > 0 && shots + 1 < args.Length) _ = Screenshots(args[shots + 1]);
        };
        PreviewKeyDown += (_, e) => { if (e.Key == Key.Escape) StopAll(this, new RoutedEventArgs()); };
    }

    // ---------------------------------------------------------------- engine messages
    void OnMessage(JsonElement m)
    {
        var type = m.GetProperty("type").GetString();
        switch (type)
        {
            case "frame":
                lastFrame = Frame.Parse(m);
                handView.Show(lastFrame);
                cameraView.Show(lastFrame);
                linesView.Show(lastFrame);
                OnFrameForCalibration(lastFrame);
                break;
            case "log":
                AddLog(m.GetProperty("text").GetString() ?? "", m.TryGetProperty("kind", out var k) && k.GetString() == "safety");
                break;
            case "phase":
                currentPhase = m.GetProperty("name").GetString() ?? "";
                ShowPhase(m.GetProperty("name").GetString() ?? "");
                break;
            case "metric":
                OnMetric(m.GetProperty("kind").GetString() ?? "", m.GetProperty("data"));
                break;
            case "map":
                OnMap(m);
                break;
            case "busy":
                SetBusy(true);
                break;
            case "done":
                SetBusy(false);
                OnDone(m);
                break;
            case "error":
                var text = m.GetProperty("text").GetString() ?? "";
                Status.Text = text;
                AddLog("Problem: " + text, true);
                break;
            case "reset":
                bool real = m.TryGetProperty("real", out var r) && r.GetBoolean();
                bool emu = m.TryGetProperty("emulated", out var em) && em.GetBoolean();
                mode = real ? m.GetProperty("port").GetString() ?? "real" : emu ? "emulator" : "sim";
                HandMode.Text = real ? $"Real hand on {mode}" : emu ? "Emulated USB hand" : "Simulated hand";
                linesView.FingerOfMotor = linesView.FingerOfSense = null;
                UpdateConnectPage();
                break;
            case "connect":
                OnConnect(m);
                break;
            case "pulsed":
                OnPulsed(m);
                break;
            case "ask":
                Ask(m.GetProperty("text").GetString() ?? "");
                break;
        }
    }

    void SetBusy(bool on)
    {
        busy = on;
        foreach (var b in busyButtons) b.IsEnabled = !on;
    }

    readonly List<Button> busyButtons = new();

    void Ask(string text)
    {
        if (text.Contains("(h)"))
        {
            var r = MessageBox.Show(this, text + "\n\nYes = held it    No = dropped it    Cancel = cracked it", "The hand needs you", MessageBoxButton.YesNoCancel);
            engine.Send(new { cmd = "answer", text = r == MessageBoxResult.Yes ? "h" : r == MessageBoxResult.No ? "d" : "c" });
        }
        else
        {
            MessageBox.Show(this, text, "The hand needs you", MessageBoxButton.OK);
            engine.Send(new { cmd = "answer", text = "" });
        }
    }

    // ---------------------------------------------------------------- the live stage shared by pages
    Grid Stage()
    {
        if (stage == null)
        {
            stage = new Grid();
            stage.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1.25, GridUnitType.Star) });
            stage.RowDefinitions.Add(new RowDefinition { Height = new GridLength(10) });
            stage.RowDefinitions.Add(new RowDefinition { Height = new GridLength(1, GridUnitType.Star) });
            stage.Children.Add(handView);
            var bottom = new Grid();
            bottom.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1, GridUnitType.Star) });
            bottom.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(10) });
            bottom.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(1.15, GridUnitType.Star) });
            bottom.Children.Add(cameraView);
            var lines = new Border { Child = linesView, Padding = new Thickness(8, 4, 4, 4) };
            Grid.SetColumn(lines, 2);
            bottom.Children.Add(lines);
            Grid.SetRow(bottom, 2);
            stage.Children.Add(bottom);
        }
        if (stage.Parent is Panel p) p.Children.Remove(stage);
        else if (stage.Parent is Decorator d) d.Child = null;
        return stage;
    }

    // ---------------------------------------------------------------- navigation
    void Navigate(object sender, RoutedEventArgs e)
    {
        int n = int.Parse((string)((FrameworkElement)sender).Tag);
        TitleText.Text = titles[n];
        Sub.Text = subs[n];
        if (n is 1 or 2) pages.Remove(n == 1 ? 2 : 1, out _);   // the stage moves between these two pages
        if (!pages.TryGetValue(n, out var page))
        {
            page = n switch
            {
                0 => StartPage(), 1 => LearnPage(), 2 => CalibratePage(), 3 => ConnectPage(), 4 => WiringPage(), 5 => PartsPage(),
                6 => ProstheticPage(), 7 => TestingPage(), 8 => ResearchPage(), _ => EnvironmentPage()
            };
            pages[n] = page;
        }
        Host.Content = page;
    }

    void NavClick(object sender, RoutedEventArgs e)
    {
        var tag = (string)((FrameworkElement)sender).Tag;
        if (FindName("N" + tag) is RadioButton rb) rb.IsChecked = true;
    }

    // ---------------------------------------------------------------- UI helpers
    static TextBlock H(string text) => new() { Text = text, FontSize = 16, FontWeight = FontWeights.SemiBold, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 0, 4) };

    TextBlock Para(string text, double top = 6)
    {
        var t = new TextBlock { Text = text, TextWrapping = TextWrapping.Wrap, LineHeight = 20, Margin = new Thickness(0, top, 0, 0) };
        t.SetResourceReference(TextBlock.ForegroundProperty, "TextFillColorSecondaryBrush");
        return t;
    }

    TextBlock Small(string text)
    {
        var t = new TextBlock { Text = text, TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 4, 0, 0) };
        t.Style = (Style)FindResource("Muted");
        return t;
    }

    Border Card(params UIElement[] children)
    {
        var sp = new StackPanel();
        foreach (var c in children) sp.Children.Add(c);
        return new Border { Style = (Style)FindResource("Card"), Child = sp, Margin = new Thickness(0, 0, 0, 12) };
    }

    Button Btn(string text, RoutedEventHandler click, bool primary = false, bool lockWhileBusy = false)
    {
        var b = new Button { Content = text, Style = (Style)FindResource(primary ? "PrimaryButton" : "SubtleButton"), Margin = new Thickness(0, 8, 8, 0) };
        if (!primary)
        {
            b.SetResourceReference(Control.BackgroundProperty, "SubtleFillColorSecondaryBrush");
            b.Padding = new Thickness(12, 7, 12, 7);
        }
        b.Click += click;
        if (lockWhileBusy) { busyButtons.Add(b); b.IsEnabled = !busy; }
        return b;
    }

    static WrapPanel Row(params UIElement[] children)
    {
        var w = new WrapPanel();
        foreach (var c in children) w.Children.Add(c);
        return w;
    }

    static ScrollViewer Scroll(UIElement content) => new() { VerticalScrollBarVisibility = ScrollBarVisibility.Auto, Content = content, Padding = new Thickness(0, 0, 10, 0) };

    static Image Picture(string name) => new()
    {
        Source = new BitmapImage(new Uri($"pack://application:,,,/img/{name}")), Stretch = Stretch.Uniform, Margin = new Thickness(0, 8, 0, 0),
        HorizontalAlignment = HorizontalAlignment.Left
    };

    // ---------------------------------------------------------------- menu actions
    void StopAll(object sender, RoutedEventArgs e)
    {
        engine.Send(new { cmd = "stop" });
        Status.Text = "All motors stopped.";
    }

    void Theme(object sender, RoutedEventArgs e)
    {
        var t = (string)((FrameworkElement)sender).Tag;
#pragma warning disable WPF0001
        Application.Current.ThemeMode = t switch { "Light" => ThemeMode.Light, "Dark" => ThemeMode.Dark, _ => ThemeMode.System };
#pragma warning restore WPF0001
    }

    void About(object sender, RoutedEventArgs e) => MessageBox.Show(this,
        "D.Orlo's AI Prosthetics Lab 1.0\n\nAn open lab for teaching an AI to use a robotic hand by itself: simulator, " +
        "calibration tools, firmware for an ESP32-S3 controller and the wiring to build one.\n\nResearch software. Not a medical device.\n\nApache License 2.0",
        "About", MessageBoxButton.OK);

    void Quit(object sender, RoutedEventArgs e) => Close();

    void OnClosing(object? sender, System.ComponentModel.CancelEventArgs e)
    {
        usbTimer?.Stop();
        engine.Dispose();
    }

    // ---------------------------------------------------------------- screenshots for the README
    async Task Screenshots(string dir)
    {
        Directory.CreateDirectory(dir);
        await Task.Delay(2500);
        async Task Shot(int page, string name, int wait = 900)
        {
            ((RadioButton)FindName("N" + page)).IsChecked = true;
            await Task.Delay(wait);
            var bmp = new RenderTargetBitmap((int)ActualWidth, (int)ActualHeight, 96, 96, PixelFormats.Pbgra32);
            var dv = new DrawingVisual();
            using (var dc = dv.RenderOpen())
            {
                var bg = TryFindResource("ApplicationBackgroundBrush") as Brush ?? new SolidColorBrush(Color.FromRgb(0x20, 0x20, 0x20));
                dc.DrawRectangle(bg, null, new Rect(0, 0, ActualWidth, ActualHeight));
                dc.DrawRectangle(new VisualBrush(this), null, new Rect(0, 0, ActualWidth, ActualHeight));
            }
            bmp.Render(dv);
            var enc = new PngBitmapEncoder();
            enc.Frames.Add(BitmapFrame.Create(bmp));
            using var f = File.Create(Path.Combine(dir, name));
            enc.Save(f);
        }
        await Shot(0, "start.png");
        ((RadioButton)FindName("N1")).IsChecked = true;
        await Task.Delay(500);
        engine.Send(new { cmd = "options", speed = 6.0 });
        engine.Send(new { cmd = "run", stages = new[] { "meet", "practice", "watch", "grab" }, @object = "egg" });
        while (currentPhase != "grab") await Task.Delay(50);
        engine.Send(new { cmd = "options", speed = 1.0 });
        await Task.Delay(5200);
        await Shot(1, "learn.png", 100);
        engine.Send(new { cmd = "options", speed = 6.0 });
        while (busy) await Task.Delay(200);
        engine.Send(new { cmd = "options", speed = 1.0 });
        await Shot(2, "calibrate.png");
        await AutoCalibrateForShots();
        await Shot(2, "calibrate.png", 2500);
        await Shot(3, "connect.png");
        await Shot(4, "wiring.png");
        await Shot(7, "testing.png");
        Close();
    }
    bool shotGrabSeen;
    string currentPhase = "";
}
