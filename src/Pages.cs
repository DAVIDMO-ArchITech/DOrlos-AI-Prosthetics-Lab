using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Documents;
using System.Windows.Media;

namespace AIProstheticsLab;

public partial class MainWindow
{
    FrameworkElement Text(params UIElement[] cards)
    {
        var sp = new StackPanel { MaxWidth = 940, HorizontalAlignment = HorizontalAlignment.Left };
        foreach (var c in cards) sp.Children.Add(c);
        return Scroll(sp);
    }

    FrameworkElement StartPage() => Text(
        Card(H("The idea"),
            Para("Let the AI learn to control a robot body by itself, with almost no training from the person using it. Think of Neo in The Matrix: the kung fu is uploaded, and his body already knows how to make the moves. Here the AI gets a body it has never seen and wires itself to it: which line moves which finger, which way, how far and how hard. Then it learns a skill by watching a person do it, and practices until it is reliable."),
            Para("The first body is a robotic hand for people who have lost one. Five motors pull tendons to curl the fingers and springs open them again. Each finger has a position sensor and a fingertip pressure sensor. A camera watches the hand and what is in front of it."),
            Para("The AI is given nothing but labeled lines: five motor lines it can power, five position lines and five pressure lines it can read, the motor current, the emergency stop, and the camera. Nobody tells it which line belongs to which finger. The person wearing the hand does not program anything: plug it in, let it meet its body, show it a grab, and it learns the rest."),
            Row(Btn("1  Connect a hand  →", (_, _) => N3.IsChecked = true, primary: true), Btn("2  Calibrate & drive", (_, _) => N2.IsChecked = true), Btn("3  Watch it learn", (_, _) => N1.IsChecked = true))),
        Card(H("How the AI learns, in five stages"),
            Para("1  Meet the body. Short pulses on each motor line while it watches the camera and the sensors. Which finger moved, which way, and which sensor saw it? Then it calibrates each sensor against the camera and measures each finger's dead zone and range. A baby does the same thing and researchers call it motor babbling."),
            Para("2  Practice. It picks target poses, tries to reach each one, and fits a small model of each finger from every try. The error shrinks over a couple of dozen tries, not millions."),
            Para("3  Watch a demonstration. A video of a person's hand grabbing the object. It tracks the 21 hand points a camera model like MediaPipe gives and pulls out the open pose, the closed pose, how fast and which finger leads."),
            Para("4  Grab it. It copies the movement, closes fast until near the object, then slowly until it feels contact, and holds with a target force. A slip means grip harder next time; a crack means softer. It stops when it has three good grabs in a row."),
            Para("5  Assist. A person's arm carries the hand toward an object. The AI watches the distance and the approach. It opens the hand only when the intent is clear, grabs on arrival, and relaxes instead of guessing when the person changes their mind.")),
        Card(H("What runs where"),
            Para("This app is the cockpit. The Python engine (engine/) is the AI and the simulated hand; it talks to this app over a pipe. On real hardware an ESP32-S3 microcontroller (firmware/) reads every sensor, applies hard safety limits, and sends one combined stream to the PC over USB."),
            Small("Research software, not a medical device. Everything stays on this PC.")));

    FrameworkElement ProstheticPage() => Text(
        Card(H("Who it is for"),
            Para("People who have lost a hand, and people who cannot use theirs. Many electric prosthetic hands are hard to control: studies find a large share of users give them up. Biddiss and Chau (2007) found rejection rates of about 23 % for electric hands in adults and 35 % in children; later work finds similar numbers in some groups and better ones in others.")),
        Card(H("Without surgery"),
            Para("Brain implants, such as the one Neuralink shows a participant using to move a robot arm, aim at the same people and the same goal: move a hand by intent. They need brain surgery. This project tries a different route: the hand sees what you reach for with its own camera, feels with its own sensors, and does the fine work itself. You only bring it close and confirm."),
            Para("That is shared control: the person decides what and when, the hand works out how. Mouchoux and colleagues (2021) showed vision-based semi-autonomous control of a prosthesis made tasks faster and needed less effort than conventional control; Ghazaei and colleagues (2017) showed a simple camera can pick the right grasp for an object.")),
        Card(H("The door handle"),
            Para("The goal behaviour, in one example: you reach for a door. The camera sees a handle getting closer, the hand opens to the right shape, and when it arrives it closes with a firm grip, firm enough to turn the handle and not so hard that it hurts. If you pull back, it relaxes. The simulator's door handle is a first step toward that.")),
        Card(H("What has to be true first"),
            Para("• It must never surprise the wearer: no grab without clear intent, and an easy way to say no."),
            Para("• Hard limits live in the microcontroller, below the AI: power caps, current and force limits, a watchdog and an emergency stop."),
            Para("• It must learn the wearer's own hand quickly, because every build is a little different."),
            Para("• It must be tested with people who would use it, with clinicians, long before any real use.")));

