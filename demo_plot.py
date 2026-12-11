import glob
import json
import os
from plot import plot_column, save_figure

os.makedirs("out", exist_ok=True)
for path in sorted(glob.glob("data/sample_json/*.json")):
    nama = os.path.splitext(os.path.basename(path))[0]
    with open(path, encoding="utf-8") as f:
        layers = json.load(f)
    fig = plot_column(layers, judul=nama)
    with open(f"out/{nama}.png", "wb") as f:
        f.write(save_figure(fig, "png"))
    with open(f"out/{nama}.pdf", "wb") as f:
        f.write(save_figure(fig, "pdf"))
    print("OK", nama)