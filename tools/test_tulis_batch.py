# -*- coding: utf-8 -*-
"""
Uji regresi penulisan ulang batch: pembuka TIDAK boleh hilang.

Bug nyata: saat memperbaiki 87 baris (register/ejaan/gelar), skrip sekali
pakai menulis ulang batch hanya dari daftar blok dan membuang baris komentar
di atasnya. Akibatnya:

  1. deteksi entri HILANG kehilangan acuan -> test_check gagal;
  2. perbaikan berikutnya yang membaca pembuka ikut salah, dan entri
     pertama batch terhapus.

Uji ini mengunci janji tulis_blocks(): pembuka, header '>>>', dan 'EN:'
kembali persis; hanya 'ID:' yang boleh berubah.
"""
import os
import shutil
import sys

sys.path.insert(0, "tools")
import batch as B

TMP = "text/_uji_tulis"
os.makedirs(TMP, exist_ok=True)

sumber = "text/batch/indonesian_batch_6.txt"
p = os.path.join(TMP, "salin.txt")
shutil.copyfile(sumber, p)

asli = open(sumber, encoding="utf-8", errors="surrogateescape").read()
pembuka_asli = B.baca_pembuka(sumber)

hasil = []

# 1. pembuka terbaca dan tidak kosong
hasil.append(("pembuka terbaca", bool(pembuka_asli.strip()),
              "%d baris" % pembuka_asli.count("\n")))

# 2. jumlah baris resmi ada di pembuka (dipakai check untuk deteksi HILANG)
import re
m = re.search(r";\s+\S+\s+-\s+(\d+)\s+baris", pembuka_asli)
hasil.append(("jumlah baris ada", bool(m),
              "acuan %s" % (m.group(1) if m else "-")))

# 3. tulis ulang tanpa mengubah apa pun -> berkas identik
blok = B.parse_blocks(p)
B.tulis_blocks(p, blok)
hasil.append(("tulis ulang identik", open(p, encoding="utf-8",
                                          errors="surrogateescape").read() == asli,
              "byte sama"))

# 4. ubah satu ID -> hanya baris ID itu yang berubah
blok = B.parse_blocks(p)
blok[0]["idn"] = "UJI PEMBUKA"
B.tulis_blocks(p, blok)
baru = open(p, encoding="utf-8", errors="surrogateescape").read()
hasil.append(("pembuka tetap utuh", B.baca_pembuka(p) == pembuka_asli,
              "pembuka sama"))
hasil.append(("jumlah blok tetap", len(B.parse_blocks(p)) == len(blok),
              "%d blok" % len(B.parse_blocks(p))))

# 5. entri pertama tidak hilang: bandingkan header pertama yang DIAWALI '>>>'
def header_pertama(teks):
    for baris in teks.split("\n"):
        if baris.startswith(">>>"):
            return baris
    return ""

h_asli = header_pertama(asli)
h_baru = header_pertama(baru)
hasil.append(("entri pertama utuh", h_asli == h_baru and bool(h_asli),
              h_baru[:44]))

# 6. hanya satu baris ID berubah
beda = [(a, b) for a, b in zip(asli.split("\n"), baru.split("\n")) if a != b]
hasil.append(("hanya 1 baris berubah", len(beda) == 1,
              "%d baris" % len(beda)))

# 7. check masih bisa mendeteksi entri hilang: buang satu blok dari BERKAS,
#    lalu pastikan acuan jumlah baris di pembuka tetap ada dan berbeda.
blok = B.parse_blocks(p)
teks = open(p, encoding="utf-8", errors="surrogateescape").read()
bagian = teks.split("\n>>> ")
dibuang = bagian[:1] + bagian[2:]
with open(p, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n>>> ".join(dibuang))
m2 = re.search(r";\s+\S+\s+-\s+(\d+)\s+baris", B.baca_pembuka(p))
terbaca = len(B.parse_blocks(p))
hasil.append(("acuan hilang masih benar",
              bool(m2) and int(m2.group(1)) != terbaca,
              "header %s, terbaca %d" % (m2.group(1) if m2 else "-", terbaca)))

print("%-24s %-8s %s" % ("KASUS", "LULUS", "KETERANGAN"))
ok = True
for nama, lulus, ket in hasil:
    print("%-24s %-8s %s" % (nama, "YA" if lulus else "TIDAK", ket))
    ok = ok and lulus
print()
print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if ok else 1)
