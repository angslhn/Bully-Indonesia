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
TAG_RE = re.compile(r"~[A-Za-z0-9_]+~")

# Kata depan (preposisi) dan kata sambung (konjungsi). Menurut EYD keduanya
# ditulis dengan huruf kecil, termasuk di tengah judul. Ini yang dipakai untuk
# memeriksa kapitalisasi terjemahan; sengaja TIDAK memuat kata seperti "ini",
# "itu", "akan", atau "juga", karena EYD tidak mewajibkan huruf kecil untuk
# kata tunjuk dan kata bantu.
KATA_FUNGSI = [
    # kata depan
    "di", "ke", "dari", "pada", "untuk", "dengan", "dalam", "oleh",
    "terhadap", "tentang", "antara", "tanpa", "bagi", "demi", "guna",
    "sampai", "hingga", "sejak", "selama", "menurut", "melalui", "sebagai",
    # kata sambung
    "dan", "atau", "yang", "tetapi", "tapi", "karena", "jika", "kalau",
    "saat", "ketika", "setelah", "sebelum", "serta", "bahwa", "agar",
    "supaya", "sehingga", "meskipun", "walaupun", "sebab",
]
KATA_FUNGSI_SET = set(KATA_FUNGSI)

# Kata majemuk: kata fungsi yang di sini BUKAN preposisi, melainkan bagian
# dari satu kata benda. "Celana Dalam" bukan "celana di dalam", jadi huruf
# kapitalnya tidak boleh dikecilkan.
KATA_MAJEMUK = {
    ("celana", "dalam"), ("pakaian", "dalam"), ("dalam", "negeri"),
    ("luar", "negeri"), ("dalam", "hati"), ("dalam", "pikiran"),
    ("ke", "luar"), ("di", "dalam"), ("oleh", "oleh"),
}

# Bentuk non-baku yang paling sering muncul kalau model "melunak" ke bahasa
# gaul. Hanya kata yang TIDAK ADA dalam bahasa Indonesia baku; kata baku
# seperti "sampai", "memang", "bikin", atau "anda" tidak boleh ada di sini.
NONBAKU = [
    "nggak", "ngga", "gak", "gimana", "gimane", "udah", "udh", "aja", "ajah",
    "dong", "banget", "bgt", "gue", "gw", "lu", "lo", "elu", "elo", "kalo",
    "gitu", "gini", "dibikin", "sampe", "emang", "udahan", "bener", "beneran",
    "tuh", "deh", "nih", "sih", "makasih",
]

# Ejaan yang tidak ada di KBBI beserta bentuk bakunya. Ini beda dari NONBAKU:
# NONBAKU itu bahasa gaul, ini murni salah eja yang sulit terlihat karena
# bentuknya mirip kata baku. 'karnival' dipakai sejak batch 1 dan baru
# ketahuan saat audit batch 6; KBBI menulis 'karnaval'.
EJAAN_SALAH = {
    "karnival": "karnaval",
}

