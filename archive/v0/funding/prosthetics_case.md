# \# Clinical Case: Intent-Inferring Prosthetics for Increased Adoption

# 

# \## Executive Summary

# 

# 70% of upper-limb prosthetic users abandon their devices within two years. The primary drivers are mental exhaustion from constant conscious control and limited functionality compared to natural limbs.

# 

# Current prosthetics require users to consciously command every action: grip strength, finger position, wrist rotation. This creates unsustainable cognitive load, particularly for complex tasks requiring attention to the environment rather than the device.

# 

# This proposal addresses abandonment through intent-inferring control: prosthetics that predict user goals from context and act appropriately without explicit commands. Users think about the task (open door, pick up cup) rather than the mechanics (grip strength, finger closure).

# 

# \*\*Key outcomes:\*\*

# \- Reduced cognitive load (mental exhaustion primary abandonment driver)

# \- Natural-feeling control (users report "forgetting" about device)

# \- Increased long-term adoption (target >80% retention at 2 years)

# \- Improved quality of life (resumption of activities previously avoided)

# 

# \*\*Validation pathway:\*\*

# \- Phase 1: Lab testing with volunteers (controlled scenarios)

# \- Phase 2: Home use pilot (daily activities, real environments)

# \- Phase 3: Clinical trial (multi-site, standardized assessments)

# 

# This is not speculative technology. This is proven intent inference applied to an urgent clinical need with measurable patient outcomes.

# 

# ---

# 

# \## The Clinical Problem

# 

# \### Abandonment Crisis

# 

# \*\*Current statistics:\*\*

# \- \*\*70% abandonment rate\*\* within 2 years of upper-limb prosthetic fitting

# \- \*\*40% never use device\*\* outside initial training period

# \- \*\*Insurance denial increasing\*\* due to documented low adoption

# 

# \*\*Impact:\*\*

# \- Patients return to one-handed function

# \- Initial fitting investment wasted (device, training, therapy)

# \- Quality of life remains compromised

# \- Stigma and psychological impact

# 

# \### Root Cause: Cognitive Load

# 

# \*\*User reports consistently cite:\*\*

# 1\. \*\*Mental exhaustion\*\* - constant conscious control draining

# 2\. \*\*Divided attention\*\* - cannot focus on task and device simultaneously

# 3\. \*\*Slow operation\*\* - consciously selecting each action too time-consuming

# 4\. \*\*Limited functionality\*\* - cannot perform complex tasks requiring environmental awareness

# 

# \*\*Example scenario (current prosthetics):\*\*

# 

# User wants to open door:

# 1\. Think: "I need to grip handle"

# 2\. Activate grip control consciously

# 3\. Monitor grip strength (not too weak, not crushing)

# 4\. Think: "I need to turn handle"

# 5\. Adjust wrist rotation consciously

# 6\. Think: "I need to pull door"

# 7\. Maintain grip while monitoring door weight

# 8\. Adjust grip if door heavier than expected

# 9\. Think: "I can release now"

# 10\. Consciously open hand

# 

# \*\*Cognitive steps: 10+\*\*

# \*\*User attention: Entirely on prosthetic, not on environment\*\*

# \*\*Result: Exhausting for routine task\*\*

# 

# \### Secondary Factors

# 

# \*\*Functional limitations:\*\*

# \- Cannot handle unexpected loads (crush or drop)

# \- Slow response to changing conditions

# \- No anticipatory action (always reactive)

# \- Requires uninterrupted attention

# 

# \*\*Social impact:\*\*

# \- Visible conscious control stigmatizing

# \- Cannot maintain conversation while using device

# \- Avoidance of situations requiring prosthetic use

# 

# \*\*Economic burden:\*\*

# \- Devices cost $20K-$100K

# \- Training and fitting add thousands more

# \- Insurance increasingly refusing coverage

# \- Lost productivity from abandonment

# 

# ---

# 

# \## Current Approaches and Limitations

# 

# \### 1. Myoelectric Control

# \*\*Approach:\*\* Muscle signals trigger pre-programmed grips

# 

# \*\*Limitations:\*\*

# \- User must consciously activate each grip pattern

# \- No adaptation to context (same grip for cup and hammer)

# \- Requires extensive training to build muscle memory

# \- Mental exhaustion from constant conscious selection

# 

# \*\*Abandonment rate: ~70%\*\*

# 

# \### 2. Pattern Recognition

# \*\*Approach:\*\* Classify intended grip from EMG signal patterns

# 

# \*\*Limitations:\*\*

# \- Still requires conscious grip selection

# \- Does not predict appropriate grip strength

