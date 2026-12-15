"""Plotting helpers for the JFET transfer curve."""

from pathlib import Path


def _build_figure(plt, dataset: list[dict], q_point: dict | None):
    points = [point for point in dataset if point.get("id_ma") is not None]
    x_values = [point["vgs_v"] for point in points]
    y_values = [point["id_ma"] for point in points]

    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    ax.plot(x_values, y_values, color="#07766e", linewidth=2.2, label="Shockley transfer")
    if q_point is not None:
        marker_color = "#c0392b" if q_point.get("status") == "WARNING" else "#a65a2c"
        ax.plot([q_point["vgsq_v"]], [q_point["idq_ma"]], marker="o", markersize=8,
                color=marker_color, linestyle="None", label="Q-point")
        ax.annotate(
            f"Q: ID={q_point['idq_ma']:.3f} mA, VGS={q_point['vgsq_v']:.3f} V",
            xy=(q_point["vgsq_v"], q_point["idq_ma"]),
            xytext=(8, 8),
            textcoords="offset points",
            fontsize=8,
            color=marker_color,
        )
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.set_title("N-channel JFET Transfer Characteristic")
    ax.grid(True, alpha=0.3)
    ax.legend()
    return fig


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

    fig = _build_figure(plt, dataset, q_point)
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(destination, dpi=140)
    plt.close(fig)
    return str(destination)


def show_transfer_curve(dataset: list[dict], q_point: dict | None = None) -> bool:
    """Show the transfer curve in a window; return False when matplotlib is missing."""
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not available; skipping graph window. "
              "Install with: python -m pip install matplotlib")
        return False

    fig = _build_figure(plt, dataset, q_point)
    fig.tight_layout()
    plt.show()
    return True
