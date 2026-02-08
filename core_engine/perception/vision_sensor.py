"""Perception module.

Outputs a structured state that downstream layers can consume without touching raw pixels.
"""

from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class DetectedObject:
    label: str
    bbox: List[int]
    confidence: float

@dataclass
class PerceptionState:
    objects: List[DetectedObject]
    distances: Dict[str, float]
    signals: Dict[str, Any]
    confidence: float

class PerceptionModule:
    def __init__(self):
        pass

    def step(self, sensor_frame: Any) -> PerceptionState:
        # Placeholder implementation.
        return PerceptionState(objects=[], distances={}, signals={}, confidence=0.0)
