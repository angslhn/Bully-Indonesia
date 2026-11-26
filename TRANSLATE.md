# TRANSLATE.md — Aturan Terjemahan Bully PS2 ke Bahasa Indonesia

Dokumen ini **kontrak kerja untuk agent penerjemah**. Baca seluruhnya sebelum
menerjemahkan satu baris pun. Tujuannya: hasil terjemahan konsisten, sesuai
konteks, dan bisa langsung di-inject tanpa error.

---

## 1. Input, Output, dan Aturan Emas

| | |
|---|---|
| **Input / acuan** | `text/english.txt` — teks Inggris asli, ber-penanda. **Jangan diubah.** |
| **Output** | `text/indonesian.txt` — file yang kamu isi. **Hanya file ini yang diubah.** |
| **Batch kerja** | `text/batch/batch_NNN.txt` — opsional, untuk kerja bertahap |

### Aturan emas (satu-satunya yang tidak boleh dilanggar)

> **Yang diterjemahkan HANYA teks yang bisa dibaca pemain.**
> Semua kode di dalam `~...~`, semua angka, dan semua tanda baca khusus adalah
> **mesin game**, bukan teks. Jangan pernah menghapus, memotong, menggabung,
> atau "merapikan" kode itu. Kalau sebuah tag hilang, game bisa menampilkan
> teks salah, kehilangan tombol, atau **crash**.

Jangan pernah mengubah `english.txt`, `work/`, `backup/`, atau ISO.
Hasil akhir yang diharapkan: `indonesian.txt` siap di-inject.

### Format `indonesian.txt`

```
>>> 1-02B_SUB.bin #0 id=0x011C392F max=43 tags=-
ID: Hei - kau anak baru ya!
```

- `>>>` = penanda. Berisi nama file, nomor urut, `id` hash, `max`, `tags`.
  **Jangan diubah, jangan dihapus, jangan diurutkan ulang.**
- `ID:` = satu-satunya baris yang kamu isi.
- Urutan baris harus tetap sama persis dengan aslinya.
- Baris `;` adalah komentar, biarkan.

### Padanan di `english.txt`

```
>>> 1-02B_SUB.bin #0 id=0x011C392F
EN: Hey - you're the new kid!
```

Penanda `>>>` di kedua file **identik**. Pakai itu untuk mencocokkan baris.
Baris `EN:` hanya acuan baca — kalau kamu menulisnya di batch, nilainya
diabaikan saat merge.

---

## 2. Aturan Bahasa (WAJIB)

### 2.1 Register: bahasa Indonesia baku, seperti subtitle film

Tulis seperti **subtitle film Indonesia** — bukan bahasa gaul, bukan bahasa
sekolahan, bukan bahasa chat.

- **Baku tapi luwes.** Kalimat terasa alami diucapkan, tapi tidak memakai
  bentuk non-baku (`nggak`, `gimana`, `udah`, `bikin`, `aja`, `dong`, `banget`,
  `makasih`).
- **Jangan ramah berlebihan.** Hindari menambah sapaan, pemanis, atau
  partikel yang tidak ada di teks Inggris. Kalimat Inggris yang ketus tetap
  ketus; yang kasar tetap kasar; yang datar tetap datar.
- **Ikuti nada aslinya.** Sarkasme, ancaman, ledekan, dan makian harus
  terasa sama tajamnya. Jangan dilembutkan. Bully adalah game tentang
  perundungan — dialognya memang kasar, jangan disensor jadi sopan.
- **Ringkas.** Subtitle dibaca sekilas. Buang kata yang tidak menambah makna.
- **Jangan menambah informasi** yang tidak ada di teks Inggris (tidak
  menjelaskan, tidak menambahkan nama, tidak menambahkan konteks).
- **Pertahankan bentuk aslinya**: kalau Inggrisnya KAPITAL SEMUA (tombol/menu),
  Indonesia juga KAPITAL SEMUA. Tapi untuk kalimat dan judul, kapitalisasi
  mengikuti EYD — lihat §2.6.

Contoh nada:

