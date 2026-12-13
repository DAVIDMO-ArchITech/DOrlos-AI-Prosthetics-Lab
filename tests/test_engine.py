"""Checks for the learning engine, the safety layer and the serial protocol. Standard library only.

    python -m unittest discover -s tests -v
"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine"))

from body import SafeBody, SimWorld  # noqa: E402
from geometry import FINGERS  # noqa: E402
from learner import Learner  # noqa: E402
from serial_body import EmulatedPort, SerialBody, fsr_newtons, parse  # noqa: E402
from calib import PRESETS, Mover, memory_test, positions  # noqa: E402


def learner_for(seed=7, force=True, log=None):
    world = SimWorld(seed=seed, force_sensors=force)
    body = SafeBody(world)
    metrics = []
    ai = Learner(body, say=(log.append if log is not None else lambda t: None),
                 metric=lambda kind, data: metrics.append(dict(data, type=kind)))
    return world, body, ai, metrics


class MeetTheBody(unittest.TestCase):
    def test_finds_hidden_wiring_on_several_hands(self):
        for seed in (1, 2, 3, 7):
            world, _, ai, _ = learner_for(seed)
            ai.meet()
            truth = world.truth()
            for line, finger in enumerate(truth["motor_finger"]):
                i = FINGERS.index(finger)
                self.assertEqual(ai.map.motor_of[i], line, f"seed {seed}: motor line for {finger}")
                self.assertEqual(ai.map.sign[i], truth["motor_sign"][line], f"seed {seed}: direction of {finger}")
            for line, finger in enumerate(truth["sense_finger"]):
                self.assertEqual(ai.map.sense_of[FINGERS.index(finger)], line, f"seed {seed}: sense line for {finger}")

    def test_sensor_calibration_agrees_with_camera(self):
        _, _, ai, _ = learner_for(7)
        ai.meet()
        for i in range(5):
            self.assertGreater(ai.map.cal[i][2], 0.8, FINGERS[i])


class Practice(unittest.TestCase):
    def test_reaches_poses_within_a_few_degrees(self):
        _, _, ai, metrics = learner_for(7)
        ai.meet()
        ai.practice()
        errors = [m["error"] for m in metrics if m["type"] == "practice"]
        self.assertEqual(len(errors), 24)
        self.assertLess(sum(errors[-8:]) / 8, 4.0)


class Grab(unittest.TestCase):
    def outcomes(self, kind, force):
        _, body, ai, metrics = learner_for(7, force)
        ai.meet()
        ai.practice(8)
        mastered = ai.grab(kind)
        return mastered, [m["outcome"] for m in metrics if m["type"] == "grab"], body

    def test_egg_with_force_sensors_never_cracks(self):
        mastered, outcomes, body = self.outcomes("egg", True)
        self.assertTrue(mastered)
        self.assertNotIn("cracked", outcomes)
        self.assertEqual(body.events, [])

    def test_egg_without_sensors_learns_from_mistakes(self):
        mastered, outcomes, _ = self.outcomes("egg", False)
        self.assertTrue(mastered)
        self.assertLessEqual(len(outcomes), 8)

    def test_door_handle_and_ball(self):
        for kind in ("handle", "ball"):
            mastered, outcomes, _ = self.outcomes(kind, True)
            self.assertTrue(mastered, kind)
            self.assertEqual(outcomes[-3:], ["held"] * 3, kind)


class Assist(unittest.TestCase):
    def test_waits_when_person_changes_mind_and_helps_when_they_mean_it(self):
        log = []
        _, _, ai, _ = learner_for(7, log=log)
        ai.meet()
        ai.practice(8)
        ai.watch("egg")
        ai.grab("egg")
        ai.assist("egg")
        text = "\n".join(log)
        self.assertIn("Correct: no grab when the person changed their mind.", text)
        self.assertIn("Holding it for the person (held).", text)


class Safety(unittest.TestCase):
    def test_force_limit_stops_motors(self):
        world = SimWorld(seed=7, scramble=False)
        body = SafeBody(world, max_force=0.5)
        world.place("handle")
        for n in range(5):
            body.drive(n, 0.8)
        for _ in range(60):
            body.wait(1 / 30)
            body.read()
        self.assertTrue(body.events)
        self.assertIn("fingertip force", body.events[0][1])

    def test_power_is_capped(self):
        world = SimWorld(seed=7)
        body = SafeBody(world, max_power=0.5)
        body.drive(0, 1.0)
        self.assertAlmostEqual(world.hand.power[0], 0.5)

    def test_emergency_stop(self):
        world = SimWorld(seed=7)
        body = SafeBody(world)
        world.hand.estop = True
        body.drive(0, 0.6)
        body.read()
        self.assertEqual(world.hand.power[0], 0.0)
        self.assertIn("emergency stop", body.events[0][1])


class Protocol(unittest.TestCase):
    def test_parse_lines(self):
        d = parse("D 1200 2048 2050 1999 3000 100 0 15 -1 4095 7 350 0 0")
        self.assertEqual(d["S"], [2048, 2050, 1999, 3000, 100])
        self.assertEqual(d["F"][2], -1)
        self.assertEqual(d["mA"], 350)
        self.assertFalse(d["E"])
        h = parse("H 5 " + " ".join(str(k) for k in range(42)))
        self.assertEqual(h["points"][20], (40, 41))
        self.assertEqual(parse("O 5 1 320 240 80 60")["w"], 80)
        self.assertIsNone(parse("D 1 2 3"))
        self.assertIsNone(parse("garbage"))

    def test_fsr_curve_round_trip(self):
        for n in (0.2, 1.0, 3.0, 6.0):
            self.assertAlmostEqual(fsr_newtons(EmulatedPort._fsr_adc(n)), n, delta=0.05 * n + 0.01)
        self.assertIsNone(fsr_newtons(-1))

    def test_serial_body_moves_a_finger_through_the_emulator(self):
        port = EmulatedPort(seed=7)
        try:
            hand = SerialBody(port, ask=lambda text: "")
            before = hand.read()["S"]
            hand.drive(0, 0.5)
            hand.wait(0.4)
            after = hand.read()["S"]
            hand.stop()
            moved = max(abs(a - b) for a, b in zip(after, before))
            self.assertGreater(moved, 50)
            self.assertEqual(len(hand.look()["hand"]), 21)
        finally:
            port.close()

    def test_handshake_identifies_the_firmware(self):
        port = EmulatedPort(seed=7)
        try:
            hand = SerialBody(port, ask=lambda text: "")
            self.assertEqual(hand.info["board"], "emulator")
            self.assertEqual(hand.info["force"], "1")
        finally:
            port.close()

    def test_handshake_rejects_a_silent_device(self):
        class Silent:
            def write(self, data):
                return len(data)

            def readline(self):
                time.sleep(0.01)
                return b""
        with self.assertRaises(RuntimeError):
            SerialBody(Silent(), ask=lambda text: "")

    def test_watchdog_stops_motors_when_the_pc_goes_quiet(self):
        port = EmulatedPort(seed=7)
        try:
            port.write(b"M 1 600\n")
            time.sleep(0.5)
            self.assertEqual(port.hand.power[0], 0.0)
        finally:
            port.close()


def calibrate_by_hand(world, body):
    """What a person does in the app's Calibrate page: bend each finger open and closed by hand,
    then tap each motor line and say which finger moved."""
    fingers = []
    for i in range(5):
        world.hand.hold_finger(i, 0)
        world.wait(0.2)
        opened = body.read()["S"]
        world.hand.hold_finger(i, world.hand.fingers[i].max_curl * 0.95)
        world.wait(0.2)
        closed = body.read()["S"]
        world.hand.hold_finger(i, None)
        world.wait(0.8)
        line = max(range(5), key=lambda n: abs(closed[n] - opened[n]))
        fingers.append({"name": FINGERS[i], "sense": line, "open": opened[line], "closed": closed[line], "motor": None, "sign": 1})
    for line in range(5):
        before = body.read()["S"]
        body.drive(line, 0.4)
        world.wait(0.3)
        body.drive(line, 0.0)
        after = body.read()["S"]
        world.wait(0.8)
        n = max(range(5), key=lambda k: abs(after[k] - before[k]))
        f = next(f for f in fingers if f["sense"] == n)          # the person clicks the finger that moved
        f["motor"] = line
        moved_closed = (after[n] - before[n]) * (f["closed"] - f["open"]) > 0
        f["sign"] = 1 if moved_closed else -1
    return {"fingers": fingers}


class Calibration(unittest.TestCase):
    def setUp(self):
        self.world = SimWorld(seed=5)
        self.body = SafeBody(self.world)
        self.profile = calibrate_by_hand(self.world, self.body)

    def test_profile_matches_hidden_wiring(self):
        truth = self.world.truth()
        for f in self.profile["fingers"]:
            self.assertEqual(truth["sense_finger"][f["sense"]], f["name"])
            self.assertEqual(truth["motor_finger"][f["motor"]], f["name"])
            self.assertEqual(truth["motor_sign"][f["motor"]], f["sign"])

    def test_presets_reach_their_targets(self):
        mover = Mover(self.body, self.profile)
        for name in ("Fist", "Point", "Open hand", "Peace sign"):
            err = mover.goto(PRESETS[name], 2.0)
            self.assertLess(max(abs(e) for e in err), 6.0, f"{name}: {err}")

    def test_position_memory_is_repeatable(self):
        mover = Mover(self.body, self.profile)
        mover.goto([30, 60, 20, 70, 45], 2.0)
        saved = positions(self.body.read(), self.profile)
        rows = memory_test(mover, [saved, saved, saved], 2.0)
        for row in rows:
            self.assertLess(max(abs(e) for e in row), 6.0, str(rows))


if __name__ == "__main__":
    unittest.main()
