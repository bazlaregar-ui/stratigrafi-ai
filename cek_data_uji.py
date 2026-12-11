"""Periksa kelengkapan dan format data uji. Jalankan: python cek_data_uji.py"""

import glob
import json
import os

BUTIR = {
    "lempung",
    "lanau",
    "pasir halus",
    "pasir sedang",
    "pasir kasar",
    "kerikil",
    "bongkah",
}
KONTAK = {"tegas", "erosional", "gradasional"}
ARAH_VALID = {"atas_ke_bawah", "bawah_ke_atas"}


def periksa_data_uji(
    folder_catatan: str = "data/catatan",
    folder_kunci: str = "data/kunci_jawaban",
) -> tuple[int, list[str]]:
    masalah: list[str] = []
    pola_txt = os.path.join(folder_catatan, "*.txt")
    berkas_txt = sorted(glob.glob(pola_txt))

    for path in berkas_txt:
        nama = os.path.splitext(os.path.basename(path))[0]
        kunci_path = os.path.join(folder_kunci, f"{nama}.json")

        with open(path, encoding="utf-8") as f_txt:
            isi_catatan = f_txt.read().strip()
        if not isi_catatan:
            masalah.append(f"{nama}: file catatan kosong")

        if not os.path.exists(kunci_path):
            masalah.append(f"{nama}: kunci jawaban tidak ditemukan")
            continue

        try:
            with open(kunci_path, encoding="utf-8") as f_json:
                data_kunci = json.load(f_json)
        except json.JSONDecodeError as exc:
            masalah.append(f"{nama}: JSON rusak ({exc})")
            continue

        if not isinstance(data_kunci, dict):
            masalah.append(f"{nama}: akar JSON harus berupa objek/dict")
            continue

        if data_kunci.get("arah") not in ARAH_VALID:
            masalah.append(f"{nama}: 'arah' tidak valid")

        tag = data_kunci.get("tag")
        if not isinstance(tag, list) or not tag:
            masalah.append(f"{nama}: belum ada 'tag' yang valid")

        lapisan = data_kunci.get("lapisan")
        if not isinstance(lapisan, list) or not lapisan:
            masalah.append(f"{nama}: daftar 'lapisan' kosong atau bukan list")
            continue

        urutan_tercatat = sorted(
            item.get("urutan", 0)
            for item in lapisan
            if isinstance(item, dict)
        )
        urutan_diharapkan = list(range(1, len(lapisan) + 1))
        if urutan_tercatat != urutan_diharapkan:
            masalah.append(
                f"{nama}: urutan harus 1..{len(lapisan)} tanpa lompatan, "
                f"ditemukan {urutan_tercatat}"
            )

        for idx, item in enumerate(lapisan, start=1):
            if not isinstance(item, dict):
                masalah.append(f"{nama}: elemen lapisan ke-{idx} bukan objek/dict")
                continue

            litologi = str(item.get("litologi") or "").strip()
            if not litologi:
                masalah.append(
                    f"{nama}: ada lapisan tanpa litologi (urutan {item.get('urutan')})"
                )

            tebal = item.get("ketebalan_m")
            if isinstance(tebal, bool) or not isinstance(tebal, (int, float)) or tebal <= 0:
                masalah.append(
                    f"{nama}: ketebalan_m harus angka > 0 (urutan {item.get('urutan')})"
                )

            butir = item.get("ukuran_butir")
            if butir is not None and butir != "" and butir not in BUTIR:
                masalah.append(
                    f"{nama}: ukuran_butir '{butir}' di luar daftar"
                )

            kontak = item.get("kontak_bawah")
            if kontak is not None and kontak != "" and kontak not in KONTAK:
                masalah.append(
                    f"{nama}: kontak_bawah '{kontak}' di luar daftar"
                )

    return len(berkas_txt), masalah


def main() -> None:
    jumlah, masalah = periksa_data_uji()
    print(f"{jumlah} catatan diperiksa.")
    if masalah:
        print(f"{len(masalah)} masalah ditemukan:")
        for m in masalah:
            print("-", m)
    else:
        print("Semua data uji valid.")


if __name__ == "__main__":
    main()