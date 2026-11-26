# -*- coding: utf-8 -*-
"""
Uji regresi aturan kata ganti (kau/kamu).

Aturan lama berbasis NAMA FILE: "FRONTEND = menu (kamu), sisanya dialog (kau)".
Itu menghasilkan 155 peringatan PALSU di batch 2 dan 3 (69 + 86) karena
GENERAL.bin berisi CAMPURAN pesan sistem dan ucapan NPC.

Lalu ketahuan celah kedua saat audit batch 6: file misi (*_SUB.bin) juga
berisi CAMPURAN. Pesan sistem di dalamnya ('You attacked Eunice.') memakai
'kamu', bukan 'kau'. Aturan berbasis nama file melaporkan 9 baris yang BENAR
sebagai salah, dan melewatkan 38 baris yang benar-benar salah.

Uji ini mengunci tiga hal sekaligus:
  1. file campuran TIDAK diperiksa otomatis (tidak ada tuduhan palsu);
  2. file yang jenisnya pasti MASIH diperiksa (deteksinya tidak dimatikan);
  3. pesan sistem dibedakan dari ucapan tokoh DI DALAM file yang sama.

Poin 2 dan 3 sama pentingnya dengan poin 1: mematikan pemeriksaan seluruhnya
juga akan membuat uji ini lolos, padahal itu regresi yang berbeda.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, "tools")
import batch as B

TMP = "text/_uji_kata"
os.makedirs(TMP, exist_ok=True)

ASLI = {(b["name"], b["idx"]): b for b in B.parse_blocks("text/english.txt")}


def blok(nama, idx, idn):
    """Bangun blok dengan EN dan id ASLI, supaya check tidak melaporkan EN-BERGESER."""
    a = ASLI[(nama, idx)]
    return (">>> %s #%d id=0x%s max=400 tags=-\nEN: %s\nID: %s\n\n"
            % (nama, idx, a["id"], a["en"], idn))


def tulis(nama, isi):
    p = os.path.join(TMP, nama)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write("; uji - %d baris - file: %s\n; komentar\n\n"
                % (len(isi), isi[0].split()[1] if isi else "-"))
        for s in isi:
            f.write(s)
    return p


def run(path):
    p = subprocess.run([sys.executable, "tools/batch.py", "check", path],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="surrogateescape")
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def ada_kategori(out, nama):
    return any(l.strip().startswith(nama + " ") for l in out.split("\n"))


hasil = []

# 1. GENERAL.bin (campuran): 'kau' pada ucapan NPC TIDAK boleh ditandai.
#    Ini kasus nyata #1362 "Kau bajingan!" -- teriakan NPC, bukan menu.
p = tulis("campur_kau.txt", [blok("GENERAL.bin", 1362, "Kau bajingan!")])
rc, out = run(p)
kena = ada_kategori(out, "kau_menu")
hasil.append(("GENERAL 'kau' bebas", rc == 0 and not kena,
              "tidak ditandai" if not kena else "SALAH ditandai"))

# 2. GENERAL.bin: 'kamu' pada pesan sistem juga tidak boleh ditandai.
#    Ini kasus nyata #1226 "Kamu tertangkap." -- pesan sistem, bukan dialog.
p = tulis("campur_kamu.txt", [blok("GENERAL.bin", 1226, "Kamu tertangkap.")])
rc, out = run(p)
kena = ada_kategori(out, "kamu_dialog")
hasil.append(("GENERAL 'kamu' bebas", rc == 0 and not kena,
              "tidak ditandai" if not kena else "SALAH ditandai"))

# 3. file dialog murni: 'kamu' HARUS tetap ditangkap.
#    Kalau ini lolos juga, berarti pemeriksaannya dimatikan, bukan diperbaiki.
p = tulis("dialog_salah.txt", [blok("1_01.bin", 0, "Kamu lihat anak itu?")])
rc, out = run(p)
kena = ada_kategori(out, "kamu_dialog")
hasil.append(("dialog 'kamu' ditandai", rc == 0 and kena,
              "ditandai" if kena else "TIDAK ditandai"))

# 4. FRONTEND (menu murni): 'kau' HARUS tetap ditangkap.
p = tulis("menu_salah.txt", [blok("FRONTEND.bin", 0, "Kau yakin ingin keluar?")])
rc, out = run(p)
kena = ada_kategori(out, "kau_menu")
hasil.append(("menu 'kau' ditandai", rc == 0 and kena,
              "ditandai" if kena else "TIDAK ditandai"))

# 5. klasifikasi file itu sendiri
harap = {"1_01.bin": "dialog", "1-02B_SUB.bin": "dialog",
         "FRONTEND.bin": "ui", "GENERAL.bin": "campur",
         "CREDITS.bin": "campur", "CLASSENGLISH.bin": "campur"}
salah = [n for n, j in harap.items() if B.jenis_file(n) != j]
hasil.append(("klasifikasi file", not salah,
              "benar semua" if not salah else "salah: " + ", ".join(salah)))

# 6. PESAN SISTEM di file dialog: 'kau' HARUS ditandai.
#    Kasus nyata batch 5/6: "You attacked Eunice." -> "Kau menyerang Eunice."
#    Ini yang dulu lolos, karena jenis_file() cuma melihat nama file.
p = tulis("sistem_kau.txt", [blok("1_02B.bin", 13, "Kau menyerang Eunice.")])
rc, out = run(p)
kena = ada_kategori(out, "kau_sistem")
hasil.append(("sistem 'kau' ditandai", rc == 0 and kena,
              "ditandai" if kena else "TIDAK ditandai"))

# 7. pesan sistem yang sudah benar ('kamu') TIDAK boleh ditandai.
#    Ini kasus nyata 1_11XP.bin #11 yang dulu dilaporkan sebagai kamu_dialog.
p = tulis("sistem_kamu.txt",
          [blok("1_11XP.bin", 11, "Kamu sudah mengenai orang itu.")])
rc, out = run(p)
kena = ada_kategori(out, "kamu_dialog") or ada_kategori(out, "kau_sistem")
hasil.append(("sistem 'kamu' bebas", rc == 0 and not kena,
              "tidak ditandai" if not kena else "SALAH ditandai"))

# 8. ucapan tokoh di file yang SAMA tidak boleh ikut dianggap pesan sistem.
#    Kalau pola terlalu longgar, seluruh pemeriksaan jadi mati.
p = tulis("dialog_biasa.txt", [blok("1_S01.bin", 14, "Kamu cukup berguna, ya?")])
rc, out = run(p)
kena = ada_kategori(out, "kamu_dialog")
hasil.append(("ucapan 'kamu' ditandai", rc == 0 and kena,
              "ditandai" if kena else "TIDAK ditandai"))

# 9. salah eja yang mirip kata baku: 'karnival' -> 'karnaval'.
p = tulis("ejaan.txt", [blok("2_G2.bin", 34, "Karnival sudah tutup.")])
rc, out = run(p)
kena = ada_kategori(out, "ejaan")
hasil.append(("ejaan 'karnival'", rc == 0 and kena,
              "ditandai" if kena else "TIDAK ditandai"))

# 10. pesan sistem bentuk BARU yang dulu lolos (audit batch 7).
#     'You were spotted.' / 'You harassed Gary.' / 'You knocked out ...'
#     Semua ini pernyataan tentang tindakan pemain, bukan ucapan tokoh.
for i, (nm, ix, en, idn) in enumerate([
        ("1_04.bin", 48, "You were spotted.", "Kau terlihat."),
        ("1_02A.bin", 7, "You harassed Gary.", "Kau mengganggu Gary."),
        ("1_04.bin", 25, "You knocked out Mr. Burton.",
         "Kau membuat Pak Burton pingsan."),
        ("2_S05.bin", 26, "Got the Candy.", "Kau dapat Permen."),
        ("3_05.bin", 3, "You got Lola's Lipstick.", "Kau dapat Lipstik Lola."),
]):
    p = tulis("sistem_baru_%d.txt" % i, [blok(nm, ix, idn)])
    rc, out = run(p)
    kena = ada_kategori(out, "kau_sistem")
    hasil.append(("sistem baru %d" % (i + 1), rc == 0 and kena,
                  "ditandai" if kena else "TIDAK ditandai"))

# 11. KALIMAT BERTANYA tidak boleh dianggap pesan sistem.
#     'Got the eggs, Hopkins?' awalannya sama dengan 'Got the Candy.',
#     tetapi itu ucapan tokoh. Pesan sistem selalu deklaratif.
p = tulis("tanya.txt", [blok("2-03B_SUB.bin", 0, "Kau dapat telurnya, Hopkins?")])
rc, out = run(p)
kena = ada_kategori(out, "kau_sistem")
hasil.append(("pertanyaan bukan sistem", rc == 0 and not kena,
              "tidak ditandai" if not kena else "SALAH ditandai"))

# 12. 'You blew it Jimmy.' dan 'You have earned it... wenches' adalah DIALOG.
#     Pola tidak boleh menangkapnya, walaupun ada kata 'blew'/'earned'.
for i, (nm, ix, en, idn) in enumerate([
        ("1_11.bin", 12, "You blew it Jimmy.", "Kau gagal, Jimmy."),
        ("2_S04.bin", 8, "You have earned it... and don't forget about the wenches.",
         "Kau sudah mendapatkannya... dan jangan lupa soal pelayannya."),
]):
    p = tulis("dialog_you_%d.txt" % i, [blok(nm, ix, idn)])
    rc, out = run(p)
    kena = ada_kategori(out, "kau_sistem")
    hasil.append(("dialog 'You %d' bebas" % (i + 1), rc == 0 and not kena,
                  "tidak ditandai" if not kena else "SALAH ditandai"))

# 13. pesan misi bentuk baru (audit batch 8). Semuanya deklaratif dan
#     memberi tahu status pemain, jadi harus ditandai kalau masih 'kau'.
#     'You have the <kata>.' dibatasi sampai titik akhir supaya tidak
#     menangkap kalimat panjang seperti 'You have the nerve to say that.'
for i, (nm, ix) in enumerate([
        ("4_03.bin", 21),    # You are too far away to help the nerds.
        ("4_03.bin", 36),    # You didn't reach the Observatory in time.
        ("4_04.bin", 45),    # You let too many jocks escape.
        ("4_S12.bin", 3),    # You have the dress.
        ("5_02.bin", 37),    # You've been spotted.
        ("5_03.bin", 34),    # You do NOT have permission to be here.
]):
    p = tulis("sistem_misi_%d.txt" % i, [blok(nm, ix, "Kau melakukannya.")])
    rc, out = run(p)
    kena = ada_kategori(out, "kau_sistem")
    hasil.append(("sistem misi %d" % (i + 1), rc == 0 and kena,
                  "ditandai" if kena else "TIDAK ditandai"))

# 14. penjaga: 'You can't ...' yang MENYAPA lawan bicara tetap dialog.
#     Kalau pola diperluas asal-asalan, dua baris ini ikut tertangkap.
for i, (nm, ix) in enumerate([
        ("4_02.bin", 38),    # You can't beat all of us!
        ("5_03.bin", 19),    # You can't keep me locked up! ...
]):
    p = tulis("dialog_cant_%d.txt" % i, [blok(nm, ix, "Kau tidak bisa!")])
    rc, out = run(p)
    kena = ada_kategori(out, "kau_sistem")
    hasil.append(("dialog 'You can't %d'" % (i + 1), rc == 0 and not kena,
                  "tidak ditandai" if not kena else "SALAH ditandai"))

# 15. pesan status misi bentuk baru (audit batch 9): layar skor, area misi,
#     dan status tertinggal. Semuanya deklaratif tentang pemain.
for i, (nm, ix) in enumerate([
        ("6_01.bin", 1),     # You have been expelled.
        ("6_03.bin", 47),    # You've left the school grounds.
        ("5_06.bin", 10),    # You are falling behind.
        ("5_09.bin", 2),     # You tagged City Hall.
        ("5_G5.bin", 17),    # You beat Zoe's score.
        ("5_G5.bin", 25),    # You didn't beat Zoe's score.
        ("5_G5.bin", 14),    # Your Score~n~$~i~
]):
    # ID harus memuat tag yang sama dengan EN, kalau tidak check melaporkan
    # TAG dan uji mengukur hal lain (exit != 0), bukan klasifikasi sistem.
    idn = "Skor Kau~n~$~i~" if ix == 14 else "Kau berhasil."
    p = tulis("sistem_status_%d.txt" % i, [blok(nm, ix, idn)])
    rc, out = run(p)
    kena = ada_kategori(out, "kau_sistem")
    hasil.append(("sistem status %d" % (i + 1), rc == 0 and kena,
                  "ditandai" if kena else "TIDAK ditandai"))

# 16. penjaga untuk pola baru di atas: 'You beat them all in front of
#     everybody.' adalah UCAPAN tokoh. Kalau 'You beat ' ditambahkan
#     sendirian ke PESAN_SISTEM, baris ini ikut tertangkap.
p = tulis("dialog_beat.txt", [blok("4-B2B_SUB.bin", 4,
                                   "Kau mengalahkan mereka semua di depan semua orang.")])
rc, out = run(p)
kena = ada_kategori(out, "kau_sistem")
hasil.append(("dialog 'You beat' bebas", rc == 0 and not kena,
              "tidak ditandai" if not kena else "SALAH ditandai"))

print("%-22s %-8s %s" % ("KASUS", "LULUS", "KETERANGAN"))
ok = True
for nama, lulus, ket in hasil:
    print("%-22s %-8s %s" % (nama, "YA" if lulus else "TIDAK", ket))
    ok = ok and lulus
print()
print("SEMUA UJI LOLOS" if ok else "ADA UJI GAGAL")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if ok else 1)
