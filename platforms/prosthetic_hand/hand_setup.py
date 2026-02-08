"""Platform adapter for a prosthetic style hand.

Replace the placeholder mappings with your real servo channels and sensor endpoints.
"""

from dataclasses import dataclass

@dataclass
class HandConfig:
    joints: dict
    sensors: dict

def default_hand_config() -> HandConfig:
    return HandConfig(
        joints={
            "thumb": 0,
            "index": 1,
            "middle": 2,
            "ring": 3,
            "pinky": 4,
            "wrist": 5,
        },
        sensors={
            "external_cam": "usb0",
            "palm_cam": "usb1",
        },
    )
