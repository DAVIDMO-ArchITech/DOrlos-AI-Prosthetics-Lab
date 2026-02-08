"""Embodiment learning.

Builds and updates a body model from safe exploration and feedback.
"""

from dataclasses import dataclass
from typing import Dict, Tuple, Optional

@dataclass
class BodyModel:
    joint_limits: Dict[str, Tuple[float, float]]
    torque_limits: Dict[str, float]
    damage_state: Dict[str, float]

class BodyMapper:
    def __init__(self):
        self.model: Optional[BodyModel] = None

    def initialize(self, joint_names):
        self.model = BodyModel(
            joint_limits={j: (-1.0, 1.0) for j in joint_names},
            torque_limits={j: 1.0 for j in joint_names},
            damage_state={j: 1.0 for j in joint_names},
        )

    def update_limits(self, joint: str, new_min: float, new_max: float, torque_limit: float):
        if self.model is None:
            raise RuntimeError("BodyMapper not initialized")
        self.model.joint_limits[joint] = (new_min, new_max)
        self.model.torque_limits[joint] = torque_limit

    def get_model(self) -> BodyModel:
        if self.model is None:
            raise RuntimeError("BodyMapper not initialized")
        return self.model