# Pola PESAN SISTEM: kalimat pemberitahuan/sasaran misi yang ditujukan ke
# pemain, bukan ucapan tokoh. Register-nya 'kamu' (informasi), bukan 'kau'
# (percakapan) -- sama seperti menu.
#
# Kenapa perlu dipisahkan: jenis_file() hanya bisa membedakan berdasarkan
# nama file, padahal file misi (*_SUB.bin) berisi DUA jenis teks sekaligus:
#
#     1_11XP.bin  #11  Kamu sudah mengenai orang itu.   <- pesan sistem
#     1_S01.bin   #14  Kau cukup berguna, ya?           <- ucapan tokoh
#
# Keduanya di file yang sama. Tanpa pola ini, audit batch 6 melaporkan 9
# peringatan PALSU (pesan sistem dianggap dialog) sekaligus melewatkan 38
# baris yang benar-benar salah (pesan sistem ditulis 'kau').
#
# Pola ini diperluas saat audit batch 7. Daftar pertama hanya menangkap 20
# bentuk, padahal bahasa sistemnya jauh lebih banyak: 'You got the meat.',
# 'You knocked out Mr. Burton.', 'You were spotted.', 'You harassed Gary.',
# 'You missed ...', 'You ruined ...'. Akibatnya 13 baris yang benar-benar
# salah tetap lolos, dan 46 baris yang benar tetap dilaporkan sebagai
# 'kamu_dialog' -- dua-duanya salah.
#
# Cara memperluasnya TIDAK boleh asal tambah awalan 'You'. Banyak dialog
# juga diawali 'You' ("You're dead new kid, dead.", "You blew it Jimmy.").
# Karena itu polanya memakai BENTUK KALIMAT, bukan awalan:
#
#   pesan sistem  : pernyataan tentang tindakan/hasil pemain, tanpa menyapa
#                   lawan bicara. "You attacked Eunice." / "You were spotted."
#   ucapan tokoh  : menyapa, bertanya, memerintah, atau menilai lawan bicara.
#                   "You're dead new kid, dead." / "You blew it Jimmy."
#
# Pola di bawah sengaja TIDAK memuat '^You' sendirian, dan tidak memuat
# bentuk yang lazim dipakai berdialog ('You're ', 'You'll ', 'You know',
# 'You think', 'You want', 'You better', 'You and me', 'You can't reach').
#
# Tambahan audit batch 8: pesan misi juga memakai bentuk yang tidak ada di
# daftar pertama ('You are too far away to help the nerds.', 'You didn't
# reach the Observatory in time.', 'You let too many jocks escape.',
# 'You have the dress.', "You've been spotted.", 'You do NOT have
# permission to be here.'). Semuanya deklaratif dan memberi tahu status
# pemain, jadi masuk kategori sistem.
#
# 'You have the <kata>.' sengaja dibatasi sampai titik akhir supaya hanya
# menangkap kalimat pendek berisi status barang. Di seluruh bank teks pola
# ini hanya cocok 3 kali (gaun, parfum, kalung) -- semuanya pesan misi.
PESAN_SISTEM = re.compile(
    # --- perolehan & kehilangan barang ---
    r"^(Got the |You got the |You got [A-Z]|You got busted|"
    r"You have hit |You hit |You knocked out |You harassed |You angered |"
    r"You alerted |You missed |You ruined |You used the wrong |"
    r"You pissed off |You failed |You have the [a-z]+\.|"
    # --- kondisi & status pemain ---
    r"You were spotted|You were late |You ran from |You ran out of |"
    r"You lost |You are too far away|You didn't reach |You let too many |"
    r"You have lost |You left |You already have |You didn't take |"
    r"You did not |You're losing |You're supposed to |You shouldn't |"
    r"You've been spotted|You do NOT have permission|"
    r"You don't have permission|"
    # --- petunjuk & sasaran misi ---
    r"You can now buy |You can't buy |You can buy |You need |"
    r"You can fill up |You can restart |"
    # --- hadiah, tangkapan, kekerasan ---
    r"You've got a new |You've earned|You will now earn |"
    r"You were caught |You abandoned |You wandered |You attacked |"
    r"You were knocked out|You already hit |You have already hit |"
    r"You dropped |You've unlocked|You have unlocked|You were too violent|"
    r"You are not supposed to|You have gone far enough|"
    # --- tambahan audit batch 9 ---
    # Semua bentuk di bawah ini muncul SEKALI di seluruh bank teks dan
    # semuanya pesan status misi, bukan ucapan tokoh:
    #   'You have been expelled.'      (6_01, layar dikeluarkan)
    #   "You've left the school grounds."  (6_03, keluar area misi)
    #   'You are falling behind.'      (5_06, Russell tertinggal)
    #   'You tagged City Hall.'        (5_09, sasaran graffiti)
    #   'You beat/didn't beat Zoe's score.' + 'Your Score' (5_G5, papan skor)
    # 'You beat ' TIDAK boleh ditambahkan sendirian: 4-B2B_SUB.bin #4
    # ("You beat them all in front of everybody.") adalah ucapan tokoh.
    r"You have been expelled|You've left |You are falling behind|You tagged |"
    r"You beat [A-Z][a-z]+'s score|You didn't beat |Your [Ss]core)")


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


def baca_pembuka(path):
    """
    Ambil baris pembuka (komentar dan baris kosong) sebelum blok '>>>' pertama.

    Wajib dipertahankan saat menulis balik: baris komentar pertama memuat
    jumlah baris resmi batch, dan 'check' memakainya untuk mendeteksi entri
    yang HILANG. Tanpa ini, batch yang kehilangan entri tetap lolos
    pemeriksaan. Itu pernah terjadi: penulisan ulang membuang pembuka, lalu
    test_check gagal pada kasus 'entri hilang'.
    """
    pembuka = []
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        for line in fh:
            if line.startswith(">>>"):
                break
            pembuka.append(line)
    return "".join(pembuka)


