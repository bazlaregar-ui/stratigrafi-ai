import textwrap
from io import BytesIO
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Patch, Rectangle
from patterns import SKALA_BUTIR, dikenal, lebar_untuk, pola_untuk

LEBAR_KOLOM = 1.0   # lebar maksimum balok
X_LABEL = 1.12      # posisi teks label di sisi kanan


def _gambar_kontak(ax, y, x_akhir, jenis, tinggi_total):
    """Gambar garis kontak pada ketinggian y."""
    if jenis == "erosional":
        x = np.linspace(0, x_akhir, 150)
        yy = y + 0.012 * tinggi_total * np.sin(x / x_akhir * 6 * np.pi)
        ax.plot(x, yy, color="black", lw=1.5, zorder=5)
    elif jenis == "gradasional":
        ax.plot([0, x_akhir], (y, y), color="black", lw=1.0,
                linestyle=(0, (2, 2)), zorder=5)
    else:  # 'tegas' atau kosong
        ax.plot([0, x_akhir], (y, y), color="black", lw=1.5, zorder=5)


def plot_column(layers: list[dict], judul: str = "") -> Figure:
    """Gambar kolom stratigrafi. Mengembalikan matplotlib Figure.
    layers: daftar dict sesuai kontrak (urutan 1 = lapisan paling bawah).
    """
    fig = Figure(figsize=(7, 8.5))
    ax = fig.subplots()

    if not layers:
        ax.text(0.5, 0.5, "Tidak ada lapisan untuk digambar",
                ha="center", va="center", transform=ax.transAxes)
        ax.axis("off")
        return fig

    urut = sorted(layers, key=lambda l: l["urutan"])
    total = sum(l["ketebalan_m"] for l in urut)
    jarak_min = 0.045 * total  # jarak minimum antar label
    y = 0.0
    lebar_bawah = None
    y_label_terakhir = -jarak_min
    legenda = {}  # nama litologi -> (pola, dikenal)
    ada_ambigu = False

    for l in urut:
        t = l["ketebalan_m"]
        nama = (l.get("litologi") or "").strip().lower()
        pola = pola_untuk(nama)
        w = lebar_untuk(l.get("ukuran_butir"))
        ambigu = bool(l.get("ketebalan_ambigu", False))
        ada_ambigu = ada_ambigu or ambigu

        ax.add_patch(Rectangle(
            (0, y), w, t, facecolor=pola["warna"], hatch=pola["hatch"],
            edgecolor="#444444", linewidth=0.7,
            linestyle="--" if ambigu else "-", zorder=2))

        if lebar_bawah is not None:
            # kontak dengan lapisan di bawahnya
            _gambar_kontak(ax, y, max(w, lebar_bawah),
                           l.get("kontak_bawah"), total)

        # label di sisi kanan, digeser ke atas bila bertabrakan
        teks = f"{nama.capitalize()}{'*' if ambigu else ''} ({t:g} m)"
        if l.get("struktur_sedimen"):
            teks += "\n" + textwrap.fill(l["struktur_sedimen"], 38)

        y_tengah = y + t / 2
        y_teks = max(y_tengah, y_label_terakhir + jarak_min)
        ax.plot([w, X_LABEL - 0.02], [y_tengah, y_teks],
                color="#999999", lw=0.6, zorder=1)
        ax.text(X_LABEL, y_teks, teks, va="center", fontsize=8)
        y_label_terakhir = y_teks

        legenda.setdefault(nama, (pola, dikenal(nama)))
        lebar_bawah = w
        y += t

    ax.set_xlim(0, 2.3)
    ax.set_ylim(0, max(total, y_label_terakhir) * 1.03)
    ax.set_ylabel("Ketebalan dari dasar (m)")
    ax.set_xticks([w for _, w in SKALA_BUTIR])
    ax.set_xticklabels([n for n, _ in SKALA_BUTIR], rotation=60,
                       ha="right", fontsize=7)
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(judul or "Kolom Stratigrafi", fontsize=12, fontweight="bold")

    handles = []
    for nama, (pola, ok) in legenda.items():
        label = nama.capitalize() if ok else f"{nama.capitalize()} (tidak ada di daftar)"
        handles.append(Patch(facecolor=pola["warna"], hatch=pola["hatch"],
                             edgecolor="#444444", label=label))
    if ada_ambigu:
        handles.append(Patch(facecolor="white", edgecolor="#444444",
                             linestyle="--", label="* Ketebalan perkiraan/rentang"))

    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8,
               frameon=False)
    fig.subplots_adjust(left=0.12, right=0.97, top=0.93, bottom=0.20)
    return fig


def save_figure(fig: Figure, format: str = "png") -> bytes:
    """Kembalikan isi file (bytes) untuk tombol unduh. format: 'png' atau 'pdf'."""
    format = format.lower()
    if format not in ("png", "pdf"):
        raise ValueError("format harus 'png' atau 'pdf'")
    buf = BytesIO()
    fig.savefig(buf, format=format, dpi=300, bbox_inches="tight")
    return buf.getvalue()