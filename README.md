# Bully (PS2) — Terjemahan Teks Indonesia

Tool untuk menerjemahkan **seluruh teks** Bully PS2 (`SLUS-212.69`): menu,
percakapan/subtitle, nama item, misi, tips loading. Audio tetap Inggris
(suara ada di `AUDIO/PLAYLIST/SPEECH.BIN`, file terpisah).

Teks game ada di **dua tempat**, dan dua-duanya ditangani:

| Fase | Sumber | Baris | Tool |
|---|---|---|---|
| 1 | `CONFIG/TEXT/AMERICAN.{DIR,IMG}` — bank teks | **10.847** | `tools/bully_text.py` |
| 2 | `SCRIPTS/SCRIPTS.IMG` — teks di bytecode Lua | **27** | `tools/scripts_text.py` |

- **Aturan terjemahan untuk agent:** [`TRANSLATE.md`](TRANSLATE.md)
- **Prosedur kerja (kontrak batch):** [`RULES.md`](RULES.md)
- **Catatan kegagalan batch 1 & pencegahan:** [`NOTE.md`](NOTE.md)
- **Prompt siap pakai:** [`PROMPT.md`](PROMPT.md)
- **Cakupan teks (apa yang sudah & belum):** [`COVERAGE.md`](COVERAGE.md)

---

## ⚠️ Soal "Inggris pendek, Indonesia panjang"

Ini bagian yang perlu kamu tahu dulu, karena hitungan awal saya sempat salah.

`AMERICAN.IMG` asli = **353 blok × 2048 byte = 722.944 byte**. Terpakai
481.668 byte, jadi kelihatannya sisa 241.276 byte (33%). **Tapi sisa itu bukan
ruang kosong** — itu cuma ekor blok terakhir tiap file (218 file, tiap file
dibulatkan ke 2048). Buktinya: `sum(ceil(used/2048)) = 353` → **IMG asli sudah
100% terpakai**.

Tanpa langkah tambahan:

| | |
|---|---|
| ruang tambahan efektif | **0 byte** |
| teks boleh memanjang | **0%** |

Dan `AMERICAN.IMG` **tidak bisa membesar di tempat**, karena blok setelahnya
(7723) sudah dipakai `CONFIG/TIMECYCE.DAT`.

### Solusinya: `expand.py`

ISO ini punya lubang **~899 MB** (blok 95696–534938, isinya nol semua) bekas
data yang tidak dipakai. Game merakit nama file saat runtime
(`Config\%s` + `AMERICAN` + `%s%s.img`), jadi file dicari **lewat ISO9660
berdasarkan nama**, bukan LBA hardcoded. Karena itu `AMERICAN.IMG` boleh
dipindah ke lubang tersebut, asal record direktorinya diperbarui.

```
python tools/expand.py              # +2 MB -> kapasitas teks jadi ~717% ekstra
python tools/expand.py --mb 8       # kalau mau lebih lega lagi
```

Hasil uji di salinan ISO (bukan ISO asli):

| panjang teks | hasil |
|---|---|
| asli (x1) | muat |
| **x2** (2× panjang Inggris) | muat |
| **x3** | muat |
| **x5** | muat |
| x7 | muat |
| x8 | tidak muat |

Jadi setelah `expand`, teks Indonesia yang ~20–30% lebih panjang dari Inggris
**sangat aman** — bahkan 3× pun masih muat.

Tanpa `expand` masih bisa menerjemah, asalkan **total panjang tidak melebihi
aslinya** (`inject` akan menolak dan melaporkan berapa byte kelebihan).

---

## Alur kerja

```
python tools/expand.py          # 0. sekali saja: beri ruang teks (disarankan)
python tools/bully_text.py pull     # 1. ISO -> work/
python tools/bully_text.py dump     # 2. work/ -> text/english.txt + indonesian.txt
                                    # 3. isi baris "ID:" di indonesian.txt
python tools/bully_text.py inject   # 4. txt -> work/ (rebuild IMG + rebalance blok)
python tools/bully_text.py push     # 5. work/ -> ISO
python tools/bully_text.py verify   # 6. cek ISO vs txt
```

`pull` **hanya** mengambil `CONFIG/TEXT/AMERICAN.{DIR,IMG}` dari ISO. Kalau
`work/` sudah ada isinya, langkah ini boleh dilewati — tapi jalankan sekali di
awal supaya ada acuan.

### Fase 2: teks di dalam script