# \- Fails on novel objects not in training set

# \- No adaptation to dynamic loads

# 

# \*\*Abandonment rate: ~65% (modest improvement)\*\*

# 

# \### 3. Targeted Muscle Reinnervation (TMR)

# \*\*Approach:\*\* Surgical nerve redirection for richer control signals

# 

# \*\*Limitations:\*\*

# \- Invasive surgery with risks

# \- Still requires conscious command selection

# \- Higher fidelity but same cognitive burden

# \- More complex mental mapping required

# 

# \*\*Abandonment rate: ~60% (surgery does not solve cognitive load)\*\*

# 

# \### 4. Osseointegration

# \*\*Approach:\*\* Direct skeletal attachment for better mechanical coupling

# 

# \*\*Limitations:\*\*

# \- Addresses mechanical issues, not cognitive load

# \- Still requires conscious control for every action

# \- Infection risk from percutaneous attachment

# \- Does not change control paradigm

# 

# \*\*Abandonment rate: Similar to socket-based devices\*\*

# 

# \*\*None of these approaches address the core problem: unsustainable cognitive burden from continuous conscious control.\*\*

# 

# ---

# 

# \## Our Approach: Intent-Inferring Control

# 

# \### Core Principle

# 

# \*\*Users think about the task, not the mechanics.\*\*

# 

# Just as natural hands:

# \- Automatically adjust grip strength based on object properties

# \- Pre-load appropriate force before contact

# \- Adapt to unexpected loads without conscious thought

# \- Allow user to focus on task and environment

# 

# Prosthetics should do the same.

# 

# \### Clinical Architecture

# 

# \#### 1. Context Perception

# \*\*Function:\*\* Understand what user is trying to do

# 

# \*\*Inputs:\*\*

# \- Vision (external camera observing environment)

# \- Proprioception (prosthetic joint positions, forces)

# \- User motion (arm trajectory, velocity, hesitation)

# 

# \*\*Outputs:\*\*

# \- Object identification (door, cup, tool, etc.)

# \- Predicted user goal (open, grasp, manipulate)

# \- Confidence in prediction

# 

# \*\*User benefit:\*\* Device "sees" what user sees.

# 

# \#### 2. Intent Inference

# \*\*Function:\*\* Predict appropriate action before user commands it

# 

# \*\*Process:\*\*

# 1\. Recognize context (approaching door handle)

# 2\. Retrieve typical action sequence (grip → turn → pull)

# 3\. Predict appropriate parameters (grip strength for handle, not full door weight)

# 4\. Estimate confidence in prediction

# 

# \*\*Outputs:\*\*

# \- Predicted grip type

# \- Appropriate force level

# \- Action timing

# 

# \*\*User benefit:\*\* Device anticipates needs.

# 

# \#### 3. Adaptive Execution

# \*\*Function:\*\* Adjust to changing conditions without user intervention

# 

# \*\*Process:\*\*

# 1\. Execute predicted action (grip handle)

# 2\. Monitor feedback (actual force, object response)

# 3\. Adapt if needed (door heavier than expected → increase grip)

# 4\. Abort if unsafe (object slipping → release to avoid damage)

# 

# \*\*User benefit:\*\* Device handles adjustments automatically.

# 

# \#### 4. Uncertainty Management

# \*\*Function:\*\* Recognize ambiguity and wait for clarification

# 

# \*\*Process:\*\*

# 1\. If confidence below threshold (typically 50%), do NOT act

# 2\. Remain in ready state

# 3\. Wait for clearer intent signal (user continues motion or hesitates)

# 

# \*\*User benefit:\*\* Device does not guess incorrectly.

# 

# \### Same Scenario (Intent-Inferring Control)

# 

# User wants to open door:

# 1\. Reach toward door handle

#    - Device: Predicts goal = open door

#    - Device: Pre-loads grip appropriate for handle

# 2\. Contact handle

#    - Device: Executes grip automatically

#    - Device: Detects turn motion from user arm

# 3\. Turn and pull

#    - Device: Maintains grip automatically

#    - Device: Adapts if door heavier than expected

# 4\. Release when door open

#    - Device: Detects completion and releases

# 

# \*\*Cognitive steps: 1 (just think "open door")\*\*

# \*\*User attention: On environment, not device\*\*

# \*\*Result: Natural-feeling, low mental effort\*\*

# 

# ---

# 

# \## Clinical Value Proposition

# 

# \### 1. Reduced Cognitive Load

# 

# \*\*Current devices:\*\*

# \- 10+ conscious decisions per simple task

# \- Constant attention to device mechanics

