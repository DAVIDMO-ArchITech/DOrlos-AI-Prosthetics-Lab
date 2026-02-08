# Safety by design

Safety is not a feature. It is architecture.

The safety layer
Cannot be disabled
Cannot be overridden
Operates at reflex speed
Independent of all other layers

## Three tier safety model

### Tier 1 Hardware limits
Enforced at electrical and mechanical level.
Cannot be overridden even with a software exploit.

Examples
Current limiters on motor drivers
Mechanical hard stops on joints
Emergency power cutoff hardware switch

Goal
Physical impossibility of harm, not software prevention.

### Tier 2 Reflex abort
Target response sub 10ms.
Enforced by a dedicated safety processor, independent of the main loop.

Triggers
Torque spike above threshold
Sensor disagreement beyond noise margin
Confidence drop below safety threshold
Human abort signal physical button

Response
Immediate halt. Do not wait for deliberation.

### Tier 3 Uncertainty gates
About 100ms deliberation scale.
Enforced by the intent inference layer.
Action can resume when confidence is restored.

Triggers
Intent confidence below threshold, typically 0.50
Ambiguous context signals
Novel scenario detection
User hesitation indicators

Response
Pause. Do not guess. Wait for clarity.

## Uncertainty threshold

Why 0.50
Above 0.50, more evidence for action than against.
Below 0.50, the system is guessing.

Philosophy
When uncertain, inaction is the safe default.
Exception cases where inaction itself is dangerous must be handled explicitly with conservative bounds.

## Abort first bias

Let go beats hold on.

When doubt arises
Release grip
Reduce speed
Open hand

Broken cup beats broken hand.

## Design patterns

Pattern 1 Explicit abort conditions

```python
from dataclasses import dataclass
from typing import Optional

UNCERTAINTY_THRESHOLD = 0.50

@dataclass
class SafetyDecision:
    approved: bool
    rejection_reason: Optional[str] = None
    emergency_abort: bool = False

def execute_action(intent_confidence: float) -> SafetyDecision:
    if intent_confidence < UNCERTAINTY_THRESHOLD:
        return SafetyDecision(
            approved=False,
            rejection_reason="Confidence below threshold",
            emergency_abort=False
        )
    return SafetyDecision(approved=True)
```

Pattern 2 Abort on sensor disagreement

```python
def validate_sensor_consistency(vision_distance: float, proprio_distance: float, threshold: float = 0.1) -> bool:
    disagreement = abs(vision_distance - proprio_distance)
    if disagreement > threshold:
        return False
    return True
```

## Success metrics

Safety succeeds when
Zero safety violations across testing
Abort response time under 10ms for Tier 2
False abort rate acceptable under nominal conditions
All failures result in safe state

No exceptions.