27 kalimat ditulis langsung di bytecode Lua, jadi tidak ada di bank teks.
Tool terpisah, bisa dikerjakan kapan saja:

```
python tools/scripts_text.py list      # lihat 27 baris + panjang aslinya
python tools/scripts_text.py pull      # ISO -> work/SCRIPTS.{DIR,IMG}
python tools/scripts_text.py dump      # -> text/scripts_english.txt
python tools/scripts_text.py check     # validasi mekanis
python tools/scripts_text.py inject    # tulis ke ISO
```

Batasnya beda dari fase 1: **terjemahan tidak boleh lebih panjang** dari teks
Inggris, karena bytecode Lua menyimpan offset absolut. Lebih pendek diisi spasi
otomatis; lebih panjang ditolak. Ukuran file tidak berubah, jadi fase 2 **tidak
perlu `expand.py`**. Detail: [`COVERAGE.md`](COVERAGE.md).

### Kerja bertahap (disarankan)

```
python tools/batch.py split --prio   # pecah per file, menu dulu
#  ...isi text/batch/indonesian_batch_1.txt, indonesian_batch_2.txt, dst...
python tools/batch.py check          # WAJIB: periksa struktur + tag + ASCII
python tools/batch.py case           # laporan kapitalisasi EYD (lunak)
python tools/batch.py case --write   # rapikan kapitalisasi di file batch
python tools/batch.py merge          # gabung ke indonesian.txt
python tools/batch.py status         # progres per file
python tools/bully_text.py inject
python tools/bully_text.py push
```

`check` sekarang juga memeriksa **struktur** (entri hilang, duplikat, `EN`
bergeser, header asing), bukan cuma tag dan ASCII. Kalau `check` keluar dengan
kode 1, jangan merge. Lihat [`NOTE.md`](NOTE.md) untuk alasannya.

`--prio` mengurutkan: `FRONTEND.bin` (menu/setting/save) → `GENERAL.bin`
(item/misi/pesan) → dialog misi → `CREDITS.bin`. Jadi hasil yang paling
kelihatan selesai dulu.

### Utilitas

```
python tools/bully_text.py stats              # progres + kapasitas per file
python tools/bully_text.py inject --dry-run   # validasi saja, tidak menulis
python tools/bully_text.py push --dry-run     # lihat offset tujuan, tidak menulis
python tools/bully_text.py restore            # balikin file teks ke versi asli
```

---

## Format txt

`text/english.txt` (bahan, jangan diubah) dan `text/indonesian.txt` (hasil)
memakai penanda yang sama:

```
>>> 1-02B_SUB.bin #0 id=0x011C392F max=43 tags=-
EN: Hey - you're the new kid!
ID: Hei - kau anak baru ya!
```

| bagian | arti |
|---|---|
| `>>>` | penanda file + nomor + id hash. **jangan diubah** |
| `EN:` | teks asli (acuan, hanya di `english.txt`) |
| `ID:` | **isi terjemahan di sini** |
| `max=` | perkiraan jatah wajar (panduan, bukan dinding keras) |
| `tags=` | tag yang wajib dipertahankan |

Aturan lengkap ada di [`TRANSLATE.md`](TRANSLATE.md). Ringkasnya:

- `ID:` kosong → pakai teks Inggris (boleh dicicil per batch)
- `ID: -` → string dikosongkan
- `\n` = newline asli, `\\` = backslash asli
- tag `~n~ ~i~ ~t~ ~R1~` dan semua simbol tombol wajib ada, jumlahnya sama
- `~i~ ~a~ ~f~ ~z~` adalah **variabel angka/nama**, bukan gaya teks
- baris `;` = komentar
- teks kembar otomatis ikut terjemahan yang sama (578 duplikat, hemat kerja)

---

## Keamanan

- `pull`/`push` hanya menyentuh **2 file** di dalam ISO, bukan menulis ulang ISO.
- **Backup ISO otomatis**: setiap perintah yang menulis ke ISO (`push`,
  `expand`, `restore`) menyalin ISO asli ke `backup/Bully.iso.original`
  lebih dulu — sekali saja, dan tidak menimpa backup yang sudah ada.
  Kalau ruang disk tidak cukup, proses dibatalkan sebelum ISO disentuh.
- Backup file teks: `backup/AMERICAN.{DIR,IMG}`.
- `inject` menolak jalan kalau: tag beda, huruf non-ASCII, id berubah, atau
  IMG meluap.
