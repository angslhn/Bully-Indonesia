# NOTE.md — Catatan kegagalan batch 1 & pencegahan untuk batch berikutnya

Dokumen ini untuk **penggabung** (agent di sesi ini) dan **penerjemah** (model
lain). Isinya bukan teori: semua yang tertulis di sini benar-benar terjadi di
batch 1 dan sempat masuk ke ISO.

Baca ini sebelum mengerjakan batch 2.

> Uji regresinya ada di `tools/test_check.py`. Jalankan kapan saja untuk
> memastikan `batch.py check` masih menangkap keenam jenis kerusakan di bawah.
> Hasil terakhir: **8/8 lolos**.

---

## 1. Ringkasan: apa yang terjadi

Batch 1 (FRONTEND, 725 baris) dikerjakan model lain dan hasilnya **tampak
beres**: semua 725 baris `ID:` terisi, tidak ada error. Kenyataannya rusak di
tiga lapis.

| # | Kerusakan | Akibat kalau lolos | Ketahuan dari |
|---|---|---|---|
| 1 | 111 entri **hilang**, 12 entri terjemahannya **menempel di entri salah** | menu berisi teks yang tidak nyambung | jumlah `>>>` 614, bukan 725 |
| 2 | 4 baris mengandung `®`, 2 baris kehilangan `~nbsp~` | karakter tidak tampil / tata letak rusak | `batch.py check` |
| 3 | `work/AMERICAN.IMG` sudah tercemar terjemahan lama | inject memakai acuan yang salah | `inject` melaporkan 460, bukan 684 |
| 4 | `label_pendek()` menghitung token `:` sebagai kata | label judul 4 kata dianggap 5 kata, lalu `case` "memperbaiki" kata depan yang sudah benar (`Musim Panas Tanpa Akhir : ~a~` → `Tanpa` dikecilkan) | `case` melaporkan 1 baris padahal teksnya sudah benar |
| 5 | Pemeriksaan kata ganti hanya memakai **nama file**, padahal file misi (`*_SUB.bin`) memuat pesan sistem **dan** dialog | 9 baris benar dilaporkan salah, **38 baris salah lolos** (`Kau menyerang Eunice.` seharusnya `Kamu menyerang Eunice.`) | audit batch 6, `kau_sistem` 0 |
| 6 | Skrip sekali pakai menulis ulang batch hanya dari daftar blok, membuang baris komentar pembuka | deteksi entri HILANG kehilangan acuan; percobaan perbaikan berikutnya menghapus **entri pertama** batch | `test_check` gagal pada kasus "entri hilang" |
| 7 | Penulis batch menambahkan baris kosong pemisah ke semua batch, padahal tata letaknya tidak seragam | diff batch 2–5 membengkak 3.600 baris padahal hanya 48 ID berubah | `git diff --numstat` |
| 8 | `PESAN_SISTEM` hanya mengenal 20 bentuk pesan sistem, lalu diperluas dengan menambah awalan `You` — terlalu sempit **dan** terlalu luas sekaligus | 46 baris benar dilaporkan salah, **13 baris salah lolos** (`Kau terlihat.`), dan `You blew it Jimmy.` nyaris dianggap pesan sistem | audit batch 7; `test_kata_ganti` kasus 10–12 |
| 9 | `PESAN_SISTEM` belum mengenal pesan misi bentuk panjang (`You are too far away…`, `You didn't reach…`, `You let too many…`, `You have the <barang>.`, `You've been spotted.`, `You do NOT have permission…`) | 9 pesan sistem di batch 8 sudah memakai `kamu`, tapi dilaporkan sebagai `kamu_dialog` | audit batch 8; `test_kata_ganti` kasus 13–14 |
| 10 | `check` hanya memeriksa struktur, tag, dan ejaan — **bukan makna** | 8 baris batch 8 lolos `check` padahal salah arti atau kaku (`Oh yeah they do` → `Oh tidak`, `fearless leader` → `pemimpin tak takut`, `Dah` nonbaku) | audit manual batch 8 |
| 11 | `kata_minigame_salah()` menandai **semua** entri satu kata di file `CLASS*` | `CLASSART.bin #25 Reversal → Serangan Balik` dilaporkan sebagai minigame rusak, padahal itu label kemampuan yang **harus** diterjemahkan; 10 label `CLASSART` lain ikut terbengkalai | audit batch 9; `test_minigame` kasus 4 |
| 12 | `PESAN_SISTEM` belum mengenal pesan status misi bentuk pendek (`You have been expelled.`, `You've left …`, `You are falling behind.`, `You tagged …`, `You beat/didn't beat …score`, `Your Score`) | 6 baris batch 9 yang sudah memakai `kamu` dilaporkan `kamu_dialog`, dan 1 baris (`You've left the school grounds.`) masih `kau` tapi lolos | audit batch 9; `test_kata_ganti` kasus 15–16 |
| 13 | Verifikasi ISO membandingkan teks batch **mentah**, padahal batch menyimpan newline sebagai `\n` dan `inject` membalikkannya lewat `unesc()` | 70 baris `CREDITS` dilaporkan `beda` padahal isinya sama; terlihat seperti kegagalan inject padahal salah alat ukur | audit batch 10 |
| 14 | `inject` fase 2 menulis di `idx * 2048`, padahal `idx` dari `SCRIPTS.DIR` adalah blok **relatif terhadap awal `SCRIPTS.IMG`** (LBA 539.585), bukan awal ISO | 4.188.160 byte pertama ISO tertimpa isi `SCRIPTS.IMG`; offset 0 jadi bytecode Lua, `\x01CD001` hilang, semua perintah gagal dengan `Bukan ISO9660.` | `tools/test_scripts_offset.py` 9/9; ISO dipulihkan dari backup |

