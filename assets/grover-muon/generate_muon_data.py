"""
Generate a 128-event underground 4-layer muon detector dataset (7-qubit index space).

Physical setup:
- 4 detector layers (layer_0..layer_3), each with 8 strips numbered 0..7.
- -1 indicates NO detection in that layer.
- Exactly M = 4 high-energy muons pass through all 4 layers in a steady straight line
  (constant integer slope: s_i = s_0 + i * slope, all 4 layers in 0..7).
- The 4 muons are placed at random event indices in 0..127.
- All other 124 events are background noise:
    * Partial-layer noise: >=1 layer has -1 (stopped/missed).
    * Non-collinear 4-layer noise: all 4 layers hit (0..7), but NOT a steady straight line.
"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

SEED = 42
N_QUBITS = 7
N_EVENTS = 1 << N_QUBITS   # 128 = 2^7 -> 7-qubit event index space
N_LAYERS = 4
N_STRIPS = 8               # Strips 0..7 per layer (-1 = no detection)
N_MUONS = 4                # Exactly 4 straight-line muons


def is_valid_muon(s0: int, s1: int, s2: int, s3: int) -> bool:
    """Return True iff all 4 layers detected a strip (0..7) AND form a steady straight line."""
    hits = (s0, s1, s2, s3)
    if any(h < 0 or h >= N_STRIPS for h in hits):
        return False
    return (s0 + s2 == 2 * s1) and (s1 + s3 == 2 * s2)


def main():
    rng = np.random.default_rng(SEED)
    out_dir = Path(__file__).resolve().parent

    # 4 distinct straight-line muons (steady slopes: +1, 0, -1, +2)
    muon_tracks = [
        (1, 2, 3, 4),   # slope +1
        (5, 5, 5, 5),   # slope  0
        (6, 5, 4, 3),   # slope -1
        (0, 2, 4, 6),   # slope +2
    ]
    for trk in muon_tracks:
        assert is_valid_muon(*trk), f"Invalid muon track: {trk}"

    # Pick 4 random event indices out of 0..127
    muon_indices = sorted(int(x) for x in rng.choice(N_EVENTS, size=N_MUONS, replace=False))
    muon_map = {idx: trk for idx, trk in zip(muon_indices, muon_tracks)}

    rows = []
    partial_noise_count = 0
    four_layer_noise_count = 0

    for idx in range(N_EVENTS):
        if idx in muon_map:
            s0, s1, s2, s3 = muon_map[idx]
            slope = str(s1 - s0)
            is_m = 1
            lbl = "MUON"
        else:
            # Generate realistic noise that is guaranteed NOT to be a straight-line muon
            while True:
                if rng.random() < 0.70:
                    # Partial-layer background: at least 1 layer has -1 (no detection)
                    vals = [int(rng.integers(0, N_STRIPS)) if rng.random() < 0.65 else -1 for _ in range(N_LAYERS)]
                    if -1 not in vals:
                        vals[int(rng.integers(0, N_LAYERS))] = -1
                    s0, s1, s2, s3 = vals
                else:
                    # 4-layer coincidence background: all 4 layers hit (0..7), but NOT collinear
                    s0, s1, s2, s3 = [int(x) for x in rng.integers(0, N_STRIPS, size=N_LAYERS)]
                if not is_valid_muon(s0, s1, s2, s3):
                    break
            if -1 in (s0, s1, s2, s3):
                partial_noise_count += 1
            else:
                four_layer_noise_count += 1
            slope = ""
            is_m = 0
            lbl = "NOISE"

        rows.append({
            "event_id": idx,
            "binary_7q": format(idx, "07b"),
            "layer_0": s0,
            "layer_1": s1,
            "layer_2": s2,
            "layer_3": s3,
            "slope": slope,
            "is_muon": is_m,
            "label": lbl,
        })

    assert sum(r["is_muon"] for r in rows) == N_MUONS
    assert len(rows) == N_EVENTS

    csv_path = out_dir / "muon_detector_128_data.csv"
    fieldnames = ["event_id", "binary_7q", "layer_0", "layer_1", "layer_2", "layer_3", "slope", "is_muon", "label"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print("=" * 68)
    print("  GENERATED 128-EVENT DETECTOR DATASET (7-QUBIT INDEX SPACE)")
    print("=" * 68)
    print(f"  File:                    {csv_path.name}")
    print(f"  Total Events (N):        {N_EVENTS:,}  (2^7)")
    print(f"  True Muons (M):          {N_MUONS}")
    print(f"  Partial Noise (has -1):  {partial_noise_count:,}")
    print(f"  4-Layer Non-Linear Noise:{four_layer_noise_count:,}")
    print("\n  Placed Muon Events:")
    for idx in muon_indices:
        trk = muon_map[idx]
        print(f"    event_id = {idx:>3}  (|{format(idx, '07b')}>)  hits = {trk}  slope = {trk[1]-trk[0]:+d}")
    print("=" * 68)

    # Plot the 4 muons passing through the 4 detector layers
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    layers_y = [0, 1, 2, 3]

    # Draw detector strips background grid
    for ly in layers_y:
        ax.axhline(ly, color="#cbd5e1", lw=1.2, zorder=1)
        ax.scatter(range(N_STRIPS), [ly] * N_STRIPS, s=55, color="#e2e8f0", edgecolor="#94a3b8", zorder=2)

    colors = ["#2563eb", "#059669", "#dc2626", "#7c3aed"]
    markers = ["o", "s", "^", "D"]
    for i, idx in enumerate(muon_indices):
        trk = muon_map[idx]
        sl = trk[1] - trk[0]
        ax.plot(
            trk,
            layers_y,
            marker=markers[i],
            color=colors[i],
            lw=2.5,
            markersize=9,
            zorder=4,
            label=f"Muon {i+1}: event #{idx} (|{format(idx, '07b')}>) | hits={trk}, slope={sl:+d}",
        )

    ax.set_yticks(layers_y)
    ax.set_yticklabels(["Layer 0 (top)", "Layer 1", "Layer 2", "Layer 3 (bottom)"])
    ax.invert_yaxis()
    ax.set_xticks(range(N_STRIPS))
    ax.set_xticklabels([f"Strip {s}" for s in range(N_STRIPS)])
    ax.set_xlim(-0.5, N_STRIPS - 0.5)
    ax.set_title("4 Straight-Line Muons Across the 4-Layer Underground Detector (N = 128 Events)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Detector Strip Number (0..7; -1 = No Hit in Noise Events)")
    ax.legend(loc="upper right", fontsize=8.8, framealpha=0.95)
    ax.grid(axis="x", alpha=0.25)

    plt.tight_layout()
    fig_path = out_dir / "muon_tracks_128.png"
    plt.savefig(fig_path, dpi=200)
    plt.close(fig)
    print(f"Saved plot: {fig_path.name}")


if __name__ == "__main__":
    main()