def tulis_blocks(path, blocks):
    """
    Tulis ulang berkas batch dengan mengganti HANYA isi baris 'ID:'.

    Semua baris lain (pembuka, header '>>>', 'EN:', dan pemisah antar blok)
    ditulis kembali apa adanya. Ini penting karena tata letak antar batch
    tidak seragam: batch 1 dan 6 memakai baris kosong pemisah, batch 2-5
    tidak. Penulis lama menambahkan baris kosong ke semua batch, sehingga
    diff-nya membengkak ribuan baris padahal hanya puluhan ID yang berubah.

    Cara kerjanya: berkas asli dibaca baris demi baris; setiap kali bertemu
    baris 'ID:', nilainya diganti dengan ID dari blok yang bersesuaian
    (urutannya sama karena parse_blocks membaca berurutan).
    """
    with open(path, encoding="utf-8", errors="surrogateescape") as fh:
        baris_asli = fh.read().split("\n")

    out = []
    i = 0          # indeks blok
    sudah_header = False
    for baris in baris_asli:
        if baris.startswith(">>>"):
            sudah_header = True
            out.append(baris)
            continue
        if sudah_header and baris.startswith("ID:"):
            # ambil blok yang sesuai, lalu tulis ID-nya
            if i < len(blocks) and blocks[i]["idn"] is not None:
                out.append("ID: " + blocks[i]["idn"])
            else:
                out.append(baris)
            i += 1
            continue
        out.append(baris)

    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(out))


def load_english():
    """Peta (nama file, nomor) -> teks Inggris, dipakai sebagai acuan di batch."""
    if not os.path.exists(ENGLISH):
        return {}
    return {(b["name"], b["idx"]): b["en"] for b in parse_blocks(ENGLISH)}


def semua_kapital(teks):
    """True kalau seluruh huruf teks kapital (mis. 'SIMPAN', 'BAB II')."""
    huruf = [c for c in TAG_RE.sub("", teks or "") if c.isalpha()]
    return len(huruf) > 1 and all(c.isupper() for c in huruf)


# tanda yang mengakhiri kalimat: kata sesudahnya boleh (bahkan harus) kapital
AKHIR_KALIMAT = ".!?:-"


def jenis_file(nama):
    """
    Klasifikasi file berdasarkan keyakinan kita soal jenis teksnya.

    'dialog'  : file misi (*_SUB.bin, berawalan angka) -- isinya percakapan.
    'ui'      : FRONTEND.bin -- isinya menu dan pesan sistem.
    'campur'  : sisanya (GENERAL, CLASS*, CREDITS, minigame) -- TIDAK bisa
                diputuskan secara mekanis.

    Kenapa ini perlu: aturan lama menganggap semua file selain FRONTEND adalah
    dialog, lalu mewajibkan 'kau'. Itu melaporkan 155 peringatan PALSU di
    batch 2 dan 3 (69 + 86), dan setelah diperiksa satu per satu, nol di
    antaranya benar-benar salah.

    GENERAL.bin adalah buktinya: satu file berisi DUA register sekaligus.

        #1226  Kamu tertangkap.                    <- pesan sistem, 'kamu'
        #1362  Kau bajingan!                       <- teriakan NPC, 'kau'

    Keduanya benar. Tidak ada petunjuk mekanis (kutipan, panjang, tanda baca)
    yang bisa memisahkannya -- 63 dari 65 baris 'kau' di batch 3 berakhir
    tanda baca, sama seperti pesan sistem. Karena itu file campuran sengaja
    TIDAK diperiksa otomatis: lebih baik tidak memeriksa daripada menuduh
    yang benar sebagai salah.
    """
    nama = nama or ""
    if nama.endswith("_SUB.bin") or re.match(r"^\d[_\-]", nama):
        return "dialog"
    if nama == "FRONTEND.bin":
        return "ui"
    return "campur"