Yang paling berbahaya adalah **#1**, karena `batch.py check` versi lama
**meloloskannya**. Semua tag benar, semua ASCII benar — yang salah hanya
posisinya. Pemeriksaan lama memeriksa isi tiap baris, tapi tidak pernah
memeriksa **apakah barisnya masih di tempat yang benar**.

---

## 2. Akar masalahnya: nomor urut dipakai sebagai kunci

Model penerjemah membuat skrip bantu `apply_translations.py` seperti ini:

```python
translations = {
    0: "AM",
    1: "umum",
    2: "pertarungan",
    ...
    724: "Gym",
}
```

Lalu menulis ulang file batch dari dict itu. **Kuncinya nomor urut `0..724`,
bukan `id=` hash.** Begitu satu entri tidak ikut ditulis, semua nomor
sesudahnya bergeser satu, dan terjemahan mulai menempel di entri yang salah.

Bukti dari data: pada 12 entri, teks `EN:` tidak cocok dengan `id=`-nya.

```
id=0x262A9A12   EN seharusnya: Food Fights Started
                EN yang tertulis: Hit By Car
id=0x262A9A13   EN seharusnya: Snowball Fights Started
                EN yang tertulis: Food Fights Started
```

Pergeseran seperti ini tidak terlihat kalau kamu hanya membaca file. Ia baru
kelihatan kalau `EN:` dibandingkan dengan `id=`.

**Aturan:** kunci sebuah entri adalah `id=0x...` pada header `>>>`, **bukan**
nomor `#N` dan **bukan** posisi baris. Nomor `#N` hanya untuk memudahkan
manusia membaca.

---

## 3. Kenapa penerjemah tidak boleh menulis ulang file

Penerjemah hanya boleh **mengisi baris `ID:`**. Tidak menambah blok, tidak
menghapus blok, tidak mengurutkan ulang, tidak membuat skrip yang menulis
ulang file.

Alasannya bukan soal kepercayaan, tapi soal sifat pekerjaan: menulis ulang
file berarti menyalin 1.200 baris. Setiap penyalinan punya peluang menghilangkan
baris, dan **tidak ada satu pun pemeriksaan yang bisa membedakan "baris hilang"
dari "baris belum diterjemahkan"** kalau jumlah totalnya tidak dibandingkan
dengan acuan.

Skrip bantu yang mengunci nomor urut **dilarang**. Kalau perlu otomatisasi,
kuncinya harus `id=`:

```python
# BENAR: kunci = id hash, tidak terpengaruh urutan
translations = {
    "0x00002190": "AM",
    "0x00002486": "umum",
}

# SALAH: kunci = nomor urut, hancur kalau ada satu baris hilang
translations = {
    0: "AM",
    1: "umum",
}
```

---

## 4. Yang sudah diperbaiki di tool (supaya tidak terulang)

### 4.1 `batch.py check` sekarang memeriksa STRUKTUR

Sebelumnya hanya memeriksa isi per baris. Sekarang juga:

| Pemeriksaan | Menangkap |
|---|---|
| `[HEADER]` | header `>>>` yang nomornya tidak ada di `english.txt` |
| `[DUP]` | entri yang muncul dua kali |
| `[EN-BERGESER]` | `EN:` tidak cocok dengan `id=` → terjemahan nyasar |
| `[HILANG]` | entri hilang di antara dua posisi yang ada |

Diuji dengan lima kasus palsu, semuanya tertangkap:

```
KASUS              exit benar terdeteksi   pesan
utuh (kontrol)     YA         YA
entri hilang       YA         YA           [HILANG] 50 entri hilang (header bilang 725, terbaca 675)
EN bergeser        YA         YA           [EN-BERGESER] FRONTEND.bin #5: EN tidak cocok dengan id-nya
duplikat           YA         YA           [DUP] FRONTEND.bin #3 muncul dua kali
header asing       YA         YA           [HEADER] FRONTEND.bin #9999 tidak ada di english.txt
tag dihapus        YA         YA           [TAG] FRONTEND.bin #9
```

Uji ini disimpan permanen sebagai `tools/test_check.py`, bukan skrip sekali
pakai, supaya kalau `check` diubah nanti kerusakan ini tidak diam-diam lolos
lagi.