| Inggris | Salah (terlalu ramah/gaul) | Benar (baku, sesuai nada) |
|---|---|---|
| `Gimme a break, loser.` | `Yaudah deh, santai aja kawan.` | `Sudahlah, dasar pecundang.` |
| `Get off man.` | `Mohon maaf, tolong minggir ya.` | `Pergi sana.` |
| `You're dead new kid, dead.` | `Wah kamu habis deh, anak baru.` | `Kau habis, anak baru. Habis.` |
| `Hey - you're the new kid!` | `Halo! Kamu anak baru ya, selamat datang!` | `Hei - kau anak baru ya!` |
| `Yeah, what's it to you?` | `Iya dong, emang kenapa gitu?` | `Iya, memangnya kenapa?` |
| `You feckless maggots.` | `Kalian anak-anak yang kurang ajar.` | `Dasar belatung tak berguna.` |

### 2.2 Kata ganti: `kau` vs `kamu` — WAJIB dan mutlak

Ditentukan oleh **jenis teks**, bukan selera.

| Jenis teks | Kata ganti | Contoh |
|---|---|---|
| **Percakapan / dialog in-game** | **`kau`** dan **`-mu`** | `Kau anak baru ya?` · `Sekolahmu memang terbaik.` |
| **Menu, tombol, info sistem, tips, pesan UI** | **`kamu`** dan **`-mu`** | `Simpan progres kamu` · `Pilih karakter kamu` |

Cara menentukan jenis teks:

- **Dialog / percakapan** → ada pembicara, kalimat orang pertama/kedua,
  biasanya di file misi (`1-02B_SUB.bin`, `1_02.bin`, `2_05.bin`, dst),
  dan `GENERAL.bin` untuk pesan yang diucapkan karakter.
- **Menu / sistem / UI** → `FRONTEND.bin` hampir seluruhnya, plus label
  tombol, nama opsi, pesan error, nama item, judul misi, dan tips loading.

Kalau ragu: apakah kalimat itu **diucapkan karakter** (→ `kau`) atau
**dibaca pemain sebagai antarmuka** (→ `kamu`)?

Selain itu: **jangan** memakai `Anda` (terlalu formal) dan jangan memakai
`elo/gue/lu` (terlalu gaul).

### 2.3 Konsistensi istilah (WAJIB)

**Satu istilah Inggris = satu padanan Indonesia, di seluruh game.**

Kalau sebuah kata/frasa sudah kamu terjemahkan di satu tempat, terjemahan
yang sama **harus** dipakai di tempat lain. Ini berlaku untuk:

- nama tempat, kelas, aktivitas, item, dan istilah sistem;
- kata kerja perintah (`Press`, `Hold`, `Return`, `Find`, `Use`, `Exit`);
- nama misi dan judul bab;
- umpatan dan ledekan yang berulang.

Banyak teks di game ini **duplikat persis** (578 baris). `indonesian.txt`
punya baris terpisah untuk tiap kemunculan, jadi terjemahkan **semuanya
dengan hasil yang sama**. Kalau kamu mengubah pilihan terjemahan sebuah
istilah, ubah **semua** kemunculannya.

`inject` juga otomatis menyalin terjemahan ke baris duplikat yang masih
kosong, tapi tetap periksa hasilnya.

### 2.4 Nama diri, gelar, dan nama tempat

**Nama orang — JANGAN diterjemahkan:** `Jimmy`, `Gary`, `Pete`/`Petey`,
`Russell`, `Johnny`, `Lola`, `Mandy`, `Edna`, `Algie`, `Gord`, `Earnest`,
`Bucky`, `Tad`, `Derby`, `Bif`, `Chad`, `Bryce`, `Justin`, `Norton`, `Hal`,
`Zoe`, `Beatrice`, `Christy`, `Pinky`, `Angie`, `Kirby`, `Trent`, `Damon`,
`Lefty`, `Vance`, `Lucky`, `Ricky`, `Peanut`, `Omar`, `Melvin`, `Thad`,
`Wade`, `Cornelius`, `Davis`, `Constantinos`, `Parker`, `Bo`, `Jerry`, `Leon`,
`Juri`, `Duncan`, `Gurney`.

**Nama keluarga — JANGAN diterjemahkan:** `Hopkins`, `Hattrick`, `Philips`,
`Galloway`, `Burton`, `Crabbitt`, `Wiggins`, `Danvers`, `Watts`.

