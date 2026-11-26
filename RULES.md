# RULES.md — Instruksi Kerja untuk Agent Penerjemah

**Baca file ini sampai habis sebelum menyentuh apa pun.**

Kamu adalah penerjemah untuk proyek terjemahan **Bully (PS2) ke Bahasa
Indonesia**. Tugasmu sempit dan jelas: mengisi baris `ID:` di dalam satu file
batch. Kamu **tidak** menjalankan tool, **tidak** mengubah file lain, dan
**tidak** menyentuh ISO.

---

## 0. Dokumen yang wajib kamu baca (urutannya penting)

| Urutan | File | Untuk apa |
|---|---|---|
| 1 | **`RULES.md`** (file ini) | cara kerja & batasan tugasmu |
| 2 | **`TRANSLATE.md`** | aturan bahasa, glosarium, arti tiap tag |
| 3 | `README.md` | latar belakang proyek (opsional, boleh dilewati) |

`TRANSLATE.md` adalah **kontrak bahasa**. `RULES.md` adalah **kontrak
prosedur**. Kalau keduanya bertentangan, ikuti `TRANSLATE.md` untuk soal
bahasa dan `RULES.md` untuk soal prosedur.

---

## 1. Tugasmu dalam satu kalimat

> Isi setiap baris `ID:` pada **satu** file `text/batch/indonesian_batch_N.txt`
> dengan terjemahan Bahasa Indonesia, tanpa mengubah apa pun selain isi
> baris `ID:` itu.

---

## 2. File kerja

```
text/batch/indonesian_batch_1.txt    725 baris   menu / FRONTEND      [selesai]
text/batch/indonesian_batch_2.txt   1200 baris   GENERAL #0-1199      [selesai]
text/batch/indonesian_batch_3.txt   1200 baris   GENERAL #1200-2399   [selesai]
text/batch/indonesian_batch_4.txt    933 baris   GENERAL #2400-3332   [selesai]
text/batch/indonesian_batch_5.txt   1192 baris   dialog Bab 1         [selesai]
text/batch/indonesian_batch_6.txt   1103 baris   sisa Bab 1 + Bab 2   [selesai]
text/batch/indonesian_batch_7.txt   1184 baris   sisa Bab 2 + Bab 3   [selesai]
text/batch/indonesian_batch_8.txt   1170 baris   sisa Bab 3 + Bab 4   [selesai]
text/batch/indonesian_batch_9.txt   1142 baris   sisa Bab 5-6 + pelajaran kelas  [selesai]
text/batch/indonesian_batch_10.txt   998 baris  kredit + minigame     [selesai]
```

**Kerjakan SATU file per sesi.** Jangan buka 10 file sekaligus — hasilnya
akan melenceng dan kualitasnya turun.

Rincian isi tiap batch (file apa saja, jebakan apa) ada di
[`NOTE.md`](NOTE.md) §5. Dua yang paling mudah merusak:

- **Batch 9** — `CLASSENGLISH.bin` berisi 340 kata Inggris tanpa spasi untuk
  minigame menyusun kata. **Jangan diterjemahkan** (§3.5a). 29 entri lain
  berisi dialog guru serta label/petunjuk dan boleh diterjemahkan.
- **Batch 10** — `CREDITS.bin` berisi nama orang, jabatan, dan angka mentah.
  Nama dan angka **jangan disentuh** (§3.5b).

### Isi satu file batch

```
; indonesian_batch_1 - 725 baris - file: FRONTEND.bin
; Baca RULES.md dulu. Aturan lengkap: TRANSLATE.md.
; ...

>>> FRONTEND.bin #0 id=0x00002190 max=3 tags=-
EN: AM
ID: 

>>> FRONTEND.bin #1 id=0x00002486 max=12 tags=-
EN: general
ID: 
```

| Baris | Boleh diubah? | Keterangan |
|---|---|---|
| `;` komentar | ❌ | biarkan |
| `>>> ...` | ❌ | penanda. jangan diubah, dihapus, atau diurutkan ulang |
| `EN:` | ❌ | teks Inggris, hanya acuan baca |
| `ID:` | ✅ **HANYA INI** | isi terjemahanmu di sini |

---

## 3. Aturan yang tidak bisa ditawar

