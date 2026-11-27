# COVERAGE.md — Seberapa lengkap terjemahan ini?

Jawaban singkat: **dua sumber teks, dua tool, dua fase. Total 10.874 baris.**

| Fase | Sumber | Baris | Tool | Status |
|---|---|---|---|---|
| 1 | `CONFIG/TEXT/AMERICAN.IMG` (bank teks) | **10.847** | `tools/bully_text.py` | 9.659 terisi (89,0%); sisanya nama/minigame yang sengaja Inggris |
| 2 | `SCRIPTS/SCRIPTS.IMG` (teks di bytecode Lua) | **27** | `tools/scripts_text.py` | 27/27 diterjemah, masuk ISO |

Fase 1 adalah tempat mayoritas teks game: menu, dialog, subtitle, item, misi,
tips. Fase 2 menangkap kalimat yang ditulis langsung di script, sehingga tidak
ada di bank teks dan tidak ikut ter-dump.

---

## Hasil pemindaian seluruh ISO

| Sumber | Isi | Ditangani? |
|---|---|---|
| `CONFIG/TEXT/AMERICAN.IMG` | 218 file, **10.847 baris** | ✅ fase 1 |
| `SCRIPTS/SCRIPTS.IMG` | 269 file `.lur`, 83.609 konstanta string | ✅ fase 2 (27 baris tampil) |
| `CONFIG/DAT/*.DAT` | komentar konfigurasi | ❌ tidak tampil |
| `SLUS_212.69` (ELF) | pesan error internal | ❌ tidak tampil |
| `AUDIO/PLAYLIST/SPEECH.BIN` | 818 MB suara | ❌ audio, bukan teks |
| `TXD/*` | tekstur | ❌ gambar |

Dari 83.609 konstanta string di `SCRIPTS.IMG`, hanya **27** yang benar-benar
teks tampil. Sisanya nama file, kunci lookup, nama objek internal, dan log
developer — menerjemahkannya justru merusak game (lihat bawah).

---

## 27 baris fase 2

Semua ada di `text/scripts_english.txt`. Yang bertanda ✅ punya bukti kuat:
fungsi tampil (`TextPrintString` / `TextPrint` / `QueueTextString`) muncul di
tabel konstanta fungsi yang sama, atau baris berawalan nama pembicara.

| File | Teks | Bukti |
|---|---|---|
| `1_02.lur` | `Hey you two, break it up!` | ✅ fungsi tampil |
| `1_02.lur` | `And you, go into the dorm and change into your uniform!` | ✅ fungsi tampil |
| `2_01.lur` | `Go Find Edna's Bike.` | ✅ fungsi tampil |
| `3_G3.lur` | `LOLA: Wow Jimmy, you really are FAST.` | ✅ pembicara |
| `3_G3.lur` | `LOLA: Here's your reward...` | ✅ pembicara |
| `3_G3.lur` | `JOHNNY: What do you think you're doing?` | ✅ pembicara |
| `3_G3.lur` | `JIMMY: Don't hate the player, hate the game.` | ✅ pembicara |
| `3_G3.lur` | `Try to stay out of the water` | ✅ fungsi tampil |
| `5_06.lur` | `Jimmy: Maybe we can steal that bike and crash it against the barricade!` | ✅ pembicara |
| `5_06.lur` | `Russell: Sure, I like crushing!` | ✅ pembicara |
| `5_06.lur` | `Jimmy: I'll distract the cop, you drive the bike!` | ✅ pembicara |
| `5_06.lur` | `Get to the Bike` | ✅ fungsi tampil |
| `5_07a.lur` | ` Now we can open the main door` | ✅ fungsi tampil |
| `LibDelivery.lur` | `Your made $` | ✅ fungsi tampil |
| `LibDelivery.lur` | ` in profit` | ✅ fungsi tampil |
| `MGArcade.lur` | `You win!` | ✅ fungsi tampil |
| `MGFend.lur` | `You win!` | ✅ fungsi tampil |
| `MGFling.lur` | `You win!` | ✅ fungsi tampil |
| `MGLock.lur` | `You win!` | ✅ fungsi tampil |
| `MGLock.lur` | `You lose.  GAME OVER.` | ✅ fungsi tampil |
| `PhotoFilters.lur` | `Excellent job, now return to the classroom` | ✅ fungsi tampil |
| `PhotoFilters.lur` | `Ms. Phillips: Nice work Jimmy, you're quite the photographer.` | ✅ pembicara |
| `PhotoFilters.lur` | `Ms. Phillips: Welcome to photography class, I'm Miss Phillips.` | ✅ pembicara |
| `PhotoFilters.lur` | `Ms. Phillips: I'll be handing out your cameras and first assignment in a moment.` | ✅ pembicara |
| `PhotoFilters.lur` | `Ms. Phillips: Welcome back everybody. I hope none of you forgot your cameras.` | ✅ pembicara |
| `StaffRoom.lur` | `Hey you ! What the hell you think you are doing ! Get out of my here !` | ✅ fungsi tampil |
| `STimeCycle.lur` | `You got home in time for curfew` | ✅ fungsi tampil |

