"""Uncertainty gates.

Pauses execution when intent confidence is below threshold.
"""

from dataclasses import dataclass
from typing import Optional

@dataclass
class GateDecision:
    allowed: bool
    reason: Optional[str] = None

class UncertaintyGate:
    def __init__(self, threshold: float = 0.50):
        self.threshold = threshold

    def evaluate(self, intent_confidence: float) -> GateDecision:
        if intent_confidence < self.threshold:
            return GateDecision(allowed=False, reason="Confidence below threshold")
        return GateDecision(allowed=True)