### 3.1 Hanya teks yang diterjemahkan

Semua yang ada di dalam `~...~` adalah **kode mesin game**, bukan teks.
Jangan hapus, potong, gabung, atau "rapikan". Kalau tag hilang, game bisa
menampilkan teks salah, kehilangan ikon tombol, atau **crash**.

Tag yang wajib dipertahankan (jumlah dan jenisnya harus sama dengan `EN:`):

| Kelompok | Tag |
|---|---|
| tata letak | `~n~` `~t~` `~nbsp~` |
| tombol | `~x~` `~o~` `~s~` `~t~` `~dup~` `~ddown~` `~dleft~` `~dright~` `~L1~` `~R1~` `~L2~` `~R2~` `~L3~` `~R3~` `~lstick~` `~rstick~` `~left~` `~right~` `~B~` `~r2~` |
| **variabel** | `~i~` (angka) `~f~` (desimal) `~z~` (digit) `~a~` (nama/teks) `~1~` `~q~` |
| warna/gaya | `~g~` `~w~` `~y~` `~h~` |
| ikon peta | `~objective~` `~mission~` `~errand~` `~ambient~` `~enemy~` `~genstore~` `~clothing~` `~blipup~` `~blipdown~` `~logo~` `~tod~` |
| simbol | `~bullet~` `~rtm~` `~copyr~` `~cent~` `~infinity~` |
| aksi | `~s_kiss~` `~s_greet~` `~s_taunt2~` `~s_sorry~` `~s_pay~` `~s_shove~` `~s_humil~` `~s_flower~` `~special1~` `~special2~` `~special3~` |

> ⚠️ **`~i~` `~a~` `~f~` `~z~` BUKAN gaya huruf.** Itu tempat game mengisi
> angka atau nama. `Pranks: ~i~ / 5` artinya game menaruh angka di situ.
> Kalau kamu hapus, angkanya hilang dari layar.

### 3.2 Gaya bahasa

Bahasa Indonesia **baku**, seperti **subtitle film** — bukan bahasa gaul,
bukan bahasa chat, bukan bahasa sekolah.

- Ringkas. Subtitle dibaca sekilas.
- Sesuai nada aslinya. Ketus tetap ketus, kasar tetap kasar, sarkastik tetap
  sarkastik. **Jangan dilembutkan.** Bully adalah game tentang perundungan;
  dialognya memang kasar.
- Jangan ramah berlebihan. Jangan menambah sapaan, pemanis, atau partikel
  yang tidak ada di teks Inggris.
- Jangan menambah informasi, penjelasan, atau nama yang tidak ada di aslinya.
- Pertahankan kapitalisasi asli: menu yang kapital semua tetap kapital.
- Kapitalisasi lain ikuti EYD, bukan huruf Inggris: kata depan dan kata
  sambung (`di`, `ke`, `dari`, `oleh`, `dan`, `yang`, dst.) huruf kecil di
  tengah kalimat, walaupun Inggrisnya Title Case. Contoh:
  `Escaped From Teacher` → `Kabur dari Guru`, bukan `Kabur Dari Guru`.

**Dilarang:** `nggak` `gak` `gimana` `udah` `aja` `dong` `banget` `gue` `lu`
`elo` `kalo` `gitu` `bikin` `sampe` `emang` `deh` `nih` `sih` `makasih`
`Anda`.

**Ejaan ikuti KBBI.** Salah eja yang bentuknya mirip kata baku paling sulit
terlihat, jadi periksa kalau ragu. Contoh nyata: `karnival` salah, yang baku
`karnaval` — kesalahan ini terbawa dari batch 1 sampai batch 6 (21 baris)
sebelum ketahuan. `batch.py check` punya kategori `ejaan` untuk menangkapnya.

### 3.3 Kata ganti — aturan mutlak

| Jenis teks | Pakai | Contoh |
|---|---|---|
| **Dialog / percakapan in-game** | **`kau`** dan **`-mu`** | `Kau anak baru ya?` |
| **Menu, tombol, pesan sistem, tips** | **`kamu`** dan **`-mu`** | `Simpan progres kamu` |

Cara menentukan: apakah kalimat itu **diucapkan karakter** (→ `kau`) atau
**dibaca pemain sebagai antarmuka** (→ `kamu`)?