- Setelah `inject`, hasil dibaca ulang dan dibandingkan per entri.
- `push` memverifikasi ulang isi ISO setelah menulis.
- `restore` mengembalikan ISO ke versi asli (termasuk memindahkan IMG kembali
  ke blok 7370 kalau pernah di-`expand`).
- Rebuild dengan teks asli menghasilkan IMG **identik byte-per-byte** (diuji).
- `expand` hanya menulis ke blok yang isinya nol, dan memverifikasi semua teks
  tetap utuh setelah pemindahan.

---

## Format teknis

### AMERICAN.DIR
`N × 32 byte`: `u32 index`, `u32 blocks`, `char name[24]`
- `index` = **offset blok kumulatif** (bukan nomor urut)
- `blocks` = jumlah blok 2048 byte milik file itu
- urutan entri = urutan tata letak di IMG

### AMERICAN.IMG
Rangkaian blok 2048 byte, satu blok = satu paket teks:

```
0x00 u32 magic 0xABCD1234
0x04 u32 version 1
0x08 u32 0
0x0C u32 area_size    panjang area string (relatif ke 0x28)
0x10 u32 table_size   count * 8
0x14 u32 count
0x18 u32 type 2
0x1C u32 0
0x20 char tag[8] "BD"
0x28 area string: FF FF <teks> 00 <pad>, start kelipatan 4,
                  panjang entri = (floor((len+3)/4) + 1) * 4
     tabel: count × (u32 id, u32 offset), offset = posisi+1 rel. 0x28
```

`id` = hash teks asli (lookup key). **Tidak boleh diubah** — kalau diubah,
game tidak menemukan string-nya.

---

## Struktur folder

```
bully_text.py    tool utama: pull / dump / inject / push / verify / restore / stats
scripts_text.py  teks hardcoded di SCRIPTS.IMG: pull / dump / check / list / inject
expand.py        pindahkan IMG ke ruang kosong ISO + patch record ISO9660
batch.py         pecah & gabung indonesian.txt untuk kerja bertahap
test_check.py    uji regresi batch.py check (struktur, tag, EYD)
test_case.py     uji regresi batch.py case (aman menulis ke file)
test_minigame.py uji regresi deteksi kata minigame yang diterjemahkan
test_kata_ganti.py uji regresi aturan kau/kamu per jenis teks
test_tulis_batch.py uji regresi penulisan ulang batch (pembuka & tata letak utuh)
test_sinkron.py  uji regresi inject menolak work/ tak sinkron dengan ISO
selftest.py      uji 7 tahap di salinan ISO
text/english.txt        bahan fase 1 (teks Inggris asli, ber-penanda)
text/indonesian.txt     hasil fase 1 (siap inject)
text/scripts_english.txt bahan + hasil fase 2 (27 baris)
text/batch/             batch kerja: indonesian_batch_1..10.txt
work/            AMERICAN.{DIR,IMG} + SCRIPTS.{DIR,IMG} yang sedang dikerjakan
backup/          ISO asli + file teks asli (jangan dihapus)
```

---

## Catatan

- Font (`CONFIG/FONTS.BIN`, `TXD/FONTS.TXD`) ASCII murni → aman untuk Bahasa
  Indonesia tanpa glyph baru. Hindari huruf beraksen.
- Nama karakter & istilah khas (Jimmy, Bullworth, Derby, dll) dibiarkan atau
  mengikuti glosarium di `TRANSLATE.md`.
- Jangan jalankan game saat `push`/`expand`/`restore`.

---

## Status

- [x] Format teks di-reverse-engineer & tool dibuat
- [x] Rebuild identik byte-per-byte dengan asli
- [x] Kapasitas diuji (x3 muat setelah `expand`)
- [x] Uji end-to-end di salinan ISO (`tools/selftest.py`, 7 tahap)
- [x] Aturan terjemahan untuk agent (`TRANSLATE.md` + `PROMPT.md`)
- [x] Prosedur batch (`RULES.md`) + `batch.py check` untuk menilai hasil model lain
- [x] Cakupan teks dipetakan (`COVERAGE.md`): 10.847 baris di bank teks +
       **27 kalimat hardcoded** di script (bukan 11 — hasil pemilahan ulang)
- [x] Tool fase 2 (`scripts_text.py`) + uji alur di salinan kerja (lolos,
       hanya isi string yang berubah: 0 byte di luar area string)
- [x] **Batch 1 (FRONTEND, 725 baris) diterjemah & masuk ISO** — diverifikasi
       langsung dari ISO
