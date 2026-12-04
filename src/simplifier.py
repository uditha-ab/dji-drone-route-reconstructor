import math
from typing import List, Tuple

import numpy as np

from .models import TelemetryFrame, Waypoint


def geodetic_to_enu(frames: List[TelemetryFrame]) -> np.ndarray:
    """Convert (lat, lon, height) frames to local ENU meters relative to takeoff."""
    lat0 = frames[0].latitude
    lon0 = frames[0].longitude
    m_per_deg_lat = 111_320.0
    m_per_deg_lon = 111_320.0 * math.cos(math.radians(lat0))

    coords = np.zeros((len(frames), 3), dtype=np.float64)
    for i, f in enumerate(frames):
        coords[i, 0] = (f.longitude - lon0) * m_per_deg_lon  # East (m)
        coords[i, 1] = (f.latitude - lat0) * m_per_deg_lat   # North (m)
        coords[i, 2] = f.height_m                            # Up (m)
    return coords


def _point_to_segment_distance_3d(
    point: np.ndarray, start: np.ndarray, end: np.ndarray
) -> float:
    """Perpendicular Euclidean distance from a 3D point to line segment [start, end]."""
    seg = end - start
    seg_len_sq = float(np.dot(seg, seg))
    if seg_len_sq < 1e-12:
        return float(np.linalg.norm(point - start))
    t = np.clip(np.dot(point - start, seg) / seg_len_sq, 0.0, 1.0)
    projection = start + t * seg
    return float(np.linalg.norm(point - projection))


def rdp_indices(points: np.ndarray, epsilon_m: float) -> List[int]:
    """Return vertex indices retained by 3D Ramer-Douglas-Peucker simplification."""
    if len(points) < 3:
        return list(range(len(points)))

    max_dist = -1.0
    split_idx = -1
    for i in range(1, len(points) - 1):
        d = _point_to_segment_distance_3d(points[i], points[0], points[-1])
        if d > max_dist:
            max_dist = d
            split_idx = i

    if max_dist > epsilon_m:
        left = rdp_indices(points[: split_idx + 1], epsilon_m)
        right = rdp_indices(points[split_idx:], epsilon_m)
        return left[:-1] + [idx + split_idx for idx in right]
    return [0, len(points) - 1]


def simplify_trajectory(
    frames: List[TelemetryFrame],
    epsilon_m: float = 0.15,
    cruise_speed_mps: float = 1.2,
) -> Tuple[List[Waypoint], np.ndarray, List[int]]:
    """Compress dense telemetry frames into clean inspection waypoints."""
    enu_points = geodetic_to_enu(frames)
    kept_indices = rdp_indices(enu_points, epsilon_m=epsilon_m)

    waypoints: List[Waypoint] = []
    for wp_idx, frame_idx in enumerate(kept_indices):
        f = frames[frame_idx]
        waypoints.append(
            Waypoint(
                index=wp_idx,
                latitude=f.latitude,
                longitude=f.longitude,
                height_m=round(f.height_m, 2),
                speed_mps=cruise_speed_mps,
                heading_deg=round(f.yaw_deg, 1),
                gimbal_pitch_deg=round(f.gimbal_pitch_deg, 1),
                trigger_photo=True,
            )
        )
    return waypoints, enu_points, kept_indices