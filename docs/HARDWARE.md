# Hardware

Cheap, modular, Arduino-style parts that are easy to buy and easy to program. Wiring, pin table and the
full parts list with prices: [WIRING.md](WIRING.md). Nothing here has been built and tested yet; see
[TESTING.md](../TESTING.md).

## What the controller board must have

Any board works if it has:

- **Speed:** a 32-bit processor, 100 MHz or more (the control loop runs at 100 Hz with room to spare).
- **Inputs:** 10 analog inputs (5 position, 5 pressure), or fewer plus an ADS1115 add-on board.
- **Buses:** I2C (motor board and current sensor) and one spare UART (camera module).
- **USB:** ideally native USB, which runs at 12 Mbit/s whatever baud rate is set (see
  [INTERFACE.md](INTERFACE.md)). USB-C is preferred.

The app does not lock you to one board. It recognises common USB vendors from `src/boards.json`
(regular expressions, easy to extend) and trusts any port whose firmware answers the handshake.

## The pick: ESP32-S3 development board

About $10 to $15. Two 240 MHz cores, up to 20 analog inputs, native USB, and the Arduino tools.
Many current ESP32-S3 boards have USB-C; check the listing.

- ADC2 pins (GPIO11 to GPIO20) cannot read while WiFi is on. Only F5 uses one, and the firmware keeps
  WiFi off. GPIO3 is a strapping pin, so it is skipped.
- Five motors need 15 signals (PWM plus two direction pins each). A **PCA9685** 16-channel PWM board
  makes them over two I2C wires, leaving plenty of pins.

Other boards that fit:

| Board | Why | Catch |
|---|---|---|
| Arduino Nano ESP32 | Same chip, USB-C, Arduino-made | 8 analog inputs: add an ADS1115 |
| Teensy 4.1 | 600 MHz, 18 analog inputs | Micro-USB, about $30 |
| Raspberry Pi Pico 2 | Cheap, fast, good USB | 3 analog inputs: add two ADS1115 boards |
| Arduino Mega 2560 | 16 analog inputs, the firmware already compiles for it | 8-bit and 5 V: bench tests only |
| Arduino UNO Q | Linux and a microcontroller on one board, so the AI could live on the hand | 6 analog inputs: needs add-on boards |

## Motors and sensors

- **N20 6 V gear motors** wind a spool that pulls a tendon (fishing line) to curl each finger. Elastic or
  springs open it again, so the hand rests in a gentle curl with no power.
- **TB6612FNG** dual drivers, three boards for five motors.
- **Position:** a 10 kΩ potentiometer on each spool, or an **AS5600** magnetic encoder in analog-out mode
  (its I2C address is fixed, so five on one bus would clash; analog mode avoids that).
- **Pressure:** **FSR402** on each fingertip, with a 10 kΩ resistor to ground. Calibrate with known weights.
- **Current:** an **INA219** on the motor supply. Bridge its A0 pad so its address (0x41) does not clash
  with the PCA9685 (0x40).
- **Emergency stop:** a latching mushroom button that cuts motor power in hardware. A divider reports
  "motor power present" to the controller, so the firmware also knows.

## The camera

| Option | Price | Hand points | How it connects | Notes |
|---|---|---|---|---|
| USB webcam + MediaPipe on the PC | $0 to $30 | 21, with depth | USB to the PC | Free start; `vision/webcam_mediapipe.py` |
| DFRobot HuskyLens 2 | about $90 | 21 + gestures built in | UART or I2C | Easiest plug-in module |
| Sipeed MaixCAM / MaixCAM-Pro | about $40 to $75 | 21 (MaixPy) | UART | Best value; `vision/maixcam_hand.py` |
| OpenMV N6 | about $180 | MediaPipe, about 20 fps | UART, USB | Very well documented |
| Seeed Grove Vision AI V2 | about $16 | none out of the box | UART, I2C | Cheapest, but needs your own model |

Prices are typical late-2026 online prices, rounded.

## Diagrams without Fritzing

Fritzing's free route is building it from source, which needs Visual Studio and Qt (tens of GB). Instead,
`tools/circuit.py` draws a breadboard view and a schematic from `tools/netlist.py` with matplotlib, and
writes the firmware's `pins.h` from the same list, so pictures and code always agree. KiCad (free) is
the natural next step for a real circuit board.

## Flashing the firmware

1. Install the Arduino IDE 2 (or arduino-cli) and the **esp32** board package by Espressif.
2. Open `firmware/hand_controller/hand_controller.ino`, choose **ESP32S3 Dev Module**, and set
   **USB CDC On Boot: Enabled** so the native USB port is the serial port.
3. Upload. The Connect page of the app should find the board and complete the handshake.

No extra libraries: the PCA9685 and INA219 are driven directly over I2C.
