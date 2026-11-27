#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bully (PS2, SLUS-212.69) — teks hardcoded di dalam SCRIPTS.IMG.

Fase 1 (tools/bully_text.py) menangani bank teks AMERICAN.IMG: 10.847 baris.
Fase 2 (file ini) menangani kalimat yang ditulis langsung di bytecode Lua,
jadi tidak ada di bank teks dan tidak bisa diterjemah lewat sana.

Alur:
    dump    ISO -> text/scripts_english.txt    daftar teks + kerangka ID:
    check   text/scripts_english.txt           validasi mekanis
    inject  text/scripts_english.txt -> ISO    tulis di tempat

Kenapa aman:
    Setiap string Lua disimpan sebagai  04 <u32 panjang> <teks> 00  di dalam
    tabel konstanta. Bytecode menunjuk konstanta lewat INDEKS, bukan offset,
    tetapi header prototipe fungsi memakai offset absolut. Kalau panjang string
    berubah, semua offset sesudahnya bergeser dan bytecode rusak.

    Karena itu tool ini TIDAK PERNAH mengubah panjang. Terjemahan yang lebih
    pendek diisi spasi sampai panjang aslinya. Terjemahan yang lebih panjang
    ditolak, bukan dipotong. Hasilnya: ukuran file identik, offset identik,
    dan ISO cukup ditimpa di tempat (tanpa tools/expand.py).

    Spasi tambahan tidak terlihat di layar. Kalau game memusatkan teks, sisa
    spasi bisa menggeser sedikit; itu satu-satunya efek sampingnya.

