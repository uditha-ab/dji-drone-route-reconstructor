import argparse
import json
import os
from dataclasses import asdict
from pathlib import Path

from dotenv import load_dotenv

from .extractor import extract_from_dji_log, generate_synthetic_aisle_flight
from .models import ReconstructedMission
from .simplifier import simplify_trajectory
from .visualizer import plot_reconstruction
from .wpml_exporter import export_mission_kmz


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Extract DJI flight paths, simplify via RDP, and reconstruct WPML .kmz missions."
    )
    parser.add_argument("--log", type=str, help="Path to DJIFlightRecord_*.txt file")
    parser.add_argument("--demo-aisle", action="store_true", help="Run using synthetic indoor warehouse aisle flight")
    parser.add_argument("--epsilon", type=float, default=0.15, help="RDP lateral tolerance in meters (default: 0.15)")
    parser.add_argument("--speed", type=float, default=1.2, help="Target inspection speed in m/s (default: 1.2)")
    parser.add_argument("--out-dir", type=str, default="output", help="Output directory")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.log:
        api_key = os.getenv("DJI_API_KEY")
        frames = extract_from_dji_log(args.log, api_key=api_key)
        mission_name = Path(args.log).stem
    elif args.demo_aisle:
        frames = generate_synthetic_aisle_flight()
        mission_name = "warehouse_aisle_inspection"
    else:
        parser.error("Specify either --log <path/to/DJIFlightRecord.txt> or --demo-aisle")

    waypoints, enu_points, kept_indices = simplify_trajectory(
        frames, epsilon_m=args.epsilon, cruise_speed_mps=args.speed
    )

    mission = ReconstructedMission(
        name=mission_name,
        waypoints=waypoints,
        metadata={"raw_frame_count": len(frames), "rdp_epsilon_m": args.epsilon},
    )

    # 1. Export vendor-neutral intermediate JSON
    json_path = out_dir / f"{mission_name}_neutral.json"
    json_path.write_text(json.dumps(asdict(mission), indent=2), encoding="utf-8")

    # 2. Export DJI WPML .kmz package
    kmz_path = export_mission_kmz(mission, out_dir / f"{mission_name}.kmz")

    # 3. Export validation plot
    plot_path = plot_reconstruction(enu_points, kept_indices, args.epsilon, out_dir / f"{mission_name}_plot.png")

    print(f"Extracted {len(frames)} raw frames -> Simplified to {len(waypoints)} waypoints (epsilon={args.epsilon}m)")
    print(f"  - Vendor-neutral JSON : {json_path}")
    print(f"  - DJI WPML KMZ route  : {kmz_path}")
    print(f"  - Validation figure   : {plot_path}")


if __name__ == "__main__":
    main()