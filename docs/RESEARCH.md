# Research behind the design

With honest caveats. The first version of this repository made claims (for example "70 % abandonment",
"learns in 5 to 15 minutes", "under 100 ms") that were not backed by sources; they are gone.

## The need

- **Biddiss and Chau (2007)**, *Prosthetics and Orthotics International*, review of upper-limb prosthesis
  use: mean rejection of about 35 % (children) and 23 % (adults) for electric hands, 45 % and 26 % for
  body-powered ones. Rates vary a lot between studies.
- **Salminger and colleagues (2022)**: 44 % rejection in an Austrian cohort
  (68 people, a small study).

## Shared control with a camera

- **Mouchoux and colleagues (2021)**, *IEEE Transactions on Robotics*: a prosthesis with a camera and
  semi-autonomous grasping made tasks faster and needed less effort than conventional myoelectric control.
- **Ghazaei and colleagues (2017)**, *Journal of Neural Engineering*: a webcam on an i-limb hand chose
  grasps for objects; tested with two people with limb loss.
- Studies of grip-force feedback for fragile objects (eggs, cups) show mixed but generally helpful results.

## Learning a body

- **Kwiatkowski and Lipson (2019)**, *Science Robotics*: a robot arm learned a self-model from about 1,000
  random movements; with that model, closed-loop pick-and-place worked 100 % of the time versus 44 % open loop.
- **Chen and colleagues (2022)**, *Science Robotics*: a robot learned a visual self-model from cameras alone,
  accurate to about 1 % of its workspace.
- **Motor babbling versus goal babbling** (*Frontiers in Neurorobotics*, 2019): random movements versus
  trying to reach goals; goal-directed exploration usually learns with fewer tries.
- **Meltzoff and Moore (1997)**: infants imitate facial and hand gestures from very early on.

## Learning from people

- **MediaPipe Hands** (Zhang and colleagues, 2020, arXiv 2006.10214): 21 hand points from ordinary video,
  with relative depth.
- **DexMV** (2021, arXiv 2108.05877): turning videos of human hands into demonstrations for robot hands.
- Companies now pay people to film their own hands for robot training; reporters found much of the footage
  unusable and raised privacy questions about everything else the camera captures.

## Simulation to reality

- **OpenAI Dactyl** (2018, arXiv 1808.00177): learned in simulation with randomized physics, then worked on a
  real hand. This simulator randomizes motors, springs, dead zones and wiring for the same reason.
- Robot learning tools (MuJoCo, Isaac Lab, LeRobot) follow a simulate, train, test, deploy loop, with hard
  limits, encoders and emergency stops on the hardware side.
- Vision-language-action models (NVIDIA GR00T N1, Gemini Robotics) pair a slow planner with a fast
  controller. This lab is the fast layer plus a small planner; the line interface would let a bigger model
  take over planning.

## Hands people can build

- **LEAP Hand** (Shaw, Agarwal and Pathak, RSS 2023): an open robot hand for about $2,000, built in about
  four hours, roughly an eighth of the cost of an Allegro hand.

## The non-surgical route

Brain-computer interfaces such as Neuralink's have let participants move robot arms by thought. They need
brain surgery. This project aims at the same people with a different split: the hand sees and feels, the
person decides. It complements implants rather than competing with them.

## Caveats

- Every result in this repository comes from a simplified simulator. None of it shows the method works on
  a real hand or for a real person yet.
- A prosthesis is a medical device. Real use needs clinicians, users and regulatory work long before it
  touches anyone.
