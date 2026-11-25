#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bully (PS2, SLUS-212.69) — tool terjemahan teks.

Alur kerja:
    pull    ISO -> work/            tarik CONFIG/TEXT/AMERICAN.{DIR,IMG}
    dump    work/ -> text/          hasilkan translation.txt (ber-penanda)
    inject  text/ -> work/          rebuild IMG + rebalance blok + update DIR
    push    work/ -> ISO            in-place, ukuran file TIDAK berubah
    verify / restore / stats

Soal kapasitas (penting):
    AMERICAN.IMG asli 353 blok x 2048 = 722.944 byte. Terpakai 481.668 byte,
    tapi sisa 241.276 byte itu HANYA ekor blok terakhir tiap file
    (sum(ceil(used/2048)) == 353), jadi IMG asli sudah 100% penuh.
    IMG juga tidak bisa membesar di tempat karena blok setelahnya sudah dipakai
    CONFIG/TIMECYCE.DAT. Jalankan tools/expand.py lebih dulu untuk memberi ruang.

Format AMERICAN.DIR : N x 32 byte -> (u32 index, u32 blocks, char name[24])
                      index  = offset blok kumulatif (bukan nomor urut)
                      blocks = jumlah blok 2048 byte milik file itu
Format AMERICAN.IMG : rangkaian blok 2048 byte, satu blok = satu paket teks:
    0x00 u32 magic 0xABCD1234
    0x04 u32 version 1
    0x08 u32 0
    0x0C u32 area_size   panjang area string (relatif ke 0x28)
    0x10 u32 table_size  count * 8
    0x14 u32 count
    0x18 u32 type 2
    0x1C u32 0
    0x20 char tag[8] "BD"
    0x28 area string: FF FF <teks> 00 <pad>, start kelipatan 4,
                      panjang entri = (floor((len+3)/4) + 1) * 4
    lalu tabel: count x (u32 id, u32 offset), offset = posisi+1 rel. 0x28