def jenis_baris(block):
    """
    Klasifikasi satu BARIS: 'sistem' (pesan sistem/sasaran misi) atau 'ucap'.

    jenis_file() hanya tahu nama file, padahal satu file misi memuat keduanya.
    Diperiksa dari teks INGGRIS, karena terjemahan sudah terlanjur salah --
    kalau diperiksa dari terjemahan, tidak ada lagi yang bisa dijadikan acuan.

    Hanya file 'dialog' yang dipisah begini. Di file 'campur' (GENERAL.bin)
    pola yang sama bisa berupa ucapan NPC, jadi di sana hasilnya selalu
    'ucap' -- lebih baik tidak memeriksa daripada menuduh yang benar.

    Dua saringan dipakai:

      1. POLA PESAN_SISTEM cocok dengan awal kalimatnya.
      2. Kalimatnya DEKLARATIF, bukan pertanyaan. Pesan sistem selalu
         memberi tahu, tidak pernah bertanya. Saringan ini menangkap kasus
         seperti 'Got the eggs, Hopkins?' yang awalannya sama dengan
         'Got the Candy.' tetapi sebenarnya ucapan tokoh.
    """
    if jenis_file(block.get("name")) != "dialog":
        return "ucap"
    en = (block.get("en") or "").strip()
    if "?" in en:
        return "ucap"
    if PESAN_SISTEM.match(en):
        return "sistem"
    return "ucap"


_KATA_MINIGAME = None


def kata_minigame():
    """
    Himpunan kata Inggris yang harus TETAP Inggris (huruf besar).

    Diambil dari CLASSENGLISH.bin: kosakata satu kata tanpa spasi yang
    ditulis HURUF BESAR SEMUA. Itu kata yang harus disusun pemain di kelas
    Bahasa Inggris, jadi tidak boleh diterjemahkan.

    Saringan `isupper()` bukan hiasan: dari 155 entri satu kata di file itu,
    152 berhuruf besar semua (ELM, SLIME, DAGGER) dan hanya tiga yang
    campuran huruf -- Passed, Excellent, Perfect. Ketiganya label hasil di
    layar (tetangganya `~s~ Delete` dan `~x~ Select`), bukan kata yang
    disusun, jadi justru harus diterjemahkan. Tanpa saringan ini ketiganya
    dilaporkan sebagai minigame rusak dan tidak pernah bisa dirapikan.
    """
    global _KATA_MINIGAME
    if _KATA_MINIGAME is None:
        _KATA_MINIGAME = set()
        for b in parse_blocks(ENGLISH):
            if b["name"] != "CLASSENGLISH.bin":
                continue
            en = (b["en"] or "").strip()
            if en and " " not in en and en.isalpha() and en.isupper():
                _KATA_MINIGAME.add(en)
    return _KATA_MINIGAME


def kata_minigame_salah(block):
    """
    True kalau entri ini kata minigame Inggris yang DITERJEMAHKAN.

    Di CLASSENGLISH.bin pemain diminta menyusun kata bahasa Inggris, jadi
    kata seperti ELM, SLIME, SMILES harus tetap Inggris. Kalau ID: diisi
    teks lain, minigame-nya rusak. Ini pernah nyaris terjadi di batch 9.

    Pemeriksaannya memakai DAFTAR KATA, bukan nama file. Versi pertama
    menandai SEMUA entri satu kata di file CLASS*, dan itu salah: di
    CLASSART.bin satu kata berarti label kemampuan ('Exploder', 'Freeze',
    'Reversal'), bukan kata yang harus disusun. Akibatnya 'Reversal ->
    Serangan Balik' dilaporkan sebagai minigame rusak padahal justru harus
    diterjemahkan. Sekarang yang ditandai hanya kata yang benar-benar ada
    di kosakata CLASSENGLISH.bin.
    """
    en = (block["en"] or "").strip()
    idn = (block["idn"] or "").strip()
    if not en or not idn or idn == en:
        return False
    if " " in en or not en.isalpha():
        return False
    return en.upper() in kata_minigame()


def label_pendek(teks):
    """
    True kalau teks ini label/judul pendek, bukan kalimat.

    Dipakai untuk membebaskan label menu dari aturan EYD: "Masuk Tanpa Izin"
    dan "Tidak Ada Gambar Tersedia" adalah judul, bukan kalimat, jadi Title
    Case di dalamnya sah. Batasnya: paling banyak 4 kata DAN tidak memuat
    tanda baca akhir kalimat.
    """
    bersih = TAG_RE.sub(" ", teks or "").strip()
    if not bersih:
        return True
    if any(c in bersih for c in ".!?"):
        return False
    # Tanda baca berdiri sendiri (mis. ':' pada "Musim Panas Tanpa Akhir : ~a~")
    # BUKAN kata. Dulu token itu ikut dihitung, sehingga label 4 kata dianggap
    # 5 kata, lolos dari pengecualian, lalu kata fungsinya "diperbaiki" padahal
    # judul. Hitung hanya token yang memuat huruf.
    kata = [w for w in bersih.split() if any(c.isalpha() for c in w)]
    return len(kata) <= 4


