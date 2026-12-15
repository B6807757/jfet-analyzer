"""Plotting helpers for the JFET transfer curve."""

from pathlib import Path


def plot_transfer_curve(dataset: list[dict], output_path: str = "outputs/transfer_curve.png",
                        q_point: dict | None = None) -> str | None:
    """Write a labeled ID vs VGS PNG; return None when matplotlib is missing."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available; skipping PNG. "
              "Install with: python -m pip install matplotlib")
        return None

    points = [point for point in dataset if point.get("id_ma") is not None]
    x_values = [point["vgs_v"] for point in points]
    y_values = [point["id_ma"] for point in points]

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(x_values, y_values, color="#07766e", linewidth=2.2, label="Shockley transfer")
    if q_point is not None:
        ax.plot([q_point["vgsq_v"]], [q_point["idq_ma"]], marker="o", markersize=8,
                color="#a65a2c", linestyle="None", label="Q-point")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_title("N-channel JFET Transfer Characteristic")
    ax.grid(True, alpha=0.3)
    ax.legend()

    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(destination, dpi=140)
    plt.close(fig)
    return str(destination)