"""
import argparse
import os
import re
import shutil
import struct
import sys

SECTOR = 2048
HDR = 0x28
MAGIC = 0xABCD1234

DIR_PATH = "CONFIG/TEXT/AMERICAN.DIR"
IMG_PATH = "CONFIG/TEXT/AMERICAN.IMG"
EXTRA_PATHS = ["CONFIG/FONTS.BIN", "SYSTEM.CNF"]

TAG_RE = re.compile(r"~[A-Za-z0-9_]+~")


# ============================================================ ISO 9660

def iso_lookup(iso, path):
    """
    Cari posisi sebuah file di dalam ISO9660.

    Mengembalikan (extent, size): extent dalam satuan blok 2048 byte.
    Dipakai untuk tahu di mana file harus ditulis tanpa menulis ulang ISO.
    """
    with open(iso, "rb") as f:
        f.seek(16 * SECTOR)
        pvd = f.read(SECTOR)
        if pvd[1:6] != b"CD001":
            raise SystemExit("Bukan ISO9660.")
        ext = struct.unpack("<I", pvd[156 + 2:156 + 6])[0]
        size = struct.unpack("<I", pvd[156 + 10:156 + 14])[0]
        # telusuri direktori satu per satu mengikuti komponen path
        for part in [p for p in path.split("/") if p]:
            f.seek(ext * SECTOR)
            data = f.read(size)
            found, i = None, 0
            while i < len(data):
                ln = data[i]
                if ln == 0:
                    # record padding: lompat ke sektor berikutnya
                    i = (i // SECTOR + 1) * SECTOR
                    continue
                rec = data[i:i + ln]
                i += ln
                if ln < 34:
                    continue
                name = rec[33:33 + rec[32]].decode("ascii", "replace").split(";")[0]
                if name.upper() == part.upper():
                    found = (struct.unpack("<I", rec[2:6])[0],
                             struct.unpack("<I", rec[10:14])[0])
                    break
            if not found:
                raise SystemExit("Tidak ada di ISO: %s" % part)
            ext, size = found
        return ext, size


def read_iso_file(iso, path):
    """Baca seluruh isi satu file dari ISO berdasarkan namanya."""
    ext, size = iso_lookup(iso, path)
    with open(iso, "rb") as f:
        f.seek(ext * SECTOR)
        return f.read(size)


def write_iso_at(iso, offset, data):
    """Tulis data ke ISO pada offset byte tertentu, lalu flush ke disk."""
    with open(iso, "r+b") as f:
        f.seek(offset)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


# ============================================================ backup

def ensure_iso_backup(iso, backup_dir, name="Bully.iso.original"):
    """
    Pastikan salinan ISO asli sudah ada di folder backup sebelum ISO ditulis.

    Dipanggil otomatis oleh setiap perintah yang mengubah ISO (expand, push,
    restore). Kalau backup sudah ada, tidak disalin ulang supaya tidak
    menimpa versi asli dengan versi yang sudah terpatch.

    Salinan diverifikasi ukurannya setelah selesai; kalau gagal, proses
    dibatalkan supaya ISO tidak ditulis tanpa jaring pengaman.

    Mengembalikan path backup.
    """
    os.makedirs(backup_dir, exist_ok=True)
    dst = os.path.join(backup_dir, name)
    if os.path.exists(dst):
        size_src = os.path.getsize(iso)
        size_dst = os.path.getsize(dst)
        if size_src == size_dst:
            print("backup ISO sudah ada: %s (%.1f MB)"
                  % (dst, size_dst / 1e6))
            return dst
        raise SystemExit(
            "Backup ISO ada tapi ukurannya beda (%d vs %d byte).\n"
            "Periksa manual: %s" % (size_dst, size_src, dst))
    size_src = os.path.getsize(iso)
    free = shutil.disk_usage(backup_dir).free
    if free < size_src + (64 << 20):
        raise SystemExit(
            "Ruang disk tidak cukup untuk backup ISO.\n"
            "butuh %.1f MB, tersedia %.1f MB di %s"
            % (size_src / 1e6, free / 1e6, backup_dir))
    print("membuat backup ISO asli -> %s" % dst)
    print("  ukuran %.1f MB, ini sekali saja dan bisa memakan waktu..."
          % (size_src / 1e6))
    shutil.copyfile(iso, dst)
    if os.path.getsize(dst) != size_src:
        raise SystemExit("Backup gagal: ukuran tidak cocok. ISO tidak ditulis.")
    print("  backup selesai dan terverifikasi")
    return dst


def ensure_text_backup(c):
    """
    Simpan salinan AMERICAN.{DIR,IMG} asli ke folder backup.

    Dipakai sebelum folder kerja ditimpa hasil inject, supaya isi asli bisa
    dibandingkan atau dikembalikan tanpa perlu menyentuh ISO.
    """
    os.makedirs(c.backup, exist_ok=True)
    dirb, imgb = c.load()
    for name, data in (("AMERICAN.DIR", dirb), ("AMERICAN.IMG", imgb)):
        p = os.path.join(c.backup, name)
        if not os.path.exists(p):
            open(p, "wb").write(data)
            print("backup teks asli: %s" % name)



# ============================================================ IMG / DIR

def entry_size(text_len):
    """
    Hitung panjang satu entri string di dalam area teks.

    Layout: 2 byte prefix FF FF + teks + 1 byte NUL, dibulatkan ke kelipatan 4
    lalu ditambah 4 byte pembatas. Rumus ini harus sama dengan yang dipakai game.
    """
    return ((2 + text_len + 1) // 4 + 1) * 4


def parse_dir(dirb):
    """
    Urai AMERICAN.DIR menjadi daftar [index, blocks, name].

    index adalah offset blok kumulatif, bukan nomor urut. Kalau jumlah blok
    sebuah file berubah, index file-file sesudahnya wajib dihitung ulang.
    """
    rows = []
    for i in range(0, len(dirb), 32):
        idx, blocks = struct.unpack("<II", dirb[i:i + 8])
        name = dirb[i + 8:i + 32].split(b"\0")[0].decode("latin1")
        rows.append([idx, blocks, name])
    return rows


def parse_img(dirb, imgb):
    """
    Baca semua paket teks dari IMG memakai peta dari DIR.

    Hasilnya list dict per file: index, blocks, name, data, area, cnt, ents,
    dan used. ents berisi pasangan (id_hash, teks_bytes). Prefix FF FF
    diverifikasi supaya salah baca langsung ketahuan, bukan diam-diam rusak.
    """
    files = []
    rows = parse_dir(dirb)
    for idx, blocks, name in rows:
        off = idx * SECTOR
        data = imgb[off:off + blocks * SECTOR]
        if len(data) != blocks * SECTOR:
            raise SystemExit("IMG terpotong di %s" % name)
        if struct.unpack("<I", data[0:4])[0] != MAGIC:
            raise SystemExit("Magic salah di %s" % name)
        area, _tbl, cnt = struct.unpack("<III", data[0x0C:0x18])
        ents = []
        for j in range(cnt):
            h, o = struct.unpack("<II", data[HDR + area + j * 8:HDR + area + j * 8 + 8])
            start = HDR + o - 1
            if data[start:start + 2] != b"\xff\xff":
                raise SystemExit("Prefix FF FF hilang di %s #%d" % (name, j))
            end = data.index(b"\0", start + 2)
            ents.append((h, data[start + 2:end]))
        files.append(dict(index=idx, blocks=blocks, name=name, data=data,
                          area=area, cnt=cnt, ents=ents,
                          used=HDR + area + 8 * cnt))
    return files


def need_blocks(f, texts):
    """
    Hitung berapa blok yang dibutuhkan satu file untuk daftar teks tertentu.

    Mengembalikan (jumlah_blok, jumlah_byte_terpakai). Dipakai saat rebalance
    supaya tiap file dapat blok sesuai kebutuhan aslinya, bukan rata.
    """
    body = sum(entry_size(len(t)) for t in texts)
    total = HDR + body + 8 * f["cnt"]
    return (total + SECTOR - 1) // SECTOR, total


def build_file(f, texts, blocks):
    """
    Bangun ulang satu file paket teks dengan jumlah blok tertentu.

    Header asli dipertahankan (magic, version, type, tag), area string dan
    tabel (id, offset) ditulis ulang dari daftar texts. Offset dihitung ulang
    agar selalu menunjuk ke posisi sebenarnya. Gagal keras kalau meluap.
    """
    out = bytearray(blocks * SECTOR)
    out[0:HDR] = f["data"][:HDR]
    body, table = bytearray(), bytearray()
    for (h, _old), t in zip(f["ents"], texts):
        table += struct.pack("<II", h, len(body) + 1)
        raw = b"\xff\xff" + t + b"\0"
        body += raw + b"\0" * (entry_size(len(t)) - len(raw))
    need = HDR + len(body) + len(table)
    if need > len(out):
        raise SystemExit("%s meluap: butuh %d > %d" % (f["name"], need, len(out)))
    out[HDR:HDR + len(body)] = body
    out[HDR + len(body):HDR + len(body) + len(table)] = table
    struct.pack_into("<III", out, 0x0C, len(body), len(table), f["cnt"])
    return bytes(out)


def rebalance(files, texts, total_blocks):
    """
    Bagi jumlah blok ke semua file supaya totalnya tetap sama.

    Tiap file minta blok sesuai kebutuhannya, sisanya dibagikan proporsional
    terhadap panjang teks. Total blok tidak boleh berubah karena kalau berubah
    offset file lain di ISO akan bergeser.
    """
    need = []
    for f in files:
        nb, tot = need_blocks(f, texts[f["name"]])
        need.append([nb, tot])
    total_need = sum(n[0] for n in need)
    if total_need > total_blocks:
        raise SystemExit(
            "Tidak muat: butuh %d blok, tersedia %d blok (kelebihan %d byte).\n"
            "Kurangi teks sekitar %d byte, atau jalankan tools/expand.py."
            % (total_need, total_blocks, (total_need - total_blocks) * SECTOR,
               (total_need - total_blocks) * SECTOR + 1024))
    extra = total_blocks - total_need
    weights = [max(1, sum(len(t) for t in texts[f["name"]])) for f in files]
    wsum = float(sum(weights))
    blocks = [n[0] for n in need]
    give = [int(extra * w / wsum) for w in weights]
    for i in range(len(files)):
        blocks[i] += give[i]
    rest = total_blocks - sum(blocks)
    order = sorted(range(len(files)), key=lambda i: -weights[i])
    k = 0
    while rest > 0:
        blocks[order[k % len(order)]] += 1
        rest -= 1
        k += 1
    return blocks


def rebuild(dirb, imgb, files, texts):
    """
    Bangun ulang DIR + IMG dari daftar teks terjemahan.

    Menghitung ulang field index sebagai offset blok kumulatif, lalu menulis
    ulang tiap file. Total blok diverifikasi tetap sama di akhir.
    """
    rows = parse_dir(dirb)
    total_blocks = sum(r[1] for r in rows)
    blocks = rebalance(files, texts, total_blocks)
    new_dir = bytearray(dirb)
    img = bytearray()
    cum = 0
    for i, f in enumerate(files):
        struct.pack_into("<II", new_dir, i * 32, cum, blocks[i])
        img += build_file(f, texts[f["name"]], blocks[i])
        cum += blocks[i]
    if cum != total_blocks:
        raise SystemExit("Total blok berubah (%d != %d)" % (cum, total_blocks))
    return bytes(new_dir), bytes(img), blocks


# ============================================================ TXT format

def esc(b):
    """
    Ubah bytes teks game menjadi satu baris aman untuk file txt.

    Newline asli jadi \\n, backslash jadi \\\\. Tanpa ini satu string
    multi-baris akan memecah format dan merusak parsing saat inject.
    """
    s = b.decode("utf-8", "surrogateescape")
    return s.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def unesc(s):
    """Kebalikan esc: ubah \\n, \\r, \\\\, dan \\xHH kembali jadi bytes asli."""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            n = s[i + 1]
            if n == "n":
                out.append("\n"); i += 2; continue
            if n == "r":
                out.append("\r"); i += 2; continue
            if n == "\\":
                out.append("\\"); i += 2; continue
            if n == "x":
                try:
                    out.append(chr(int(s[i + 2:i + 4], 16))); i += 4; continue
                except ValueError:
                    pass
        out.append(c); i += 1
    return "".join(out).encode("utf-8", "surrogateescape")


def parse_txt(path, files):
    """
    Baca indonesian.txt dan petakan ke entri tiap file.

    Teks Inggris selalu diambil dari data game, bukan dari txt. Jadi
    indonesian.txt cukup berisi penanda '>>>' dan baris 'ID:' saja; baris
    'EN:' kalau ada hanya diabaikan sebagai komentar.

    Aturan yang ditegakkan:
      - baris '>>>' penanda file + nomor + id, tidak boleh diubah
      - id di txt harus sama dengan id asli, kalau beda dianggap masalah
      - 'ID:' kosong berarti pakai teks Inggris (boleh dicicil)
      - 'ID: -' berarti string dikosongkan
      - jumlah dan jenis tag (~n~ ~i~ ~R1~) harus sama dengan teks Inggris
      - baris '>>>' yang tidak punya 'ID:' sama sekali juga dianggap kosong

    Teks Inggris yang muncul di beberapa tempat otomatis memakai terjemahan
    yang sama, jadi tidak perlu diterjemahkan dua kali dan konsistensi terjaga.

    Mengembalikan (texts, problems, reused).
    """
    want = {(f["name"], j): (h, t) for f in files for j, (h, t) in enumerate(f["ents"])}
    got, problems = {}, []
    cur = None
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for lineno, line in enumerate(fh, 1):
            line = line.rstrip("\n").rstrip("\r")
            if not line or line.startswith(";"):
                continue
            if line.startswith(">>>"):
                m = re.match(r">>>\s+(\S+)\s+#(\d+)\s+id=0x([0-9A-Fa-f]+)", line)
                if not m:
                    problems.append("%d: header rusak" % lineno)
                    cur = None
                    continue
                key = (m.group(1), int(m.group(2)))
                if key not in want:
                    problems.append("%d: entri tak dikenal %s" % (lineno, key))
                    cur = None
                    continue
                if int(m.group(3), 16) != want[key][0]:
                    problems.append("%d: id tak cocok %s" % (lineno, key))
                    cur = None
                    continue
                cur = key
                got.setdefault(cur, None)
            elif line.startswith("ID:"):
                if cur is None:
                    continue
                body = line[3:][1:] if line[3:4] == " " else line[3:]
                if not body.strip():
                    got[cur] = want[cur][1]
                    continue
                if body.strip() == "-":
                    got[cur] = b""
                    continue
                tr = unesc(body)
                en = want[cur][1]
                tr_s = tr.decode("utf-8", "surrogateescape")
                en_s = en.decode("utf-8", "surrogateescape")
                if TAG_RE.findall(tr_s) != TAG_RE.findall(en_s):
                    problems.append("%d: tag beda dari EN (%s)" % (lineno, cur))
                # font game ASCII murni: karakter di luar ASCII tidak akan tampil
                bad = sorted({ch for ch in tr_s if ord(ch) > 127})
                if bad:
                    problems.append("%d: huruf non-ASCII %s (%s)"
                                    % (lineno, "".join(bad), cur))
                got[cur] = tr
            # 'EN:' sengaja diabaikan: acuan selalu dari data game

    tm, reused = {}, 0
    for (name, j), v in got.items():
        if v is None:
            continue
        src = want[(name, j)][1]
        if v != src and src.strip():
            tm.setdefault(src, v)

    texts = {}
    for f in files:
        arr = []
        for j, (h, t) in enumerate(f["ents"]):
            v = got.get((f["name"], j))
            if v is None:
                v = tm.get(t, t)
                if t in tm:
                    reused += 1
            arr.append(v)
        texts[f["name"]] = arr
    return texts, problems, reused


# ============================================================ paths

class Ctx:
    """Kumpulan path yang dipakai semua perintah, dihitung sekali dari argumen."""

    def __init__(self, args):
        self.iso = args.iso
        self.root = os.path.abspath(args.root)
        self.work = os.path.join(self.root, "work")
        self.text = os.path.join(self.root, "text")
        self.backup = os.path.join(self.root, "backup")
        self.english = os.path.join(self.text, "english.txt")
        self.indonesian = args.txt or os.path.join(self.text, "indonesian.txt")

    def need_work(self):
        """Pastikan folder kerja sudah terisi, kalau belum arahkan ke perintah pull."""
        for n in ("AMERICAN.DIR", "AMERICAN.IMG"):
            if not os.path.exists(os.path.join(self.work, n)):
                raise SystemExit("Jalankan 'pull' dulu (%s hilang)" % n)

    def load(self):
        """Baca AMERICAN.DIR dan AMERICAN.IMG dari folder kerja."""
        self.need_work()
        return (open(os.path.join(self.work, "AMERICAN.DIR"), "rb").read(),
                open(os.path.join(self.work, "AMERICAN.IMG"), "rb").read())


# ============================================================ commands

def cmd_pull(c, a):
    """
    Tarik file teks dari ISO ke folder kerja.

    Hanya CONFIG/TEXT/AMERICAN.{DIR,IMG} yang wajib, plus FONTS.BIN dan
    SYSTEM.CNF sebagai referensi. ISO tidak diubah sama sekali.
    """
    os.makedirs(c.work, exist_ok=True)
    os.makedirs(c.text, exist_ok=True)
    for iso_path, fname in [(DIR_PATH, "AMERICAN.DIR"), (IMG_PATH, "AMERICAN.IMG")]:
        data = read_iso_file(c.iso, iso_path)
        open(os.path.join(c.work, fname), "wb").write(data)
        ext, _ = iso_lookup(c.iso, iso_path)
        print("tarik %-32s %8d byte (blok %d)" % (iso_path, len(data), ext))
    for extra in EXTRA_PATHS:
        try:
            data = read_iso_file(c.iso, extra)
        except SystemExit:
            continue
        open(os.path.join(c.work, os.path.basename(extra)), "wb").write(data)
        print("tarik %-32s %8d byte" % (extra, len(data)))
    print("folder kerja: %s" % c.work)


def cmd_dump(c, a):
    """
    Hasilkan english.txt (bahan terjemahan) dan indonesian.txt (kerangka kerja).

    english.txt berisi penanda + teks Inggris murni per baris, dibaca manusia
    dan agent sebagai acuan. indonesian.txt berisi penanda + baris 'ID:' kosong
    yang nanti diisi hasil terjemahan. Keduanya memakai penanda yang sama
    sehingga hasil agent bisa langsung di-inject.
    """
    dirb, imgb = c.load()
    files = parse_img(dirb, imgb)
    total_blocks = sum(f["blocks"] for f in files)
    cap = total_blocks * SECTOR
    used = sum(f["used"] for f in files)
    chars = sum(len(t) for f in files for _h, t in f["ents"])
    share = (cap - used) / float(chars) if chars else 0
    real = cap - sum((f["used"] + SECTOR - 1) // SECTOR * SECTOR for f in files)
    os.makedirs(c.text, exist_ok=True)

    # pengaman: jangan menimpa terjemahan yang sudah ada tanpa izin.
    # Tanpa ini satu kali 'dump' bisa menghapus hasil kerja berhari-hari.
    if os.path.exists(c.indonesian) and not a.force:
        done = 0
        with open(c.indonesian, encoding="utf-8", errors="surrogateescape") as fh:
            for line in fh:
                if line.startswith("ID:") and line[3:].strip():
                    done += 1
        if done:
            raise SystemExit(
                "indonesian.txt sudah berisi %d terjemahan.\n"
                "'dump' akan menimpanya dengan kerangka kosong.\n"
                "Pakai --force kalau memang ingin memulai ulang\n"
                "(atau hapus/rename file itu dulu)." % done)

    # ---------- english.txt : bahan, hanya teks Inggris ----------
    with open(c.english, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as out:
        w = out.write
        w("; " + "=" * 76 + "\n")
        w("; Bully (PS2 / SLUS-212.69) — teks Inggris asli (BAHAN)\n")
        w("; %d file, %d baris. Jangan diubah: ini acuan untuk indonesian.txt\n"
          % (len(files), sum(f["cnt"] for f in files)))
        w("; " + "=" * 76 + "\n\n")
        for f in files:
            w("; " + "-" * 76 + "\n")
            w("; FILE %s   (%d blok, %d teks)\n" % (f["name"], f["blocks"], f["cnt"]))
            w("; " + "-" * 76 + "\n")
            for j, (h, t) in enumerate(f["ents"]):
                w(">>> %s #%d id=0x%08X\n" % (f["name"], j, h))
                w("EN: %s\n" % esc(t))
            w("\n")

    # ---------- indonesian.txt : kerangka siap isi ----------
    with open(c.indonesian, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as out:
        w = out.write
        w("; " + "=" * 76 + "\n")
        w("; Bully (PS2 / SLUS-212.69) — terjemahan Indonesia (HASIL)\n")
        w("; %d file, %d baris teks. Aturan lengkap: TRANSLATE.md\n" % (len(files), sum(f["cnt"] for f in files)))
        w("; Kapasitas IMG %d byte, terpakai %d byte (%.1f%%).\n"
          % (cap, used, 100.0 * used / cap))
        w("; Ruang efektif tambahan: %d byte.\n" % real)
        w("; Kalau 0, jalankan tools/expand.py dulu supaya teks boleh memanjang.\n")
        w("; Batas bersifat GLOBAL: satu baris boleh panjang selama totalnya muat.\n")
        w("; 'max' = perkiraan jatah wajar per baris (panduan, bukan dinding).\n")
        w(";\n")
        w("; CARA ISI:\n")
        w(";   - ubah baris 'ID:' saja. '>>>' jangan disentuh.\n")
        w(";   - 'ID:' kosong = tetap teks Inggris (boleh dicicil).\n")
        w(";   - 'ID: -' = string dikosongkan.\n")
        w(";   - tag ~n~ ~i~ ~t~ ~R1~ wajib ada, jumlahnya sama.\n")
        w(";   - newline asli = \\n , backslash asli = \\\\\n")
        w(";   - baris ';' = komentar.\n")
        w("; " + "=" * 76 + "\n\n")
        for f in files:
            slack = f["blocks"] * SECTOR - f["used"]
            w("; " + "-" * 76 + "\n")
            w("; FILE %s   (%d blok, %d teks, sisa lokal %d byte)\n"
              % (f["name"], f["blocks"], f["cnt"], slack))
            w("; " + "-" * 76 + "\n")
            for j, (h, t) in enumerate(f["ents"]):
                tags = " ".join(TAG_RE.findall(t.decode("utf-8", "surrogateescape"))) or "-"
                mx = len(t) + int(len(t) * share)
                w(">>> %s #%d id=0x%08X max=%d tags=%s\n" % (f["name"], j, h, mx, tags))
                w("ID: \n")
            w("\n")

    total = sum(f["cnt"] for f in files)
    print("english.txt   : %d file / %d teks -> %s" % (len(files), total, c.english))
    print("indonesian.txt: %d file / %d teks -> %s" % (len(files), total, c.indonesian))
    print("kapasitas %d byte, ruang efektif %d byte" % (cap, real))
    if real <= 0:
        print("PERHATIAN: IMG penuh -> teks tidak bisa memanjang.")
        print("           jalankan 'python tools/expand.py' dulu (ISO, sekali saja).")


def cek_work_sinkron(c):
    """
    Pastikan work/ masih seukuran dengan AMERICAN.{DIR,IMG} di ISO.

    Kenapa ini ada: 'push' hanya menimpa di tempat, jadi ia menolak kalau
    ukuran work/ beda dari ISO. Itu benar, tapi penolakannya datang TERLAMBAT
    -- sesudah inject menulis work/ dan melaporkan "verifikasi OK". Akibatnya
    laporan inject terlihat sukses padahal hasilnya tidak bisa dipakai.

    Ini pernah terjadi sungguhan: expand.py dijalankan dua kali, dan yang
    kedua membesarkan work/ jadi 2.401 blok sementara ISO tetap 1.377 blok.
    inject bilang OK, push menolak, dan penyebabnya baru ketahuan setelah
    memeriksa ukuran blok satu per satu.

    Sekarang inject memeriksa ini di awal dan menyebutkan perbaikannya.
    """
    dirb, imgb = c.load()
    _, dsize = iso_lookup(c.iso, DIR_PATH)
    _, isize = iso_lookup(c.iso, IMG_PATH)
    if len(dirb) == dsize and len(imgb) == isize:
        return
    raise SystemExit(
        "work/ tidak sinkron dengan ISO -- jalankan 'pull' dulu.\n"
        "  DIR  work %d byte, ISO %d byte\n"
        "  IMG  work %d byte (%d blok), ISO %d byte (%d blok)\n"
        "Kalau IMG work lebih BESAR, kemungkinan expand.py pernah dijalankan\n"
        "dan gagal di tengah: work/ sudah dibesarkan, ISO belum. 'pull'\n"
        "mengembalikan work/ ke ukuran ISO; setelah itu inject bisa lagi."
        % (len(dirb), dsize, len(imgb), len(imgb) // SECTOR,
           isize, isize // SECTOR))


def cmd_inject(c, a):
    """
    Tulis indonesian.txt kembali ke folder kerja.

    Sebelum menulis: cek masalah tag/id, hitung ulang blok, pastikan ukuran
    IMG tidak berubah. Sesudah menulis: baca ulang dan bandingkan per entri,
    jadi kalau ada yang tidak konsisten ketahuan sebelum menyentuh ISO.

    Dengan --dry-run hanya memvalidasi dan melaporkan; tidak ada yang ditulis.
    """
    dirb, imgb = c.load()
    cek_work_sinkron(c)
    files = parse_img(dirb, imgb)
    texts, problems, reused = parse_txt(c.indonesian, files)

    if problems:
        print("MASALAH txt (%d):" % len(problems))
        for p in problems[:30]:
            print("   ", p)
        if not a.force:
            raise SystemExit("inject dibatalkan (--force untuk lanjut)")

    new_dir, new_img, blocks = rebuild(dirb, imgb, files, texts)
    if len(new_img) != len(imgb):
        raise SystemExit("Ukuran IMG berubah (%d != %d) — batal." % (len(new_img), len(imgb)))

    changed = sum(1 for f in files
                  for (h, t), n in zip(f["ents"], texts[f["name"]]) if t != n)
    moved = sum(1 for f, b in zip(files, blocks) if b != f["blocks"])
    print("inject: %d baris diterjemah, %d auto-isi teks kembar, %d file blok-nya digeser"
          % (changed, reused, moved))
    print("ukuran IMG tetap %d byte, total blok %d" % (len(new_img), sum(blocks)))

    if a.dry_run:
        print("(dry-run) tidak ada yang ditulis.")
        return

    if new_dir == dirb and new_img == imgb:
        print("tidak ada perubahan teks.")
        return

    ensure_text_backup(c)

    open(os.path.join(c.work, "AMERICAN.DIR"), "wb").write(new_dir)
    open(os.path.join(c.work, "AMERICAN.IMG"), "wb").write(new_img)

    # verifikasi: hasil tulis harus terbaca sama persis dengan yang diminta
    f2 = parse_img(new_dir, new_img)
    bad = 0
    for f, g in zip(files, f2):
        for j, ((h1, _), (h2, t2)) in enumerate(zip(f["ents"], g["ents"])):
            if h1 != h2 or t2 != texts[f["name"]][j]:
                bad += 1
                if bad <= 5:
                    print("   beda: %s #%d" % (f["name"], j))
    print("verifikasi baca-ulang: %s" % ("OK" if bad == 0 else "%d MASALAH" % bad))
    if bad:
        raise SystemExit("hasil tidak konsisten, jangan di-push")


def cmd_push(c, a):
    """
    Salin folder kerja ke dalam ISO pada posisi file yang sama.

    Ukuran DIR dan IMG wajib identik dengan yang tercatat di ISO, karena
    hanya isinya yang ditimpa di tempat. Sesudah menulis, ISO dibaca ulang
    dan dibandingkan byte-per-byte.
    """
    dirb, imgb = c.load()
    dext, dsize = iso_lookup(c.iso, DIR_PATH)
    iext, isize = iso_lookup(c.iso, IMG_PATH)
    if dsize != len(dirb):
        raise SystemExit("ukuran DIR beda dari ISO (%d vs %d)" % (dsize, len(dirb)))
    if isize != len(imgb):
        raise SystemExit("ukuran IMG beda dari ISO (%d vs %d)" % (isize, len(imgb)))

    if a.dry_run:
        print("(dry-run) tulis DIR @blok %d (%d byte), IMG @blok %d (%d byte)"
              % (dext, len(dirb), iext, len(imgb)))
        return

    # jaring pengaman: ISO asli disalin ke backup/ sebelum ditulis
    ensure_iso_backup(c.iso, c.backup)
    ensure_text_backup(c)

    write_iso_at(c.iso, dext * SECTOR, dirb)
    write_iso_at(c.iso, iext * SECTOR, imgb)
    ok = (read_iso_file(c.iso, DIR_PATH) == dirb and read_iso_file(c.iso, IMG_PATH) == imgb)
    print("push OK: DIR @blok %d, IMG @blok %d" % (dext, iext))
    print("verifikasi ISO: %s" % ("OK" if ok else "GAGAL"))
    if not ok:
        raise SystemExit("verifikasi gagal, jalankan 'restore'")


def cmd_verify(c, a):
    """
    Bandingkan isi ISO dengan translation.txt.

    Berguna setelah push untuk memastikan tidak ada yang tertinggal atau
    salah tulis, tanpa perlu membuka game.
    """
    dirb, imgb = c.load()
    files = parse_img(dirb, imgb)
    texts, _p, _r = parse_txt(c.indonesian, files)
    iso_dir = read_iso_file(c.iso, DIR_PATH)
    iso_img = read_iso_file(c.iso, IMG_PATH)
    if iso_dir != dirb or iso_img != imgb:
        print("catatan: ISO belum sama dengan folder kerja (perlu 'push')")
    f2 = parse_img(iso_dir, iso_img)
    bad = 0
    for f, g in zip(files, f2):
        for j, ((h1, _), (h2, t2)) in enumerate(zip(f["ents"], g["ents"])):
            if h1 != h2 or t2 != texts[f["name"]][j]:
                bad += 1
    print("verify: %s" % ("OK, semua cocok" if bad == 0 else "%d masalah" % bad))


def cmd_restore(c, a):
    """
    Kembalikan file teks di ISO ke versi asli dari backup.

    Kalau ISO pernah di-expand, IMG dikembalikan ke blok aslinya dan record
    direktori ISO9660 diperbarui lagi, supaya ISO benar-benar seperti semula.
    """
    dp = os.path.join(c.backup, "AMERICAN.DIR")
    ip = os.path.join(c.backup, "AMERICAN.IMG")
    if not (os.path.exists(dp) and os.path.exists(ip)):
        raise SystemExit("backup tidak ada di %s" % c.backup)
    dirb, imgb = open(dp, "rb").read(), open(ip, "rb").read()

    # jaring pengaman sebelum menyentuh ISO
    ensure_iso_backup(c.iso, c.backup)

    # DIR ukurannya tetap -> selalu tulis di tempatnya
    dext, _dsize = iso_lookup(c.iso, DIR_PATH)
    write_iso_at(c.iso, dext * SECTOR, dirb)

    manifest = os.path.join(c.backup, "iso_layout.json")
    if os.path.exists(manifest):
        import json
        m = json.load(open(manifest))
        cur_lba, cur_size = iso_lookup(c.iso, IMG_PATH)
        if cur_lba != m["orig_lba"] or cur_size != m["orig_size"]:
            print("mengembalikan IMG ke posisi asli: blok %d (%d byte)"
                  % (m["orig_lba"], m["orig_size"]))
            write_iso_at(c.iso, m["orig_lba"] * SECTOR, imgb)
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            import expand as E
            rec_off, _l, _s = E.find_record(c.iso, IMG_PATH)
            E.patch_record(c.iso, rec_off, m["orig_lba"], m["orig_size"])
            os.remove(manifest)
            print("manifest dihapus, posisi asli dipulihkan")
        else:
            write_iso_at(c.iso, cur_lba * SECTOR, imgb)
    else:
        iext, _ = iso_lookup(c.iso, IMG_PATH)
        write_iso_at(c.iso, iext * SECTOR, imgb)

    open(os.path.join(c.work, "AMERICAN.DIR"), "wb").write(dirb)
    open(os.path.join(c.work, "AMERICAN.IMG"), "wb").write(imgb)
    print("ISO + folder kerja dikembalikan ke versi asli.")


def cmd_stats(c, a):
    """
    Tampilkan kapasitas per file dan progres terjemahan.

    Kolom 'head%' menunjukkan berapa persen teks di file itu masih bisa
    memanjang. Kalau ada file 0%, file itulah yang akan menolak terjemahan
    lebih panjang saat inject.
    """
    dirb, imgb = c.load()
    files = parse_img(dirb, imgb)
    cap = sum(f["blocks"] * SECTOR for f in files)
    used = sum(f["used"] for f in files)
    chars = sum(len(t) for f in files for _h, t in f["ents"])
    print("%-16s %6s %6s %8s %9s %7s" % ("FILE", "blok", "teks", "charEN", "sisa", "head%"))
    for f in sorted(files, key=lambda x: (x["blocks"] * SECTOR - x["used"]) /
                    max(1, sum(len(t) for _h, t in x["ents"]))):
        ch = sum(len(t) for _h, t in f["ents"])
        sl = f["blocks"] * SECTOR - f["used"]
        print("%-16s %6d %6d %8d %9d %6.0f%%"
              % (f["name"], f["blocks"], f["cnt"], ch, sl, 100.0 * sl / max(1, ch)))
    print("-" * 62)
    print("total %d file, %d teks, %d karakter EN" % (len(files), sum(f["cnt"] for f in files), chars))
    print("kapasitas %d byte, terpakai %d (%.1f%%), sisa %d byte"
          % (cap, used, 100.0 * used / cap, cap - used))
    # sisa di atas BUKAN ruang bebas: itu ekor blok terakhir tiap file.
    # ruang yang benar-benar bisa dipakai = selisih terhadap ceil per file.
    real = cap - sum((f["used"] + SECTOR - 1) // SECTOR * SECTOR for f in files)
    print("ruang efektif  : %d byte (sisa di atas hanya padding blok terakhir)" % real)
    if real > 0:
        print("-> teks boleh memanjang ~%.0f%%" % (100.0 * real / chars))
    else:
        print("-> IMG PENUH: teks tidak bisa memanjang sama sekali.")
        print("   jalankan: python tools/expand.py   (pindahkan IMG ke ruang kosong ISO)")
    try:
        _t, probs, _r = parse_txt(c.indonesian, files)
        done = 0
        with open(c.indonesian, encoding="utf-8", errors="surrogateescape") as fh:
            for line in fh:
                if line.startswith("ID:") and line[3:].strip():
                    done += 1
        total = sum(f["cnt"] for f in files)
        print("progres: %d / %d baris (%.1f%%), tag bermasalah: %d"
              % (done, total, 100.0 * done / total, len(probs)))
    except FileNotFoundError:
        pass


def main():
    """Titik masuk CLI: baca argumen, bangun Ctx, lalu jalankan perintahnya."""
    ap = argparse.ArgumentParser(description="Bully PS2 text tool")
    ap.add_argument("--iso", default=r"C:\Users\Aang Solihin\Documents\PCSX2\games\Bully.iso")
    ap.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--txt", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pull")
    d = sub.add_parser("dump")
    d.add_argument("--force", action="store_true",
                   help="timpa indonesian.txt walau sudah berisi terjemahan")
    i = sub.add_parser("inject")
    i.add_argument("--force", action="store_true")
    i.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("push")
    p.add_argument("--dry-run", action="store_true")
    sub.add_parser("verify")
    sub.add_parser("restore")
    sub.add_parser("stats")
    args = ap.parse_args()
    c = Ctx(args)
    {"pull": cmd_pull, "dump": cmd_dump, "inject": cmd_inject, "push": cmd_push,
     "verify": cmd_verify, "restore": cmd_restore, "stats": cmd_stats}[args.cmd](c, args)


if __name__ == "__main__":
    main()