def kata_bermasalah_eyd(teks):
    """
    Kembalikan kata fungsi yang salah kapital di tengah kalimat, menurut EYD.

    Aturan yang dipakai:
      - teks KAPITAL SEMUA dilewati: itu desain UI, bukan kalimat;
      - label pendek (<= 4 kata, tanpa tanda baca kalimat) dilewati: itu judul
        menu, dan EYD tidak mengikat judul;
      - kata pertama teks boleh kapital;
      - kata setelah tag yang memulai baris baru (mis. ~n~) boleh kapital;
      - kata setelah tanda akhir kalimat (. ! ? : -) boleh kapital;
      - selebihnya, kata depan dan kata sambung wajib huruf kecil.

    Pemeriksaan batas kalimat itu penting: tanpa itu, "Kau tahu apa yang
    keren? Kalau kau melempar..." akan salah ditandai, karena 'Kalau'
    memang harus kapital sebagai awal kalimat baru.

    Sengaja mengembalikan daftar kata, bukan bool, supaya laporan bisa
    menyebut kata mana yang salah dan alat perbaikan bisa memakainya.
    """
    if not teks or semua_kapital(teks):
        return []
    if label_pendek(teks):
        return []
    salah = []
    # tag seperti ~n~ memulai baris baru, jadi kata sesudahnya boleh kapital
    for segmen in re.split(r"~[A-Za-z0-9_]+~", teks):
        kata = segmen.split()
        awal_segmen = True
        for i, w in enumerate(kata):
            if awal_segmen:
                # kata pertama segmen selalu boleh kapital
                awal_segmen = False
                if w and w[-1] in AKHIR_KALIMAT:
                    awal_segmen = True
                continue
            bersih = re.sub(r"[^A-Za-z]", "", w)
            if bersih and bersih.lower() in KATA_FUNGSI_SET and bersih[0].isupper():
                # lewati kalau ini bagian kata majemuk (mis. "Celana Dalam")
                sebelum = re.sub(r"[^A-Za-z]", "", kata[i - 1]).lower()
                sesudah = re.sub(r"[^A-Za-z]", "", kata[i + 1]).lower() if i + 1 < len(kata) else ""
                if (sebelum, bersih.lower()) in KATA_MAJEMUK or \
                        (bersih.lower(), sesudah) in KATA_MAJEMUK:
                    pass
                else:
                    salah.append(w)
            # kata berikutnya boleh kapital kalau kata ini mengakhiri kalimat
            if w and w[-1] in AKHIR_KALIMAT:
                awal_segmen = True
    return salah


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
        p = os.path.join(BATCH, "indonesian_batch_%d.txt" % i)
        n = sum(len(c) for _name, c in batch)
        with open(p, "w", encoding="utf-8", errors="surrogateescape", newline="\n") as f:
            w = f.write
            w("; indonesian_batch_%d - %d baris - file: %s\n"
              % (i, n, ", ".join(name for name, _c in batch)))
            w("; Baca RULES.md dulu. Aturan lengkap: TRANSLATE.md.\n")
            w("; Isi HANYA baris 'ID:'. '>>>' dan 'EN:' jangan diubah.\n")
            w("; 'ID:' kosong = tetap teks Inggris. 'EN:' hanya acuan baca.\n")
            w("; Tag ~n~ ~i~ ~t~ ~R1~ dan simbol tombol WAJIB dipertahankan.\n")
            w("; Selesai: serahkan file ini apa adanya ke penggabung.\n\n")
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
    print("nama file: indonesian_batch_1.txt .. indonesian_batch_%d.txt" % len(batches))
    print("gabung: python tools/batch.py merge")