**Gelar — DITERJEMAHKAN** (keputusan pengguna: "terjemahkan semua"):

| Inggris | Indonesia |
|---|---|
| `Mr.` / `Mr` | `Pak` |
| `Mrs.` / `Mrs` | `Nyonya` |
| `Ms.` / `Miss` | `Nona` |
| `Dr.` / `Dr` | `Dokter` |

Contoh: `Mr. Galloway` → `Pak Galloway`, `Miss Abby` → `Nona Abby`,
`Dr. Watts` → `Dokter Watts`, `Mrs. Lisburn` → `Nyonya Lisburn`.

**Pengecualian:** baris yang **hanya berisi nama pembicara** (EN-nya persis
`Miss Danvers`, `Mrs.Lisburn`) adalah label nama di subtitle, bukan kalimat.
Baris itu dibiarkan apa adanya, sama seperti aturan nama pembicara di
`RULES.md` §3.7.

**Julukan, bukan gelar.** `Mr. Big` di `4-03_SUB.bin #0` bukan sapaan sopan,
melainkan julukan sarkastis untuk seseorang yang merasa berkuasa. Diterjemahkan
utuh menjadi `Tuan Besar` — `Pak Big` akan menyisakan kata Inggris di tengah
kalimat Indonesia. Aturannya: kalau kata setelah gelar **bukan nama orang**
(`Mr. Big`, `Mr. Muscles`), terjemahkan seluruhnya; kalau itu nama keluarga
(`Mr. Galloway`), gelarnya saja yang diterjemahkan.

**Nama tempat:** bagian yang berupa nama khas tetap, bagian yang berupa kata
umum diterjemahkan.

| Inggris | Indonesia | Status |
|---|---|---|
| `Bullworth` | `Bullworth` | tetap |
| `Bullworth Academy` | `Akademi Bullworth` | dipakai |
| `Old Bullworth Vale`, `New Coventry` | tetap | dipakai |
| `Carnival` | `Karnaval` | dipakai |
| `Funhouse` | `Rumah Hiburan` | dipakai |
| `Observatory` | `Observatorium` | dipakai |
| `Junkyard` | `Tempat Rongsokan` | dipakai |
| `Chem Plant` | `Pabrik Kimia` | dipakai |
| `Billy Crane's Travelling Carnival` | `Karnaval Keliling Billy Crane` | dipakai |
| `Blue Skies`, `Happy Volts`, `Chez Louis` | tetap | belum muncul di batch 1–6 |

Kalau nanti muncul nama tempat baru yang bentuknya "kata umum + nama khas",
terjemahkan bagian kata umumnya dan pertahankan nama khasnya. Kalau ragu,
biarkan utuh.

**Judul game:** `Bully` — tetap.

Nama diri tetap memakai huruf kapital awal seperti aslinya.

### 2.5 Glosarium — pakai ini, jangan bikin versi lain