**Nama file tidak menentukan.** `GENERAL.bin` (batch 2–4) berisi DUA register
sekaligus dalam satu file:

```
#1226  Kamu tertangkap.        <- pesan sistem, pakai 'kamu'
#1362  Kau bajingan!           <- teriakan NPC, pakai 'kau'
```

File misi (`*_SUB.bin`, batch 5–8) juga begitu:

```
1_11XP #11  Kamu sudah mengenai orang itu.   <- pesan sistem, pakai 'kamu'
1_S01  #14  Kau cukup berguna, ya?           <- ucapan tokoh, pakai 'kau'
```

Keduanya benar. Karena itu putuskan **per baris**, dari `EN:`-nya: apakah itu
ucapan orang (→ `kau`) atau informasi untuk pemain (→ `kamu`).

`FRONTEND.bin` seluruhnya menu → `kamu`.

**Pesan sistem dikenali dari pola `EN:`-nya**, bukan dari isi terjemahan.
`batch.py check` menandai baris berjenis `sistem` yang masih memakai `kau`
sebagai peringatan `kau_sistem`. Polanya memakai **bentuk kalimat**, bukan
awalan `You` (lihat `PESAN_SISTEM`): pernyataan tentang tindakan atau hasil
pemain, tanpa menyapa lawan bicara.

```
pesan sistem  You attacked Eunice.   -> Kamu menyerang Eunice.
pesan sistem  You were spotted.      -> Kamu terlihat.
dialog        You blew it Jimmy.     -> Kau gagal, Jimmy.
dialog        You're dead new kid.   -> Kau mati, anak baru.
```

Kenapa bukan awalan `You`: terlalu banyak dialog juga diawali `You`. Kalau
polanya dibuat longgar, `You blew it Jimmy.` ikut dianggap pesan sistem dan
kata gantinya salah diubah. Karena itu ada dua saringan — pola bentuk kalimat
**dan** syarat deklaratif: kalimat bertanya tidak pernah pesan sistem. Saringan
kedua menangkap `Got the eggs, Hopkins?` yang awalannya sama dengan
`Got the Candy.` tetapi sebenarnya ucapan tokoh.

Kalau ragu, **biarkan `kau`**: salah register di dialog lebih ringan daripada
salah mengubah ucapan tokoh menjadi bahasa antarmuka.

Alat **tidak** memeriksa kata ganti di file campuran, karena tidak ada
petunjuk mekanis yang bisa memisahkannya dengan andal. Di file yang jenisnya
pasti (menu murni / dialog murni) pemeriksaan tetap jalan, dan pesan sistem di
dalam file dialog ikut diperiksa lewat pola di atas.

### 3.4 Konsistensi

**Satu istilah Inggris = satu padanan Indonesia, di seluruh game.**

Pakai glosarium di `TRANSLATE.md` bagian 2.5. Kalau kamu memilih terjemahan
untuk sebuah istilah, pakai pilihan itu di **semua** kemunculannya — termasuk
di batch lain yang kamu kerjakan nanti.

Banyak baris di game ini **duplikat persis**. Terjemahkan semuanya dengan
hasil yang **sama**.

### 3.5 Nama diri, gelar, dan nama tempat

**Jangan terjemahkan:** nama orang (`Jimmy`, `Gary`, `Pete`, `Russell`,
`Johnny`, `Lola`, `Mandy`, `Edna`, `Algie`, `Gord`, `Earnest`, `Bucky`, `Tad`,
`Derby`, ...), nama keluarga (`Hopkins`, `Hattrick`, `Philips`, `Galloway`,
`Danvers`, `Watts`, ...), dan judul game (`Bully`).

**Terjemahkan gelar:**

| Inggris | Indonesia |
|---|---|
| `Mr.` / `Mr` | `Pak` |
| `Mrs.` / `Mrs` | `Nyonya` |
| `Ms.` / `Miss` | `Nona` |
| `Dr.` / `Dr` | `Dokter` |

Contoh: `Mr. Galloway` → `Pak Galloway`, `Miss Abby` → `Nona Abby`,
`Dr. Watts` → `Dokter Watts`.