- [x] `batch.py check` memeriksa struktur (entri hilang, duplikat, EN bergeser,
       header asing) + uji regresi permanen `tools/test_check.py` (8/8 lolos)
- [x] Kapitalisasi ikut EYD (`TRANSLATE.md` §2.6) + `batch.py case --write`
       + uji regresi permanen `tools/test_case.py` (9/9 lolos)
- [x] Deteksi kata minigame yang diterjemahkan (`CLASSENGLISH.bin`)
       + `tools/test_minigame.py` (5/5 lolos)
- [x] Aturan kata ganti berbasis jenis teks, bukan nama file
       + `tools/test_kata_ganti.py` (33/33 lolos, termasuk pesan sistem)
- [x] `inject` menolak `work/` yang tidak sinkron dengan ISO
       + `tools/test_sinkron.py` (3/3 lolos)
- [x] Catatan kegagalan & pencegahan: [`NOTE.md`](NOTE.md)
- [x] **Batch 2 (GENERAL, 1.200 baris) diterjemah & masuk ISO** — 1.147 terisi,
       53 kosong (38 nama diri, 14 tag/simbol, 1 nama internal). Diverifikasi
       langsung dari ISO: 1.147/1.147 cocok, 0 gagal.
- [x] **Batch 3 (GENERAL, 1.200 baris) diterjemah & masuk ISO** — 1.102 terisi,
       98 kosong (83 nama diri, 15 tag/angka). Diverifikasi langsung dari ISO:
       1.102/1.102 cocok, 0 gagal.
- [x] **Batch 4 (GENERAL, 933 baris) diterjemah & masuk ISO** — 881 terisi,
       52 kosong (semuanya nama diri/tag/angka). Diverifikasi langsung dari ISO:
       881/881 cocok, 0 gagal. Batch 1–3 dicek ulang: tetap utuh.
- [x] **Batch 5 (dialog Bab 1, 1.192 baris) diterjemah & masuk ISO** — 1.186
       terisi (99,5%), 6 kosong. 38 file dialog, 286 baris pakai `kau` dan
       **0** pakai `kamu`. Diverifikasi langsung dari ISO: 1.186/1.186 cocok.
- [x] **Normalisasi istilah b1–b5** — 30 baris: nama gerakan ke Indonesia
       (`Uppercut`→`Pukulan Naik`, `Headbutt`→`Sundulan`, `Sprint`→`Lari Cepat`),
       `Combo`→`Kombinasi` seragam, angka Romawi→Arab (`BAB II`→`BAB 2`),
       plus 4 kelalaian yang terbukti dari kembarannya. Diverifikasi dari ISO.
- [x] **Bug alat diperbaiki:** `label_pendek()` menghitung token `:` sebagai
       kata, sehingga label judul 4 kata dianggap 5 kata dan `case` salah
       mengecilkan kata depan. Uji regresi `test_case.py` bertambah 2 kasus.
- [x] **Batch 6 (sisa Bab 1 + dialog Bab 2, 1.103 baris) diterjemah & masuk
       ISO** — 1.100 terisi (99,7%), 3 kosong. 41 file, register `kau` 248 /
       `kamu` 9 / `aku` 185. Diverifikasi langsung dari ISO: 1.100/1.100 cocok,
       batch 1–5 tetap utuh (total 6.141/6.141).
- [x] **Celah kata ganti ditutup:** file misi memuat pesan sistem **dan**
       dialog, jadi aturan berbasis nama file tidak cukup. `jenis_baris()`
       mengenali pesan sistem dari pola `EN:` dan `check` melaporkan
       `kau_sistem`. 38 baris diperbaiki (9 di batch 5, 29 di batch 6);
       uji regresi `test_kata_ganti.py` bertambah 4 kasus (9/9).
- [x] **Ejaan baku:** `karnival` → `karnaval` (KBBI) di 21 baris lintas batch.
       `check` sekarang punya kategori `ejaan` untuk salah eja yang mirip kata
       baku.
- [x] **Gelar diterjemahkan** (`Mr.`→`Pak`, `Mrs.`→`Nyonya`, `Miss`/`Ms.`→
       `Nona`, `Dr.`→`Dokter`) di 28 baris; label nama pembicara tetap.
       `TRANSLATE.md` §2.4 dan `RULES.md` §3.5 diperbarui.