| Inggris | Indonesia |
|---|---|
| Respect | Respek |
| Greaser | Greaser |
| Nerd | Nerd |
| Jock | Jock |
| Prefect | Prefek |
| Townie | Townie |
| Dropout | Dropout |
| Clique | Kelompok |
| Hobo | Gelandangan |
| Chapter | Bab |
| Mission | Misi |
| Errand | Tugas |
| Task | Tugas |
| Objective | Sasaran |
| Trophy | Trofi |
| Class | Kelas |
| Detention | Hukuman |
| Dorm | Asrama |
| Cafeteria | Kantin |
| Library | Perpustakaan |
| Gym | Gym |
| Principal | Kepala Sekolah |
| Teacher | Guru |
| Save | Simpan |
| Load | Muat |
| Quit | Keluar |
| Continue | Lanjut |
| Retry | Ulangi |
| Confirm | Konfirmasi |
| Cancel | Batal |
| Back | Kembali |
| Yes / No | Ya / Tidak |
| Options | Opsi |
| Audio | Audio |
| Controller | Kontroler |
| Language | Bahasa |
| Health | Darah |
| Stamina | Stamina |
| Weapon | Senjata |
| Inventory | Inventaris |
| Item | Item |
| Money | Uang |
| Reward | Hadiah |
| Bonus | Bonus |
| Complete | Selesai |
| Percent | Persen |
| Race | Balapan |
| Bike | Sepeda |
| Skateboard | Papan luncur |
| Slingshot | Ketapel |
| Firecracker | Petasan |
| Itching Powder | Bubuk Gatal |
| Stink Bomb | Bom Bau |
| Marbles | Kelereng |
| Uniform | Seragam |
| Locker | Loker |
| Candy | Permen |
| Soda | Soda |
| Chocolate | Cokelat |
| Flowers | Bunga |
| Gift | Hadiah |
| Camera | Kamera |
| Photo | Foto |
| Album | Album |
| Store / Shop | Toko |
| Carnival | Karnival |
| Funhouse | Rumah Hiburan |
| Observatory | Observatorium |
| Junkyard | Tempat Rongsokan |
| Beach | Pantai |
| Park | Taman |
| Boxing | Tinju |
| Wrestling | Gulat |
| Art | Seni |
| English | Bahasa Inggris |
| Chemistry | Kimia |
| Biology | Biologi |
| Geography | Geografi |
| Music | Musik |
| Photography | Fotografi |
| Kiss | Cium |
| Taunt | Ejek |
| Grapple | Cengkeram |
| Press | Tekan |
| Hold | Tahan |
| Return | Kembalikan |
| Find | Cari |
| Use | Pakai |
| Exit | Keluar |
| Navigate | Arahkan |
| Watch | Tonton |
| Hit | Pukul |
| Block | Tangkis |
| Lock On | Kunci Target |
| Dodgeball | Bola Dodge |
| Round | Ronde |
| Bet | Taruhan |
| Score | Skor |
| Radar | Radar |
| Minimap | Peta mini |
| Knocked out / KO | Pingsan / KO |
| Passed out | Pingsan |

**`Knocked out` = `pingsan`, bukan `terpukul`.** Dalam bahasa Indonesia
`terpukul` lebih sering berarti "terkejut" atau "tersinggung", bukan hilang
kesadaran. Untuk baris seperti `Gary was knocked out.`, konteksnya jelas
pingsan. `KO` tetap `KO` karena sudah lazim di layar pertarungan.

Hati-hati: `knock` punya arti lain yang **tidak** berarti pingsan —
`knock out the windows` = memecahkan kaca, `knock the broom over` =
menjatuhkan sapu, `knock it off` = menyuruh berhenti.

Kalau menemukan istilah penting yang belum ada di tabel ini, **catat
pilihannya** dan pakai konsisten sampai akhir.

### 2.6 Kapitalisasi — ikuti EYD, bukan huruf Inggris

Bahasa Indonesia **tidak punya Title Case**. Huruf kapital dipakai untuk huruf
pertama kalimat dan untuk nama diri; kata depan dan kata sambung tetap huruf
kecil, termasuk di tengah judul.

Tiga tingkat, ditentukan oleh **jenis teksnya**:

**a. KAPITAL SEMUA dipertahankan.** Ini desain UI, bukan bahasa.

```
EN: SAVE              ID: SIMPAN
EN: CHAPTER 2         ID: BAB 2
EN: OFF               ID: MATI
EN: STATUS            ID: STATUS
```

**b. Judul, label menu, nama statistik — Title Case boleh.** Ini bukan
kalimat, jadi EYD tidak mengikat. Ikuti bentuk aslinya supaya seragam dengan
label lain di layar yang sama. Batas praktisnya: **≤ 4 kata** dan tanpa tanda
baca akhir kalimat.

```
EN: No Pictures Available      ID: Tidak Ada Gambar Tersedia
EN: Distance Travelled On Foot ID: Jarak Tempuh Kaki
EN: Trespassing                ID: Masuk Tanpa Izin
EN: Money Spent In The Store   ID: Uang Dibelanjakan di Toko
```

Perhatikan baris terakhir: begitu jadi kalimat/lebih panjang, `di` huruf kecil.

**c. Kalimat penuh — kata depan & sambung WAJIB huruf kecil.**

