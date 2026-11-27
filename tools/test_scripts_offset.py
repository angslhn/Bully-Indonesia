# -*- coding: utf-8 -*-
"""
Uji regresi offset tulis fase 2 (tools/scripts_text.py).

Latar belakang: inject fase 2 pernah menulis di offset 0 karena memakai
idx blok SCRIPTS.IMG apa adanya, padahal IMG berada jauh di dalam ISO.
Akibatnya 4.188.160 byte pertama ISO tertimpa dan ISO9660 rusak
(NOTE.md #14). Uji ini mengunci rumusnya supaya tidak terulang.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scripts_text as S

SEC = S.B.SECTOR

GAGAL = []


def cek(nama, dapat, harap):
    if dapat != harap:
        GAGAL.append("%s: dapat %r, harap %r" % (nama, dapat, harap))


# 1. file pertama IMG tidak boleh mendarat di awal ISO
cek("idx 0 bukan 0", S.offset_tulis(539585, 0), 539585 * SEC)
cek("idx 0 != idx*SECTOR", S.offset_tulis(539585, 0) == 0, False)

# 2. selisih antar file tepat satu blok
cek("selisih 3 blok",
    S.offset_tulis(539585, 3) - S.offset_tulis(539585, 0),
    3 * SEC)

# 3. LBA 0 dianggap tidak masuk akal (ditolak di cmd_inject)
cek("lba 0 tetap 0", S.offset_tulis(0, 0), 0)

# 4. batas potongan file
cek("dalam batas", S.potong_dalam_batas(3, 5, 15), True)
cek("pas di ujung", S.potong_dalam_batas(10, 5, 15), True)
cek("lewat satu blok", S.potong_dalam_batas(10, 6, 15), False)
cek("idx negatif", S.potong_dalam_batas(-1, 1, 15), False)
cek("blok nol", S.potong_dalam_batas(0, 0, 15), False)

if GAGAL:
    print("GAGAL %d:" % len(GAGAL))
    for g in GAGAL:
        print("   " + g)
    raise SystemExit(1)
print("SEMUA UJI LOLOS (%d kasus)" % 9)