Jadi kalau batch 1 yang rusak tadi diberikan ke `check` versi sekarang, ia
akan **berhenti sebelum merge**, bukan masuk ke ISO.

### 4.2 Pemeriksaan struktur wajib dijalankan sebelum merge

Urutannya tidak boleh dibalik:

```
python tools/batch.py check text/batch/indonesian_batch_N.txt
python tools/batch.py merge
python tools/bully_text.py inject --dry-run
python tools/bully_text.py inject
python tools/bully_text.py push
python tools/bully_text.py verify
```

Kalau `check` keluar dengan kode 1, **berhenti**. Jangan merge.

### 4.3 `work/` harus bersih sebelum inject

`inject` memakai isi `work/AMERICAN.IMG` sebagai acuan teks Inggris dan sebagai
fallback untuk baris kosong. Kalau folder itu sudah berisi terjemahan lama,
acuannya tercemar dan hasilnya mewarisi kesalahan lama.

Gejalanya mudah dikenali: **angka "baris diterjemah" dari `inject` tidak sama
dengan jumlah baris terisi di batch.** Waktu itu 460 lawan 684.

Kalau itu terjadi, `work/` harus disusun ulang dari teks asli (`backup/`)
dengan alokasi blok dari ISO, lalu dipastikan **0 entri berbeda dari asli**
sebelum inject dijalankan lagi.

---

## 5. Isi tiap batch — apa yang dikerjakan

Sepuluh batch, total 10.847 baris. Dibagi **per file**, bukan per jumlah baris,
supaya satu adegan/misi tidak terbelah ke dua penerjemah berbeda.

| Batch | Baris | File | Isinya | Status |
|---|---|---|---|---|
| 1 | 725 | `FRONTEND.bin` | seluruh menu, opsi, save/load, pesan sistem | ✅ selesai |
| 2 | 1.200 | `GENERAL.bin` #0–1199 | item, pakaian, statistik, tips, pesan | ✅ selesai |
| 3 | 1.200 | `GENERAL.bin` #1200–2399 | lanjutan: misi, lokasi, peringatan | ✅ selesai |
| 4 | 933 | `GENERAL.bin` #2400–3332 | lanjutan: pakaian, harga, sisa GENERAL | ✅ selesai |
| 5 | 1.192 | 38 file `1_*` dan `1-*_SUB` | **dialog Bab 1** | ✅ selesai |
| 6 | 1.103 | 41 file `1_*`, `2_*`, `2-*_SUB` | sisa Bab 1 + **dialog Bab 2** | ✅ selesai |
| 7 | 1.184 | 44 file `2_*`, `3_*`, `4-*_SUB` | sisa Bab 2 + **dialog Bab 3** | ✅ selesai |
| 8 | 1.170 | 41 file `4_*`, `5_*`, `5-*_SUB` | sisa Bab 3 + **dialog Bab 4** | ✅ selesai |
| 9 | 1.142 | 32 file `5_*`, `6_*`, `CLASS*`, `CHAPT*` | sisa Bab 5–6 + **pelajaran kelas** | ⬜ belum |
| 10 | 998 | 21 file minigame + `CREDITS` | **kredit** (643 baris) + minigame | ⬜ belum |

### Catatan per batch

**Batch 1 — `FRONTEND.bin`.** Semua yang terlihat sebelum masuk game: menu
utama, opsi audio/tampilan/kontrol, layar simpan/muat, pesan kartu memori,
nama bab. Paling banyak teks sistem Sony, termasuk `KARTU MEMORI` yang harus
kapital. Selesai; sudah diuji di ISO.

**Batch 2–4 — `GENERAL.bin` (3.333 baris).** Satu file raksasa berisi campuran
hal yang tidak berhubungan:

- nama item dan pakaian: `Red Ninja Outfit`, `Boxing Shorts`, `Gnome Boots`
- statistik: `Townie Respect +25`, `Rat killed.`
- tips dan peringatan: `WARNING:~n~If the prefects catch anyone...`
- dialog yang tidak masuk file misi: `All right you lazy bums... look alive!`
- nama lokasi: `Infirmary`, `Serpent`
- label UI umum: `Retry`, `Purchased`, `Good Photo`

Karena itu batch 2–4 sebenarnya **satu pekerjaan yang dipecah tiga**, bukan
tiga topik berbeda. Konteks tiap baris harus dibaca dari `EN:`-nya.

**Batch 5–9 — dialog misi.** Ini bagian terbesar dan paling penting. Nama file
menunjukkan bab dan misi: `1_02.bin` = Bab 1 misi 2, `3_R09.bin` = Bab 3 misi
R09. File `*_SUB.bin` adalah subtitle, `*_R*.bin` biasanya dialog jalanan/acak.

Register di sini **`kau`**, bukan `kamu` (lihat `TRANSLATE.md` §2.2). Nada harus
mengikuti aslinya — banyak yang kasar, dan itu memang disengaja.

