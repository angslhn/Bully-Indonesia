# -*- coding: utf-8 -*-
"""
expand: pindahkan AMERICAN.IMG ke ruang kosong ISO supaya kapasitas teks bisa besar.

Kenapa perlu:
    AMERICAN.IMG asli 353 blok (722.944 byte) dan blok tepat setelahnya sudah
    dipakai file lain (CONFIG/TIMECYCE.DAT), jadi IMG TIDAK bisa membesar di
    tempat. Sisa 241 KB di dalam IMG ternyata hanya ekor blok terakhir tiap
    file (sum(ceil(used/2048)) == 353), jadi ruang efektif tambahan cuma ~1,6%.

    ISO ini punya lubang besar ~899 MB (blok 95696..534938) yang isinya nol
    semua. Game merakit nama file saat runtime ("Config\\%s" + "AMERICAN" +
    "%s%s.img"), jadi pencarian file lewat ISO9660 (nama), bukan LBA hardcoded.
    Maka IMG boleh dipindah ke lubang itu asal record direktori ISO9660
    diperbarui.

Pemakaian:
    python tools/expand.py                 # +2 MB ruang teks
    python tools/expand.py --mb 8          # lebih lega
    python tools/expand.py --iso path.iso  # ISO lain (misal salinan uji)
"""
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bully_text as B

SECTOR = B.SECTOR