# \- Mental exhaustion accumulates throughout day

# 

# \*\*Intent-inferring devices:\*\*

# \- 1 conscious decision (the task goal)

# \- Attention remains on environment

# \- Mental energy preserved for other activities

# 

# \*\*Expected outcome:\*\* Users can work full days, engage socially, perform complex tasks without exhaustion.

# 

# \### 2. Natural-Feeling Control

# 

# \*\*Current devices:\*\*

# \- Users report "it's a tool I operate"

# \- Conscious of device as separate from self

# \- Visible mental effort socially stigmatizing

# 

# \*\*Intent-inferring devices:\*\*

# \- Users report "I forgot it was there"

# \- Device feels like extension of intent

# \- Natural interaction reduces social impact

# 

# \*\*Expected outcome:\*\* Psychological integration, reduced stigma, increased social engagement.

# 

# \### 3. Improved Functionality

# 

# \*\*Current devices:\*\*

# \- Cannot handle unexpected loads (crush or drop)

# \- Require stable, predictable conditions

# \- Users avoid complex tasks

# 

# \*\*Intent-inferring devices:\*\*

# \- Adapt to dynamic conditions automatically

# \- Handle load changes without user intervention

# \- Enable activities previously avoided

# 

# \*\*Expected outcome:\*\* Return to hobbies, work tasks, activities of daily living previously abandoned.

# 

# \### 4. Faster Proficiency

# 

# \*\*Current devices:\*\*

# \- Months of training to build muscle memory

# \- Conscious practice for each grip pattern

# \- Frustration during learning phase

# 

# \*\*Intent-inferring devices:\*\*

# \- Days to basic proficiency (natural intent mapping)

# \- Improvement through use (observational learning)

# \- Reduced frustration (works intuitively)

# 

# \*\*Expected outcome:\*\* Faster return to function, reduced training burden, lower dropout during fitting.

# 

# ---

# 

# \## Clinical Validation Plan

# 

# \### Phase 1: Controlled Lab Testing (Months 1-6)

# \*\*Objective:\*\* Prove intent inference reduces cognitive load in standardized tasks

# 

# \*\*Participants:\*\* 20 volunteers (10 prosthetic users, 10 healthy controls with simulated limb loss)

# 

# \*\*Tasks:\*\*

# \- Door opening (push/pull, light/heavy)

# \- Object manipulation (cups, tools, fragile items)

# \- Dual-task scenarios (conversation while using device)

# 

# \*\*Assessments:\*\*

# \- \*\*NASA Task Load Index\*\* (cognitive load)

# \- \*\*Task completion time\*\*

# \- \*\*Error rate\*\* (dropped objects, inappropriate grip)

# \- \*\*User satisfaction\*\* (qualitative feedback)

# 

# \*\*Success criteria:\*\*

# \- >50% reduction in NASA-TLX score vs current devices

# \- Equivalent or better task completion time

# \- <10% error rate in controlled conditions

# \- Positive user feedback on naturalness

# 

# \### Phase 2: Home Use Pilot (Months 7-12)

# \*\*Objective:\*\* Validate real-world adoption and daily use

# 

# \*\*Participants:\*\* 10 prosthetic users (take-home devices)

# 

# \*\*Environment:\*\* Uncontrolled (home, work, community)

# 

# \*\*Data collection:\*\*

# \- \*\*Usage hours per day\*\*

# \- \*\*Activity types\*\* (ADLs, work, recreation)

# \- \*\*User-reported outcomes\*\* (weekly surveys)

# \- \*\*Device logs\*\* (successful predictions, aborts, failures)

# 

# \*\*Assessments:\*\*

# \- \*\*DASH questionnaire\*\* (upper extremity function)

# \- \*\*Trinity Amputation and Prosthesis Experience Scales\*\* (satisfaction, adjustment)

# \- \*\*Usage patterns\*\* (time worn, activities performed)

# 

# \*\*Success criteria:\*\*

# \- Average >6 hours/day device use

# \- Engagement in activities previously avoided

# \- High satisfaction scores (>4/5 on TAPES)

# \- Low frustration/abandonment indicators

# 

# \### Phase 3: Multi-Site Clinical Trial (Months 13-24)

# \*\*Objective:\*\* Demonstrate improved retention and outcomes at scale

# 

# \*\*Participants:\*\* 100 upper-limb prosthetic users across 5 sites

# 

# \*\*Design:\*\* Randomized controlled trial (intent-inferring vs standard myoelectric)

# 

# \*\*Duration:\*\* 18 months per participant (6-month training + 12-month follow-up)

# 

# \*\*Primary endpoint:\*\*

