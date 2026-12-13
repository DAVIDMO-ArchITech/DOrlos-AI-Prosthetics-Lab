# System overview

This testbed is modular by design.

Sensors
External camera
Palm camera
Distance and pressure
Servo position and current draw

Perception module
Vision plus identification
Runs separately
Outputs structured state with confidence

Embodiment model
Maps observed motion to motor space
Learns limits safely
Maintains a body model that can be updated under damage

Intent inference layer
Predicts goal under uncertainty
Uses abort first bias
Pauses when confidence is low

Motor primitives
Finger and wrist control
Safety envelopes
Reflex stop independent

Hardware interface
Microcontroller
Mapped serial IO
Servo drivers

See diagrams in architecture/diagrams.