```
EN: Restart Game From The Beginning
ID: Mulai Ulang Permainan dari Awal        ← "dari" kecil
EN: Escaped From Teacher
ID: Kabur dari Guru                        ← "dari" kecil
EN: Knocked Out By Nerd
ID: Dibuat Pingsan oleh Nerd               ← "oleh" kecil
```

Kata yang wajib huruf kecil kalau bukan kata pertama:

> `di` `ke` `dari` `pada` `untuk` `dengan` `dalam` `oleh` `terhadap` `tentang`
> `antara` `tanpa` `bagi` `demi` `guna` `sampai` `hingga` `sejak` `selama`
> `menurut` `melalui` `sebagai` `dan` `atau` `yang` `tetapi` `tapi` `karena`
> `jika` `kalau` `saat` `ketika` `setelah` `sebelum` `serta` `bahwa` `agar`
> `supaya` `sehingga` `meskipun` `walaupun` `sebab`

Kata pertama tiap baris tetap kapital, juga setelah tag yang memulai baris
baru seperti `~n~`:

```
ID: ~a~!~n~Tidak semua file di kartu memori ... di slot KARTU MEMORI 1
                 ↑ "di" kecil                    ↑ "di" kecil
```

**Awal kalimat tetap kapital**, juga setelah `.` `!` `?` `:` `-`:

```
ID: ...tidak cukup. Untuk menyimpan data, diperlukan ~i~KB ruang.
                    ↑ kapital: awal kalimat baru
```

**Kata majemuk bukan preposisi** — jangan dikecilkan:

```
ID: Celana Dalam Putih     ← "Dalam" bagian kata benda
ID: Pakaian Dalam
```

**Pemeriksaan otomatis:** `python tools/batch.py check` melaporkan baris yang
melanggar sebagai peringatan lunak `eyd`. Untuk memperbaiki sekaligus:

```
python tools/batch.py case            # lihat saja
python tools/batch.py case --write    # perbaiki di file
```

Alat itu hanya mengubah baris `ID:`, tidak menyentuh header, `EN:`, tag, atau
urutan blok, dan aman dijalankan berulang.

#### 2.6a Penomoran: pakai angka Arab

Nomor seri game ditulis dengan **angka Arab**, bukan angka Romawi. Pembaca
Indonesia jauh lebih terbiasa dengan `BAB 2` daripada `BAB II`, dan campuran
keduanya di satu layar terlihat tidak konsisten.

```
EN: CHAPTER I        ID: BAB 1          (bukan BAB I)
EN: CHAPTER IV       ID: BAB 4          (bukan BAB IV)
EN: A Little Help II ID: Sedikit Bantuan 2
EN: Busting In Part I ID: Menerobos Bagian 1
```

Angka yang **dieja** di teks Inggris juga disamakan, supaya satu seri memakai
gaya yang sama:

```
EN: CHAPTER SEVEN : SUMMER    ID: BAB 7 : MUSIM PANAS
```

**Pengecualian — jangan diubah:**

- Nama diri dan peristiwa bersejarah: `Perang Dunia II`, `Henry VIII`.
- Bukan angka sama sekali: `V` pada `Sweater Leher V` (bentuk leher baju),
  `I` sebagai kata ganti bahasa Inggris.

#### 2.6b Nama gerakan, jurus, dan kontrol

Nama gerakan **diterjemahkan**, karena pemain membacanya sebagai instruksi,
bukan sebagai nama merek. Satu daftar harus memakai istilah yang seragam.

```
EN: Uppercut         ID: Pukulan Naik
EN: Leg Sweep        ID: Sapu Kaki
EN: Heavy Kick       ID: Tendangan Kuat
EN: Roundhouse Kick  ID: Tendangan Putaran
EN: Overhead Punch   ID: Pukulan Atas
EN: Headbutt         ID: Sundulan          (bukan "Tendangan kepala")
EN: Grapple          ID: Cengkeram
EN: Sprint           ID: Lari Cepat
```

Istilah `Combo` **jangan dicampur** dengan `Kombinasi`. Pakai satu saja:

```
EN: 5-Hit Combo      ID: Kombinasi 5 Pukulan     (bukan "Combo 5 Pukulan")
```

