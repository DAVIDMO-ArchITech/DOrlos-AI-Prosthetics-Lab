"""Silent intent demo scaffold.

This simulates an intent confidence stream and shows pause behavior.
"""

import random
from safety_layer.uncertainty_gates import UncertaintyGate

def main():
    gate = UncertaintyGate(threshold=0.50)

    for step in range(10):
        confidence = random.random()
        decision = gate.evaluate(confidence)
        if decision.allowed:
            print(f"Step {step}: proceed, confidence {confidence:.2f}")
        else:
            print(f"Step {step}: pause, confidence {confidence:.2f}, reason {decision.reason}")

if __name__ == "__main__":
    main()