**Pesan sistem tetap `kamu`.** Satu file misi memuat dua register sekaligus:

```
1_11XP.bin #11  Kamu sudah mengenai orang itu.   <- sasaran misi, 'kamu'
1_S01.bin  #14  Kau cukup berguna, ya?           <- ucapan tokoh, 'kau'
```

File `1_11XP.bin` isinya **seluruhnya pesan sistem** (prank mission), jadi
semua barisnya `kamu`. `batch.py check` sekarang mengenali ini dari pola `EN:`
(`You attacked …`, `You got the …`, `You ran out of …`, dan seterusnya) dan
melaporkan `kau_sistem`. Sebelum celah ini ditutup, audit batch 6 melaporkan
9 peringatan palsu sekaligus melewatkan 38 baris yang benar-benar salah.

**Pola itu diperluas lagi saat audit batch 7.** Daftar pertama hanya mengenal
20 bentuk, padahal bahasa sistemnya jauh lebih banyak. Akibatnya dua kesalahan
terjadi sekaligus: 46 baris yang **sudah benar** (`Kamu mendapat Permen.`)
dilaporkan sebagai `kamu_dialog`, sementara 13 baris yang **benar-benar salah**
(`Kau terlihat.`, `Kau mengganggu Gary.`) lolos tanpa peringatan. Yang terakhir
ini yang lebih berbahaya, karena tidak pernah muncul di laporan mana pun.

Pelajarannya: **jangan menambah awalan `You` begitu saja.** Banyak dialog juga
diawali `You`:

```
pesan sistem  You attacked Eunice.        -> Kamu menyerang Eunice.
dialog        You blew it Jimmy.          -> Kau gagal, Jimmy.
dialog        You're dead new kid, dead.  -> Kau mati, anak baru.
```

Karena itu `PESAN_SISTEM` memakai **bentuk kalimat**, bukan awalan: pernyataan
tentang tindakan/hasil pemain, tanpa menyapa lawan bicara. Ditambah satu aturan
struktural — pesan sistem selalu **deklaratif**, jadi kalimat bertanya tidak
pernah dianggap pesan sistem. Aturan ini menangkap `Got the eggs, Hopkins?`
yang awalannya sama dengan `Got the Candy.` tetapi sebenarnya ucapan tokoh.

**Audit batch 8 menambah tujuh bentuk lagi**, semuanya deklaratif dan memberi
tahu status pemain: `You are too far away…`, `You didn't reach…`, `You let too
many…`, `You have the <barang>.`, `You've been spotted.`, `You do NOT have
permission…`, dan `You don't have permission…`. Pola `You have the <kata>.`
sengaja dibatasi sampai titik akhir supaya tidak menangkap kalimat panjang
seperti `You have the nerve to say that.` **Jangan** menambah awalan `You`
polos: `You can't beat all of us!` dan `You can't keep me locked up!` adalah
dialog, dan itu dikunci di `test_kata_ganti` kasus 14.

**Audit batch 9 menambah enam bentuk pendek**, semuanya muncul **sekali** di
seluruh bank teks: `You have been expelled.`, `You've left …`, `You are falling
behind.`, `You tagged …`, `You beat/didn't beat …score`, dan `Your Score`.
Yang terakhir perlu diperhatikan: `You beat ` **tidak boleh** ditambahkan
sendirian, karena `4-B2B_SUB.bin #4` (`You beat them all in front of
everybody.`) adalah ucapan tokoh. Karena itu polanya dibatasi ke
`You beat [Nama]'s score`. Dikunci di `test_kata_ganti` kasus 16.

**Batch 8 — pesan misi & dialog campur.** 41 file, 1.165 terisi (99,6%).
Audit menemukan 9 pesan sistem yang sudah `kamu` tetapi dilaporkan salah
karena bentuknya belum dikenal `PESAN_SISTEM` (semuanya deklaratif), plus 8
koreksi makna/ragam yang tidak bisa ditangkap `check`: `Oh yeah they do`
diterjemahkan `Oh tidak` (polaritas terbalik), `fearless leader` jadi
`pemimpin tak takut`, `para gadis` kaku, `di atas sini`, `Dah` (nonbaku), dan
satu kata sambung Inggris tertinggal. Satu kapital lanjutan di batch 7 juga
dikoreksi ulang. **`check` hanya memeriksa struktur/tag/ejaan — makna dan
polaritas kalimat harus dibaca manual.**

**Batch 9 — jebakan `CLASSENGLISH.bin`.** Berisi 369 entri, dan **340 di
antaranya adalah kata bahasa Inggris untuk minigame menyusun kata**:

```
25  ELM  LIE  LEI  MIL  ELMS  ISLE  SLIME  SMILES ...
```

