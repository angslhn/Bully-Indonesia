# -*- coding: utf-8 -*-
"""
Uji regresi batch.py check: memastikan kerusakan yang dulu lolos sekarang
tertangkap, dan batch utuh tetap lolos.

Semua uji memakai salinan sementara; file batch asli tidak disentuh.
"""
import os
import re
import shutil
import subprocess
import sys

BATCH = "text/batch/indonesian_batch_1.txt"
TMP = "text/_uji"
os.makedirs(TMP, exist_ok=True)

src = open(BATCH, encoding="utf-8", errors="surrogateescape").read()
parts = src.split("\n>>> ")
pembuka = parts[0]
body = [">>> " + b for b in parts[1:]]


def tulis(nama, teks):
    p = os.path.join(TMP, nama)
    open(p, "w", encoding="utf-8", newline="\n").write(teks)
    return p


def run(path):
    p = subprocess.run([sys.executable, "tools/batch.py", "check", path],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="surrogateescape")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def set_en(blok, teks):
    lines = blok.split("\n")
    for i, l in enumerate(lines):
        if l.startswith("EN:"):
            lines[i] = "EN: " + teks
            break
    return "\n".join(lines)


hasil = []

# kontrol: utuh
rc, out = run(tulis("utuh.txt", src))
hasil.append(("utuh (kontrol)", rc == 0, "masalah keras: 0" in out, ""))

# 1. entri hilang (yang dulu LOLOS)
p = tulis("hilang.txt", pembuka + "\n" + "\n".join(body[:100] + body[150:]))
rc, out = run(p)
hasil.append(("entri hilang", rc == 1, "HILANG" in out,
              [l.strip() for l in out.split("\n") if "HILANG" in l][:1]))

# 2. EN bergeser
b = list(body)
b[5] = set_en(b[5], "Teks Inggris yang salah sama sekali")
rc, out = run(tulis("bergeser.txt", pembuka + "\n" + "\n".join(b)))
hasil.append(("EN bergeser", rc == 1, "EN-BERGESER" in out,
              [l.strip() for l in out.split("\n") if "EN-BERGESER" in l][:1]))

# 3. duplikat
rc, out = run(tulis("dup.txt", pembuka + "\n" + "\n".join(body + [body[3]])))
hasil.append(("duplikat", rc == 1, "DUP" in out,
              [l.strip() for l in out.split("\n") if "[DUP]" in l][:1]))

# 4. header asing
b = list(body)
b[7] = re.sub(r"#\d+", "#9999", b[7], count=1)
rc, out = run(tulis("asing.txt", pembuka + "\n" + "\n".join(b)))
hasil.append(("header asing", rc == 1, "HEADER" in out,
              [l.strip() for l in out.split("\n") if "[HEADER]" in l][:1]))

# 5. tag hilang: cari blok yang ID-nya punya tag, lalu hapus satu tag
b = list(body)
idx = None
for i, blok in enumerate(b):
    for l in blok.split("\n"):
        if l.startswith("ID:") and "~" in l:
            idx = i
            break
    if idx is not None:
        break
assert idx is not None, "tidak ada blok ber-tag untuk diuji"
lines = b[idx].split("\n")
for i, l in enumerate(lines):
    if l.startswith("ID:") and "~" in l:
        lines[i] = re.sub(r"~[A-Za-z0-9_]+~", "", l, count=1)
        break
b[idx] = "\n".join(lines)
rc, out = run(tulis("tag.txt", pembuka + "\n" + "\n".join(b)))
hasil.append(("tag dihapus", rc == 1, "TAG" in out,
              [l.strip() for l in out.split("\n") if "[TAG]" in l][:1]))

# 6. kapitalisasi EYD: peringatan LUNAK, tidak boleh menggagalkan check
#    Pelanggaran dipaksakan langsung, bukan dicari di file (kalau batch sudah
#    benar, tidak ada teks salah yang bisa dijadikan bahan uji).
#    Harus berupa KALIMAT (>= 5 kata / bertanda baca), bukan label pendek,
#    karena label pendek memang dibebaskan dari aturan EYD.
b = list(body)
lines = b[0].split("\n")
for i, l in enumerate(lines):
    if l.startswith("ID:"):
        lines[i] = "ID: Ia kabur Dari Guru lalu pergi Ke rumah."
        break
b[0] = "\n".join(lines)
rc, out = run(tulis("eyd.txt", pembuka + "\n" + "\n".join(b)))
# check hanya mencetak SATU contoh per kategori, jadi yang diperiksa adalah
# baris ringkasannya: kategori 'eyd' muncul, exit tetap 0 (lunak), dan kata
# yang dilaporkan adalah kata fungsi berkapital.
baris_eyd = [l.strip() for l in out.split("\n") if l.strip().startswith("eyd ")]
hasil.append(("EYD (lunak)", rc == 0 and bool(baris_eyd) and "Dari" in baris_eyd[0],
              bool(baris_eyd), baris_eyd[0] if baris_eyd else ""))

# 7. label pendek TIDAK boleh ditandai (judul menu memang Title Case)
b = list(body)
lines = b[0].split("\n")
for i, l in enumerate(lines):
    if l.startswith("ID:"):
        lines[i] = "ID: Masuk Tanpa Izin"
        break
b[0] = "\n".join(lines)
rc, out = run(tulis("label.txt", pembuka + "\n" + "\n".join(b)))
tidak_kena = not any(l.strip().startswith("eyd ") for l in out.split("\n"))
hasil.append(("label pendek bebas", rc == 0 and tidak_kena, rc == 0 and tidak_kena,
              "tidak ditandai" if tidak_kena else "salah ditandai"))

print("%-18s %-10s %-12s %s" % ("KASUS", "exit benar", "terdeteksi", "pesan"))
ok = True
for nama, exit_ok, ketemu, pesan in hasil:
    print("%-18s %-10s %-12s %s"
          % (nama, "YA" if exit_ok else "TIDAK", "YA" if ketemu else "TIDAK",
             pesan[0] if pesan else ""))
    ok = ok and exit_ok and ketemu
print()
print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
shutil.rmtree(TMP, ignore_errors=True)
