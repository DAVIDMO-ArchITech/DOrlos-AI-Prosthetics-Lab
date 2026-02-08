# AI Embodied Testbed

Zero programming adaptive autonomy for robotics and prosthetics

This repo is a modular embodied testbed that learns a body map, predicts human intent under uncertainty, and executes through safety bounded motor primitives.

Core promise
Learn the body first
Predict intent before acting
Pause or abort when uncertain
Enforce safety that cannot be overridden

## What is in here

proof
Readable evidence and measured results placeholders

architecture
System design docs and diagrams

core_engine
Perception, embodiment learning, intent inference, motor primitives

safety_layer
Non negotiable safety. Hardware limits, reflex abort, uncertainty gates

platforms
Adapters for prosthetic hand, quadruped, humanoid, and generic unmanned systems

experiments
Reproducible demos in narrative order

training_data
Holy Data Protocol integration notes for provenance controlled datasets

funding
Pitch briefs and positioning

## Quick start

Create a virtual environment, then run the simulation demos

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux
# source .venv/bin/activate

pip install -r requirements.txt

python experiments/01_hand_mirroring/mirror_test.py
python experiments/02_zero_programming/no_code_demo.py
python experiments/03_silent_intent/intent_test.py
```

## Safety posture

The safety layer is designed to be independent, reflex fast, and not disableable.
See architecture/safety_by_design.md and safety_layer/ for code.

## Status

This is a scaffolded repo with working reference implementations.
Swap in your real sensors and microcontroller interfaces as hardware arrives.

## License

Choose a license before public release.
