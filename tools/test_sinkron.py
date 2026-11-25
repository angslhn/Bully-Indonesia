# -*- coding: utf-8 -*-
"""
Uji regresi: inject harus menolak work/ yang tidak sinkron dengan ISO.

Kasus nyata: expand.py dijalankan dua kali. Yang kedua membesarkan work/
menjadi 2401 blok, tapi ISO tetap 1377 blok. inject melaporkan "verifikasi
baca-ulang: OK" dan push baru menolak setelahnya.

Uji ini memastikan inject sekarang gagal LEBIH AWAL, dengan pesan yang
menyebutkan penyebab dan perbaikannya.
"""
import os
import shutil
import struct
import subprocess
import sys

sys.path.insert(0, "tools")
import bully_text as B

ISO = r"C:\Users\Aang Solihin\Documents\PCSX2\games\Bully.iso"
TMP = "text/_uji_sinkron"
os.makedirs(TMP, exist_ok=True)

hasil = []


def run(root):
    p = subprocess.run([sys.executable, "tools/bully_text.py", "--root", root,
                        "inject", "--dry-run"],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="surrogateescape")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def siapkan(nama, blok_tambahan):
    """
    Salin work/ ke folder sementara, lalu (kalau blok_tambahan > 0) besarkan
    IMG dan DIR persis seperti expand.py yang berhasil separuh.
    """
    root = os.path.join(TMP, nama)
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "work"))
    os.makedirs(os.path.join(root, "text"))
    os.makedirs(os.path.join(root, "backup"))
    for n in ("AMERICAN.DIR", "AMERICAN.IMG"):
        shutil.copy(os.path.join("work", n), os.path.join(root, "work", n))
    shutil.copy("text/indonesian.txt", os.path.join(root, "text", "indonesian.txt"))
    if blok_tambahan:
        p = os.path.join(root, "work", "AMERICAN.IMG")
        with open(p, "ab") as f:
            f.write(b"\0" * (blok_tambahan * B.SECTOR))
    return root


# 1. work/ sinkron -> inject boleh jalan
root = siapkan("sinkron", 0)
rc, out = run(root)
hasil.append(("work sinkron", rc == 0,
              "jalan" if rc == 0 else out.strip().split("\n")[0][:60]))

# 2. work/ lebih besar 1024 blok (kasus nyata expand.py dobel) -> harus DITOLAK
root = siapkan("bengkak", 1024)
rc, out = run(root)
kena = rc != 0 and "tidak sinkron" in out
hasil.append(("work bengkak ditolak", kena,
              "ditolak" if kena else "LOLOS (buruk)"))

# 3. pesannya harus menyebut perbaikannya, bukan sekadar "gagal"
saran = "pull" in out.lower()
hasil.append(("pesan menyebut solusi", saran,
              "menyebut 'pull'" if saran else "tidak menyebut"))

print("%-24s %-8s %s" % ("KASUS", "LULUS", "KETERANGAN"))
ok = True
for nama, lulus, ket in hasil:
    print("%-24s %-8s %s" % (nama, "YA" if lulus else "TIDAK", ket))
    ok = ok and lulus
print()
print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if ok else 1)
