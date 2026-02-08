"""Reflex abort.

In production this would run on a dedicated safety processor.
Here it is a reference implementation that can be called from the main loop.
"""

import time
from dataclasses import dataclass
from typing import Optional

@dataclass
class ReflexEvent:
    reason: str
    timestamp: float

class ReflexAbort:
    def __init__(self, torque_spike_threshold: float = 1.5, sensor_disagreement_threshold: float = 0.1):
        self.torque_spike_threshold = torque_spike_threshold
        self.sensor_disagreement_threshold = sensor_disagreement_threshold
        self.last_event: Optional[ReflexEvent] = None

    def trigger(self, reason: str) -> None:
        self.last_event = ReflexEvent(reason=reason, timestamp=time.time())

    def check_torque_spike(self, torque_value: float, nominal: float) -> bool:
        if nominal <= 0:
            return False
        if torque_value / nominal > self.torque_spike_threshold:
            self.trigger("Torque spike detected")
            return True
        return False

    def check_sensor_disagreement(self, a: float, b: float) -> bool:
        if abs(a - b) > self.sensor_disagreement_threshold:
            self.trigger("Sensor disagreement beyond noise margin")
            return True
        return False