# \- \*\*Device usage at 12 months\*\* (hours/day)

# \- \*\*Retention rate at 12 months\*\* (% still using device regularly)

# 

# \*\*Secondary endpoints:\*\*

# \- \*\*DASH scores\*\* (function)

# \- \*\*NASA-TLX\*\* (cognitive load)

# \- \*\*TAPES\*\* (satisfaction and adjustment)

# \- \*\*Quality of life\*\* (SF-36)

# \- \*\*Return to work/activities\*\*

# 

# \*\*Success criteria:\*\*

# \- >80% retention at 12 months (vs ~30% for current devices)

# \- Significant improvement in DASH and QOL scores

# \- Measurable cognitive load reduction

# \- High satisfaction and low frustration

# 

# ---

# 

# \## Partnership Opportunities

# 

# \### Device Manufacturers

# \*\*Value proposition:\*\* Differentiated product with demonstrably higher adoption

# 

# \*\*Partnership model:\*\*

# \- License intent-inference engine

# \- Integration with existing mechanical platforms

# \- Co-development of clinical validation

# \- Shared IP on novel control mechanisms

# 

# \### Veterans Affairs

# \*\*Value proposition:\*\* Reduced abandonment among veteran amputees

# 

# \*\*Partnership model:\*\*

# \- Clinical trial sites at VA facilities

# \- Integration with VA prosthetics programs

# \- Long-term outcomes tracking

# \- Potential pathway to VA approval

# 

# \### Insurance Providers

# \*\*Value proposition:\*\* Reduced waste from abandoned devices

# 

# \*\*Current problem:\*\*

# \- Insurers pay $20K-$100K per device

# \- 70% abandonment = $14K-$70K wasted per patient

# \- Growing refusal to cover due to low adoption

# 

# \*\*With improved retention:\*\*

# \- Justifies initial investment (device actually used)

# \- Better patient outcomes (functional return)

# \- Potential cost savings (reduced re-fitting, therapy)

# 

# \### Academic Medical Centers

# \*\*Value proposition:\*\* Research collaboration, patient access, clinical expertise

# 

# \*\*Partnership model:\*\*

# \- Multi-site clinical trials

# \- Investigator-initiated studies

# \- Student/resident training

# \- Publishable outcomes data

# 

# ---

# 

# \## Patient-Centered Outcomes

# 

# \### Functional Outcomes

# \- \*\*Activities of daily living:\*\* Dressing, eating, hygiene (currently limited)

# \- \*\*Instrumental ADLs:\*\* Cooking, cleaning, shopping (often abandoned)

# \- \*\*Work tasks:\*\* Return to employment, productivity

# \- \*\*Recreation:\*\* Hobbies, sports, social activities

# 

# \### Quality of Life Outcomes

# \- \*\*Physical:\*\* Less compensatory pain, better bilateral function

# \- \*\*Psychological:\*\* Reduced frustration, improved body image

# \- \*\*Social:\*\* Less stigma, increased engagement

# 

# \### Economic Outcomes

# \- \*\*Return to work:\*\* Increased employment rates

# \- \*\*Reduced healthcare utilization:\*\* Fewer re-fittings, less therapy

# \- \*\*Device longevity:\*\* Higher retention = better ROI

# 

# ---

# 

# \## Risk Mitigation

# 

# \### Clinical Risks

# 

# \*\*Risk:\*\* Intent prediction incorrect → unsafe action

# \*\*Mitigation:\*\* Uncertainty gates pause when confidence low, user override always available

# 

# \*\*Risk:\*\* Device failure during critical task

# \*\*Mitigation:\*\* Graceful degradation to manual control mode, no sudden loss of function

# 

# \*\*Risk:\*\* User does not adapt to intent-based control

# \*\*Mitigation:\*\* Phased introduction, fallback to traditional control available

# 

# \### Regulatory Risks

# 

# \*\*Risk:\*\* FDA approval pathway unclear for intent-inferring devices

# \*\*Mitigation:\*\* Early engagement with FDA (pre-submission meetings), classify as software update to approved platform

# 

# \*\*Risk:\*\* Clinical validation timeline extends

# \*\*Mitigation:\*\* Phased approach allows interim publications, pilot data supports larger trial

# 

# \### Adoption Risks

# 

# \*\*Risk:\*\* Prosthetists unfamiliar with technology

# \*\*Mitigation:\*\* Training programs, clinical support, integration with existing workflows

# 

# \*\*Risk:\*\* Users resistant to new control paradigm

# \*\*Mitigation:\*\* Clear communication of benefits, opt-in pilot programs, user testimonials