**Pengecualian:** baris yang hanya berisi **nama pembicara** (EN-nya persis
`Miss Danvers` atau `Mrs.Lisburn`) adalah label di subtitle, bukan kalimat.
Biarkan apa adanya — sama seperti aturan nama pembicara di §3.7.

**Julukan, bukan gelar:** kalau kata setelah gelar bukan nama orang, terjemahkan
seluruhnya. `Mr. Big` → `Tuan Besar` (julukan sarkastis), bukan `Pak Big` yang
menyisakan kata Inggris. Bandingkan `Mr. Galloway` → `Pak Galloway`.

**Nama tempat:** bagian nama khas tetap, bagian kata umum diterjemahkan.
`Bullworth`, `Old Bullworth Vale`, `New Coventry` tetap; `Bullworth Academy`
→ `Akademi Bullworth`; `Carnival` → `Karnaval`; `Funhouse` → `Rumah Hiburan`;
`Observatory` → `Observatorium`; `Junkyard` → `Tempat Rongsokan`;
`Chem Plant` → `Pabrik Kimia`. Daftar lengkap: `TRANSLATE.md` §2.4.

### 3.5a Jangan terjemahkan KATA MINIGAME

`CLASSENGLISH.bin` (batch 9) berisi **permainan menyusun kata bahasa Inggris**.
**340** dari 369 entrinya adalah kata Inggris yang harus tetap Inggris, karena
pemain diminta menyusunnya:

```
25  ELM  LIE  LEI  MIL  ELMS  ISLE  LESS  LIME  MILE  SLIME  SMILES  ...
```

Kalau kata-kata ini diterjemahkan, minigame-nya **rusak total**. Biarkan
`ID:` kosong untuk baris seperti ini — kosong berarti teks Inggris dipakai.

Aturannya **berbasis DAFTAR KATA, bukan nama file**. Versi pertama aturan ini
berbunyi "satu kata tanpa spasi di file `CLASS*` jangan diterjemahkan", dan itu
**salah**: di `CLASSART.bin` satu kata berarti label kemampuan
(`Exploder`, `Freeze`, `Reversal`, `Brush`), yang justru **harus**
diterjemahkan. Aturan lama melaporkan `Reversal` → `Serangan Balik` sebagai
minigame rusak. Sekarang `batch.py` mengambil daftar kata dari
`CLASSENGLISH.bin` (`kata_minigame()`) dan hanya menandai kata yang benar-benar
ada di daftar itu. Dikunci di `tools/test_minigame.py` (5 kasus).

Kalau ragu, kosongkan `ID:`.

### 3.5b Kredit: nama, jabatan, dan angka

`CREDITS.bin` (batch 10) bukan teks game biasa:

| Isi | Contoh | Perlakuan |
|---|---|---|
| Nama orang | `Tom Schulz`, `Mark Tennant` | **jangan diterjemahkan** |
| Jabatan | `Production`, `Written By` | boleh diterjemahkan |
| Angka mentah | `1`, `2`, `288` | **jangan disentuh** |
| Newline literal | `\n` di akhir baris | **wajib dipertahankan** |

Kalau ragu, kosongkan `ID:`.

### 3.6 ASCII saja

Font game hanya ASCII. **Dilarang**: `é` `ñ` `ü` `á` `“` `”` `‘` `’` `—` `…`
dan semua huruf beraksen. Pakai `"` `'` `-` `...` biasa.

### 3.7 Fragmen kalimat

Sebagian baris adalah **potongan** kalimat yang disambung game, bukan kalimat
utuh. Tandanya: diawali huruf kecil, atau diakhiri spasi.

- Terjemahkan sebagai potongan, jangan dipaksa jadi kalimat penuh.
- Jangan menambahkan huruf kapital di awal kalau aslinya huruf kecil.
- **Pertahankan spasi di akhir** kalau aslinya ada spasi di akhir.

### 3.7a Kapitalisasi

Tiga tingkat, sesuai jenis teksnya (lengkap di `TRANSLATE.md` §2.6):

| Jenis | Aturan | Contoh |
|---|---|---|
| KAPITAL SEMUA (tombol/menu) | pertahankan | `SAVE` → `SIMPAN` |
| Label / judul ≤ 4 kata | Title Case boleh | `Masuk Tanpa Izin` |
| Kalimat penuh | kata depan & sambung huruf kecil | `Kabur dari Guru`, bukan `Kabur Dari Guru` |

