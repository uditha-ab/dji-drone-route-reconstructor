from pathlib import Path
from typing import List

import matplotlib.pyplot as plt
import numpy as np


def plot_reconstruction(
    enu_points: np.ndarray,
    kept_indices: List[int],
    epsilon_m: float,
    output_image: str | Path = "output/trajectory_validation.png",
    export_interactive_html: bool = True,
) -> Path:
    """Render a 3D static PNG (Matplotlib) and optional interactive 3D HTML (Plotly)."""
    out_png = Path(output_image)
    out_png.parent.mkdir(parents=True, exist_ok=True)

    simplified = enu_points[kept_indices]
    compression_pct = (1.0 - len(simplified) / len(enu_points)) * 100.0

    # --- 1. Static 3D Plot with Matplotlib ---
    fig = plt.figure(figsize=(10, 7.5))
    ax = fig.add_subplot(111, projection="3d")

    # Raw noisy trajectory
    ax.plot(
        enu_points[:, 0],
        enu_points[:, 1],
        enu_points[:, 2],
        color="#94a3b8",
        linewidth=1.1,
        alpha=0.75,
        label=f"Raw Telemetry ({len(enu_points)} pts)",
    )

    # Reconstructed 3D waypoint path
    ax.plot(
        simplified[:, 0],
        simplified[:, 1],
        simplified[:, 2],
        color="#2563eb",
        linewidth=2.3,
        marker="o",
        markersize=6,
        label=f"Reconstructed WPML ({len(simplified)} wps)",
    )

    # Ground projection (z = 0) and vertical drop lines for depth perception
    ax.plot(
        simplified[:, 0],
        simplified[:, 1],
        np.zeros(len(simplified)),
        color="#cbd5e1",
        linestyle="--",
        linewidth=1.2,
        label="Ground Projection (z = 0 m)",
    )
    for idx, pt in enumerate(simplified):
        ax.plot(
            [pt[0], pt[0]],
            [pt[1], pt[1]],
            [0.0, pt[2]],
            color="#93c5fd",
            linestyle=":",
            linewidth=1.0,
        )
        ax.text(pt[0] + 0.12, pt[1] + 0.12, pt[2] + 0.08, f"WP{idx}", fontsize=8, color="#1e3a8a")

    # Preserve true 1:1:1 metric proportions across East, North, and Up axes
    ranges = np.ptp(enu_points, axis=0)
    ranges = np.where(ranges < 1.0, 1.0, ranges)
    ax.set_box_aspect(ranges)

    ax.set_title(
        f"3D Flight Path Reconstruction (RDP ε = {epsilon_m:.2f} m | {compression_pct:.1f}% reduction)"
    )
    ax.set_xlabel("East [m]")
    ax.set_ylabel("North [m]")
    ax.set_zlabel("Height AGL [m]")
    ax.view_init(elev=26, azim=-55)
    ax.legend(loc="upper left")

    plt.tight_layout()
    plt.savefig(out_png, dpi=180)
    plt.close(fig)

    # --- 2. Optional Interactive 3D Viewer with Plotly ---
    if export_interactive_html:
        try:
            import plotly.graph_objects as go

            html_path = out_png.with_suffix(".html")
            fig_3d = go.Figure()

            fig_3d.add_trace(
                go.Scatter3d(
                    x=enu_points[:, 0],
                    y=enu_points[:, 1],
                    z=enu_points[:, 2],
                    mode="lines",
                    name=f"Raw Telemetry ({len(enu_points)} pts)",
                    line=dict(color="#94a3b8", width=3),
                    opacity=0.75,
                )
            )

            fig_3d.add_trace(
                go.Scatter3d(
                    x=simplified[:, 0],
                    y=simplified[:, 1],
                    z=simplified[:, 2],
                    mode="lines+markers+text",
                    name=f"Reconstructed WPML ({len(simplified)} wps)",
                    text=[f"WP{i}" for i in range(len(simplified))],
                    textposition="top center",
                    line=dict(color="#2563eb", width=5),
                    marker=dict(size=5, color="#1d4ed8"),
                )
            )

            fig_3d.add_trace(
                go.Scatter3d(
                    x=simplified[:, 0],
                    y=simplified[:, 1],
                    z=np.zeros(len(simplified)),
                    mode="lines",
                    name="Ground Shadow (z = 0 m)",
                    line=dict(color="#cbd5e1", width=2, dash="dash"),
                )
            )

            fig_3d.update_layout(
                title=f"Interactive 3D Flight Path Reconstruction (ε = {epsilon_m:.2f} m)",
                scene=dict(
                    xaxis_title="East [m]",
                    yaxis_title="North [m]",
                    zaxis_title="Height AGL [m]",
                    aspectmode="data",
                ),
                margin=dict(l=0, r=0, b=0, t=45),
            )
            fig_3d.write_html(html_path)
        except ImportError:
            pass  # Skip HTML export cleanly if plotly is not installed

    return out_png