Kata-kata itu **tidak boleh diterjemahkan**. Kalau diubah, minigame pelajaran
bahasa Inggris rusak total — pemain diminta menyusun kata Inggris, jadi
jawabannya harus tetap Inggris. Ada **29 entri** yang mengandung spasi: 22
dialog guru (`#0–5`, `#77–80`, `#172–178`, `#312–316`) dan 7 label/petunjuk
(`#163–164`, `#170`, `#252–254`, `#368`) — semuanya boleh diterjemahkan.

Cara cepat memisahkannya: `EN:` tanpa spasi **dan berhuruf besar semua** →
kata minigame, kosongkan `ID:`. Saringan huruf besar itu penting: dari 155
entri satu kata di file ini, tiga justru label layar yang **harus**
diterjemahkan — `Passed`, `Excellent`, `Perfect` (tetangganya `~s~ Delete`,
`~x~ Select`). Versi pertama aturan ini hanya melihat ada-tidaknya spasi, jadi
ketiganya selalu dilaporkan "minigame rusak" dan tidak pernah bisa dirapikan.
Sekarang `kata_minigame()` menyaring `isupper()` dan `test_minigame.py`
mengunci aturannya (kasus 6–7).

File `CLASSART`, `CLASSCHEM`, `CLASSPHOTO`, `CLASSSHOP` juga berisi dialog guru
dan komentar siswa — itu boleh diterjemahkan. **Jangan pakai aturan "satu kata
di file CLASS\* berarti minigame"**: di `CLASSART.bin` sepuluh entri satu kata
adalah label kemampuan (`Exploder`, `Freeze`, `Floater`, `Speed`, `Enemies`,
`Crawler`, `Brush`, `Reversal`, `Clear`) dan semuanya **harus** diterjemahkan.
Itu kesalahan yang benar-benar terjadi di audit batch 9 — lihat tabel #11.

**Hasil batch 9.** 32 file, 1.142 baris, **786 terisi (68,8%)**, 356 kosong:
340 kata minigame `CLASSENGLISH` + 16 nama pembicara/placeholder. Register
`kau` 163 / `kamu` 24 / `aku` 107, tanpa `saya`/`anda`. Diverifikasi langsung
dari ISO: 9.272/9.272 cocok.

