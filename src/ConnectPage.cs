using System.Diagnostics;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Threading;

namespace AIProstheticsLab;

public partial class MainWindow
{
    DispatcherTimer? usbTimer;
    HashSet<string> knownPorts = new();
    List<SerialPortInfo> ports = new();
    readonly ListBox portList = new() { MinHeight = 90, Margin = new Thickness(0, 8, 0, 0) };
    readonly TextBlock handshakeText = new() { TextWrapping = TextWrapping.Wrap, LineHeight = 20, Margin = new Thickness(0, 8, 0, 0) };
    readonly CheckBox autoConnect = new() { Content = "Connect automatically when a hand controller is plugged in", IsChecked = true, Margin = new Thickness(0, 10, 0, 0) };
    RadioButton? simMode, emuMode, realMode;
    string? pendingPort;

    void StartUsbWatch()
    {
        knownPorts = Usb.Ports().Select(p => p.Port).ToHashSet();
        usbTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1.5) };
        usbTimer.Tick += (_, _) => CheckUsb();
        usbTimer.Start();
    }

    void CheckUsb()
    {
        List<SerialPortInfo> now;
        try { now = Usb.Ports(); } catch { return; }
        var names = now.Select(p => p.Port).ToHashSet();
        var added = now.Where(p => !knownPorts.Contains(p.Port)).ToList();
        bool removedOurs = mode.StartsWith("COM", StringComparison.OrdinalIgnoreCase) && !names.Contains(mode);
        knownPorts = names;
        ports = now;
        RefreshPortList();
        if (removedOurs)
        {
            engine.Send(new { cmd = "reset" });
            Status.Text = $"The hand on {mode} was unplugged. Switched to the simulated hand.";
            AddLog(Status.Text, true);
        }
        var candidate = added.Where(p => p.Vid != null).OrderByDescending(p => p.Score).FirstOrDefault();
        if (candidate != null)
        {
            Status.Text = $"New USB device on {candidate.Port}: {candidate.Board ?? $"USB {candidate.Vid}:{candidate.Pid}"}.";
            if (autoConnect.IsChecked == true && !busy && !mode.StartsWith("COM"))
                Connect(candidate.Port, auto: true);
        }
    }

    void RefreshPortList()
    {
        var selected = (portList.SelectedItem as SerialPortInfo)?.Port;
        portList.ItemsSource = null;
        portList.DisplayMemberPath = nameof(SerialPortInfo.Label);
        portList.ItemsSource = ports;
        portList.SelectedItem = ports.FirstOrDefault(p => p.Port == selected) ?? ports.FirstOrDefault(p => p.Score > 0) ?? ports.FirstOrDefault();
    }

    FrameworkElement ConnectPage()
    {
        ports = Usb.Ports();
        RefreshPortList();
        simMode = new RadioButton { Content = "Simulated hand: physics on this PC, nothing to plug in", GroupName = "mode", Margin = new Thickness(0, 8, 0, 0) };
        emuMode = new RadioButton { Content = "Emulated USB hand: a software microcontroller that speaks the real protocol, handshake and safety rules included", GroupName = "mode", Margin = new Thickness(0, 8, 0, 0) };
        realMode = new RadioButton { Content = "Real hand on a USB port", GroupName = "mode", Margin = new Thickness(0, 8, 0, 0) };
        UpdateConnectPage();
        var side = new StackPanel { MaxWidth = 900, HorizontalAlignment = HorizontalAlignment.Left };
        side.Children.Add(Card(H("Which hand?"), simMode, emuMode, realMode,
            Row(Btn("Use this hand", (_, _) => UseMode(), primary: true, lockWhileBusy: true)),
            handshakeText));
        side.Children.Add(Card(H("USB serial ports on this PC"),
            Para("The app checks for new ports every 1.5 seconds. It lists likely hand controllers first, using the USB vendor IDs in boards.json (Espressif, Arduino, CH340, CP210x, Raspberry Pi, Adafruit, Seeed, SparkFun, Teensy and others). That list only sorts the ports: any board works once its firmware answers the handshake.", 2),
            portList,
            Row(Btn("Refresh", (_, _) => { Usb.ReloadRules(); ports = Usb.Ports(); RefreshPortList(); }),
                Btn("Connect to selected port", (_, _) => { if (portList.SelectedItem is SerialPortInfo p) Connect(p.Port, false); }, lockWhileBusy: true)),
            autoConnect));
        side.Children.Add(Card(H("How the app knows it is really the hand"),
            Para("1. Windows reports a new serial port with a USB vendor and product ID.\n2. The app opens it and sends HELLO with a random number.\n3. The hand firmware must answer HELLO DOrlos-Hand, the same number, its board name and which parts answered (force sensors, motor board, current sensor).\n4. Only then does the app send motor power. If the answer is wrong or missing, the port is left alone.\n5. If the cable comes out, the app notices within two seconds and the firmware stops the motors by itself within 0.25 seconds.", 2),
            Small("The real hand needs the small pyserial package. The emulated hand does not."),
            Row(Btn("Install pyserial", (_, _) => InstallPyserial()))));
        return Scroll(side);
    }

    void UpdateConnectPage()
    {
        if (simMode == null) return;
        simMode.IsChecked = mode == "sim";
        emuMode!.IsChecked = mode == "emulator";
        realMode!.IsChecked = mode.StartsWith("COM", StringComparison.OrdinalIgnoreCase);
    }

    void UseMode()
    {
        if (simMode?.IsChecked == true) engine.Send(new { cmd = "reset" });
        else if (emuMode?.IsChecked == true) Connect("emulator", false);
        else if (portList.SelectedItem is SerialPortInfo p) Connect(p.Port, false);
        else Status.Text = "No serial port found. Plug the hand in with a USB data cable.";
    }

    void Connect(string port, bool auto)
    {
        pendingPort = port;
        handshakeText.Text = port == "emulator" ? "Starting the emulated controller and sending the handshake…" : $"Opening {port} and sending the handshake…";
        Status.Text = handshakeText.Text;
        engine.Send(new { cmd = "connect", port });
    }

    void OnConnect(JsonElement m)
    {
        var port = m.GetProperty("port").GetString();
        if (m.GetProperty("ok").GetBoolean())
        {
            var info = m.GetProperty("info");
            string Get(string k) => info.TryGetProperty(k, out var v) ? v.GetString() ?? "?" : "?";
            string yes(string k) => Get(k) == "1" ? "yes" : "no";
            handshakeText.Text = $"Handshake OK on {port}: firmware {Get("firmware")}, board {Get("board")}. " +
                                 $"Force sensors {yes("force")}, motor board {yes("pca")}, current sensor {yes("ina")}.";
            Status.Text = handshakeText.Text;
            if (Get("pca") == "0" && port != "emulator") AddLog("The motor board (PCA9685) did not answer on I2C: check SDA, SCL and its power.", true);
        }
        else
        {
            handshakeText.Text = $"Could not connect to {port}: {m.GetProperty("text").GetString()}";
            Status.Text = handshakeText.Text;
        }
        pendingPort = null;
    }

    void InstallPyserial()
    {
        var py = Engine.FindPython();
        if (py == null) { Status.Text = "Python was not found."; return; }
        if (MessageBox.Show(this, "Install pyserial for your user with pip?\n\n" + $"{py.Value.exe} {py.Value.prefix}-m pip install --user pyserial", "Install pyserial",
                MessageBoxButton.OKCancel) != MessageBoxResult.OK) return;
        try
        {
            Process.Start(new ProcessStartInfo("cmd.exe", $"/k {py.Value.exe} {py.Value.prefix}-m pip install --user pyserial") { UseShellExecute = true });
            Status.Text = "pip is running in a console window. Restart the app when it finishes.";
        }
        catch (Exception e) { Status.Text = e.Message; }
    }
}
