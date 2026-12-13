"""Intent inference.

Predicts goals from perception state and history.
Outputs confidence and flags for uncertainty handling.
"""

from dataclasses import dataclass
from typing import List, Optional

@dataclass
class IntentPrediction:
    goal: str
    confidence: float
    ambiguity_flags: List[str]
    abort_recommended: bool = False

class GoalPredictor:
    def __init__(self, uncertainty_threshold: float = 0.50):
        self.uncertainty_threshold = uncertainty_threshold

    def predict(self, perception_state, body_model) -> IntentPrediction:
        # Placeholder.
        return IntentPrediction(goal="idle", confidence=0.0, ambiguity_flags=["no_model"], abort_recommended=True)

    def should_pause(self, prediction: IntentPrediction) -> bool:
        return prediction.confidence < self.uncertainty_threshold
