# -*- coding: utf-8 -*-
"""
batch: pecah indonesian.txt jadi beberapa berkas kerja, lalu gabung balik.

Alur pakai:
    python tools/batch.py split --prio          # pecah per file, menu dulu
    python tools/batch.py status                # progres per file
    python tools/batch.py merge                 # gabung hasil agent

Pemecahan default mengikuti batas FILE, bukan jumlah baris, supaya satu
adegan/misi tidak terbelah ke dua agent berbeda (konteks tetap utuh).
Satu file hanya dipecah kalau jumlah barisnya melebihi --max-lines.

Teks Inggris disertakan sebagai baris 'EN:' di dalam batch hanya sebagai
acuan baca. Saat merge, baris 'EN:' diabaikan; yang diambil hanya 'ID:'.
"""
import argparse
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXT = os.path.join(ROOT, "text")
MASTER = os.path.join(TEXT, "indonesian.txt")
ENGLISH = os.path.join(TEXT, "english.txt")
BATCH = os.path.join(TEXT, "batch")

# urutan prioritas tampilan: menu dulu, kredit terakhir
PRIO = {"FRONTEND.bin": 0, "GENERAL.bin": 1, "CREDITS.bin": 90}

HEADER_RE = re.compile(r">>>\s+(\S+)\s+#(\d+)\s+id=0x([0-9A-Fa-f]+)")


def parse_blocks(path):
    """
    Baca satu berkas ber-penanda menjadi daftar blok.

    Tiap blok berisi header '>>>' apa adanya, teks Inggris (kalau ada), dan
    isi 'ID:'. Header disimpan utuh supaya bisa ditulis balik tanpa risiko
    mengubah id atau atribut lain.
    """
    out, cur = [], None
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            line = line.rstrip("\n").rstrip("\r")
            if line.startswith(">>>"):
                m = HEADER_RE.match(line)
                if not m:
                    cur = None
                    continue
                cur = {"header": line, "name": m.group(1), "idx": int(m.group(2)),
                       "id": m.group(3), "en": None, "idn": None}
                out.append(cur)
            elif cur is None:
                continue
            elif line.startswith("EN:"):
                cur["en"] = line[3:][1:] if line[3:4] == " " else line[3:]
            elif line.startswith("ID:"):
                cur["idn"] = line[3:][1:] if line[3:4] == " " else line[3:]
    return out


def load_english():
    """Peta (nama file, nomor) -> teks Inggris, dipakai sebagai acuan di batch."""
    if not os.path.exists(ENGLISH):
        return {}
    return {(b["name"], b["idx"]): b["en"] for b in parse_blocks(ENGLISH)}


def group_by_file(blocks):
    """Kelompokkan blok per nama file, urutan file mengikuti kemunculan awal."""
    groups, order = {}, []
    for b in blocks:
        if b["name"] not in groups:
            groups[b["name"]] = []
            order.append(b["name"])
        groups[b["name"]].append(b)
    return order, groups


