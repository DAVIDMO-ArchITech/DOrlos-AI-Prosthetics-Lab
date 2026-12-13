"""Generic platform adapter placeholder."""

from dataclasses import dataclass

@dataclass
class GenericPlatform:
    actuators: dict
    sensors: dict

def build_generic(actuators: dict, sensors: dict) -> GenericPlatform:
    return GenericPlatform(actuators=actuators, sensors=sensors)