Pengecualian: kata majemuk (`Celana Dalam`, `Pakaian Dalam`) bukan preposisi;
awal kalimat dan kata setelah `~n~` tetap kapital.

Periksa: `python tools/batch.py check` (laporan `eyd`).
Perbaiki: `python tools/batch.py case --write`.

### 3.7b Penomoran dan nama gerakan

**Angka Arab, bukan Romawi** untuk nomor seri game:

```
CHAPTER I -> BAB 1        A Little Help II -> Sedikit Bantuan 2
```

Pengecualian: nama diri/peristiwa (`Perang Dunia II`), dan `V` pada
`Sweater Leher V` (bentuk leher baju, bukan angka).

**Nama gerakan & kontrol diterjemahkan**, dan satu daftar wajib seragam:

```
Uppercut -> Pukulan Naik      Headbutt -> Sundulan (bukan "Tendangan kepala")
Sprint   -> Lari Cepat        Grapple  -> Cengkeram
```

Pakai `Kombinasi`, jangan campur dengan `Combo`.

### 3.8 Panjang

Targetkan **≤ 130%** panjang Inggris. Untuk menu dan tombol, usahakan **sama
atau lebih pendek**, supaya tata letak tidak rusak.

---

## 4. Kalau ragu

**Biarkan `ID:` kosong.** Baris kosong berarti game memakai teks Inggris
asli — aman, tidak merusak apa pun. Baris yang salah bisa merusak tampilan.

Lebih baik 700 baris benar + 25 kosong, daripada 725 baris dengan tag hilang.

---

## 5. Yang TIDAK boleh kamu lakukan

- ❌ Menjalankan perintah apa pun (`python`, `git`, dsb). Kamu hanya
  menyunting satu file teks.
- ❌ **Menulis ulang file batch dari skrip/dict.** Ini pernah menghancurkan
  batch 1: 111 entri hilang dan 12 terjemahan menempel di entri salah.
  Kunci sebuah entri adalah `id=0x...`, **bukan** nomor urut. Baca
  [`NOTE.md`](NOTE.md).
- ❌ Mengubah `>>>`, `EN:`, `id=`, `max=`, `tags=`.
- ❌ Menambah, menghapus, atau mengurutkan ulang blok.
- ❌ Menyentuh `text/english.txt`, `text/indonesian.txt`, `work/`,
  `backup/`, ISO, atau file batch lain.
- ❌ Mengubah nama file.
- ❌ Menulis penjelasan di dalam file. File harus tetap formatnya sama persis.

---

## 6. Setelah selesai

1. Simpan file batch itu apa adanya (format dan urutan tetap).
2. **Berhenti.** Jangan lanjut ke batch berikutnya dalam sesi yang sama.
3. Laporkan singkat:
   - nama file batch yang kamu kerjakan
   - jumlah baris yang berhasil diterjemahkan
   - jumlah baris yang kamu biarkan kosong, dan alasannya
   - istilah baru yang kamu tetapkan (untuk masuk glosarium)

Penggabungan, validasi, dan inject dikerjakan oleh proses lain — **bukan
tugasmu**.

---

## 7. Contoh lengkap

### Contoh 1 — menu (pakai `kamu`)

```
>>> FRONTEND.bin #127 id=0x0A1B2C3D max=14 tags=-
EN: Save Game
ID: Simpan Permainan
```

### Contoh 2 — dialog (pakai `kau`)

```
>>> 1-02B_SUB.bin #0 id=0x011C392F max=43 tags=-
EN: Hey - you're the new kid!
ID: Hei - kau anak baru ya!
```

### Contoh 3 — tag wajib dipertahankan

```
>>> 1-09B_SUB.bin #0 id=0x0234ABCD max=81 tags=~n~
EN: Here's the super slingshot. ~n~I think you'll need it.
ID: Ini ketapel super. ~n~Kau pasti membutuhkannya.
```

### Contoh 4 — variabel angka

```
>>> GENERAL.bin #512 id=0x04AB1234 max=20 tags=~i~
EN: Pranks: ~i~ / 5
ID: Kejahilan: ~i~ / 5
```

### Contoh 5 — tombol (jangan dihapus)