Nama diri tetap utuh meski berada di daftar yang sama: `Gary`, `Petey`,
`Bullworth`. Nama merek pakaian tetap utuh: `Aquaberry`, `Spandex`.

---

## 3. Tag dan Simbol — JANGAN DIHAPUS (WAJIB)

Bagian ini adalah hasil pembacaan langsung data game, bukan perkiraan.
**Jumlah dan jenis tag harus sama dengan teks Inggris.** Posisi boleh
digeser agar kalimat Indonesia mengalir enak.

### 3.1 Tag kontrol & tata letak

| Tag | Arti | Contoh asli |
|---|---|---|
| `~n~` | pindah baris | `Baris satu~n~baris dua` |
| `~t~` | ikon tombol **Segitiga** | `~t~ - Ambil senjata.` |
| `~x~` | ikon tombol **Silang** | `~x~ Lanjut` |
| `~o~` | ikon tombol **Lingkaran** | `~o~ Lompat` |
| `~s~` | ikon tombol **Kotak** | `~s~ Oper` |
| `~dup~` `~ddown~` `~dleft~` `~dright~` | ikon tombol **D-pad** | `~dup~ Naikkan Taruhan` |
| `~L1~` `~R1~` `~L2~` `~R2~` `~L3~` `~R3~` | ikon tombol **L/R** | `Tekan ~R2~ + ~s~` |
| `~left~` `~right~` | ikon panah kiri/kanan | `~left~~lstick~~right~` |
| `~lstick~` `~rstick~` | ikon **stik analog** | `~lstick~ untuk menyetir` |
| `~bullet~` | tanda butir untuk bar statistik | `Kecepatan: ~bullet~ ~bullet~ ~bullet~` |
| `~nbsp~` | spasi tak-terpisah | `PlayStation~nbsp~2` |
| `~rtm~` | simbol merek dagang ® | `PlayStation~rtm~2` |
| `~copyr~` | simbol hak cipta © | `~copyr~ 1995` |
| `~cent~` | simbol sen (mata uang) | `hanya 25~cent~!` |
| `~infinity~` | simbol tak terhingga | `(~infinity~)` |

### 3.2 Tag variabel — diisi game saat berjalan

Ini **bukan** teks dan **bukan** gaya huruf. Game menggantinya dengan angka
atau nama. Kalau dihapus, angka/nama itu hilang dari layar.

| Tag | Isi yang diganti game |
|---|---|
| `~i~` | bilangan bulat (skor, jumlah, hitungan) |
| `~f~` | bilangan desimal |
| `~z~` | digit angka (jam/tanggal) |
| `~a~` | teks/nama (nama misi, nama item, nama karakter) |
| `~1~` | nilai berulang pada satu kalimat |
| `~q~` | nama/penanda objek |
| `~B~` | ikon tombol khusus |
| `~r2~` | ikon R2 varian |

Contoh nyata:

```
EN: Pranks: ~i~ / 5
ID: Kejahilan: ~i~ / 5          <- ~i~ tetap, hanya kata yang diterjemah

EN: Page ~i~/~i~
ID: Halaman ~i~/~i~

EN: ~t~ Start "~a~"
ID: ~t~ Mulai "~a~"
```

### 3.3 Tag kode warna & gaya

| Tag | Arti |
|---|---|
| `~g~` | mulai teks warna (biasanya hijau) |
| `~w~` | mulai teks warna putih |
| `~y~` | mulai teks warna kuning/sorot |
| `~h~` | mulai teks sorot tombol |
| `~dup~` | penanda urutan tombol berulang |

Tag ini **berpasangan dengan teks sesudahnya**. Jangan dipindah ke posisi
yang membuat warna salah kena:

```
EN: ~g~New Record Set!! ~w~~1~ minutes ~g~and ~w~~1~ seconds.
ID: ~g~Rekor Baru!! ~w~~1~ menit ~g~dan ~w~~1~ detik.
```

### 3.4 Tag ikon & penanda peta

