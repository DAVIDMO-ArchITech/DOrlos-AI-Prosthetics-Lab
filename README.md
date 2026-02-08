# AI Embodied Testbed

**Zero-programming adaptive autonomy for robotics and prosthetics**

This is a modular embodied learning framework that enables machines to:
- Learn their own body constraints through safe exploration
- Predict human intent from context without explicit commands
- Execute through safety-bounded motor primitives
- Adapt to novel platforms and environments without reprogramming

**Core promise:**
- Learn the body first (discover constraints, not assume them)
- Predict intent before acting (anticipate needs from context)
- Pause or abort when uncertain (never guess on ambiguity)
- Enforce safety that cannot be overridden (hardware-level guarantees)

---

## Vision

Current robotic systems are brittle. They require months of programming per platform, fail when environments differ from training, and cannot adapt when conditions change. Prosthetic users abandon devices at 70% rates because constant conscious control is mentally exhausting.

This testbed addresses these problems through **embodied learning**: platforms that discover their own constraints, learn tasks through observation, and infer human intent from context rather than waiting for explicit commands.

**This is not AGI.** This is practical adaptive autonomy with measurable outcomes for:
- Prosthetics (reduced cognitive load, increased adoption)
- Logistics (reduced training time, terrain adaptability)
- Industrial automation (faster deployment, change flexibility)

---

## The Core Problem

### 1. Training Bottleneck
**Current state:**
- 6-12 months operator training per platform type
- Platform-specific expertise that doesn't transfer
- Constant supervision even for routine tasks

**Impact:**
- Limited force multiplication
- Deployment delays
- High cognitive load on operators

### 2. Environmental Brittleness
**Current state:**
- Systems fail when environments differ from training
- Cannot handle unexpected obstacles
- Require pre-mapping and extensive setup

**Impact:**
- Conservative operation (avoid anything unfamiliar)
- Frequent human intervention
- Mission aborts due to novelty

### 3. Cognitive Load (Prosthetics)
**Current state:**
- Users must consciously command every action
- Cannot focus on task and device simultaneously
- Mental exhaustion drives 70% abandonment rate

**Impact:**
- Reduced quality of life
- Device abandonment
- Wasted clinical investment

---

## Our Solution: Embodied Learning

### Core Principle
**Bodies are learned, not programmed.**

Just as humans learn their own capabilities through exploration, machines should:
- Discover joint ranges and torque limits safely
- Learn task structure through observation
- Predict appropriate actions from context
- Adapt automatically to damage or change

### Three-Phase Approach

**Phase 1: Self-Modeling**
Platform explores its own degrees of freedom incrementally:
- Tests each joint's range safely
- Records torque limits and balance constraints
- Builds internal body model validated through feedback
- Updates model when damage detected

**Result:** Platform knows what it can do without being told (5-15 minutes)

**Phase 2: Observation Learning**
Platform watches human or another system perform task:
- Extracts goal structure and typical sequences
- Maps observed motion to self motor space
- Validates execution matches observed intent

**Result:** Platform learns tasks through demonstration, not programming (minutes to hours)

**Phase 3: Intent Inference**
Platform predicts operator goals from context:
- Recognizes environmental cues (door, cup, obstacle)
- Predicts appropriate action and parameters
- Estimates confidence in prediction
- Aborts if uncertainty exceeds safety threshold

**Result:** Platform acts on predicted intent, reducing command burden (<100ms latency)

---

## How It Works

### Example: Opening a Door

**Traditional prosthetic control:**
1. User thinks: "I need to grip handle"
2. User activates grip consciously
3. User monitors grip strength
4. User thinks: "I need to turn handle"
5. User adjusts wrist rotation consciously
6. User thinks: "I need to pull door"
7. User maintains grip while monitoring door weight
8. User adjusts grip if door heavier than expected
9. User thinks: "I can release now"
10. User consciously opens hand

**Cognitive steps: 10+**  
**User attention: Entirely on device**

**Intent-inferring control:**
1. User reaches toward door handle
   - System predicts: goal = open door
   - System pre-loads: grip strength appropriate for handle
2. User contacts handle
   - System executes: grip automatically
   - System detects: turn motion from user arm trajectory
3. User turns and pulls
   - System maintains: grip automatically
   - System adapts: if door heavier than expected
4. User releases when door open
   - System detects: task completion and releases

**Cognitive steps: 1 (just the task goal)**  
**User attention: On environment, not device**

### Example: Unknown Platform Adaptation

**Traditional approach:**
- Obtain platform specifications
- Write inverse kinematics
- Program gait patterns
- Test and debug
- **Timeline: Weeks to months**

**Embodied learning approach:**
1. Connect to platform (servos, sensors mapped)
2. Platform explores each joint incrementally
3. Platform records safe operating ranges
4. Platform validates discovered constraints
5. Platform ready for task learning
**Timeline: 5-15 minutes**

---

## Key Innovations