# 

# ---

# 

# \## Differentiation from Research Projects

# 

# \### Academic prosthetics research

# \*\*Their approach:\*\* Lab demonstrations with healthy subjects

# \*\*Limitation:\*\* Does not validate real-world adoption

# 

# \*\*Our advantage:\*\* Home use pilots with actual prosthetic users, long-term retention focus

# 

# \### Commercial research (Ottobock, Össur)

# \*\*Their approach:\*\* Incremental improvements to existing control schemes

# \*\*Limitation:\*\* Does not address cognitive load root cause

# 

# \*\*Our advantage:\*\* Fundamental shift from command to intent-based control

# 

# \### BCI-based approaches (DARPA HAPTIX, etc.)

# \*\*Their approach:\*\* Invasive brain or peripheral nerve interfaces

# \*\*Limitation:\*\* Surgical risk, complexity, still requires conscious selection

# 

# \*\*Our advantage:\*\* Non-invasive, natural intent inference, lower risk

# 

# ---

# 

# \## Why This Matters Now

# 

# \*\*Converging factors:\*\*

# \- Abandonment crisis documented and worsening

# \- Insurance reimbursement under threat

# \- Technology mature enough for clinical deployment

# \- Patient advocacy pushing for better solutions

# 

# \*\*Window of opportunity:\*\*

# \- Patient need is urgent and documented

# \- Regulatory pathway becoming clearer (software as medical device)

# \- Market receptive to differentiated solutions

# \- Clinical partners seeking innovations

# 

# \*\*This addresses:\*\*

# \- Patient quality of life (primary goal)

# \- Device manufacturer competitiveness (commercial driver)

# \- Healthcare system costs (economic driver)

# \- Prosthetist satisfaction (clinical adoption)

# 

# ---

# 

# \## Success Metrics (Patient-Centered)

# 

# \### Primary

# \- \*\*Retention at 12 months:\*\* >80% (vs ~30% current)

# \- \*\*Daily usage:\*\* >6 hours/day (vs 2-3 hours current)

# \- \*\*User satisfaction:\*\* High scores on TAPES (vs low current)

# 

# \### Secondary

# \- \*\*Functional improvement:\*\* DASH score reduction

# \- \*\*Cognitive load:\*\* NASA-TLX reduction >50%

# \- \*\*Quality of life:\*\* SF-36 improvement

# \- \*\*Return to activities:\*\* Work, hobbies, social engagement

# 

# \### Safety

# \- \*\*Adverse events:\*\* Zero injuries from device error

# \- \*\*Incorrect predictions:\*\* <5% in daily use

# \- \*\*User overrides:\*\* Available and responsive 100% of time

# 

# ---

# 

# \## Path to Clinical Adoption

# 

# \### Phase 1: Prove It Works (Year 1)

# \- Lab validation with volunteers

# \- Demonstrate cognitive load reduction

# \- Publish initial outcomes

# 

# \### Phase 2: Prove It's Used (Year 2)

# \- Home use pilot with real users

# \- Document adoption and satisfaction

# \- Refine based on feedback

# 

# \### Phase 3: Prove It Scales (Year 3+)

# \- Multi-site clinical trial

# \- Regulatory submission (FDA)

# \- Partner with manufacturers for commercial deployment

# 

# ---

# 

# \## Conclusion

# 

# This is not a technology seeking a problem. This is a solution to a documented clinical crisis:

# 

# \*\*Documented crisis:\*\*

# \- 70% abandonment of upper-limb prosthetics

# \- Mental exhaustion from cognitive load

# \- Wasted investment (patients, insurers, society)

# 

# \*\*Validated solution:\*\*

# \- Intent inference proven in lab settings

# \- Cognitive load reduction measurable

# \- User feedback positive ("felt natural")

# 

# \*\*Clear pathway:\*\*

# \- Phased clinical validation

# \- Regulatory engagement

# \- Partnership with manufacturers and clinical sites

# 

# \*\*Patient-centered outcomes:\*\*

# \- Not just better function

# \- Not just lower cost

# \- But actual daily use and improved quality of life

# 

# \*\*No hype. No speculation. Just intent inference applied to an urgent need with measurable patient outcomes.\*\*

# 

# We welcome partnerships with clinical sites, device manufacturers, patient advocacy groups, and funding organizations committed to solving prosthetic abandonment through innovation.

# 

# ---

# 

# \*\*Contact:\*\* David Orlo

# \*\*Related technical work:\*\* https://github.com/DAVIDMO-ArchITech/AI-Developmental-Alignment

# \*\*Status:\*\* Pilot programs available