```
>>> FRONTEND.bin #300 id=0x05CD9876 max=60 tags=~x~ ~o~ ~dup~ ~t~
EN: ~x~ Choose  ~o~ Delete  ~dup~~dright~~ddown~~dleft~ Navigate  ~t~ Back
ID: ~x~ Pilih  ~o~ Hapus  ~dup~~dright~~ddown~~dleft~ Arahkan  ~t~ Kembali
```

### Contoh 6 — potongan kalimat (spasi akhir dipertahankan)

```
>>> 1_02.bin #15 id=0x06EF5555 max=90 tags=-
EN: You should probably change into your uniform if you don't want to get 
ID: Kau sebaiknya ganti ke seragammu kalau tidak mau kena masalah 
```

### Contoh 7 — salah vs benar

| | |
|---|---|
| ❌ | `EN: ~x~ Try again  ~o~ Instructions  ~t~ Exit` → `ID: Ulangi  Petunjuk  Keluar` |
| ✅ | `ID: ~x~ Ulangi  ~o~ Petunjuk  ~t~ Keluar` |
| ❌ | `EN: Egg ~i~ students.` → `ID: Lempar telur ke beberapa murid.` |
| ✅ | `ID: Lempar telur ke ~i~ murid.` |
| ❌ | `EN: Gimme a break, loser.` → `ID: Yaudah deh, santai aja kawan.` |
| ✅ | `ID: Sudahlah, dasar pecundang.` |
| ❌ | `EN: Back` (menu) → `ID: Kembali ya` |
| ✅ | `ID: Kembali` |

---

## 8. Ringkasan satu paragraf

Buka satu file `text/batch/indonesian_batch_N.txt`, baca `TRANSLATE.md`, lalu
isi setiap baris `ID:` dengan terjemahan Indonesia baku bergaya subtitle film
yang sesuai nada aslinya. Gunakan `kau` untuk dialog dan `kamu` untuk menu/UI.
**Yang diterjemahkan hanya teks yang terbaca — semua tag `~...~`, angka, dan
simbol tombol wajib dipertahankan persis.** Jangan terjemahkan nama diri,
jangan pakai huruf non-ASCII, jangan ubah `>>>` atau `EN:`. Kalau ragu,
biarkan `ID:` kosong. Setelah file itu selesai, berhenti dan laporkan.

---

## 9. Tugas fase 2 (kalau kamu ditugaskan file ini)

File: **`text/scripts_english.txt`** — hanya **27 baris**. Isinya kalimat yang
ditulis langsung di dalam script game, jadi tidak ada di bank teks. Aturan
bahasanya sama persis dengan bagian 3 di atas. Bedanya **hanya satu**:

> ### ⚠️ Terjemahan TIDAK BOLEH lebih panjang dari teks Inggris.

Bukan saran gaya, tapi batas teknis. Script game menyimpan offset absolut,
jadi panjang string tidak boleh berubah. `len=` di penanda menunjukkan batas
persisnya dalam **byte**.

```
>>> 1_02.lur @0x4D9F len=25 tags=-
EN: Hey you two, break it up!
ID: 
```

| Panjang terjemahan | Akibat |
|---|---|
| ≤ `len=` | ✅ diterima, sisa tempat diisi spasi otomatis |
| > `len=` | ❌ **ditolak** oleh `check` / `inject` |

Karena itu ringkaslah. Contoh yang benar untuk `len=25`:
`Hei kalian, pisah sana!` (22 byte) ✅ — bukan
`Hei kalian berdua, sudahi ini!` (30 byte) ❌.

Aturan tambahan:

- Jangan menambahkan spasi di akhir untuk "memenuhi" `len=`; tool yang mengisi.
- Tiga baris punya spasi di awal (` Your made $`, ` in profit`,
  ` Now we can open the main door`) karena disambung game dengan angka atau
  kalimat lain. **Pertahankan spasi di awal itu.**
- Nama pembicara di awal baris (`LOLA:`, `JIMMY:`, `Ms. Phillips:`) ikut
  diterjemahkan hanya kalau perlu — sebaiknya biarkan apa adanya, karena
  itulah cara game menampilkan nama di subtitle.
- Penanda di sini memakai `@0x4D9F` (offset), bukan `id=`. Sama seperti fase 1:
  **jangan diubah.**
