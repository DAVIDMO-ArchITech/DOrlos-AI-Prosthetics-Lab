# Separation of concerns

Perception
Turns sensors into structured state with confidence.

Embodiment learning
Learns joint limits, torque limits, and motor to task mappings.

Intent inference
Predicts goal and estimates confidence.
Never directly drives actuators.

Motor primitives
Translate goals into trajectories and continuous commands.
Never bypass safety.

Safety layer
Enforces bounds and abort logic.
Cannot be disabled.

Hardware interface
Owns IO and real time constraints.
