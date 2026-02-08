"""Motor primitives.

Translates a goal into bounded joint commands.
"""

from dataclasses import dataclass
from typing import Dict

@dataclass
class MotorCommand:
    joint_targets: Dict[str, float]
    velocity_limits: Dict[str, float]
    force_request: float

class MotorPrimitives:
    def plan(self, goal: str, body_model) -> MotorCommand:
        # Placeholder.
        joint_targets = {j: 0.0 for j in body_model.joint_limits.keys()}
        velocity_limits = {j: 0.2 for j in body_model.joint_limits.keys()}
        return MotorCommand(joint_targets=joint_targets, velocity_limits=velocity_limits, force_request=0.0)