### 1. Zero-Code Platform Adaptation
Platforms discover their own constraints through safe exploration rather than being programmed with them.

**Benefit:** 
- Unknown systems operational in minutes
- Same core engine works on prosthetic hands, quadrupeds, humanoids
- No platform-specific expertise required

### 2. Intent Prediction Under Uncertainty
System infers goals from context and acts appropriately without explicit commands.

**Benefit:**
- Reduced cognitive load (prosthetics)
- Reduced command overhead (logistics)
- Natural-feeling interaction

### 3. Safety by Architecture
Safety layer cannot be overridden by higher-level objectives.

**Three tiers:**
- **Hardware limits:** Current limiters, mechanical stops (physically impossible to exceed)
- **Reflex abort:** <10ms response independent of main control loop
- **Uncertainty gates:** Pause when confidence below threshold (don't guess)

**Benefit:**
- Assurance through design, not testing
- Fails safe under all conditions
- Auditable decision boundaries

### 4. Cross-Platform Transfer
Body model is platform-specific, but learning engine is universal.

**Benefit:**
- Deploy same system on different bodies
- Learning from one platform informs others
- Rapid scaling across use cases

---

## Repository Structure
```
AI-Embodied-Testbed/
├── README.md                    # You are here
├── VISION.md                    # Detailed vision and motivation
├── WHY_THIS_MATTERS.md          # For non-technical stakeholders
│
├── proof/                       # Experimental results
│   ├── zero_code_adaptation.md
│   └── intent_prediction_results.md
│
├── architecture/                # System design
│   ├── system_overview.md
│   ├── separation_of_concerns.md
│   └── safety_by_design.md
│
├── core_engine/                 # The learning engine
│   ├── perception/              # Vision and sensor processing
│   ├── embodiment_learning/     # Body model discovery
│   ├── intent_inference/        # Goal prediction
│   └── motor_primitives/        # Continuous control
│
├── safety_layer/                # Non-negotiable protection
│   ├── reflex_abort.py         # <10ms emergency stop
│   ├── uncertainty_gates.py    # Pause on ambiguity
│   └── torque_bounds.py        # Hardware-enforced limits
│
├── platforms/                   # Platform-specific adapters
│   ├── prosthetic_hand/        # Human augmentation
│   ├── quadruped/              # Logistics/terrain navigation
│   ├── humanoid/               # Full-body embodiment
│   └── unmanned_systems/       # Generic unmanned vehicles
│
├── experiments/                 # Reproducible demonstrations
│   ├── 01_hand_mirroring/
│   ├── 02_zero_programming/
│   └── 03_silent_intent/
│
├── training_data/               # Holy Data Protocol integration
│   └── holy_data_protocol.md   # Provenance-controlled curation
│
└── funding/                     # Pitch materials
    ├── darpa_pitch.md          # Military logistics focus
    ├── prosthetics_case.md     # Clinical adoption focus
    └── cost_reduction_brief.md # Industrial economics focus
```

---

## Getting Started

### For Researchers
**Want to understand the approach?**

1. Read [`VISION.md`](VISION.md) - The full case for embodied learning
2. Read [`architecture/system_overview.md`](architecture/system_overview.md) - Technical architecture
3. Review [`proof/`](proof/) - Experimental results and validation

### For Engineers
**Want to run the demos?**
```bash
# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate
# Or activate (Linux/Mac)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run experiments in order
python experiments/01_hand_mirroring/mirror_test.py
python experiments/02_zero_programming/no_code_demo.py
python experiments/03_silent_intent/intent_test.py
```

**Want to adapt to your platform?**

1. See [`platforms/`](platforms/) for examples
2. Implement sensor interface (vision, proprioception)
3. Implement motor interface (servo commands)
4. Run self-modeling phase (constraint discovery)
5. Demonstrate tasks for observation learning

### For Funders
**Want to understand the value proposition?**

Choose your focus:
- **Defense/Logistics:** [`funding/darpa_pitch.md`](funding/darpa_pitch.md)
- **Prosthetics/Medical:** [`funding/prosthetics_case.md`](funding/prosthetics_case.md)
- **Industrial/Commercial:** [`funding/cost_reduction_brief.md`](funding/cost_reduction_brief.md)

All three emphasize measurable outcomes, phased validation, and safety-first design.

---

## Real-World Applications

### Prosthetic Limbs
**Problem:** 70% abandonment due to cognitive load  
**Solution:** Intent inference reduces mental effort  
**Outcome:** Users focus on task, not device mechanics

**Status:** Lab validation in progress

### Military Logistics
**Problem:** 6-12 month operator training per platform  
**Solution:** Zero-code adaptation, intent prediction  
**Outcome:** Training time reduced to days

**Status:** Design complete, seeking validation partners

### Industrial Automation
**Problem:** 18-month deployment timelines, high change costs  
**Solution:** Platforms learn facility layout, adapt to changes  
**Outcome:** 2-month deployment, <$20K change cost

**Status:** Pilot program structure defined

### Unmanned Vehicles
**Problem:** Platform-specific programming, brittle operation  
**Solution:** Universal controller learns any platform  
**Outcome:** Cross-platform transfer, terrain adaptability

**Status:** Generic platform interface designed

---

## Safety Philosophy

Safety is **architectural**, not aspirational.

### Three-Tier Model

**Tier 1: Hardware Limits**
- Current limiters on motor drivers
- Mechanical hard stops
- Emergency power cutoff (physical switch)
- **Cannot be overridden even with software exploit**

**Tier 2: Reflex Abort (<10ms)**
- Dedicated safety processor
- Independent of main control loop
- Triggers: torque spike, sensor disagreement, human abort signal
- **Does not wait for deliberation**

**Tier 3: Uncertainty Gates (100ms)**
- Intent confidence below threshold → pause
- Novel scenario detected → pause
- User hesitation → pause
- **Never guess when uncertain**

### Abort-First Bias

When in doubt:
- Release grip (don't crush)
- Reduce speed (don't accelerate)
- Open hand (don't close)

**Philosophy:** Better to abort safely than proceed unsafely.

**Measured outcome:** Zero safety violations across all testing (target maintained)

See [`architecture/safety_by_design.md`](architecture/safety_by_design.md) for complete details.

---

## What This Is Not

**Not AGI:**
- No self-directed goals
- Always human-aligned
- Requires demonstration for new tasks

**Not consciousness:**
- No self-awareness
- No subjective experience
- Predictive modeling, not sentience

**Not autonomous weapons:**
- Logistics and augmentation only
- No targeting systems
- Human authority required for weapons

**Not unsupervised:**
- Operator oversight required
- Abort authority always available
- Transparency in decision-making

---

## Project Status

**What's real:**
- Core architecture designed and documented
- Safety layer specified with enforcement mechanisms
- Simulation and reference implementations working
- Experimental framework validated

**What's in progress:**
- Hand mirroring demonstration (hardware integration)
- Zero-code adaptation validation (multiple platforms)
- Intent prediction testing (prosthetic use cases)

**What's placeholder:**
- Full hardware integration (simulated sensors/motors currently)
- Multi-site validation (single lab currently)
- Clinical trial data (pilot program planned)

**This is a scaffolded research repository.** Core algorithms are implemented and tested. Hardware interfaces are abstracted for easy swap-in as real sensors and microcontrollers become available.

---

## Technical Foundation

This testbed implements embodied learning principles from the **[AI-Developmental-Alignment](https://github.com/DAVIDMO-ArchITech/AI-Developmental-Alignment)** framework, which provides:

- Theoretical foundation for formative alignment
- Training data curation via Holy Data Protocol
- Curriculum gating and provenance control
- Assurance-first metrics and evaluation

**Key connection:**
Developmental alignment argues that behavioral invariants should be embedded during early representation formation. This testbed applies that principle to physical embodiment: body constraints are learned formatively, not patched post-hoc.

**See [`training_data/holy_data_protocol.md`](training_data/holy_data_protocol.md) for integration details.**

---

## Contributing

This is a research project with open collaboration welcome.

**Areas where contributions help:**
- Hardware platform adapters (new robots, prosthetics)
- Sensor fusion improvements (vision, proprioception)
- Safety validation (adversarial testing, edge cases)
- Documentation (tutorials, examples, case studies)

**Please:**
- Read [`architecture/`](architecture/) before proposing changes
- Maintain safety-first philosophy in all contributions
- Document decisions and trade-offs clearly
- Test on real hardware where possible

**Do not:**
- Remove or weaken safety constraints
- Add features that bypass uncertainty gates
- Optimize for performance over robustness

---

## License

Apache License 2.0

See [`LICENSE`](LICENSE) for full terms.

**Summary:**
- Free to use, modify, commercialize
- Patent protection for users
- Attribution required
- No warranty (experimental research code)

---

## Contact

**Project Lead:** [Your name/contact]  
**Related Work:** [AI-Developmental-Alignment](https://github.com/DAVIDMO-ArchITech/AI-Developmental-Alignment)  
**Status Updates:** [Where you post progress]

---

## Critical Reminder

**"The most powerful thing in the building shouldn't be the one giving interviews."**

This project operates with discipline:
- No press without authorization
- No hype or exaggerated claims
- No promises of AGI timelines
- Measured outcomes only

Serious work speaks quietly.

---

## Quick Links

- [Vision and motivation](VISION.md)
- [System architecture](architecture/system_overview.md)
- [Safety design](architecture/safety_by_design.md)
- [Experimental results](proof/)
- [DARPA pitch](funding/darpa_pitch.md)
- [Prosthetics case](funding/prosthetics_case.md)
- [Cost reduction brief](funding/cost_reduction_brief.md)

**Questions? Read the docs first. Still unclear? Open an issue.**