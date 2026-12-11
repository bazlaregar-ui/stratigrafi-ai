import os
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from patterns import POLA

os.makedirs("out", exist_ok=True)

fig = Figure(figsize=(5, 6))
ax = fig.subplots()

for i, (nama, gaya) in enumerate(POLA.items()):
    ax.add_patch(Rectangle(
        (0, i), 1.0, 0.8,
        facecolor=gaya["warna"],
        hatch=gaya["hatch"],
        edgecolor="black",
        linewidth=0.8
    ))
    ax.text(1.15, i + 0.4, f"{nama.capitalize()} (hatch: '{gaya['hatch']}')", va="center", fontsize=10)

ax.set_xlim(0, 2.8)
ax.set_ylim(-0.2, len(POLA))
ax.axis("off")
ax.set_title("Daftar Pola Arsir Litologi", fontweight="bold")
fig.savefig("out/daftar_simbol.png", dpi=200, bbox_inches="tight")
print("Tersimpan di out/daftar_simbol.png")