def cmd_split(a):
    """
    Pecah indonesian.txt menjadi beberapa berkas batch.

    Dengan --prio, batch disusun menurut prioritas tampilan: FRONTEND (menu),
    lalu GENERAL (item/misi/pesan), lalu dialog misi, kredit paling akhir.
    """
    blocks = parse_blocks(MASTER)
    if not blocks:
        raise SystemExit("indonesian.txt kosong atau tidak ada. Jalankan 'dump' dulu.")
    english = load_english()

    os.makedirs(BATCH, exist_ok=True)
    for f in os.listdir(BATCH):
        if f.endswith(".txt"):
            os.remove(os.path.join(BATCH, f))

    order, groups = group_by_file(blocks)
    if a.prio:
        order.sort(key=lambda n: (PRIO.get(n, 50), n))

    # susun daftar batch: satu batch berisi file-file utuh
    batches, cur, cur_lines = [], [], 0
    for name in order:
        chunk = groups[name]
        # file raksasa dipecah sendiri agar tiap batch tetap wajar
        if len(chunk) > a.max_lines:
            if cur:
                batches.append(cur)
                cur, cur_lines = [], 0
            for k in range(0, len(chunk), a.max_lines):
                batches.append([(name, chunk[k:k + a.max_lines])])
            continue
        if cur and cur_lines + len(chunk) > a.max_lines:
            batches.append(cur)
            cur, cur_lines = [], 0
        cur.append((name, chunk))
        cur_lines += len(chunk)
    if cur:
        batches.append(cur)

    total = 0
    for i, batch in enumerate(batches, 1):
        p = os.path.join(BATCH, "batch_%03d.txt" % i)
        n = sum(len(c) for _name, c in batch)
        with open(p, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
            w = f.write
            w("; batch %d - %d baris - file: %s\n"
              % (i, n, ", ".join(name for name, _c in batch)))
            w("; Aturan lengkap: TRANSLATE.md. Isi baris 'ID:' saja.\n")
            w("; 'ID:' kosong = tetap teks Inggris. 'EN:' hanya acuan, jangan diubah.\n")
            w("; Tag ~n~ ~i~ ~t~ ~R1~ dan simbol tombol WAJIB dipertahankan.\n")
            w("; Selesai: python tools/batch.py merge\n\n")
            for name, chunk in batch:
                for b in chunk:
                    w(b["header"] + "\n")
                    en = b["en"] if b["en"] is not None else english.get((name, b["idx"]))
                    if en is not None:
                        w("EN: " + en + "\n")
                    w("ID: " + (b["idn"] or "") + "\n")
                w("\n")
        total += n
    print("split %d baris -> %d batch di %s" % (total, len(batches), BATCH))
    print("selesai terjemah: python tools/batch.py merge")


def cmd_merge(a):
    """
    Gabung seluruh batch kembali ke indonesian.txt.

    Hanya blok yang 'ID:'-nya terisi yang ditimpa, jadi batch yang belum
    dikerjakan tidak menghapus hasil yang sudah ada. Urutan dan header di
    indonesian.txt tetap dipertahankan persis.
    """
    master = parse_blocks(MASTER)
    if not master:
        raise SystemExit("indonesian.txt kosong atau tidak ada. Jalankan 'dump' dulu.")
    index = {(b["name"], b["idx"]): b for b in master}
    done = unknown = 0
    for f in sorted(os.listdir(BATCH)):
        if not f.endswith(".txt"):
            continue
        for b in parse_blocks(os.path.join(BATCH, f)):
            key = (b["name"], b["idx"])
            if key not in index:
                print("! blok tidak ada di indonesian.txt: %s #%d" % key)
                unknown += 1
                continue
            if b["idn"] and b["idn"].strip():
                index[key]["idn"] = b["idn"]
                done += 1

    with open(MASTER, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
        w = f.write
        w("; " + "=" * 76 + "\n")
        w("; Bully (PS2 / SLUS-212.69) - terjemahan Indonesia (HASIL)\n")
        w("; Aturan lengkap: TRANSLATE.md\n")
        w("; " + "=" * 76 + "\n\n")
        for b in master:
            w(b["header"] + "\n")
            w("ID: " + (b["idn"] or "") + "\n")
    print("merge: %d baris terisi dari batch, %d baris tak dikenal" % (done, unknown))


def cmd_status(a):
    """
    Tampilkan progres terjemahan per file.

    Membaca batch kalau ada (supaya progres terlihat sebelum merge), lalu
    membandingkan dengan indonesian.txt.
    """
    master = parse_blocks(MASTER)
    if not master:
        raise SystemExit("indonesian.txt kosong atau tidak ada. Jalankan 'dump' dulu.")
    done_map = {}
    for b in master:
        if b["idn"] and b["idn"].strip():
            done_map[(b["name"], b["idx"])] = True
    if os.path.isdir(BATCH):
        for f in sorted(os.listdir(BATCH)):
            if not f.endswith(".txt"):
                continue
            for b in parse_blocks(os.path.join(BATCH, f)):
                if b["idn"] and b["idn"].strip():
                    done_map[(b["name"], b["idx"])] = True

    per = {}
    for b in master:
        d, t = per.get(b["name"], (0, 0))
        per[b["name"]] = (d + (1 if (b["name"], b["idx"]) in done_map else 0), t + 1)

    done = len(done_map)
    print("%d / %d baris (%.1f%%)" % (done, len(master), 100.0 * done / len(master)))
    print("\n%-24s %7s %7s %8s" % ("FILE", "selesai", "total", "persen"))
    for name in sorted(per, key=lambda n: (-per[n][1], n)):
        d, t = per[name]
        print("%-24s %7d %7d %7.1f%%" % (name, d, t, 100.0 * d / t))


def main():
    """Titik masuk CLI: pilih subperintah split, merge, atau status."""
    ap = argparse.ArgumentParser(description="Bully PS2 batch helper")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("--max-lines", type=int, default=1200,
                   help="batas baris per batch (default 1200)")
    s.add_argument("--prio", action="store_true",
                   help="urutkan: menu, item/misi, dialog, kredit")
    sub.add_parser("merge")
    sub.add_parser("status")
    args = ap.parse_args()
    {"split": cmd_split, "merge": cmd_merge, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    main()