- [x] **Bug penulis batch diperbaiki:** `tulis_blocks()` kini hanya mengganti
       isi baris `ID:` dan mempertahankan pembuka, header, `EN:`, serta tata
       letak asli. Dulu pembuka bisa hilang (deteksi entri hilang mati) dan
       baris kosong pemisah ditambahkan ke semua batch (diff membengkak).
       Uji regresi `tools/test_tulis_batch.py` (8/8 lolos).
- [x] **Batch 7 (sisa Bab 2 + dialog Bab 3, 1.184 baris) diterjemah & masuk
       ISO** — 1.180 terisi (99,7%), 4 kosong (aslinya memang satu spasi).
       43 file, register `kau` 229 / `kamu` 47 / `aku` 219, tanpa `saya`/`anda`.
       Diverifikasi langsung dari ISO: 1.180/1.180 cocok, batch 1–6 tetap utuh
       (total 7.321/7.321).
- [x] **Celah kata ganti ditutup lagi (audit batch 7):** `PESAN_SISTEM` hanya
       mengenal 20 bentuk, sehingga 46 baris benar dilaporkan salah **dan** 13
       baris salah lolos. Pola diperluas memakai bentuk kalimat + aturan
       deklaratif (kalimat bertanya tidak pernah pesan sistem), supaya
       `You blew it Jimmy.` tetap dialog. 13 baris `kau`→`kamu`; uji
       `test_kata_ganti.py` bertambah 8 kasus (17/17 saat itu, kini 25/25).
- [x] **Normalisasi lintas batch:** `Makasih`→`Terima kasih`, `Mr. Big`→`Tuan
       Besar`, `Grottos and Gremlins`→`Grottos dan Gremlins` (4 baris),
       `ngomong-omong`→`omong-omong`, kapital awal `4-02_SUB #13`, dan
       `Apa masalahmu, sih?`→`Apa masalahmu?`. `makasih` masuk `NONBAKU`.
- [x] **Batch 8 (sisa Bab 3 + dialog Bab 4, 1.170 baris) diterjemah & masuk
       ISO** — 1.165 terisi (99,6%), 5 kosong (nama pembicara/placeholder).
       41 file, register `kau` 207 / `kamu` 28 / `aku` 196, tanpa `saya`/`anda`.
       Diverifikasi langsung dari ISO: 1.165/1.165 cocok, batch 1–7 tetap utuh
       (total 8.486/8.486).
- [x] **Audit batch 8:** `PESAN_SISTEM` diperluas untuk 7 bentuk pesan misi
       baru (`You are too far away…`, `You didn't reach…`, `You let too many…`,
       `You have the <barang>.`, `You've been spotted.`, `You do NOT/don't have
       permission…`), sehingga 9 baris `kamu` yang sudah benar tidak lagi
       dilaporkan salah. 8 koreksi makna/ragam: `Oh yeah they do` yang menjadi
       `Oh tidak`, `fearless leader` → `pemimpin pemberani`, `para gadis`,
       `di atas sini`, `Dah` nonbaku, kata sambung Inggris tertinggal, dan
       kapital lanjutan; plus koreksi kapital `4-02_SUB #13`.
       `test_kata_ganti.py` kini 25/25.
- [x] **Batch 9 (sisa Bab 5–6 + pelajaran kelas, 1.142 baris) diterjemah &
       masuk ISO** — 786 terisi (68,8%), 356 kosong: **340 kata minigame
       `CLASSENGLISH`** + 16 nama pembicara/placeholder. 32 file, register
       `kau` 163 / `kamu` 24 / `aku` 107, tanpa `saya`/`anda`. Diverifikasi
       langsung dari ISO: 786/786 cocok, batch 1–8 tetap utuh
       (total 9.272/9.272).
- [x] **Bug alat diperbaiki (audit batch 9):** `kata_minigame_salah()`
       menandai **semua** entri satu kata di file `CLASS*`, sehingga
       `CLASSART #25 Reversal → Serangan Balik` dilaporkan sebagai minigame
       rusak padahal label kemampuan memang harus diterjemahkan. Sekarang
       daftar katanya diambil dari `CLASSENGLISH.bin` (`kata_minigame()`).
       `test_minigame.py` bertambah 2 kasus (5/5).
- [x] **`PESAN_SISTEM` diperluas lagi** untuk 6 bentuk status misi pendek
       (`You have been expelled.`, `You've left …`, `You are falling behind.`,
       `You tagged …`, `You beat/didn't beat …score`, `Your Score`). Pola
       `You beat ` sengaja dibatasi ke `You beat [Nama]'s score`, karena
       `You beat them all in front of everybody.` adalah dialog.
       `test_kata_ganti.py` bertambah 8 kasus (33/33).
