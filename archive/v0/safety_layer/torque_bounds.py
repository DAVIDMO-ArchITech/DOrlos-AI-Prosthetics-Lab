"""Torque bounds.

Enforces per joint torque ceilings.
In production these bounds should be enforced in hardware as Tier 1.
"""

from dataclasses import dataclass
from typing import Dict, Optional

@dataclass
class BoundDecision:
    allowed: bool
    reason: Optional[str] = None

class TorqueBounds:
    def __init__(self, torque_limits: Dict[str, float]):
        self.torque_limits = dict(torque_limits)

    def validate(self, joint: str, requested: float) -> BoundDecision:
        limit = self.torque_limits.get(joint)
        if limit is None:
            return BoundDecision(allowed=False, reason=f"No limit set for {joint}")
        if abs(requested) > limit:
            return BoundDecision(allowed=False, reason=f"Torque limit exceeded for {joint}")
        return BoundDecision(allowed=True)
