import math
from pathlib import Path
from typing import List, Optional

import numpy as np
from pydjirecord import DJILog

from .models import TelemetryFrame


def extract_from_dji_log(
    log_path: str | Path,
    api_key: Optional[str] = None,
    verify_tls: bool = True,
) -> List[TelemetryFrame]:
    """Decrypt and extract normalized telemetry frames from a DJIFlightRecord_*.txt file."""
    raw_bytes = Path(log_path).read_bytes()
    log = DJILog.from_bytes(raw_bytes)  #

    keychains = None
    if log.version >= 13:
        if not api_key:
            raise ValueError(
                f"Log version {log.version} is AES-encrypted and requires a DJI Open API key."
            )
        keychains = log.fetch_keychains(api_key, verify=verify_tls)  #

    frames: List[TelemetryFrame] = []
    for idx, frame in enumerate(log.frames(keychains)):  #
        osd = getattr(frame, "osd", None)  #
        if osd is None:
            continue

        lat = getattr(osd, "latitude", 0.0) or 0.0  #
        lon = getattr(osd, "longitude", 0.0) or 0.0  #
        height = getattr(osd, "height", 0.0) or 0.0  #
        yaw = getattr(osd, "yaw", 0.0) or 0.0
        fly_time = getattr(osd, "fly_time", idx * 0.1) or (idx * 0.1)

        # Skip pre-fix (0, 0) frames
        if abs(lat) < 1e-6 and abs(lon) < 1e-6:
            continue

        gimbal = getattr(frame, "gimbal", None)
        gimbal_pitch = getattr(gimbal, "pitch", -15.0) if gimbal else -15.0

        frames.append(
            TelemetryFrame(
                timestamp_s=float(fly_time),
                latitude=float(lat),
                longitude=float(lon),
                height_m=float(height),
                yaw_deg=float(yaw),
                gimbal_pitch_deg=float(gimbal_pitch),
            )
        )

    if not frames:
        raise RuntimeError(
            "No valid positional frames found (indoor flights without GPS may record 0,0 coordinates)."
        )
    return frames


def generate_synthetic_aisle_flight(
    origin_lat: float = 53.1065,
    origin_lon: float = 8.8520,
    aisle_length_m: float = 35.0,
    num_samples: int = 350,
) -> List[TelemetryFrame]:
    """Generate a realistic noisy manual inspection flight down a narrow warehouse aisle."""
    rng = np.random.default_rng(42)
    t = np.linspace(0.0, 35.0, num_samples)

    # U-shaped inspection pass: fly down aisle 1, shift 4m laterally, return down aisle 2
    x_east = np.zeros_like(t)
    y_north = np.zeros_like(t)
    z_up = np.full_like(t, 2.2)

    for i, ti in enumerate(t):
        if ti < 15.0:
            y_north[i] = (ti / 15.0) * aisle_length_m
            x_east[i] = 0.0
        elif ti < 20.0:
            y_north[i] = aisle_length_m
            x_east[i] = ((ti - 15.0) / 5.0) * 4.0
        else:
            y_north[i] = aisle_length_m * (1.0 - (ti - 20.0) / 15.0)
            x_east[i] = 4.0

    # Add realistic pilot stick jitter & sensor noise (~6 cm std dev)
    x_east += rng.normal(0.0, 0.06, size=num_samples)
    y_north += rng.normal(0.0, 0.06, size=num_samples)
    z_up += rng.normal(0.0, 0.03, size=num_samples)

    meters_per_deg_lat = 111_320.0
    meters_per_deg_lon = 111_320.0 * math.cos(math.radians(origin_lat))

    frames: List[TelemetryFrame] = []
    for i in range(num_samples):
        frames.append(
            TelemetryFrame(
                timestamp_s=float(t[i]),
                latitude=origin_lat + (y_north[i] / meters_per_deg_lat),
                longitude=origin_lon + (x_east[i] / meters_per_deg_lon),
                height_m=float(z_up[i]),
                yaw_deg=0.0 if t[i] < 15.0 else (90.0 if t[i] < 20.0 else 180.0),
                gimbal_pitch_deg=-15.0,
            )
        )
    return frames