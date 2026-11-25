# -*- coding: utf-8 -*-
"""
Uji regresi: deteksi kata minigame yang diterjemahkan.

Di CLASSENGLISH.bin pemain menyusun kata bahasa Inggris, jadi kata seperti
ELM atau SMILES wajib tetap Inggris. Kalau diterjemahkan, minigame rusak.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, "tools")
import batch as B

TMP = "text/_uji_mg"
os.makedirs(TMP, exist_ok=True)


def tulis(nama, blok):
    p = os.path.join(TMP, nama)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write("; uji - %d baris - file: CLASSENGLISH.bin\n" % len(blok))
        f.write("; komentar\n\n")
        for b in blok:
            f.write(b)
    return p


# EN dan id WAJIB diambil dari english.txt asli, kalau tidak check akan
# melaporkan EN-BERGESER dan uji jadi mengukur hal yang salah.
ASLI = {(b["name"], b["idx"]): b for b in B.parse_blocks("text/english.txt")}


def blok(idx, idn):
    a = ASLI[("CLASSENGLISH.bin", idx)]
    return (">>> CLASSENGLISH.bin #%d id=0x%s max=200 tags=-\nEN: %s\nID: %s\n\n"
            % (idx, a["id"], a["en"], idn))


def run(path):
    p = subprocess.run([sys.executable, "tools/batch.py", "check", path],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="surrogateescape")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


hasil = []

# 1. kata minigame DITERJEMAHKAN -> harus dilaporkan
p = tulis("salah.txt", [
    blok(7, "POHON"),
    blok(30, "LENDIR"),
])
rc, out = run(p)
hasil.append(("kata minigame diterjemah", rc == 0 and "minigame" in out,
              [l.strip() for l in out.split("\n") if l.strip().startswith("minigame")][:1]))

# 2. kata minigame DIBIARKAN -> tidak boleh dilaporkan
p = tulis("benar.txt", [
    blok(7, ""),
    blok(30, "SLIMES"),
])
rc, out = run(p)
tidak = not any(l.strip().startswith("minigame") for l in out.split("\n"))
hasil.append(("kata minigame dibiarkan", rc == 0 and tidak,
              "tidak ditandai" if tidak else "salah ditandai"))

# 3. dialog guru di file CLASS tetap boleh diterjemahkan
p = tulis("dialog.txt", [
    blok(0, "Kenapa tidak kau selesaikan di kelas? Dengan begitu kau punya waktu lebih."),
])
rc, out = run(p)
tidak = not any(l.strip().startswith("minigame") for l in out.split("\n"))
hasil.append(("dialog kelas bebas", rc == 0 and tidak,
              "tidak ditandai" if tidak else "salah ditandai"))

print("%-26s %-8s %s" % ("KASUS", "LULUS", "KETERANGAN"))
ok = True
for nama, lulus, ket in hasil:
    print("%-26s %-8s %s" % (nama, "YA" if lulus else "TIDAK", ket[0] if ket else ""))
    ok = ok and lulus
print()
print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if ok else 1)
