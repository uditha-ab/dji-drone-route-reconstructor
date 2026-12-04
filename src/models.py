from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class TelemetryFrame:
    """Normalized flight state in global + local metric coordinates."""
    timestamp_s: float
    latitude: float
    longitude: float
    height_m: float          # Relative height above takeoff (AGL)
    yaw_deg: float = 0.0
    gimbal_pitch_deg: float = 0.0


@dataclass
class Waypoint:
    """Simplified inspection waypoint ready for mission compilation."""
    index: int
    latitude: float
    longitude: float
    height_m: float
    speed_mps: float = 1.5
    heading_deg: float = 0.0
    gimbal_pitch_deg: float = -15.0
    trigger_photo: bool = True


@dataclass
class ReconstructedMission:
    """Hardware-agnostic mission container."""
    name: str
    drone_model_code: int = 77     # e.g., 77 = Mavic 3 Enterprise Series
    payload_model_code: int = 66   # Default integrated camera
    waypoints: List[Waypoint] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)