    FrameworkElement WiringPage()
    {
        var img1 = Picture("breadboard.png"); img1.MaxWidth = 1100;
        var img2 = Picture("schematic.png"); img2.MaxWidth = 1100;
        return Text(
            Card(H("Breadboard view"), Para("Modules and wires as they sit on the bench. Wire colours: red 3.3 V, black ground, dark red motor power, blue and yellow I2C, green position, purple force, orange motor PWM.", 2), img1),
            Card(H("Schematic"), Para("The same circuit as a schematic. Net labels with the same name are connected.", 2), img2),
            Card(H("One source of truth"), Para("tools/netlist.py lists every connection. tools/circuit.py draws both pictures from it and writes the firmware's pins.h and docs/WIRING.md, so the drawings, the pin table and the code cannot disagree.", 2)));
    }

    FrameworkElement PartsPage() => Text(
        Card(H("The controller: ESP32-S3"),
            Para("An ESP32-S3 development board (about $10 to $15): two 240 MHz 32-bit cores, up to 20 analog inputs, native USB, and the Arduino tools. Look for one with a USB-C port; many current boards have one."),
            Para("Any board works if it has, at the least: 10 analog inputs (or an ADS1115 add-on), I2C, a spare UART for the camera, and USB. Other good fits: Arduino Nano ESP32 (USB-C), Teensy 4.1 (very fast, 18 analog inputs), Raspberry Pi Pico 2 with two ADS1115 boards. An Arduino Mega also runs the firmware for bench tests."),
            Para("Five motors need 15 control signals, more than the analog inputs leave free, so a PCA9685 16-channel board makes them over two I2C wires. That is the usual Arduino-style answer.")),
        Card(H("The parts"),
            Para("• 5 × N20 6 V gear motors winding tendon spools, plus return springs or elastic\n• 3 × TB6612FNG dual motor drivers\n• 1 × PCA9685 16-channel PWM board\n• 5 × 10 kΩ potentiometers on the spools (or AS5600 magnetic encoders in analog mode)\n• 5 × FSR402 pressure sensors with 10 kΩ resistors\n• 1 × INA219 current sensor\n• 1 × latching emergency stop button that cuts motor power\n• a 6 V 2 A supply for the motors\nRoughly $90 to $160 without the hand itself. Full list with prices: docs/WIRING.md.")),
        Card(H("The camera"),
            Para("Free to start: any USB webcam with MediaPipe Hand Landmarker on the PC (vision/webcam_mediapipe.py)."),
            Para("Plug-in options that run the hand model on the camera and send points to the controller:\n• DFRobot HuskyLens 2 (about $90): hand keypoints and gestures built in, UART or I2C. The easiest.\n• Sipeed MaixCAM or MaixCAM-Pro (about $40 to $75): 21-point hand model in MaixPy, UART. Best value; script in vision/maixcam_hand.py.\n• OpenMV N6 (about $180): MediaPipe hand at roughly 20 frames a second, very well documented.\n• Seeed Grove Vision AI V2 (about $16): cheap, but no hand-point model out of the box."),
            Small("Prices are typical late-2026 online prices, rounded.")),
        Card(H("Later: one box"),
            Para("Arduino UNO Q pairs a Linux processor with a microcontroller on one board, so the AI and the hand controller could live together. It has only six analog inputs, so it would still need the add-on boards.")));

