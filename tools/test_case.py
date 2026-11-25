# -*- coding: utf-8 -*-
"""
Uji regresi batch.py case: alat ini MENULIS ke file batch, jadi harus
dibuktikan aman sebelum dipakai pada hasil terjemahan sungguhan.

Yang diuji pada salinan (bukan batch asli):
  1. hanya baris 'ID:' yang berubah
  2. header, 'EN:', urutan, dan jumlah blok tidak berubah
  3. tag tidak berubah
  4. idempoten (jalan dua kali hasilnya sama)
  5. setelah perbaikan, tidak ada lagi pelanggaran EYD
  6. KAPITAL SEMUA tidak ikut diubah
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, "tools")
import batch as B

ASLI = "text/batch/indonesian_batch_1.txt"
TMP = "text/_uji_case"


def baca(p):
    return open(p, encoding="utf-8", errors="surrogateescape").read().split("\n")


def jalankan(path):
    return subprocess.run([sys.executable, "tools/batch.py", "case", path, "--write"],
                          capture_output=True, text=True, encoding="utf-8",
                          errors="surrogateescape")


def main():
    os.makedirs(TMP, exist_ok=True)
    salin = os.path.join(TMP, "salinan.txt")
    shutil.copyfile(ASLI, salin)

    asli = baca(ASLI)
    blok_asli = B.parse_blocks(ASLI)

    p = jalankan(salin)
    hasil = baca(salin)
    blok_baru = B.parse_blocks(salin)

    kasus = []

    # 1. hanya baris ID: yang berubah
    beda_lain = sum(1 for a, b in zip(asli, hasil)
                    if a != b and not (a.startswith("ID:") and b.startswith("ID:")))
    kasus.append(("hanya baris ID berubah", beda_lain == 0, "%d baris lain berubah" % beda_lain))

    # 2. struktur utuh
    ok_struktur = (len(asli) == len(hasil) and len(blok_asli) == len(blok_baru)
                   and all(x["header"] == y["header"] for x, y in zip(blok_asli, blok_baru))
                   and all(x["en"] == y["en"] for x, y in zip(blok_asli, blok_baru)))
    kasus.append(("header/EN/urutan utuh", ok_struktur,
                  "%d -> %d baris, %d -> %d blok"
                  % (len(asli), len(hasil), len(blok_asli), len(blok_baru))))

    # 3. tag utuh
    tag_beda = sum(1 for x, y in zip(blok_asli, blok_baru)
                   if sorted(B.TAG_RE.findall(x["idn"] or ""))
                   != sorted(B.TAG_RE.findall(y["idn"] or "")))
    kasus.append(("tag utuh", tag_beda == 0, "%d entri tag berubah" % tag_beda))

    # 4. idempoten
    jalankan(salin)
    kasus.append(("idempoten", baca(salin) == hasil,
                  "jalan kedua %s mengubah hasil" % ("tidak" if baca(salin) == hasil else "masih")))

    # 5. tidak ada sisa pelanggaran
    sisa = sum(1 for b in blok_baru if B.kata_bermasalah_eyd(b["idn"] or ""))
    kasus.append(("sisa pelanggaran 0", sisa == 0, "%d sisa" % sisa))

    # 6. KAPITAL SEMUA tidak diubah
    kapital_berubah = 0
    for x, y in zip(blok_asli, blok_baru):
        if B.semua_kapital(x["idn"] or "") and x["idn"] != y["idn"]:
            kapital_berubah += 1
    kasus.append(("KAPITAL SEMUA utuh", kapital_berubah == 0,
                  "%d baris kapital berubah" % kapital_berubah))

    # 7. kata di AWAL KALIMAT tidak boleh dikecilkan (bug nyata batch 1)
    #    "...tidak cukup. Untuk menyimpan..." -> 'Untuk' harus tetap kapital
    uji_awal = [
        ("Ruang tidak cukup. Untuk menyimpan data, perlu ruang.",
         "Ruang tidak cukup. Untuk menyimpan data, perlu ruang."),
        ("Kau tahu? Kalau kau melempar, awas.", "Kau tahu? Kalau kau melempar, awas."),
        ("Ingat - Setelah memulai, kau tak bisa kembali.",
         "Ingat - Setelah memulai, kau tak bisa kembali."),
    ]
    gagal_awal = [t for t, harap in uji_awal if B.perbaiki_eyd(t) != harap]
    kasus.append(("awal kalimat utuh", not gagal_awal,
                  "%d kasus salah dikecilkan" % len(gagal_awal)))

    # 8. kata majemuk tidak boleh diubah ("Celana Dalam", bukan preposisi)
    uji_majemuk = ["Celana Dalam Putih", "Pakaian Dalam", "Masuk Tanpa Izin"]
    gagal_majemuk = [t for t in uji_majemuk if B.perbaiki_eyd(t) != t]
    kasus.append(("kata majemuk utuh", not gagal_majemuk,
                  "%d kasus berubah: %s" % (len(gagal_majemuk), gagal_majemuk)))

    # 8b. tanda baca berdiri sendiri BUKAN kata saat menghitung panjang label
    #     "Musim Panas Tanpa Akhir : ~a~" = 4 kata + ':' -> masih label judul,
    #     jadi 'Tanpa' tidak boleh dikecilkan. Dulu ':' dihitung, label jadi
    #     5 kata, dan alat salah "memperbaiki" judul yang sudah benar.
    uji_label = [
        "Musim Panas Tanpa Akhir : ~a~",
        "Sedikit Bantuan Dari Kawan : ~a~",
        "Pergi Ke Sekolah : ~a~",
    ]
    gagal_label = [t for t in uji_label if B.label_pendek(t) is False]
    kasus.append(("label + tanda baca", not gagal_label,
                  "%d label salah dihitung: %s" % (len(gagal_label), gagal_label)))

    # 8c. kalimat panjang tetap TIDAK dibebaskan
    uji_bukan_label = "Ia kabur Dari Guru lalu pergi Ke rumah."
    kasus.append(("kalimat bukan label", not B.label_pendek(uji_bukan_label),
                  "label_pendek=%r" % B.label_pendek(uji_bukan_label)))

    # 9. pelanggaran NYATA tetap harus diperbaiki
    uji_perbaiki = [
        ("Ia kabur Dari Guru lalu pergi Ke rumah.",
         "Ia kabur dari Guru lalu pergi ke rumah."),
        ("Uang Dibelanjakan Di Toko Umum.", "Uang Dibelanjakan di Toko Umum."),
    ]
    gagal_perbaiki = [(t, B.perbaiki_eyd(t)) for t, harap in uji_perbaiki
                      if B.perbaiki_eyd(t) != harap]
    kasus.append(("pelanggaran nyata diperbaiki", not gagal_perbaiki,
                  "%d gagal" % len(gagal_perbaiki)))

    print("%-24s %-8s %s" % ("KASUS", "LULUS", "KETERANGAN"))
    ok = True
    for nama, lulus, ket in kasus:
        print("%-24s %-8s %s" % (nama, "YA" if lulus else "TIDAK", ket))
        ok = ok and lulus
    print()
    print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
    shutil.rmtree(TMP, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