Tiga baris pertama (`Your made $`, ` in profit`, ` Now we can open the main
door`) punya spasi tepi karena disambung game dengan angka atau kalimat lain.
Spasi itu wajib dipertahankan.

---

## Kenapa hanya 27, bukan 263?

Pemindaian awal menemukan 263 kandidat. Setelah diperiksa satu per satu,
sebagian besar ternyata **bukan teks tampil**:

- **Kunci lookup** — string yang sama juga ada di bank teks. Game memakainya
  sebagai indeks pencarian (`"Balcony Rumble"`, `"Boxing NG"`, `"1_03The Setup"`).
  Kalau diterjemah, lookup-nya gagal dan misi tidak jalan.
- **Nama objek internal** — daftar senjata di `SZone.lur` (`cherry bomb`,
  `fire extinguisher`, `Lead Pipe`), nama area di `SInitGl.lur`
  (`Business District`, `Classroom 2`), nama pemicu di `SGlFunc.lur`
  (`Alarm Clock`, `School Bell 2D`).
- **Log developer** — `CheckInCarThread done`, `Main loop in RaceControl() done`,
  `putting ped `, `Race won: `. Tidak muncul ke pemain.

Aturan penentunya sederhana dan bisa diperiksa ulang: **kalau sebuah string
juga ada di bank teks, ia kunci lookup; kalau tidak ada dan tidak didahului
fungsi tampil, ia nama internal.**

---

## Batas teknis fase 2 (penting)

`SCRIPTS.IMG` adalah bytecode Lua terkompilasi. Header prototipe fungsi
menyimpan **offset absolut**, jadi panjang string tidak boleh berubah — kalau
berubah, seluruh bytecode sesudahnya bergeser dan game crash.

Karena itu `tools/scripts_text.py` **tidak pernah mengubah panjang**:

- terjemahan lebih pendek → diisi spasi sampai panjang aslinya
- terjemahan lebih panjang → **ditolak**, bukan dipotong
- ukuran file tetap identik → ISO cukup ditimpa di tempat, **tanpa** `expand.py`

Akibatnya terjemahan fase 2 harus ringkas. Contoh: `Hey you two, break it up!`
(25 byte) → `Hei kalian, pisah sana!` (22 byte) ✅, bukan
`Hei kalian berdua, sudahi ini!` (30 byte) ❌.

Spasi tambahan tidak terlihat di layar. Kalau game memusatkan teks, sisa spasi
bisa menggeser posisi satu-dua piksel; itu satu-satunya efek sampingnya.

---

## Cara memakai

```bash
# fase 1 (10.847 baris)
python tools/bully_text.py dump        # -> text/english.txt + indonesian.txt
python tools/bully_text.py inject      # text/indonesian.txt -> work/
python tools/expand.py                 # sekali, sebelum push pertama
python tools/bully_text.py push        # work/ -> ISO

# fase 2 (27 baris)
python tools/scripts_text.py pull      # -> work/SCRIPTS.{DIR,IMG}
python tools/scripts_text.py dump      # -> text/scripts_english.txt
python tools/scripts_text.py check     # validasi mekanis
python tools/scripts_text.py inject    # tulis ke ISO (ukuran tidak berubah)
```

Fase 2 bisa dikerjakan kapan saja, tidak bergantung pada fase 1, dan tidak
memerlukan `expand.py`.

---

## Cara memverifikasi ulang

Pemindaian ini dilakukan sekali dan hasilnya dicatat di sini. Kalau ISO
berubah (misal setelah `expand`), cakupan teks **tidak** berubah — `expand`
hanya memindahkan `AMERICAN.IMG`, tidak menyentuh `SCRIPTS.IMG`.

```bash
# daftar putih fase 2 beserta panjang aslinya
python tools/scripts_text.py list

# apakah sebuah kalimat ada di bank teks?
python -c "import sys;sys.path.insert(0,'tools');import bully_text as B;d=open('work/AMERICAN.DIR','rb').read();i=open('work/AMERICAN.IMG','rb').read();b=' '.join(t.decode('utf-8','replace') for f in B.parse_img(d,i) for _h,t in f['ents']).lower();print('ADA' if 'nice work jimmy' in b else 'TIDAK ADA')"
```
