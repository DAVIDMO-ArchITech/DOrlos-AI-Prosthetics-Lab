"""The single source of truth for the hand's wiring.

Every diagram (breadboard picture, schematic), the pin table in docs/WIRING.md and the firmware's
pins.h are generated from this file, so they can never disagree. Change a pin here, then run
    python tools/circuit.py
"""

BOARD = "ESP32-S3-DevKitC-1"

# Header order of the ESP32-S3-DevKitC-1 (check against the silkscreen of your board).
ESP_LEFT = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11",
            "12", "13", "14", "5V", "GND"]
ESP_RIGHT = ["GND", "43", "44", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47",
             "21", "20", "19", "GND", "GND"]

# signal -> (ESP32-S3 GPIO, Arduino Mega pin, what it does)
PINS = {
    "S1": (1, "A0", "Position sensor, finger line 1 (10k pot or AS5600 OUT)"),
    "S2": (2, "A1", "Position sensor, finger line 2"),
    "S3": (4, "A2", "Position sensor, finger line 3"),
    "S4": (5, "A3", "Position sensor, finger line 4"),
    "S5": (6, "A4", "Position sensor, finger line 5"),
    "F1": (7, "A5", "Fingertip force sensor 1 (FSR402 + 10k to GND)"),
    "F2": (8, "A6", "Fingertip force sensor 2"),
    "F3": (9, "A7", "Fingertip force sensor 3"),
    "F4": (10, "A8", "Fingertip force sensor 4"),
    "F5": (11, "A9", "Fingertip force sensor 5 (ADC2: keep WiFi off)"),
    "SDA": (12, "20", "I2C data: PCA9685 motor signals (0x40), INA219 current (0x41)"),
    "SCL": (13, "21", "I2C clock"),
    "VSENSE": (14, "22", "Motor power present (divider 10k/4.7k after the E-stop). LOW = E-stop pressed"),
    "CAM_TX": (17, "18", "UART to the vision module RX"),
    "CAM_RX": (18, "19", "UART from the vision module TX"),
}

# PCA9685 channel plan: motor k (1-5) uses PWM, IN1, IN2; channel 15 enables all drivers (STBY).
PCA_ADDR, INA_ADDR = 0x40, 0x41
MOTORS = []
for k in range(5):
    driver, side = k // 2 + 1, "AB"[k % 2]
    MOTORS.append({"motor": f"M{k + 1}", "pwm": 3 * k, "in1": 3 * k + 1, "in2": 3 * k + 2,
                   "driver": f"U{driver + 2}", "side": side})
STBY_CHANNEL = 15

PARTS = [
    ("U1", BOARD, "Main controller: reads every sensor, runs the safety rules, talks to the PC over native USB", "$10-15"),
    ("U2", "PCA9685 16-channel PWM board", "Makes the 15 motor-driver signals over I2C (address 0x40)", "$3-6"),
    ("U3-U5", "TB6612FNG dual motor driver board x3", "Each drives two motors in both directions (U5 uses one side)", "$3-5 each"),
    ("U6", "INA219 current sensor board", "Total motor current on I2C (bridge A0 for address 0x41)", "$2-4"),
    ("M1-M5", "N20 gear motor 6 V, 100-300 rpm x5", "Winds each finger's tendon spool", "$3-5 each"),
    ("RV1-RV5", "10k linear potentiometer x5 (or AS5600 boards in analog mode)", "Spool position, 0-3.3 V", "$0.50-3 each"),
    ("FSR1-FSR5", "FSR402 force sensitive resistor x5", "Fingertip pressure", "$2-7 each"),
    ("R1-R5", "10k resistor x5", "FSR divider to ground", "cents"),
    ("R6, R7", "10k and 4.7k resistors", "Motor-power sense divider for the E-stop line", "cents"),
    ("SW1", "Latching mushroom E-stop, normally closed", "Cuts motor power in hardware", "$4-8"),
    ("J1", "6 V 2 A supply (or 2xAA-NiMH x4 pack) with DC jack", "Motor power, separate from the logic", "$6-10"),
    ("CAM", "Vision module (HuskyLens 2, MaixCAM or a USB webcam on the PC)", "Hand points and object boxes", "$40-90"),
]

# Nets drawn in the schematic: net name -> list of (part, pin)
NETS = {
    "3V3": [("U1", "3V3"), ("U2", "VCC"), ("U3", "VCC"), ("U4", "VCC"), ("U5", "VCC"), ("U6", "VCC")]
           + [(f"RV{k}", "1") for k in range(1, 6)] + [(f"FSR{k}", "1") for k in range(1, 6)],
    "GND": [("U1", "GND"), ("U2", "GND"), ("U3", "GND"), ("U4", "GND"), ("U5", "GND"), ("U6", "GND"), ("J1", "-"),
            ("R7", "2"), ("CAM", "GND")] + [(f"RV{k}", "3") for k in range(1, 6)] + [(f"R{k}", "2") for k in range(1, 6)],
    "VBAT": [("J1", "+"), ("SW1", "1")],
    "VM_SW": [("SW1", "2"), ("U6", "VIN+")],
    "VM": [("U6", "VIN-"), ("U3", "VM"), ("U4", "VM"), ("U5", "VM"), ("R6", "1")],
}
