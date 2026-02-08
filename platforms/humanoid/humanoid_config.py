"""Humanoid configuration placeholder."""

from dataclasses import dataclass

@dataclass
class HumanoidConfig:
    joints: dict
    sensors: dict

def default_humanoid_config() -> HumanoidConfig:
    joints = {f"joint_{i:02d}": i for i in range(30)}
    sensors = {"stereo_cam": "usb0", "imu": "i2c0"}
    return HumanoidConfig(joints=joints, sensors=sensors)
