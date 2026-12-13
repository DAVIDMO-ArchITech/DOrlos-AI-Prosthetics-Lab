# D.Orlo's AI Prosthetics Lab

An AI that learns to control a robot body by itself, with almost no training from the person using it.
The first body is a robotic hand for people who have lost one. No brain implant: the hand watches with a camera,
feels with its fingertips, and learns from practice.

![The app learning to grab an egg](docs/img/app-learn.png)

> **Not a medical device.** This is a research and hobby project. Everything here runs on a simulated hand and an
> emulated controller; the real hand has not been built yet. See [TESTING.md](TESTING.md) for exactly what has been tested.

## The idea

Let the AI learn to control a robot body by itself, with almost no training from the person using it. Think of Neo in
*The Matrix*: the kung fu is uploaded, and his body already knows how to make the moves. Here the AI gets a body it has
never seen and wires itself to it: which line moves which finger, which way, how far and how hard. Then it learns a
skill by watching a person do it, and practices until it is reliable.

The first body is a robotic hand for people who have lost one. Five motors pull tendons to curl the fingers and springs
open them again. Each finger has a position sensor and a fingertip pressure sensor. A camera watches the hand and
whatever is in front of it.

The AI gets nothing but labeled lines: five motor lines it can power, five position lines, five pressure lines, the motor
current, the emergency stop and the camera. Nobody tells it which line belongs to which finger. The person wearing the
hand does not program anything: plug it in, let it meet its body, show it a grab, and it learns the rest.

### Five stages

1. **Meet the body.** Short pulses on each motor line while it watches the camera and the sensors: which finger moved,
   which way, and which sensor saw it. Then it calibrates each sensor against the camera and measures each finger's dead
   zone and range (researchers call this motor babbling).
2. **Practice.** It picks target poses, tries to reach each one, and fits a small model of each finger from every try.
   The error shrinks over a couple of dozen tries, not millions.
3. **Watch a demonstration.** A video of a person's hand grabbing the object, tracked as the 21 hand points a camera model
   like MediaPipe gives. It pulls out the open pose, the closed pose, the timing and which finger leads.
4. **Grab it.** It copies the movement, closes fast until near the object and then slowly until it feels contact, and
   holds with a target force. A slip means grip harder next time; a crack means softer.
5. **Assist.** A person's arm carries the hand toward an object, a door handle say. The AI opens the hand only when the
   intent is clear, grabs on arrival, and relaxes instead of guessing when the person changes their mind.

## Results in simulation

Six simulated hands, each with its wiring scrambled differently ([tools/figures.py](tools/figures.py),
[docs/results.json](docs/results.json)):

- The wiring was found on **6 of 6** hands.
- **36 of 36** grab runs mastered across the egg, ball and door handle, with and without force sensors.
- **0** safety stops.
- Egg with fingertip sensors: 3.0 attempts and **no eggs cracked**. Without sensors: 5.2 attempts and 1.8 eggs cracked
  on average, learned from the cracks.

| Practice | Grabbing |
|---|---|
| ![Practice error](docs/img/practice.png) | ![Grab attempts](docs/img/grabs.png) |

## The Windows app

| 1 · Connect a hand | 2 · Calibrate & drive |
|---|---|
| ![Connect a hand](docs/img/app-connect.png) | ![Calibrate and drive](docs/img/app-calibrate.png) |

- **Connect a hand:** a simulated hand, an emulated USB controller that speaks the real protocol, or the real hand.
  The app watches USB for a new board, ranks ports by vendor ID ([src/boards.json](src/boards.json), regex rules so
  newer boards are not locked out), and checks it with a handshake before driving any motor.
- **Calibrate & drive:** the simple way. Move each finger by hand to register its sensor, pulse each motor to assign
  it, drive fingers with sliders, play preset poses and motions, and test position memory.
- **Watch it learn:** run the five stages on a simulated hand and watch the camera view, every line and what the AI is thinking.
- **Wiring, Parts & boards, Testing status, Research:** the build docs, inside the app.

## Hardware

- **Controller:** ESP32-S3-DevKitC-1 (USB-C, native USB). Any fast board with enough pins and USB works; see
  [docs/HARDWARE.md](docs/HARDWARE.md).
- **Motors:** 5 N20 6 V gear motors pulling tendons, 3 × TB6612 drivers, driven through one PCA9685.
- **Sensors:** 5 position pots, 5 FSR402 fingertip pressure sensors, an INA219 current sensor, and a latching emergency stop that cuts motor power in hardware.
- **Camera:** a webcam with MediaPipe on the PC, or an AI camera module; see the camera table in HARDWARE.md.

| Breadboard | Schematic |
|---|---|
| ![Breadboard](docs/img/breadboard.png) | ![Schematic](docs/img/schematic.png) |

Pin-by-pin wiring: [docs/WIRING.md](docs/WIRING.md). The firmware is in
[firmware/hand_controller](firmware/hand_controller); it enforces its own safety limits (power cap, current limit,
force limit, E-stop, a 250 ms watchdog) whatever the PC says. The protocol and why it runs over native USB instead of a
plain serial link: [docs/INTERFACE.md](docs/INTERFACE.md).

## Download

Get the zip from [Releases](https://github.com/DAVIDMO-ArchITech/DOrlos-AI-Prosthetics-Lab/releases), unzip it anywhere and run
`AIProstheticsLab.exe`. It needs Windows 10 or 11 (64-bit) and Python 3.10 or newer from
[python.org](https://www.python.org/downloads/); nothing else to install.

## Build from source

You need Windows 10 or 11, the [.NET 11 SDK](https://dotnet.microsoft.com/download) and Python 3.10 or newer.
The engine uses only the Python standard library; a real hand also needs `pyserial` (the app offers to install it).

```
git clone https://github.com/DAVIDMO-ArchITech/DOrlos-AI-Prosthetics-Lab
cd DOrlos-AI-Prosthetics-Lab
dotnet run --project src -c Release
```

Without the app:

```
python engine/hand_lab.py --headless          # run all five stages on a simulated hand
python -m unittest discover -s tests          # the 19 tests
```

## Repository

| Folder | What is in it |
|---|---|
| [engine/](engine) | The AI, the simulated hand, the safety layer, the serial link and the calibration tools (Python) |
| [src/](src) | The Windows app (WPF, .NET 11) |
| [firmware/](firmware) | Arduino firmware for the hand controller |
| [vision/](vision) | Camera adapters (MediaPipe webcam, MaixCAM), not yet tested on hardware |
| [tools/](tools) | Generators for the diagrams, pin file, figures and icon |
| [tests/](tests) | Automated tests |
| [docs/](docs) | Hardware, interface, wiring and research notes |
| [archive/v0/](archive/v0) | The earlier "embodied testbed" version of this idea |

Research behind the design, with sources: [docs/RESEARCH.md](docs/RESEARCH.md).

## License

Apache 2.0, see [LICENSE](LICENSE) and [NOTICE](NOTICE). The app's styles are MIT, see
[THIRD-PARTY-LICENSE.txt](THIRD-PARTY-LICENSE.txt).
