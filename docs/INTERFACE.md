# The interface between the AI and the hand

The AI sees the hand only as labeled lines. It is never told which line belongs to which finger.

| Line | What it is | Range | Notes |
|---|---|---|---|
| M1–M5 | Motor power | −1 to +1 | Sign sets the direction. Which finger, and which sign curls it, the AI finds out. |
| S1–S5 | Position sensor on each tendon spool | 0–4095 | 12-bit raw counts. Zero, direction and scale unknown until calibrated. |
| F1–F5 | Fingertip pressure | newtons | Same connector order as S1–S5. Optional. |
| I | Total motor current | amps | A jump means a finger is stalled or squeezing. |
| E | Emergency stop | pressed or not | Hardware cuts motor power; the AI must stop and wait. |
| CAM | Camera | 21 points + objects | Hand points in image pixels (MediaPipe order) and objects with label and distance. |

The same calls work on every hand (`engine/body.py`): `drive(line, power)`, `stop()`, `read()`, `look()`,
`wait(seconds)`. `SafeBody` sits in between and cannot be switched off by the AI: power cap, current and
force limits, E-stop.

## Serial protocol (hand ↔ PC)

Plain text lines, so you can watch it in any serial monitor. The firmware is in `firmware/hand_controller`;
the PC side is `engine/serial_body.py`; `EmulatedPort` there is a software copy of the firmware for tests.

Hand to PC:

```
D <ms> <S1..S5> <F1..F5> <mA> <estop> <safety>     about 100 times a second; F is -1 when not fitted
H <ms> <x1> <y1> ... <x21> <y21>                    hand points from the vision module
O <ms> <id> <x> <y> <w> <h>                         an object box from the vision module
! <code> <text>                                    safety stop: 1 E-stop, 2 current, 3 force, 4 watchdog
OK <what>                                          reply to a command
HELLO DOrlos-Hand <fw> <nonce> <board> force=1 pca=1 ina=1
```

PC to hand:

```
HELLO <nonce>                    handshake: the hand must echo the random number
M <line 1-5> <power -1000..1000> motor power in thousandths
X                                stop all motors
P                                ping
L <max power> <max mA> <max force counts>    safety limits (defaults 850, 2000, 3400 ≈ 6 N)
C                                clear a latched safety stop (only while the E-stop is released)
R <hz>                           stream rate
```

### Connecting safely

1. The app sees a new serial port and reads its USB vendor and product ID. `src/boards.json` holds
   regular-expression patterns for common boards (Espressif, Arduino, CH340, CP210x, FTDI, Raspberry Pi,
   Adafruit, Seeed, SparkFun, Teensy, ST). The list only orders the ports, so new boards are not locked out.
2. It sends `HELLO <random number>`. Only a device that answers `HELLO DOrlos-Hand` with the same number
   is used. The answer also says which parts answered on I2C.
3. Motor commands must keep coming: if the PC goes quiet for 250 ms the firmware stops every motor.
4. If the port disappears, the app switches back to the simulated hand.

### Is serial fast enough?

The sensor stream is about 70 bytes × 100 per second = 7 KB/s, and hand points add about
180 bytes × 30 per second = 5.4 KB/s: roughly 125 kbit/s in total.

- A classic UART at 115200 baud carries about 11.5 KB/s, which is **not enough** for both at full rate.
- The ESP32-S3's **native USB** port runs at 12 Mbit/s full speed whatever baud rate is set, with
  1 ms frames: plenty, and free. That is why the design uses it.

If more is ever needed, in order of effort: send binary instead of text (about 3× smaller); lower the
hand-point rate (the AI needs 30 per second at most); put the camera on the PC instead (a USB webcam with
MediaPipe never passes through the microcontroller); or use the ESP32-S3's WiFi with UDP (then F5 must
move off its ADC2 pin, see WIRING.md).

## The app ↔ engine pipe

`engine/hand_lab.py --serve` speaks JSON lines on stdin and stdout. Messages out: `frame`, `log`,
`metric`, `phase`, `map`, `busy`, `done`, `error`, `reset`, `connect`, `pulsed`, `ask`. Commands in are listed at
the top of `hand_lab.py`. Learning: `run`, `stop`, `reset`, `options`, `connect`, `answer`. Calibration
(`engine/calib.py`): `drive`, `pulse`, `push`, `profile`, `goto`, `target`, `preset`, `sequence`, `memory`.

## The calibration profile

The Calibrate page saves `%LOCALAPPDATA%\DOrlos-AI-Prosthetics-Lab\hand-profile.json`:

```json
{"fingers": [{"name": "thumb", "sense": 2, "motor": 3, "sign": 1, "open": 1296, "closed": 2162}, ...]}
```

`sense` and `motor` count from 0 (S1 is 0). With it every finger has a position from 0 % (open) to
100 % (closed), and `calib.Mover` drives fingers to target percentages.