Daftar putih (WHITELIST) di bawah hanya memuat string yang punya bukti
dipanggil fungsi tampil (TextPrintString / TextPrint / QueueTextString muncul
di tabel konstanta fungsi yang sama), ditambah dialog berawalan pembicara.
String lain di SCRIPTS.IMG sengaja TIDAK diterjemah karena berfungsi sebagai
kunci pencarian ke bank teks atau nama objek internal; menerjemahkannya akan
merusak logika game tanpa terlihat di layar.
"""
import argparse
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bully_text as B

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DIR_PATH = "SCRIPTS/SCRIPTS.DIR"
IMG_PATH = "SCRIPTS/SCRIPTS.IMG"
OUT_PATH = os.path.join(ROOT, "text", "scripts_english.txt")

# ---------------------------------------------------------------------------
# Daftar putih: (nama file .lur, offset byte string di dalam file)
#
# Semua entri sudah diperiksa manual: fungsi tampil ada di tabel konstanta yang
# sama (bukti "YA" pada text/_evidence.txt), atau baris dialog berawalan
# pembicara. Yang tidak masuk daftar = kunci internal, jangan disentuh.
# ---------------------------------------------------------------------------
WHITELIST = [
    # --- misi pembuka: guru menyuruh bubar dan ganti seragam
    ("1_02.lur", 0x4D9F),
    ("1_02.lur", 0x4DD6),
    # --- misi Edna
    ("2_01.lur", 0x0DD3),
    # --- dialog Lola / Johnny / Jimmy
    ("3_G3.lur", 0x18CE),
    ("3_G3.lur", 0x1916),
    ("3_G3.lur", 0x1B64),
    ("3_G3.lur", 0x1C01),
    # --- tujuan misi
    ("3_G3.lur", 0x31AC),
    # --- adegan sepeda polisi
    ("5_06.lur", 0x337D),
    ("5_06.lur", 0x33CA),
    ("5_06.lur", 0x33EF),
    ("5_06.lur", 0x3456),
    # --- pesan pintu utama
    ("5_07a.lur", 0x6A83),
    # --- pesan uang hasil pengiriman
    ("LibDelivery.lur", 0x1CF0),
    ("LibDelivery.lur", 0x1D41),
    # --- minigame: menang / kalah
    ("MGArcade.lur", 0x0639),
    ("MGFend.lur", 0x0D15),
    ("MGFling.lur", 0x09B7),
    ("MGLock.lur", 0x03BC),
    ("MGLock.lur", 0x03CF),
    # --- kelas fotografi
    ("PhotoFilters.lur", 0x02F9),
    ("PhotoFilters.lur", 0x103F),
    ("PhotoFilters.lur", 0x12FA),
    ("PhotoFilters.lur", 0x134D),
    ("PhotoFilters.lur", 0x13A3),
    # --- guru di ruang staf
    ("StaffRoom.lur", 0x0489),
    # --- jam malam
    ("STimeCycle.lur", 0x04C6),
]

TAG_RE = re.compile(r"~[A-Za-z0-9_]+~")


# ---------------------------------------------------------------- offset tulis

def offset_tulis(img_lba, idx):
    """
    Offset byte di dalam ISO untuk file ke-idx di dalam SCRIPTS.IMG.

    idx dari SCRIPTS.DIR adalah blok RELATIF terhadap awal IMG, bukan awal ISO.
    Dulu fungsi ini ditulis sebagai idx * SECTOR sehingga inject fase 2 menimpa
    awal ISO dan merusak ISO9660 (lihat NOTE.md #14).
    """
    return (img_lba + idx) * B.SECTOR


def potong_dalam_batas(idx, blocks, total):
    """True kalau potongan file masih berada di dalam SCRIPTS.IMG."""
    return 0 <= idx and blocks > 0 and idx + blocks <= total


# ---------------------------------------------------------------- .lur scan

def parse_dir(dirb):
    """Urai SCRIPTS.DIR: 269 record 32 byte (u32 index, u32 blocks, char name[24])."""
    rows = []
    for i in range(0, len(dirb), 32):
        idx, blocks = struct.unpack("<II", dirb[i:i + 8])
        name = dirb[i + 8:i + 32].split(b"\0")[0].decode("latin1")
        rows.append((idx, blocks, name))
    return rows


def read_string(chunk, off):
    """
    Baca satu konstanta string pada offset tertentu.

    Layout: 04 <u32 size> <teks sepanjang size-1> 00
    Mengembalikan teks (bytes) atau None kalau bentuknya tidak cocok.
    """
    if off + 5 > len(chunk) or chunk[off] != 0x04:
        return None
    size = struct.unpack("<I", chunk[off + 1:off + 5])[0]
    if not (2 <= size <= 4096):
        return None
    end = off + 4 + size
    if end >= len(chunk) or chunk[end] != 0:
        return None
    body = chunk[off + 5:end]
    if len(body) != size - 1:
        return None
    return body


def load(iso):
    """Ambil SCRIPTS.DIR + SCRIPTS.IMG dari ISO dan petakan nama -> isi file."""
    dirb = B.read_iso_file(iso, DIR_PATH)
    imgb = B.read_iso_file(iso, IMG_PATH)
    files = {}
    for idx, blocks, name in parse_dir(dirb):
        files[name] = imgb[idx * B.SECTOR:(idx + blocks) * B.SECTOR]
    return files


def load_work():
    """Ambil SCRIPTS.{DIR,IMG} dari folder kerja (kalau sudah pernah dipull)."""
    d = os.path.join(ROOT, "work", "SCRIPTS.DIR")
    i = os.path.join(ROOT, "work", "SCRIPTS.IMG")
    if not (os.path.exists(d) and os.path.exists(i)):
        raise SystemExit("work/SCRIPTS.IMG tidak ada; pakai sumber ISO saja")
    dirb = open(d, "rb").read()
    imgb = open(i, "rb").read()
    files = {}
    for idx, blocks, name in parse_dir(dirb):
        files[name] = imgb[idx * B.SECTOR:(idx + blocks) * B.SECTOR]
    return files


def collect(files):
    """
    Ambil semua entri daftar putih beserta teks Inggris aslinya.

    Gagal keras kalau bentuk string tidak cocok: lebih baik berhenti daripada
    menulis ke offset yang salah.
    """
    out = []
    for name, off in WHITELIST:
        if name not in files:
            raise SystemExit("file tidak ada di SCRIPTS.IMG: %s" % name)
        body = read_string(files[name], off)
        if body is None:
            raise SystemExit("string tidak cocok di %s @0x%X" % (name, off))
        if not all(0x20 <= c <= 0x7E for c in body):
            raise SystemExit("bukan ASCII murni: %s @0x%X" % (name, off))
        out.append(dict(file=name, off=off, en=body))
    return out


# ---------------------------------------------------------------- perintah

def cmd_pull(c, a):
    """
    Tarik SCRIPTS.DIR + SCRIPTS.IMG dari ISO ke work/ (ISO tidak diubah).

    Dipakai untuk menguji inject tanpa menyentuh ISO: setelah ini semua perintah
    dengan --work membaca dan menulis salinan di folder kerja.
    """
    os.makedirs(os.path.join(ROOT, "work"), exist_ok=True)
    for path, fname in ((DIR_PATH, "SCRIPTS.DIR"), (IMG_PATH, "SCRIPTS.IMG")):
        data = B.read_iso_file(c.iso, path)
        open(os.path.join(ROOT, "work", fname), "wb").write(data)
        ext, _ = B.iso_lookup(c.iso, path)
        print("tarik %-24s %8d byte (blok %d)" % (path, len(data), ext))


def cmd_dump(c, a):
    """
    Tulis daftar teks hardcoded ke text/scripts_english.txt.

    Formatnya sama dengan english.txt/indonesian.txt fase 1: penanda '>>>',
    baris 'EN:' sebagai acuan, baris 'ID:' untuk diisi. Bedanya penanda di sini
    memuat nama file dan offset, karena string tidak punya id hash.
    """
    files = load_work() if a.work else load(c.iso)
    ents = collect(files)

    if os.path.exists(OUT_PATH) and not a.force:
        done = 0
        with open(OUT_PATH, encoding="utf-8", errors="surrogateescape") as fh:
            for line in fh:
                if line.startswith("ID:") and line[3:].strip():
                    done += 1
        if done:
            raise SystemExit(
                "scripts_english.txt sudah berisi %d terjemahan.\n"
                "'dump' akan menimpanya. Pakai --force kalau memang mau mulai ulang."
                % done)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", errors="surrogateescape",
              newline="\n") as out:
        w = out.write
        w("; " + "=" * 76 + "\n")
        w("; Bully (PS2 / SLUS-212.69) — teks hardcoded di SCRIPTS.IMG\n")
        w("; %d baris. Fase 2, terpisah dari bank teks AMERICAN.IMG.\n"
          % len(ents))
        w("; " + "=" * 76 + "\n")
        w(";\n")
        w("; ATURAN PALING PENTING: terjemahan TIDAK BOLEH lebih panjang dari\n")
        w("; teks Inggris (dihitung per byte). Ini bukan saran gaya, tapi batas\n")
        w("; teknis: bytecode Lua menyimpan offset absolut, jadi panjang string\n")
        w("; tidak boleh berubah. Kalau kelebihan, inject akan menolak baris itu.\n")
        w("; Sisa tempat otomatis diisi spasi oleh tool, jadi tidak perlu\n")
        w("; menambahkan spasi sendiri dan tidak perlu menghapus spasi asli.\n")
        w(";\n")
        w(";   'ID:' kosong  = tetap teks Inggris (aman, boleh dicicil)\n")
        w(";   'ID: -'       = string dikosongkan (jarang perlu)\n")
        w(";   ASCII saja, tanpa tanda kutip keriting / aksen / em dash\n")
        w(";   tag ~x~ ~n~ dsb. kalau ada wajib dipertahankan\n")
        w("; " + "=" * 76 + "\n\n")
        for e in ents:
            tags = " ".join(TAG_RE.findall(e["en"].decode("latin1"))) or "-"
            w(">>> %s @0x%04X len=%d tags=%s\n"
              % (e["file"], e["off"], len(e["en"]), tags))
            w("EN: %s\n" % e["en"].decode("latin1"))
            w("ID: \n\n")

    print("scripts_english.txt: %d baris -> %s" % (len(ents), OUT_PATH))
    print("panjang rata-rata %.1f byte, terpanjang %d byte"
          % (sum(len(e["en"]) for e in ents) / float(len(ents)),
             max(len(e["en"]) for e in ents)))


def parse_txt(path):
    """
    Baca scripts_english.txt dan kembalikan daftar terjemahan.

    Baris 'EN:' hanya komentar (acuan tetap dari data game). Penanda '>>>'
    harus cocok dengan daftar putih; entri asing atau offset salah dianggap
    masalah supaya file yang salah tempel tidak diam-diam diabaikan.
    """
    want = {(n, o): None for n, o in WHITELIST}
    got, problems = {}, []
    cur = None
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.rstrip("\n").rstrip("\r")
            if not line or line.startswith(";"):
                continue
            if line.startswith(">>>"):
                m = re.match(r">>>\s+(\S+)\s+@0x([0-9A-Fa-f]+)\s+len=(\d+)", line)
                if not m:
                    problems.append("%d: penanda rusak" % lineno)
                    cur = None
                    continue
                key = (m.group(1), int(m.group(2), 16))
                if key not in want:
                    problems.append("%d: entri tak dikenal %s @0x%X"
                                    % (lineno, key[0], key[1]))
                    cur = None
                    continue
                cur = key
                got.setdefault(cur, None)
            elif line.startswith("ID:"):
                if cur is None:
                    continue
                body = line[3:][1:] if line[3:4] == " " else line[3:]
                if not body.strip():
                    got[cur] = None
                elif body.strip() == "-":
                    got[cur] = b""
                else:
                    got[cur] = body.encode("utf-8", "surrogateescape")
    return got, problems


def validate(ents, got):
    """
    Periksa hasil terjemahan sebelum menyentuh file.

    Yang dicek: ASCII murni, tidak lebih panjang dari aslinya, tag tetap sama,
    tidak ada newline/CR yang bisa memecah format. Mengembalikan daftar masalah.
    """
    problems = []
    for e in ents:
        tr = got.get((e["file"], e["off"]))
        if not tr:
            continue
        where = "%s @0x%04X" % (e["file"], e["off"])
        if len(tr) > len(e["en"]):
            problems.append("%s: terlalu panjang %d > %d byte"
                            % (where, len(tr), len(e["en"])))
        bad = sorted({chr(ch) for ch in tr if ch > 0x7E or ch < 0x20})
        if bad:
            problems.append("%s: karakter non-ASCII/kontrol %r" % (where, "".join(bad)))
        if TAG_RE.findall(tr.decode("latin1")) != TAG_RE.findall(e["en"].decode("latin1")):
            problems.append("%s: tag beda dari EN" % where)
        if b"\n" in tr or b"\r" in tr:
            problems.append("%s: berisi newline" % where)
    return problems


def cmd_check(c, a):
    """Validasi scripts_english.txt tanpa menulis apa pun."""
    files = load_work() if a.work else load(c.iso)
    ents = collect(files)
    got, problems = parse_txt(a.txt or OUT_PATH)
    problems += validate(ents, got)
    done = sum(1 for e in ents if got.get((e["file"], e["off"])))
    print("check: %d / %d baris terisi" % (done, len(ents)))
    if problems:
        print("MASALAH (%d):" % len(problems))
        for p in problems[:40]:
            print("   ", p)
        raise SystemExit(1)
    print("tidak ada masalah mekanis.")
    print("catatan: tool ini tidak menilai mutu bahasa.")


def cmd_inject(c, a):
    """
    Tulis terjemahan ke SCRIPTS.IMG di ISO, di tempat, tanpa mengubah ukuran.

    Terjemahan yang lebih pendek diisi spasi sampai panjang aslinya, sehingga
    byte sesudah string tidak pernah bergeser. Sesudah menulis, tiap string
    dibaca ulang dan dibandingkan; kalau ada yang tidak cocok, proses berhenti
    dengan pesan untuk memulihkan dari backup.
    """
    files = load_work() if a.work else load(c.iso)
    ents = collect(files)
    got, problems = parse_txt(a.txt or OUT_PATH)
    problems += validate(ents, got)

    if problems:
        print("MASALAH txt (%d):" % len(problems))
        for p in problems[:40]:
            print("   ", p)
        if not a.force:
            raise SystemExit("inject dibatalkan (--force untuk lanjut)")

    todo = [(e, got[(e["file"], e["off"])]) for e in ents
            if got.get((e["file"], e["off"]))]
    if not todo:
        print("tidak ada baris terisi; tidak ada yang ditulis.")
        return

    # susun gambar baru di memori dulu, ISO belum disentuh
    new = {name: bytearray(data) for name, data in files.items()}
    for e, tr in todo:
        buf = new[e["file"]]
        n = len(e["en"])
        pad = tr + b" " * (n - len(tr))
        buf[e["off"] + 5:e["off"] + 5 + n] = pad
        struct.pack_into("<I", buf, e["off"] + 1, n + 1)  # panjang tetap

    # verifikasi di memori: bentuk string utuh dan isinya sesuai permintaan
    bad = 0
    for e, tr in todo:
        body = read_string(bytes(new[e["file"]]), e["off"])
        want = tr + b" " * (len(e["en"]) - len(tr))
        if body != want:
            bad += 1
            if bad <= 5:
                print("   beda: %s @0x%04X" % (e["file"], e["off"]))
    print("inject: %d baris diterjemah dari %d di daftar putih" % (len(todo), len(ents)))
    print("verifikasi memori: %s" % ("OK" if bad == 0 else "%d MASALAH" % bad))
    if bad:
        raise SystemExit("hasil tidak konsisten, tidak ada yang ditulis")

    if a.dry_run:
        for e, tr in todo:
            print("   %-18s 0x%04X  %s" % (e["file"], e["off"], tr.decode("latin1")))
        print("(dry-run) tidak ada yang ditulis.")
        return

    if a.work:
        # mode uji: tulis ke work/SCRIPTS.IMG, ISO tidak disentuh sama sekali
        imgb = bytearray(open(os.path.join(ROOT, "work", "SCRIPTS.IMG"), "rb").read())
        # tulis ulang per file memakai peta DIR
        dirb = open(os.path.join(ROOT, "work", "SCRIPTS.DIR"), "rb").read()
        for idx, blocks, name in parse_dir(dirb):
            imgb[idx * B.SECTOR:(idx + blocks) * B.SECTOR] = new[name]
        p = os.path.join(ROOT, "work", "SCRIPTS.IMG")
        open(p, "wb").write(imgb)
        print("ditulis ke %s (ISO tidak disentuh)" % p)
        return

    # jaring pengaman: ISO asli disalin ke backup/ sebelum ditulis
    B.ensure_iso_backup(c.iso, os.path.join(ROOT, "backup"))

    dirb = B.read_iso_file(c.iso, DIR_PATH)

    # SCRIPTS.IMG ada di dalam ISO, bukan di awal file. idx dari SCRIPTS.DIR
    # adalah blok relatif terhadap awal IMG, jadi harus ditambah LBA IMG.
    # Tanpa ini penulisan mendarat di offset 0 dan merusak ISO9660.
    img_lba, img_size = B.iso_lookup(c.iso, IMG_PATH)
    total = img_size // B.SECTOR
    if img_lba <= 0 or total <= 0:
        raise SystemExit("LBA SCRIPTS.IMG tidak masuk akal: %d (%d blok)"
                         % (img_lba, total))

    for idx, blocks, name in parse_dir(dirb):
        if name in new:
            if not potong_dalam_batas(idx, blocks, total):
                raise SystemExit("%s keluar batas IMG (%d+%d > %d)"
                                 % (name, idx, blocks, total))
            B.write_iso_at(c.iso, offset_tulis(img_lba, idx), bytes(new[name]))

    # verifikasi: baca balik dari ISO
    after = load(c.iso)
    bad = 0
    for e, tr in todo:
        if read_string(after[e["file"]], e["off"]) != tr + b" " * (len(e["en"]) - len(tr)):
            bad += 1
    print("verifikasi ISO: %s" % ("OK" if bad == 0 else "%d MASALAH" % bad))
    if bad:
        raise SystemExit("verifikasi gagal; pulihkan dari backup/Bully.iso.original")


def cmd_list(c, a):
    """Tampilkan daftar putih + panjang aslinya, tanpa menulis file."""
    files = load_work() if a.work else load(c.iso)
    ents = collect(files)
    print("%-18s %-7s %5s  %s" % ("FILE", "OFFSET", "LEN", "TEKS INGGRIS"))
    print("-" * 100)
    for e in ents:
        print("%-18s 0x%04X %5d  %s"
              % (e["file"], e["off"], len(e["en"]), e["en"].decode("latin1")))
    print("-" * 100)
    print("%d baris, total %d byte" % (len(ents), sum(len(e["en"]) for e in ents)))


def main():
    """Titik masuk CLI fase 2 (teks hardcoded SCRIPTS.IMG)."""
    ap = argparse.ArgumentParser(description="Bully PS2 scripts text tool")
    ap.add_argument("--iso", default=r"C:\Users\Aang Solihin\Documents\PCSX2\games\Bully.iso")
    ap.add_argument("--txt", default=None, help="file hasil terjemahan (default: text/scripts_english.txt)")
    ap.add_argument("--work", action="store_true",
                    help="pakai work/SCRIPTS.{DIR,IMG} sebagai sumber/tujuan, bukan ISO")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pull")
    d = sub.add_parser("dump")
    d.add_argument("--force", action="store_true")
    sub.add_parser("check")
    sub.add_parser("list")
    i = sub.add_parser("inject")
    i.add_argument("--force", action="store_true")
    i.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    class Ctx:
        pass

    c = Ctx()
    c.iso = args.iso
    {"pull": cmd_pull, "dump": cmd_dump, "check": cmd_check, "list": cmd_list,
     "inject": cmd_inject}[args.cmd](c, args)


if __name__ == "__main__":
    main()
