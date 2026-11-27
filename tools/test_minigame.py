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


def blok_umum(nama, idx, idn):
    """Blok dari file apa pun, EN diambil dari english.txt asli."""
    a = ASLI[(nama, idx)]
    return (">>> %s #%d id=0x%s max=200 tags=-\nEN: %s\nID: %s\n\n"
            % (nama, idx, a["id"], a["en"], idn))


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

# 4. label kemampuan di CLASSART tetap boleh diterjemahkan.
#    Ini kasus nyata batch 9: 'Reversal -> Serangan Balik' dulu dilaporkan
#    sebagai minigame rusak, padahal CLASSART bukan kelas menyusun kata.
#    Pemeriksaan berbasis nama file CLASS* membuat SEMUA entri satu kata
#    dianggap kosakata minigame -- tuduhan palsu.
p = tulis("label_art.txt", [
    blok_umum("CLASSART.bin", 25, "Serangan Balik"),
    blok_umum("CLASSART.bin", 12, "Pembeku"),
])
rc, out = run(p)
tidak = not any(l.strip().startswith("minigame") for l in out.split("\n"))
hasil.append(("label CLASSART bebas", rc == 0 and tidak,
              "tidak ditandai" if tidak else "salah ditandai"))

# 5. penjaga: daftar kata minigame diambil dari CLASSENGLISH, dan label
#    kemampuan CLASSART TIDAK boleh ada di dalamnya. Kalau suatu saat
#    daftarnya diganti lagi jadi berbasis nama file, uji ini ikut gagal.
KATA = B.kata_minigame()
ada = "ELM" in KATA and "SLIMES" in KATA
tiada = not any(k in KATA for k in
                ("EXPLODER", "FREEZE", "FLOATER", "SPEED", "ENEMIES",
                 "CRAWLER", "BRUSH", "REVERSAL", "CLEAR", "BEGIN"))
hasil.append(("daftar kata minigame", ada and tiada,
              "kosakata saja" if ada and tiada
              else "salah: ada=%s tiada=%s" % (ada, tiada)))

# 6. label hasil di layar tetap boleh diterjemahkan. Passed, Excellent, dan
#    Perfect adalah satu-satunya entri campuran huruf di CLASSENGLISH.bin
#    (152 dari 155 berhuruf besar semua), dan tetangganya `~s~ Delete`,
#    `~x~ Select`. Dulu ketiganya mustahil dirapikan karena ikut dianggap
#    kosakata minigame.
p = tulis("label_hasil.txt", [
    blok(165, "Lulus"),
    blok(166, "Luar Biasa"),
    blok(167, "Sempurna"),
])
rc, out = run(p)
tidak = not any(l.strip().startswith("minigame") for l in out.split("\n"))
hasil.append(("label hasil bebas", rc == 0 and tidak,
              "tidak ditandai" if tidak else "salah ditandai"))

# 7. penjaga daftar: yang masuk kosakata hanya entri HURUF BESAR semua.
tidak = not any(k in KATA for k in ("PASSED", "EXCELLENT", "PERFECT"))
hasil.append(("label campuran bukan kosakata", tidak,
              "bersih" if tidak else "salah: label UI masuk daftar"))

print("%-26s %-8s %s" % ("KASUS", "LULUS", "KETERANGAN"))
ok = True
for nama, lulus, ket in hasil:
    print("%-26s %-8s %s" % (nama, "YA" if lulus else "TIDAK", ket[0] if ket else ""))
    ok = ok and lulus
print()
print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if ok else 1)