`~objective~`, `~mission~`, `~errand~`, `~race~`, `~job~`, `~class~`,
`~vendetta~`, `~bike~`, `~bus~`, `~save~`, `~blipup~`, `~blipdown~`,
`~ambient~`, `~enemy~`, `~genstore~`, `~clothing~`, `~logo~`, `~tod~`,
`~s_kiss~`, `~s_greet~`, `~s_taunt2~`, `~s_sorry~`, `~s_pay~`, `~s_shove~`,
`~s_humil~`, `~s_flower~`, `~special1~`, `~special2~`, `~special3~`

Ini menyisipkan **gambar ikon** ke dalam kalimat. Perlakukan seperti kata:
boleh digeser posisinya, **jangan dihapus atau diduplikasi**.

### 3.5 Contoh benar vs salah

```
EN: Here's the super slingshot. ~n~I think you'll need it.
ID: Ini ketapel super. ~n~Kau pasti membutuhkannya.        ✓
ID: Ini ketapel super. Kau pasti membutuhkannya.           ✗ (~n~ hilang)

EN: ~x~ Try again  ~o~ Instructions  ~t~ Exit
ID: ~x~ Ulangi  ~o~ Petunjuk  ~t~ Keluar                   ✓
ID: Ulangi  Petunjuk  Keluar                               ✗ (3 tombol hilang)

EN: Egg ~i~ students.
ID: Lempar telur ke ~i~ murid.                             ✓
ID: Lempar telur ke beberapa murid.                        ✗ (~i~ hilang)
```

---

## 4. Aturan Teknis (WAJIB — kalau dilanggar, inject gagal)

### 4.1 Jangan mengubah penanda

- Jangan ubah/geser/hapus `>>>`, `id=`, `max=`, `tags=`.
- Jangan ubah urutan baris, jangan tambah/hapus baris `>>>`.
- Kalau sebuah baris belum diterjemahkan, biarkan `ID:` kosong.

### 4.2 Escape

- Newline asli ditulis `\n` (dua karakter: backslash + n), **bukan** enter.
- Backslash asli ditulis `\\`.
- Jangan menambahkan enter di tengah baris `ID:`.

### 4.3 String kosong dan spasi tepi

- `ID: -` berarti string **dikosongkan**. Pakai hanya kalau teks Inggrisnya
  memang kosong atau hanya spasi.
- Baris yang isinya hanya spasi (`EN:  `) → tulis `ID: -`.
- Beberapa baris Inggris **sengaja** diakhiri atau diawali spasi karena
  merupakan potongan kalimat yang disambung game. **Pertahankan** spasi itu.

### 4.4 Fragmen kalimat

330 baris diawali huruf kecil dan 294 diakhiri spasi: itu **potongan kalimat**
yang disambung game, bukan kalimat utuh.

- Terjemahkan sebagai potongan, jangan dipaksa jadi kalimat penuh.
- Jangan menambahkan huruf kapital di awal kalau aslinya huruf kecil.
- Jaga agar sambungannya masih enak dibaca.
- Pertahankan spasi di akhir kalau aslinya ada.

```
EN: you just arrived at the toughest school in the country
ID: kau baru saja tiba di sekolah terkeras di negeri ini

EN: and I'm offering to be your friend.
ID: dan aku menawarkan diri jadi temanmu.
```

### 4.5 Angka dan tanda `%`

- Jangan mengubah, menghapus, atau menggandakan tanda `%`.
- `%` biasanya mengikuti tag variabel (`~f~%`), jadi biarkan menempel.
- Jangan menerjemahkan isi variabel.

```
EN: game percentage completed: ~f~%
ID: persentase permainan selesai: ~f~%
```

### 4.6 Huruf — ASCII saja

Font game hanya ASCII. **Jangan memakai huruf beraksen atau non-ASCII**:
tidak ada `é`, `ñ`, `ü`, tanda kutip keriting `"` `"`, tanda pisah `—`,
elipsis `…`. Pakai ASCII biasa: `"`, `'`, `-`, `...`.

`inject` menolak baris yang mengandung karakter di luar ASCII, jadi kesalahan
ini akan langsung ketahuan.

### 4.7 Panjang teks

Batas panjang bersifat **global**, bukan per baris. Satu baris boleh lebih
panjang dari Inggrisnya selama total keseluruhan masih muat.