def perbaiki_eyd(teks):
    """
    Kecilkan kata depan/sambung yang salah kapital, tanpa menyentuh yang lain.

    Memakai aturan yang SAMA dengan kata_bermasalah_eyd: kata pertama teks,
    kata setelah tag baris baru, dan kata setelah tanda akhir kalimat tidak
    disentuh. Kalau keduanya berbeda pendapat, hasil perbaikan bisa lebih
    rusak daripada aslinya.

    Mengembalikan teks baru. Kalau tidak ada yang perlu diperbaiki, hasilnya
    sama persis dengan masukan (termasuk spasi dan tag).
    """
    if not teks or semua_kapital(teks):
        return teks
    if label_pendek(teks):
        return teks
    # pisahkan berdasarkan tag, perbaiki tiap segmen, lalu sambung lagi
    bagian = re.split(r"(~[A-Za-z0-9_]+~)", teks)
    for i, seg in enumerate(bagian):
        if TAG_RE.fullmatch(seg or ""):
            continue
        kata = seg.split(" ")
        awal_segmen = True
        for j, w in enumerate(kata):
            if not w:
                continue
            if awal_segmen:
                awal_segmen = False
                if w[-1] in AKHIR_KALIMAT:
                    awal_segmen = True
                continue
            bersih = re.sub(r"[^A-Za-z]", "", w)
            if bersih and bersih.lower() in KATA_FUNGSI_SET and bersih[0].isupper():
                # lewati kata majemuk, sama seperti di kata_bermasalah_eyd
                sebelum = re.sub(r"[^A-Za-z]", "", kata[j - 1]).lower()
                sesudah = re.sub(r"[^A-Za-z]", "", kata[j + 1]).lower() if j + 1 < len(kata) else ""
                if (sebelum, bersih.lower()) in KATA_MAJEMUK or \
                        (bersih.lower(), sesudah) in KATA_MAJEMUK:
                    pass
                else:
                    # kecilkan hanya huruf pertama, sisanya biarkan
                    pos = w.index(bersih[0])
                    kata[j] = w[:pos] + w[pos].lower() + w[pos + 1:]
            if w[-1] in AKHIR_KALIMAT:
                awal_segmen = True
        bagian[i] = " ".join(kata)
    return "".join(bagian)


def cmd_case(a):
    """
    Laporkan (dan opsional perbaiki) kapitalisasi kata fungsi menurut EYD.

    Tanpa --write hanya melapor. Dengan --write, baris 'ID:' diperbaiki di
    tempat; header, 'EN:', urutan, dan jumlah blok tidak disentuh, jadi aman
    dijalankan berkali-kali (idempoten).
    """
    targets = [a.file] if a.file else [
        os.path.join(BATCH, f) for f in sorted(os.listdir(BATCH))
        if f.endswith(".txt")] if os.path.isdir(BATCH) else []
    if not targets:
        raise SystemExit("tidak ada batch. Jalankan 'split' dulu.")

    total = 0
    for path in targets:
        baris = open(path, encoding="utf-8",
                     errors="surrogateescape").read().split("\n")
        kena = 0
        for i, line in enumerate(baris):
            if not line.startswith("ID:"):
                continue
            isi = line[3:][1:] if line[3:4] == " " else line[3:]
            if not kata_bermasalah_eyd(isi):
                continue
            kena += 1
            if a.write:
                baris[i] = "ID: " + perbaiki_eyd(isi)
            elif kena <= 5:
                print("  %-22s %s" % (os.path.basename(path), isi[:88]))
        if kena:
            print("%-24s %d baris ID: perlu diperbaiki" % (os.path.basename(path), kena))
        if a.write and kena:
            open(path, "w", encoding="utf-8", errors="surrogateescape",
                 newline="\n").write("\n".join(baris))
        total += kena
    print("-" * 78)
    print("TOTAL: %d baris %s" % (total, "diperbaiki" if a.write else "perlu diperbaiki"))
    if total and not a.write:
        print("jalankan dengan --write untuk memperbaiki")