Audit menemukan 2 bug alat (#11, #12) dan **63 koreksi** yang tidak bisa
ditangkap `check`: salah makna (`Akui saja! Kau ingin melakukannya sendiri`
untuk `You wish you'd done it yourself`, `Bawa mereka semua` untuk
`Bring 'em on`, `Kepala sekolah berikutnya` untuk `next head of this school`),
polaritas terbalik (`Kenapa dia tidak jadi kepala sekolah saja!` untuk
`Why he should be head of the school!`), register (`terlihat` → `ketahuan`,
`nongkrong` → `berkumpul`), istilah (`peeling kimia` → `kupasan kimia`,
`reset` → `setel ulang`, `orang kedua` → `wakil`), dan 13 label kelas
(`CLASSART`/`CLASSCHEM`/`CLASSSHOP`, 11 di antaranya masih kosong). Satu baris
dialog yang benar-benar kosong (`6-0_SUB.bin #0 Aah, Hopkins.`) juga terisi —
total 12 baris yang tadinya kosong.

**Batch 10 — kredit.** `CREDITS.bin` 643 baris, dan sebagian besar **bukan
kalimat**:

- nama orang: `Tom Schulz`, `Mark Tennant` → **jangan diterjemahkan**
- jabatan: `Production`, `Art Direction`, `Written By` → boleh diterjemahkan
- angka mentah: `1`, `2`, `288` → **jangan disentuh**
- newline literal `\n` di akhir → **wajib dipertahankan**

Sisa batch 10 adalah minigame (`DODGEBALLGAME`, `GOKART`, `MGDARTS`,
`WRESTLING1`, `LAWNMOWING`) — berisi aturan main dan pesan singkat.

**Hasil batch 10.** 21 file, 998 baris, **384 terisi (38,5%)**, 614 kosong:
573 baris `CREDITS` (nama orang, angka, nama perusahaan), 21 nama pemain
dodgeball, 11 string uji `TESTMISSIONLOG` (debug, tidak tampil di game), dan 9
placeholder/tag saja. Register `kau` 62 / `kamu` 18 / `aku` 19, tanpa
`saya`/`anda`. Diverifikasi langsung dari ISO: 9.656/9.656 cocok.

`CREDITS.bin` naik dari 22 ke 31 blok saat `inject`; bloknya diambil dari file
lain dan totalnya tetap 1.377. Kapasitas IMG masih lapang: terpakai 490.656
byte (17,4%), sisa 2.329.440 byte.

**Jebakan verifikasi: escape `\n`.** File batch menyimpan newline asli sebagai
`\n` dan backslash sebagai `\\`; `inject` membalikkannya lewat `unesc()`.
Kalau ISO dibandingkan dengan teks batch **mentah**, 70 baris kredit terlihat
"beda" padahal benar. Verifikasi independen wajib memakai
`bully_text.unesc()`. Lihat tabel #13.

Audit batch 10 menemukan **26 koreksi** yang tidak bisa ditangkap `check`:
salah makna dan tata bahasa (`Tetap di sisimu lapangan` tidak gramatikal,
`Jangan kau kuasai bola sendiri`, `Ronde Final` → `Ronde Terakhir`,
`batang ke isi meteran`, `sok suci` untuk `smug`, `tidak punya kemampuannya`
untuk `got what it takes`), istilah gulat (`Charge` → `Bertenaga`, bukan
`Berdaya`; `Pull Up` → `Tarik Berdiri`), glosarium (`terkapar` → `pingsan`),
register pesan sistem (`Kau naik…` → `Kamu sudah maju…`, `Kau Lulus Kelas Ini`
→ `Kamu Lulus Kelas Ini`), dan satu jabatan kredit yang kehilangan kata
(`Motion Capture Performed by` → `Motion Capture Dilakukan oleh`).

Istilah yang **sudah konsisten** dengan batch 1–9 dan sengaja tidak diubah:
`unlocked` → `terbuka` (93 baris), `You Win/Lose` → `Kamu Menang/Kalah`,
`Graffiti` tetap `Graffiti`, `Uh huh` tetap `Uh huh`, `None` → `Tidak Ada`,
`Bola Dodge`.

---

### Fase 2 — 27 kalimat di `SCRIPTS.IMG`

Fase 1 hanya menyentuh bank teks `AMERICAN.IMG`. Ada 27 kalimat yang ditulis
langsung di bytecode Lua (dialog Lola/Johnny/Jimmy, tujuan misi, pesan minigame,
kelas fotografi, skolding guru, pesan jam malam), dan semuanya masuk
`WHITELIST` `tools/scripts_text.py` karena ada bukti `TextPrintString`/
`QueueTextString` di fungsi yang sama. String lain di `SCRIPTS.IMG` **tidak**
boleh diterjemah: banyak yang berfungsi sebagai kunci pencarian ke bank teks.

Batasnya teknis, bukan gaya: bytecode menyimpan offset absolut, jadi panjang
string tidak boleh berubah. Terjemahan yang lebih pendek diisi spasi, yang lebih
panjang ditolak. Tiga kompromi yang diambil karena batas itu: `Sure,` hilang di
`Russell` (31 byte), klausa `I'm Miss Phillips` hilang di baris 62 byte, dan
`Your made $` / ` in profit` (teks aslinya rusak) disusun ulang jadi
`Untung $` + angka + ` bersih`.

**Bug yang hampir merusak ISO (tabel #14).** `inject` fase 2 menulis di
`idx * 2048`; `idx` itu blok relatif terhadap awal `SCRIPTS.IMG` (LBA 539.585),
bukan awal ISO. Sekali jalan, 4.188.160 byte pertama ISO tertimpa isi
`SCRIPTS.IMG`: offset 0 jadi bytecode Lua dan `\x01CD001` hilang, sehingga
semua perintah berhenti dengan `Bukan ISO9660.`

Pemulihannya: salin `backup/Bully.iso.original` menimpa ISO, lalu pasang lagi
layout `expand` (IMG 1.377 blok di LBA 95.696, DIR di 7.366, record ISO9660
diperbarui) memakai `work/AMERICAN.{DIR,IMG}` yang tidak tersentuh. Hasil:
9.656/9.656 cocok lagi. Setelah itu rumusnya diperbaiki menjadi
`(lba_img + idx) * 2048` + penjaga batas, dan dikunci
`tools/test_scripts_offset.py` (9/9).

---

## 5a. Checklist untuk batch berikutnya

### Sebelum menyerahkan tugas ke penerjemah

- [ ] Batch masih utuh: jumlah `>>>` = jumlah di `english.txt` untuk file itu
- [ ] `python tools/batch.py check text/batch/indonesian_batch_N.txt` → exit 0
- [ ] Penerjemah diberi tahu: **hanya isi `ID:`**, jangan tulis ulang file,
      jangan pakai nomor urut sebagai kunci
- [ ] Penerjemah diberi tahu aturan kapitalisasi (TRANSLATE.md §2.6):
      KAPITAL SEMUA dipertahankan, kalimat penuh ikut EYD

### Setelah penerjemah selesai

- [ ] `check` lagi → harus exit 0 dan `masalah keras: 0`
- [ ] Jumlah entri **tidak berubah** dari sebelum tugas
- [ ] Baris `STRUKTUR` tidak muncul di laporan (header_asing/duplikat/
      en_bergeser/hilang semuanya 0)
- [ ] `python tools/batch.py case` → tinjau daftar, lalu
      `python tools/batch.py case --write` untuk merapikan kapitalisasi
      (lihat §7a)
- [ ] `python tools/batch.py case` → tinjau daftar, lalu
      `python tools/batch.py case --write` untuk merapikan kapitalisasi

### Sebelum push

- [ ] `inject --dry-run`: jumlah baris diterjemah **sama** dengan jumlah baris
      terisi di batch
- [ ] `inject`: `verifikasi baca-ulang: OK`
- [ ] `push`: `verifikasi ISO: OK`
- [ ] `verify`: `OK, semua cocok`

### Sesudah push

- [ ] Baca beberapa entri **langsung dari ISO**, bukan dari `work/`
- [ ] Pastikan teks yang muncul sesuai dengan yang diminta batch

---

## 6. Kalau penerjemah tetap merusak file

Jangan memperbaiki manual baris per baris. Pulihkan dari git:

```
git show HEAD:text/batch/indonesian_batch_N.txt > text/batch/indonesian_batch_N.txt
```

Lalu minta penerjemah mengulang, atau salin terjemahan yang masih bisa dipakai
dengan **kunci `id=`**, bukan nomor urut.

Kalau hanya sebagian yang rusak dan terjemahannya masih ingin diselamatkan,
petakan `id= → ID:` dari file rusak, lalu tulis ulang batch dari `HEAD`
(struktur benar) sambil mengisi `ID:` berdasarkan `id=`. **Jangan** memetakan
berdasarkan posisi.

---

## 7a. Keputusan kapitalisasi (batch 1 & seterusnya)

**Masalah.** Batch 1 memakai Title Case mengikuti Inggris, sehingga muncul
`Kabur Dari Guru`, `Petasan Di Toilet`, `Dibuat Pingsan Oleh Nerd`. Bahasa
Indonesia tidak mengenal Title Case; menurut EYD kata depan dan kata sambung
ditulis huruf kecil.

**Keputusan:** tiga tingkat, ditentukan oleh **jenis teksnya**
(`TRANSLATE.md` §2.6).

| Jenis teks | Aturan | Contoh |
|---|---|---|
| KAPITAL SEMUA (tombol/menu) | pertahankan | `SAVE` → `SIMPAN` |
| Label/judul ≤ 4 kata | Title Case boleh | `Masuk Tanpa Izin` |
| Kalimat penuh | kata depan & sambung huruf kecil | `Kabur dari Guru` |

Pengecualian yang harus diingat:

- **Kata majemuk** bukan preposisi: `Celana Dalam`, `Pakaian Dalam`,
  `Luar Negeri`. Huruf kapitalnya jangan dikecilkan.
- **Awal kalimat tetap kapital**, juga setelah `.` `!` `?` `:` `-`:
  `...tidak cukup. Untuk menyimpan data...` — `Untuk` kapital.
- **Setelah tag yang memulai baris** (`~n~`), kata pertama juga kapital.

Alasan memilih EYD, bukan menyalin Inggris: teks ini dibaca sebagai bahasa
Indonesia, dan campuran `Dari`/`dari` dalam satu layar terlihat seperti salah
ketik, bukan gaya.

**Alat yang dipasang:**

```
python tools/batch.py check          # laporan: baris 'eyd' (peringatan LUNAK)
python tools/batch.py case           # lihat saja, tidak menulis
python tools/batch.py case --write   # rapikan langsung di file batch
```

`case --write` hanya mengubah baris `ID:`. Header, `EN:`, tag, urutan, dan
jumlah blok tidak disentuh, dan aman dijalankan berulang. Diuji permanen di
`tools/test_case.py` (6/6 lolos), termasuk bukti bahwa `KAPITAL SEMUA` tidak
ikut diubah.

`check` sengaja hanya **memperingatkan**, tidak menggagalkan: kapitalisasi
adalah soal mutu bahasa, bukan kerusakan teknis, jadi tidak boleh menghalangi
merge.

**Jebakan minigame (`CLASSENGLISH.bin`, batch 9).** 344 dari 369 entri adalah
kata Inggris untuk permainan menyusun kata (`ELM`, `SLIME`, `SMILES`). Kalau
diterjemahkan, minigame rusak total. `check` sekarang melaporkan kategori
`minigame` untuk kasus ini, diuji di `tools/test_minigame.py` (3/3).

**Bug yang ditemukan saat batch 2** (semua sudah diperbaiki + diuji):

| Bug | Akibat |
|---|---|
| Detektor tidak mengenali batas kalimat | `Untuk` di awal kalimat ikut dikecilkan — **2 baris batch 1 sempat rusak di ISO** (`#512`, `#535`), sudah dipulihkan |
| `KATA_MAJEMUK` tidak ada | `Celana Dalam`, `Pakaian Dalam` mau dikecilkan padahal itu kata benda |
| `label_pendek` tidak ada | `Masuk Tanpa Izin` (judul menu) ditandai salah |
| `NONBAKU` memuat kata baku | `sampai`, `memang`, `bikin`, `anda` dilaporkan non-baku padahal baku |

Pelajaran: **alat pemeriksa juga bisa salah**, dan kalau salah ia merusak
data dengan percaya diri. Karena itu `tools/test_case.py` menguji bukan hanya
"pelanggaran terdeteksi", tapi juga **"yang benar tidak diubah"**.

**Dua bug yang ditemukan saat batch 3:**

| Bug | Akibat |
|---|---|
| Aturan kata ganti berbasis **nama file** | 155 peringatan **palsu** di batch 2+3 (69 + 86). `GENERAL.bin` berisi campuran: `Kamu tertangkap.` (pesan sistem) dan `Kau bajingan!` (teriakan NPC) dalam satu file. Setelah diperiksa satu per satu: **0 dari 155 itu benar-benar salah** |
| `inject` tidak memeriksa kesinkronan `work/` | `expand.py` dijalankan dua kali; yang kedua membesarkan `work/` jadi 2.401 blok sementara ISO tetap 1.377. `inject` melaporkan **"verifikasi OK"**, lalu `push` menolak. Penyebabnya baru ketahuan setelah memeriksa blok satu per satu |

Yang kedua paling berbahaya karena **laporannya menyesatkan**: alat bilang
sukses, padahal hasilnya tidak bisa dipakai. Sekarang `inject` memeriksa
ukuran `work/` vs ISO **di awal** dan menyebutkan perbaikannya (`pull`),
diuji di `tools/test_sinkron.py` (3/3).

Untuk kata ganti, keputusannya bukan "matikan pemeriksaan" tapi **periksa
hanya yang pasti**: file menu murni (`FRONTEND`) dan dialog murni (`*_SUB`,
berawalan angka) tetap diperiksa; file campuran dilewati. Diuji dua arah di
`tools/test_kata_ganti.py` — termasuk memastikan pemeriksaan di file
yang pasti **masih** menangkap pelanggaran, supaya "perbaikan" tidak berubah
jadi mematikan fungsi.

Celah kedua muncul saat audit batch 6: file misi juga **campuran**. Pesan
sistem di dalamnya (`You attacked Eunice.`) memakai `kamu`, sedangkan ucapan
tokoh memakai `kau`. Karena nama file tidak bisa memisahkan keduanya,
`jenis_baris()` mengenali pesan sistem dari pola `EN:` dan `check` melaporkan
`kau_sistem`. Uji bertambah jadi 9 kasus (9/9).

### 7c. Penulisan batch yang aman

Semua alat yang mengubah batch **wajib** memakai `batch.tulis_blocks()`. Fungsi
itu hanya mengganti isi baris `ID:` dan menuliskan sisa berkas apa adanya.
Dua kerusakan nyata yang pernah terjadi karena penulis sendiri:

1. **Pembuka terbuang.** Skrip sekali pakai menulis ulang batch hanya dari
   daftar blok. Baris komentar `; indonesian_batch_6 - 1103 baris - ...`
   hilang, sehingga `check` kehilangan acuan jumlah baris dan deteksi entri
   HILANG mati. Percobaan pemulihan berikutnya malah menghapus entri pertama.
2. **Tata letak diseragamkan.** Penulis lama menambahkan baris kosong pemisah
   ke semua batch, padahal batch 1 & 6 memakai pemisah sedangkan batch 2–5
   tidak. Diff membengkak 3.600 baris padahal hanya 48 ID yang berubah.

Keduanya dikunci di `tools/test_tulis_batch.py` (8/8): tulis ulang tanpa
perubahan harus menghasilkan byte yang **identik**.

---

## 7b. Batas yang perlu diketahui

- `check` **tidak menilai mutu bahasa.** Ia hanya memastikan struktur dan
  aturan mekanis. Terjemahan yang tata bahasanya aneh tetap lolos.
- Untuk mutu bahasa, pakai prompt **C** di `PROMPT.md` atau periksa sendiri
  beberapa baris secara acak.
- **Risiko terbuka di batch 1:** pemulihan memakai dict `apply_translations.py`
  sebagai sumber terjemahan. Kalau model sempat merevisi hasilnya setelah dict
  itu dibuat, revisi tersebut mungkin tertimpa versi lama. Untuk 292 posisi
  yang ada di kedua versi, isinya berbeda. Tidak bisa diukur lagi karena file
  pembanding sudah dihapus. **Periksa hasil batch 1 di PCSX2** — kalau ada menu
  yang terjemahannya terasa lebih kaku daripada yang lain, itu kemungkinan
  sumbernya.
- Belum ada satu pun uji di PCSX2 sampai dokumen ini ditulis.

---

## 8. Ringkasan satu paragraf

Kegagalan batch 1 bukan karena model menerjemahkan dengan buruk, tapi karena
model **menulis ulang file** dengan kunci nomor urut sehingga 111 entri hilang
dan 12 terjemahan menempel di entri salah — dan `check` versi lama tidak bisa
melihatnya karena hanya memeriksa isi per baris. Perbaikannya: `check` sekarang
membandingkan struktur terhadap `english.txt` (header asing, duplikat, entri
hilang, `EN` bergeser), penerjemah hanya boleh mengisi `ID:`, kunci entri
selalu `id=` hash, dan jumlah baris `inject` wajib sama dengan jumlah baris
terisi di batch.