def find_record(iso, path):
    """
    Cari offset absolut record direktori ISO9660 untuk sebuah file.

    Mengembalikan (offset_record, lba, size). Offset record diperlukan karena
    di situlah LBA dan ukuran file tercatat dan harus ditulis ulang.
    """
    with open(iso, "rb") as f:
        f.seek(16 * SECTOR)
        pvd = f.read(SECTOR)
        ext = struct.unpack("<I", pvd[156 + 2:156 + 6])[0]
        size = struct.unpack("<I", pvd[156 + 10:156 + 14])[0]
        parts = [p for p in path.split("/") if p]
        for part in parts:
            base = ext * SECTOR
            f.seek(base)
            data = f.read(size)
            i = 0
            found = None
            while i < len(data):
                ln = data[i]
                if ln == 0:
                    i = (i // SECTOR + 1) * SECTOR
                    continue
                rec = data[i:i + ln]
                if ln < 34:
                    i += ln
                    continue
                name = rec[33:33 + rec[32]].decode("ascii", "replace").split(";")[0]
                if name.upper() == part.upper():
                    found = (struct.unpack("<I", rec[2:6])[0],
                             struct.unpack("<I", rec[10:14])[0],
                             base + i)
                    break
                i += ln
            if not found:
                raise SystemExit("record tidak ketemu: %s" % part)
            ext, size, rec_off = found
        return rec_off, ext, size


def patch_record(iso, rec_off, lba, size):
    """
    Tulis ulang LBA dan ukuran file pada record direktori ISO9660.

    ISO9660 menyimpan keduanya dua kali (little endian dan big endian), jadi
    kedua salinan harus diperbarui supaya konsisten.
    """
    with open(iso, "r+b") as f:
        f.seek(rec_off + 2)
        f.write(struct.pack("<I", lba) + struct.pack(">I", lba))
        f.write(struct.pack("<I", size) + struct.pack(">I", size))
        f.flush()
        os.fsync(f.fileno())


def find_free_run(iso, need_blocks, search_from=95696, search_to=534938):
    """
    Cari deretan blok yang seluruh isinya nol, cukup panjang untuk need_blocks.

    Hanya blok kosong yang dipakai, jadi data game yang masih hidup tidak
    mungkin tertimpa. Mengembalikan nomor blok awal, atau None kalau tidak ada.
    """
    with open(iso, "rb") as f:
        blk = search_from
        run_start = None
        while blk < search_to:
            f.seek(blk * SECTOR)
            chunk = f.read(SECTOR * min(256, search_to - blk))
            for k in range(0, len(chunk), SECTOR):
                empty = not any(chunk[k:k + SECTOR])
                if empty:
                    if run_start is None:
                        run_start = blk + k // SECTOR
                    if blk + k // SECTOR - run_start + 1 >= need_blocks:
                        return run_start
                else:
                    run_start = None
            blk += len(chunk) // SECTOR
    return None


def main():
    """
    Jalankan perluasan: bagi blok baru ke tiap file, tulis DIR + IMG,
    pindahkan IMG ke lubang kosong, lalu perbarui record direktori.

    Posisi asli dicatat sekali di backup/iso_layout.json supaya 'restore'
    tahu harus mengembalikan IMG ke blok berapa.
    """
    iso = r"C:\Users\Aang Solihin\Documents\PCSX2\games\Bully.iso"
    extra_mb = 2.0
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--iso" and i + 1 < len(argv):
            iso = argv[i + 1]
        elif a.startswith("--iso="):
            iso = a.split("=", 1)[1]
        elif a == "--mb" and i + 1 < len(argv):
            extra_mb = float(argv[i + 1])
        elif a.startswith("--mb="):
            extra_mb = float(a.split("=", 1)[1])

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    work = os.path.join(root, "work")
    backup = os.path.join(root, "backup")
    dirb = open(os.path.join(work, "AMERICAN.DIR"), "rb").read()
    imgb = open(os.path.join(work, "AMERICAN.IMG"), "rb").read()
    files = B.parse_img(dirb, imgb)

    # jaring pengaman: ISO asli disalin ke backup/ sebelum dipindah isinya
    B.ensure_iso_backup(iso, backup)

    rec_off, lba, size = find_record(iso, B.IMG_PATH)
    print("record AMERICAN.IMG di offset %d, LBA %d, size %d" % (rec_off, lba, size))

    # simpan posisi asli sekali saja, supaya 'restore' tahu harus kembali ke mana
    manifest = os.path.join(backup, "iso_layout.json")
    if not os.path.exists(manifest):
        os.makedirs(backup, exist_ok=True)
        json.dump({"iso": os.path.abspath(iso), "orig_lba": lba, "orig_size": size,
                   "rec_off": rec_off}, open(manifest, "w"), indent=2)
        print("manifest posisi asli -> %s" % manifest)
    else:
        print("catatan: manifest sudah ada (posisi asli tersimpan sebelumnya)")

    total_old = sum(f["blocks"] for f in files)
    extra_blocks = int(extra_mb * 1024 * 1024 / SECTOR)
    total_new = total_old + extra_blocks
    print("blok: %d -> %d (+%.1f MB)" % (total_old, total_new, extra_blocks * SECTOR / 1e6))

    new_lba = find_free_run(iso, total_new)
    if new_lba is None:
        raise SystemExit("tidak ada ruang kosong %d blok" % total_new)
    print("ruang kosong ditemukan mulai blok %d" % new_lba)

    # bagikan blok baru: tiap file dapat jatah proporsional terhadap panjang teks
    need = [B.need_blocks(f, [t for _h, t in f["ents"]])[0] for f in files]
    weights = [max(1, sum(len(t) for _h, t in f["ents"])) for f in files]
    wsum = float(sum(weights))
    blocks = [need[i] + int(extra_blocks * weights[i] / wsum) for i in range(len(files))]
    rest = total_new - sum(blocks)
    order = sorted(range(len(files)), key=lambda i: -weights[i])
    k = 0
    while rest > 0:
        blocks[order[k % len(order)]] += 1
        rest -= 1
        k += 1

    # rebuild DIR + IMG dengan kapasitas baru
    new_dir = bytearray(dirb)
    img = bytearray()
    cum = 0
    for i, f in enumerate(files):
        struct.pack_into("<II", new_dir, i * 32, cum, blocks[i])
        img += B.build_file(f, [t for _h, t in f["ents"]], blocks[i])
        cum += blocks[i]
    assert cum == total_new and len(img) == total_new * SECTOR

    open(os.path.join(work, "AMERICAN.DIR"), "wb").write(bytes(new_dir))
    open(os.path.join(work, "AMERICAN.IMG"), "wb").write(bytes(img))

    dir_lba, dir_size = B.iso_lookup(iso, B.DIR_PATH)
    if len(new_dir) != dir_size:
        raise SystemExit("ukuran DIR berubah (%d != %d)" % (len(new_dir), dir_size))

    with open(iso, "r+b") as f:
        # DIR ukurannya tetap -> tulis di tempatnya
        f.seek(dir_lba * SECTOR)
        f.write(bytes(new_dir))
        # IMG pindah ke ruang kosong
        f.seek(new_lba * SECTOR)
        f.write(bytes(img))
        f.flush()
        os.fsync(f.fileno())
    patch_record(iso, rec_off, new_lba, len(img))
    print("DIR ditulis di blok %d, IMG di blok %d (%d byte), record diperbarui"
          % (dir_lba, new_lba, len(img)))

    # verifikasi lewat pembacaan ISO9660
    dir2 = B.read_iso_file(iso, B.DIR_PATH)
    img2 = B.read_iso_file(iso, B.IMG_PATH)
    print("verifikasi DIR: %s | IMG: %s"
          % (dir2 == bytes(new_dir), img2 == bytes(img)))
    files2 = B.parse_img(dir2, img2)
    ok = all(a["name"] == b["name"] and [t for _h, t in a["ents"]] == [t for _h, t in b["ents"]]
             for a, b in zip(files, files2))
    print("verifikasi isi teks semua file: %s" % ok)
    if not ok:
        raise SystemExit("isi teks tidak konsisten!")

    print("\nkapasitas teks sekarang: %d byte (sebelumnya %d)"
          % (len(img), total_old * SECTOR))


if __name__ == "__main__":
    main()