- [x] **63 koreksi audit batch 9** yang tidak bisa ditangkap `check`: salah
       makna (`You wish you'd done it yourself`, `Bring 'em on`, `next head of
       this school`), polaritas terbalik (`Why he should be head of the
       school!`), register (`terlihat` → `ketahuan`, `nongkrong`), istilah
       (`peeling kimia` → `kupasan kimia`, `reset` → `setel ulang`, `orang
       kedua` → `wakil`), kapital `Balai Kota`, dan 12 baris kosong yang
       ternyata dialog/label (termasuk `6-0_SUB #0`).
- [x] **Batch 10 (kredit + minigame, 998 baris) diterjemah & masuk ISO** —
       384 terisi (38,5%), 614 kosong: 573 nama/angka/nama perusahaan di
       `CREDITS.bin`, 21 nama pemain dodgeball, 11 string uji
       `TESTMISSIONLOG`, dan 9 placeholder/tag. 21 file, register `kau` 62 /
       `kamu` 18 / `aku` 19, tanpa `saya`/`anda`. Diverifikasi langsung dari
       ISO: 384/384 cocok, batch 1–9 tetap utuh (total **9.656/9.656**).
- [x] **26 koreksi audit batch 10** yang tidak bisa ditangkap `check`: tata
       bahasa (`Tetap di sisimu lapangan`, `Jangan kau kuasai bola`), istilah
       gulat (`Charge` → `Bertenaga`, `Pull Up` → `Tarik Berdiri`), glosarium
       (`terkapar` → `pingsan`), register pesan sistem (`Kau naik…` → `Kamu
       sudah maju…`, `Kau Lulus Kelas Ini` → `Kamu Lulus Kelas Ini`), dan
       jabatan kredit yang kehilangan kata (`Motion Capture Performed by`).
- [x] **Verifikasi ISO kini menangani escape:** batch menyimpan newline
       sebagai `\n`, `inject` membalikkannya lewat `unesc()`. Tanpa itu 70
       baris `CREDITS` terlihat "beda" padahal sama (NOTE.md #13).
- [x] **Fase 2 (27 kalimat hardcoded di `SCRIPTS.IMG`) diterjemah & masuk
       ISO** — 27/27 terisi. Batasnya bukan gaya tapi teknis: bytecode Lua
       memakai offset absolut, jadi terjemahan wajib <= panjang asli dan sisa
       ruang diisi spasi. Diverifikasi baca-ulang dari ISO: 27/27 cocok, fase 1
       tetap utuh (**9.656/9.656**), ukuran ISO tidak berubah.
- [x] **Bug offset inject fase 2 diperbaiki + uji regresi** — dulu menulis di
       `idx * 2048`, padahal `idx` blok relatif terhadap awal `SCRIPTS.IMG`
       (LBA 539.585). Akibatnya 4.188.160 byte pertama ISO tertimpa dan
       ISO9660 rusak. Sekarang `(lba_img + idx) * 2048`, dengan penjaga batas.
       `tools/test_scripts_offset.py` (9/9) mengunci rumusnya; ISO dipulihkan
       dari `backup/Bully.iso.original` lalu layout `expand` dipasang ulang
       (NOTE.md #14).
- [x] **Putaran bersih-bersih 8 baris** — tiga label hasil minigame
       (`Passed`/`Excellent`/`Perfect` → `Lulus`/`Luar Biasa`/`Sempurna`),
       onomatope `Hehe... boom!` → `Hehe... duar!` (dua file misi), dan dialog
       `Uh huh.` → `Iya.` (plus kalimat guru yang mengulangnya, `Apa? Iya
       apa?`), `O... K.` → `Oke...`. Nama geng (`Bullies`/`Preppies`/
       `Greasers`) sengaja tetap Inggris sebagai nama diri. Total **9.659**
       terisi; delapan barisnya diverifikasi baca-ulang dari ISO.
- [x] **`kata_minigame()` menyaring `isupper()`** — dari 155 entri satu kata
       di `CLASSENGLISH.bin`, 152 berhuruf besar semua (kosakata yang harus
       disusun) dan hanya 3 label layar yang campuran huruf. Tanpa saringan
       ini ketiga label itu selamanya dilaporkan "minigame rusak".
       `test_minigame.py` bertambah 2 kasus (7/7).
- [ ] Uji main di PCSX2 (belum pernah sama sekali)