def cmd_check(a):
    """
    Periksa satu atau semua batch tanpa menggabungkannya.

    Ini yang dipakai untuk menilai hasil agent lain: laporan berupa angka dan
    nomor baris saja, jadi tidak perlu membaca ulang seluruh isi teks. Yang
    diperiksa: STRUKTUR (header asing, duplikat, entri hilang, EN bergeser),
    tag, huruf non-ASCII, kata ganti, bentuk non-baku, dan teks yang masih
    kosong.

    Pemeriksaan struktur itu penting: batch yang kehilangan entri tetap bisa
    punya tag dan ASCII yang benar, tapi nomor urutnya sudah bergeser dan
    terjemahan menempel di entri yang salah. Itu pernah terjadi dan lolos.

    Keluar dengan kode 1 kalau ada masalah keras, supaya bisa dipakai di skrip
    otomatis.
    """
    english = load_english()
    targets = []
    if a.file:
        targets = [a.file]
    else:
        if not os.path.isdir(BATCH):
            raise SystemExit("folder batch belum ada. Jalankan 'split' dulu.")
        targets = [os.path.join(BATCH, f) for f in sorted(os.listdir(BATCH))
                   if f.endswith(".txt")]

    # urutan resmi seluruh entri, dipakai untuk memeriksa STRUKTUR batch.
    # Tanpa ini, batch yang kehilangan entri tetap lolos: tag dan ASCII-nya
    # benar, tapi nomor urutnya sudah bergeser dan terjemahan menempel di
    # entri yang salah.
    eng_order = [(b["name"], b["idx"]) for b in parse_blocks(ENGLISH)]
    eng_pos = {k: i for i, k in enumerate(eng_order)}
    eng_en = {(b["name"], b["idx"]): b["en"] for b in parse_blocks(ENGLISH)}
    total_rows = total_done = total_bad = 0
    all_lines = []
    for path in targets:
        blocks = parse_blocks(path)
        name = os.path.basename(path)
        done = bad_tag = bad_ascii = empty = 0
        soft = {"kamu_dialog": [], "kau_menu": [], "kau_sistem": [], "nonbaku": [],
                "panjang": [], "eyd": [], "minigame": [], "ejaan": []}
        unknown = dup = shifted = 0
        seen = set()
        posisi = []
        for b in blocks:
            key = (b["name"], b["idx"])
            # --- pemeriksaan struktur: header harus ada di english.txt ---
            if key not in eng_pos:
                unknown += 1
                all_lines.append("  [HEADER] %s #%d tidak ada di english.txt"
                                 % (b["name"], b["idx"]))
            else:
                posisi.append(eng_pos[key])
                # EN harus sama dengan acuan asli
                if b["en"] is not None and b["en"] != eng_en.get(key):
                    shifted += 1
                    all_lines.append(
                        "  [EN-BERGESER] %s #%d: EN tidak cocok dengan id-nya"
                        % (b["name"], b["idx"]))
            if key in seen:
                dup += 1
                all_lines.append("  [DUP] %s #%d muncul dua kali"
                                 % (b["name"], b["idx"]))
            seen.add(key)
        # --- deteksi entri HILANG ---
        # Batch mencatat jumlah barisnya di baris komentar pertama, mis.
        #   ; indonesian_batch_2 - 1200 baris - file: GENERAL.bin
        # Jumlah itu jadi acuan: kalau blok yang terbaca lebih sedikit, ada
        # entri yang terhapus. Pemeriksaan ini tidak bisa dikelabui dengan
        # memindahkan nomor urut, dan tetap berlaku untuk batch yang isinya
        # hanya sebagian file (posisi memang melompat antar file).
        harap = None
        try:
            with open(path, encoding="utf-8", errors="surrogateescape") as fh:
                for line in fh:
                    m = re.match(r";\s+\S+\s+-\s+(\d+)\s+baris", line)
                    if m:
                        harap = int(m.group(1))
                    if line.startswith(">>>"):
                        break
        except OSError:
            pass
        hilang = 0
        if harap is not None and harap != len(blocks):
            hilang = abs(harap - len(blocks))
            all_lines.append(
                "  [HILANG] %s: %d entri %s (header bilang %d, terbaca %d)"
                % (name, hilang, "hilang" if harap > len(blocks) else "berlebih",
                   harap, len(blocks)))
        for b in blocks:
            key = (b["name"], b["idx"])
            en = english.get(key, b["en"] or "")
            tr = b["idn"] or ""
            if not tr.strip():
                empty += 1
                continue
            done += 1
            if sorted(TAG_RE.findall(tr)) != sorted(TAG_RE.findall(en)):
                bad_tag += 1
                all_lines.append("  [TAG] %s #%d" % (b["name"], b["idx"]))
            if any(ord(c) > 127 for c in tr):
                bad_ascii += 1
                all_lines.append("  [ASCII] %s #%d" % (b["name"], b["idx"]))
            for w in NONBAKU:
                if re.search(r"\b" + re.escape(w) + r"\b", tr, re.I):
                    soft["nonbaku"].append("%s #%d: %s" % (b["name"], b["idx"], w))
                    break
            # Kata ganti: 'kau' untuk dialog, 'kamu' untuk menu/informasi.
            #
            # Aturan lama memakai NAMA FILE (FRONTEND = menu, sisanya dialog).
            # Itu salah: GENERAL.bin berisi CAMPURAN. Di batch 2 dan 3 aturan
            # itu melaporkan 155 peringatan palsu -- 69 + 86 -- dan setelah
            # diperiksa satu per satu, NOL di antaranya benar-benar salah.
            #
            # Karena itu pemeriksaan hanya dilakukan pada file yang jenisnya
            # pasti. File campuran dilewati; lihat jenis_file().
            #
            # Satu celah lagi ditutup di sini: file dialog pun memuat pesan
            # sistem, dan pesan sistem memakai 'kamu'. Tanpa jenis_baris(),
            # 9 baris pesan sistem di 1_11XP.bin dilaporkan sebagai salah
            # (padahal benar) dan 38 baris yang BENAR-BENAR salah di batch 6
            # lolos tanpa peringatan. Lihat jenis_baris().
            jenis = jenis_file(b["name"])
            baris = jenis_baris(b)
            if baris == "sistem":
                if re.search(r"\bkau\b", tr, re.I):
                    soft["kau_sistem"].append("%s #%d" % (b["name"], b["idx"]))
            elif jenis == "dialog" and re.search(r"\bkamu\b", tr, re.I):
                soft["kamu_dialog"].append("%s #%d" % (b["name"], b["idx"]))
            elif jenis == "ui" and re.search(r"\bkau\b", tr, re.I):
                soft["kau_menu"].append("%s #%d" % (b["name"], b["idx"]))
            for salah, benar in EJAAN_SALAH.items():
                if re.search(r"\b" + salah + r"\b", tr, re.I):
                    soft["ejaan"].append("%s #%d: %s -> %s"
                                         % (b["name"], b["idx"], salah, benar))
            if en and len(tr) > len(en) * 1.6:
                soft["panjang"].append("%s #%d (%d->%d)"
                                       % (b["name"], b["idx"], len(en), len(tr)))
            # kata minigame Inggris yang diterjemahkan -> minigame rusak
            if kata_minigame_salah(b):
                soft["minigame"].append("%s #%d: %s -> %s"
                                        % (b["name"], b["idx"], en[:20], tr[:20]))
            # kapitalisasi EYD: kata depan/sambung huruf kecil di tengah kalimat
            salah_eyd = kata_bermasalah_eyd(tr)
            if salah_eyd:
                soft["eyd"].append("%s #%d: %s"
                                   % (b["name"], b["idx"], ", ".join(salah_eyd)))

        total_rows += len(blocks)
        total_done += done
        total_bad += bad_tag + bad_ascii + unknown + dup + shifted + hilang
        pct = 100.0 * done / len(blocks) if blocks else 0
        print("%-24s %5d baris  terisi %4d (%5.1f%%)  tag_salah %d  nonascii %d"
              % (name, len(blocks), done, pct, bad_tag, bad_ascii))
        if unknown or dup or shifted or hilang:
            print("   %-12s header_asing %d  duplikat %d  en_bergeser %d  hilang %d"
                  % ("STRUKTUR", unknown, dup, shifted, hilang))
        for label, items in soft.items():
            if items:
                print("   %-12s %d  contoh: %s" % (label, len(items), items[0]))
        if empty:
            print("   %-12s %d baris masih kosong (akan pakai teks Inggris)" % ("kosong", empty))

    print("-" * 78)
    print("TOTAL: %d baris, %d terisi, masalah keras: %d" % (total_rows, total_done, total_bad))
    if all_lines:
        print("MASALAH KERAS (harus diperbaiki):")
        for line in all_lines[:40]:
            print(line)
        if len(all_lines) > 40:
            print("  ... dan %d lagi" % (len(all_lines) - 40))
    if total_bad:
        raise SystemExit("batch bermasalah, jangan digabung dulu")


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
    c = sub.add_parser("check")
    c.add_argument("file", nargs="?", default=None,
                   help="satu file batch; kosong = semua batch")
    k = sub.add_parser("case")
    k.add_argument("file", nargs="?", default=None,
                   help="satu file batch; kosong = semua batch")
    k.add_argument("--write", action="store_true",
                   help="perbaiki langsung di file (default: hanya lapor)")
    sub.add_parser("merge")
    sub.add_parser("status")
    args = ap.parse_args()
    {"split": cmd_split, "merge": cmd_merge, "status": cmd_status,
     "check": cmd_check, "case": cmd_case}[args.cmd](args)


if __name__ == "__main__":
    main()