    FrameworkElement TestingPage()
    {
        string md;
        using (var s = typeof(MainWindow).Assembly.GetManifestResourceStream("TESTING.md"))
        using (var r = new StreamReader(s!)) md = r.ReadToEnd();
        var doc = new StackPanel();
        foreach (var raw in md.Split('\n'))
        {
            var line = raw.TrimEnd('\r');
            if (line.StartsWith("# ")) continue;
            if (line.StartsWith("## ")) doc.Children.Add(new TextBlock { Text = line[3..], FontSize = 17, FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 18, 0, 4), TextWrapping = TextWrapping.Wrap });
            else if (line.StartsWith("### ")) doc.Children.Add(new TextBlock { Text = line[4..], FontSize = 14, FontWeight = FontWeights.SemiBold, Margin = new Thickness(0, 12, 0, 2), TextWrapping = TextWrapping.Wrap });
            else if (line.StartsWith("|"))
            {
                if (line.Replace("|", "").Replace("-", "").Trim().Length == 0) continue;
                var cells = line.Trim('|').Split('|').Select(c => c.Trim().Replace("`", "")).ToArray();
                var g = new Grid { Margin = new Thickness(0, 2, 0, 2) };
                double[] widths = cells.Length == 3 ? [270, 80, 520] : Enumerable.Repeat(870.0 / cells.Length, cells.Length).ToArray();
                for (int k = 0; k < cells.Length; k++)
                {
                    g.ColumnDefinitions.Add(new ColumnDefinition { Width = new GridLength(widths[Math.Min(k, widths.Length - 1)]) });
                    var t = new TextBlock { Text = cells[k], TextWrapping = TextWrapping.Wrap, Margin = new Thickness(0, 0, 12, 0) };
                    if (cells[k].StartsWith("Tested") || cells[k].StartsWith("Passes")) t.Foreground = Draw.Green;
                    else if (cells[k].StartsWith("Not yet") || cells[k].StartsWith("Untested")) t.Foreground = Draw.Amber;
                    else if (cells[k] is "Area" or "Status" or "How it was checked" or "Part") t.FontWeight = FontWeights.SemiBold;
                    Grid.SetColumn(t, k);
                    g.Children.Add(t);
                }
                doc.Children.Add(g);
            }
            else if (line.Trim().Length > 0) doc.Children.Add(Para(line.Replace("**", "").Replace("`", ""), 4));
        }
        return Text(Card(doc));
    }

    FrameworkElement ResearchPage() => Text(
        Card(H("Learning a body from scratch"),
            Para("Kwiatkowski and Lipson (2019, Science Robotics) had a robot arm learn a model of itself from about a thousand random movements, then use that self-model for tasks. Chen and colleagues (2022, Science Robotics) did it from camera images alone. This lab's stage 1 and 2 follow the same idea on a hand, with far fewer movements because the model is small."),
            Para("Motor babbling (random movements) and goal babbling (trying to reach goals) are both studied ways for robots to learn their own bodies; goal babbling usually needs fewer tries. Infants copy hand movements within weeks of birth (Meltzoff and Moore, 1997).")),
        Card(H("Learning from people"),
            Para("MediaPipe Hands (Zhang and colleagues, 2020) finds 21 hand points in ordinary video. DexMV (2021) turned human videos into training data for robot hands. Paying people to film their hands is now a business, with real privacy questions about what else the camera sees.")),
        Card(H("Simulation and the real world"),
            Para("OpenAI's Dactyl (2018) learned in simulation where every hand was slightly different (domain randomization) and then worked on the real one. This simulator does the same: every hand number has different motor strength, springs, dead zones and wiring."),
            Para("Large vision-language-action models (NVIDIA GR00T, Gemini Robotics) split control into a slow planner and a fast controller. This lab is the fast part plus a small planner, and the interface is built so a bigger model could take over the planning.")),
        Card(H("Hands people can build"),
            Para("The LEAP Hand (Shaw, Agarwal and Pathak, 2023) is an open robot hand that costs about $2,000 and takes about four hours to build. This project aims lower: hobby motors and tendons, so anyone can start.")),
        Card(H("Honest caveats"),
            Para("The simulator is simple: fingers are chains of three joints, objects are spheres and bars, and grip force is a model, not measured. The real hardware has not been built and tested yet. The results here show the method works in principle; they are not evidence that it works on a real hand or for a real person. See Testing status.")));

    FrameworkElement EnvironmentPage()
    {
        var py = Engine.FindPython();
        string pyText = py == null ? "Python 3.10 or newer: not found. Install it from python.org." : $"Python {py.Value.version}: found ({py.Value.exe} {py.Value.prefix.Trim()}).";
        string serial = py != null && Engine.HasModule(py.Value.exe, py.Value.prefix, "serial") ? "pyserial: installed (the real hand can connect)." : "pyserial: not installed. Needed only for the real hand (see Connect a hand).";
        string mpl = py != null && Engine.HasModule(py.Value.exe, py.Value.prefix, "matplotlib") ? "matplotlib: installed (you can redraw the wiring diagrams)." : "matplotlib: not installed. Needed only to redraw the wiring diagrams.";
        return Text(Card(H("This PC"), Para(pyText), Para(serial), Para(mpl),
            Para($"Engine: {Engine.EngineDir}"), Para($"Hand profile: {ProfilePath}"),
            Para($"Board list: {Path.Combine(Engine.AppDir, "boards.json")}"),
            Small("The engine and its simulator use only the Python standard library.")));
    }
}
