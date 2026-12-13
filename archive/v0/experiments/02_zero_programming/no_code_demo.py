"""Zero programming adaptation scaffold.

Simulates safe exploration of joints and construction of a body model.
"""

import random
from core_engine.embodiment_learning.body_mapper import BodyMapper

def main():
    joint_names = ["joint_0", "joint_1", "joint_2", "joint_3", "joint_4"]
    mapper = BodyMapper()
    mapper.initialize(joint_names)

    for j in joint_names:
        # Fake safe limits discovery
        new_min = -1.0 + random.random() * 0.2
        new_max =  1.0 - random.random() * 0.2
        torque_limit = 0.8 + random.random() * 0.2
        mapper.update_limits(j, new_min, new_max, torque_limit)

    model = mapper.get_model()
    print("Discovered limits")
    print(model.joint_limits)
    print("Discovered torque limits")
    print(model.torque_limits)

if __name__ == "__main__":
    main()
