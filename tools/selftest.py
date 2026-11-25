# -*- coding: utf-8 -*-
"""
selftest: uji penuh di SALINAN ISO (ISO asli tidak disentuh).

Alur yang diuji sama dengan alur kerja nyata:
    expand -> pull -> isi terjemahan -> inject -> push -> verify -> baca balik

Jalankan: python tools/selftest.py
Hapus salinan otomatis di akhir, termasuk kalau gagal.
"""
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import bully_text as B

SRC = r"C:\Users\Aang Solihin\Documents\PCSX2\games\Bully.iso"
TEST = os.path.join(ROOT, "backup", "selftest.iso")
TOOLS = os.path.join(ROOT, "tools")
PY = sys.executable

# pasangan EN -> ID untuk membuktikan teks benar-benar berubah di dalam ISO
PAIRS = [
    ("Hey - you're the new kid!", "Hei - kau anak baru ya!"),
    ("Yeah, what's it to you?", "Iya, memangnya kenapa?"),
    ("Friendly, aren't you?", "Ramah sekali kau?"),
    ("Gimme a break, loser.", "Sudahlah, dasar pecundang."),
    ("Save File 1", "Berkas Simpanan 1"),
    ("Back", "Kembali"),
    ("Yes", "Ya"),
    ("No", "Tidak"),
]


def run(*args):
    """Jalankan satu perintah python dan gagalkan uji kalau keluar dengan error."""
    r = subprocess.run([PY] + list(args), cwd=ROOT, capture_output=True, text=True)
    label = " ".join(os.path.basename(a) if a.endswith(".py") else a for a in args)
    print("$", label)
    if r.stdout.strip():
        print("  " + r.stdout.strip().replace("\n", "\n  "))
    if r.returncode:
        print("STDERR:", r.stderr.strip()[-1500:])
        raise SystemExit("GAGAL: " + label)
    return r.stdout


def main():
    print("== 0. salin ISO (ISO asli tidak disentuh) ==")
    shutil.copyfile(SRC, TEST)
    print("  salinan: %s (%d byte)" % (TEST, os.path.getsize(TEST)))

    print("\n== 1. expand: IMG dipindah ke ruang kosong ISO ==")
    run(os.path.join(TOOLS, "expand.py"), "--iso", TEST, "--mb", "2")

    print("\n== 2. pull + dump dari salinan ==")
    run(os.path.join(TOOLS, "bully_text.py"), "--iso", TEST, "pull")
    run(os.path.join(TOOLS, "bully_text.py"), "--iso", TEST, "dump", "--force")

    print("\n== 3. isi terjemahan ==")
    txt = os.path.join(ROOT, "text", "indonesian.txt")
    s = open(txt, encoding="utf-8", errors="surrogateescape").read()
    n = 0
    for en, idn in PAIRS:
        # cocokkan lewat baris EN di english.txt, lalu isi ID pada penanda yang sama
        pat = re.compile(r"(>>> \S+ #\d+ id=0x[0-9A-F]+ max=\d+ tags=\S+\n)ID: \n")
        en_txt = open(os.path.join(ROOT, "text", "english.txt"),
                      encoding="utf-8", errors="surrogateescape").read()
        m = re.search(r"(>>> \S+ #\d+ id=0x[0-9A-F]+)\nEN: " + re.escape(en) + r"\n", en_txt)
        if not m:
            continue
        head = m.group(1)
        s2 = re.sub(r"(" + re.escape(head) + r" max=\d+ tags=\S+\n)ID: \n",
                    lambda mm: mm.group(1) + "ID: " + idn + "\n", s, count=1)
        if s2 != s:
            s = s2
            n += 1
    open(txt, "w", encoding="utf-8", newline="\n").write(s)
    print("  terisi: %d" % n)

    print("\n== 4. inject + push + verify ==")
    run(os.path.join(TOOLS, "bully_text.py"), "--iso", TEST, "inject")
    run(os.path.join(TOOLS, "bully_text.py"), "--iso", TEST, "push")
    run(os.path.join(TOOLS, "bully_text.py"), "--iso", TEST, "verify")

    print("\n== 5. baca balik dari ISO ==")
    img = B.read_iso_file(TEST, B.IMG_PATH)
    d = B.read_iso_file(TEST, B.DIR_PATH)
    files = B.parse_img(d, img)
    found = {t for f in files for _h, t in f["ents"]}
    hit = sum(1 for _en, idn in PAIRS if idn.encode() in found)
    print("  terjemahan ditemukan di ISO: %d / %d" % (hit, len(PAIRS)))
    print("  IMG %d byte, total blok %d" % (len(img), sum(f["blocks"] for f in files)))
    if hit != len(PAIRS):
        raise SystemExit("GAGAL: terjemahan tidak terbaca dari ISO")

    print("\n== 6. file lain harus utuh ==")
    bad = 0
    for p in ["SYSTEM.CNF", "SLUS_212.69", "CONFIG/TIMECYCE.DAT", "MOVIES/BULN.PSS"]:
        same = B.read_iso_file(SRC, p) == B.read_iso_file(TEST, p)
        print("  %-24s %s" % (p, "OK" if same else "BERUBAH!"))
        bad += 0 if same else 1
    if bad:
        raise SystemExit("GAGAL: ada file lain yang berubah")

    print("\n== 7. restore harus mengembalikan ISO persis asli ==")
    run(os.path.join(TOOLS, "bully_text.py"), "--iso", TEST, "restore")
    for p in [B.DIR_PATH, B.IMG_PATH]:
        same = B.read_iso_file(SRC, p) == B.read_iso_file(TEST, p)
        print("  %-28s %s" % (p, "OK" if same else "BERBEDA!"))
        if not same:
            raise SystemExit("GAGAL: restore tidak mengembalikan %s" % p)

    print("\nSEMUA UJI LOLOS. ISO asli tidak pernah disentuh.")


if __name__ == "__main__":
    try:
        main()
    finally:
        if os.path.exists(TEST):
            os.remove(TEST)
            print("salinan uji dihapus.")
