"""Quadruped adapter placeholder.

This file defines a mapping from your quadruped hardware to the core interfaces.
"""

from dataclasses import dataclass

@dataclass
class QuadrupedConfig:
    joints: dict
    sensors: dict

def default_quadruped_config() -> QuadrupedConfig:
    # Example with 12 DOF leg joints
    joints = {f"joint_{i:02d}": i for i in range(12)}
    sensors = {"imu": "i2c0", "depth_cam": "usb0"}
    return QuadrupedConfig(joints=joints, sensors=sensors)