- Targetkan terjemahan **≤ 130%** panjang Inggris. Bahasa Indonesia biasanya
  +10–25%, jadi ini wajar.
- `max` di penanda adalah **panduan**, bukan dinding keras.
- Untuk teks UI/menu/tombol, usahakan **sama atau lebih pendek** dari
  Inggrisnya supaya tata letak tidak rusak.
- Untuk dialog, kelonggaran lebih besar.

---

## 5. Prosedur Kerja

1. Baca `english.txt` untuk memahami konteks tiap baris.
2. Isi `indonesian.txt` baris per baris, mengikuti penanda yang sama.
3. Kerjakan **per file**, bukan acak, supaya konteks satu adegan tetap utuh.
   Urutan prioritas: `FRONTEND.bin` (menu) → `GENERAL.bin` (item/misi/pesan)
   → dialog misi → `CREDITS.bin` paling akhir.
4. Setelah satu file selesai, cek ulang:
   - jumlah dan jenis tag sama?
   - istilah konsisten dengan glosarium?
   - kata ganti sesuai jenis teks (`kau` untuk dialog, `kamu` untuk UI)?
5. Setelah semua selesai, jalankan validasi (bagian 6).

### Kerja bertahap dengan batch

```bash
python tools/batch.py split --prio     # pecah per file, menu dulu
# ...isi text/batch/indonesian_batch_1.txt, indonesian_batch_2.txt, dst...
python tools/batch.py check            # validasi mekanis semua batch
python tools/batch.py merge            # gabung ke indonesian.txt
python tools/batch.py status           # progres per file
```

Satu batch = satu file utuh (kecuali file > 1200 baris), supaya konteks
satu adegan tidak terbelah ke dua agent berbeda.

---

## 6. Validasi Sebelum Diserahkan

```bash
python tools/bully_text.py inject --dry-run
```

Perintah ini melaporkan:

- baris yang **tag-nya tidak sama** dengan Inggris;
- baris yang mengandung **huruf non-ASCII**;
- baris dengan `id` tidak cocok;
- total ukuran dan apakah masih muat.

Kalau muncul `MASALAH txt`, perbaiki dulu. **Jangan menyerahkan hasil yang
masih bermasalah.**

Setelah bersih:

```bash
python tools/bully_text.py inject    # tulis ke folder kerja
python tools/bully_text.py push      # tulis ke ISO (backup otomatis)
python tools/bully_text.py verify    # pastikan ISO == txt
```

---

## 7. Larangan

- ❌ Mengubah `english.txt`
- ❌ Mengubah penanda `>>>`, `id=`, `max=`, `tags=`
- ❌ Menghapus, memotong, atau menambah tag `~...~` (termasuk `~i~`, `~a~`,
  `~f~`, `~z~` yang berupa variabel)
- ❌ Menghapus simbol tombol (`~x~`, `~o~`, `~s~`, `~t~`, `~R1~`, `~dup~`, ...)
- ❌ Menerjemahkan nama diri dan nama tempat
- ❌ Memakai `kamu` di dialog, atau `kau` di menu
- ❌ Memakai `Anda`, `gue/lu`, `nggak`, `gimana`, `udah`, `aja`, `dong`
- ❌ Menambah kalimat/sapaan yang tidak ada di aslinya
- ❌ Memakai huruf non-ASCII
- ❌ Mengubah urutan atau jumlah baris
- ❌ Menyentuh ISO, `work/`, atau `backup/`

---

## 8. Ringkasan Satu Paragraf

Terjemahkan setiap baris `ID:` di `indonesian.txt` menjadi bahasa Indonesia
baku bergaya subtitle film: ringkas, sesuai nada aslinya, tanpa pemanis.
Gunakan `kau`/`-mu` untuk dialog dan `kamu`/`-mu` untuk menu dan UI.
**Yang diterjemahkan hanya teks yang terbaca; semua tag `~...~`, angka, dan
simbol tombol wajib dipertahankan persis** — jangan dihapus, dipotong, atau
"dirapikan". Jangan terjemahkan nama diri. Pakai glosarium di atas dan jaga
konsistensi istilah di seluruh game. Hasil akhir harus lolos
`python tools/bully_text.py inject --dry-run` tanpa masalah.
