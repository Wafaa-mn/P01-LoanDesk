import matplotlib.pyplot as plt
from pathlib import Path

output_dir = Path("output/tuned")
output_dir.mkdir(parents=True, exist_ok=True)

labels = ["Original R3", "Tuned R3"]
precision = [72.73, 100.00]

fig, ax = plt.subplots(figsize=(8, 5))

bars = ax.bar(labels, precision, width=0.5)

ax.set_title("R3 Precision Before and After Tuning")
ax.set_ylabel("Precision (%)")
ax.set_ylim(0, 110)
ax.set_xlabel("R3 implementation")

for bar, value in zip(bars, precision):
    ax.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height() + 2,
        f"{value:.2f}%",
        ha="center",
        fontweight="bold",
    )

ax.grid(axis="y", alpha=0.3)
fig.tight_layout()

chart_path = output_dir / "r3_precision_comparison.png"
fig.savefig(chart_path, dpi=300, bbox_inches="tight")
plt.close(fig)

print("CHART CREATED")
print(chart_path)
