# COVERAGE.md — Seberapa lengkap `english.txt`?

Jawaban singkat: **`english.txt` mencakup ~99,9% teks game, tapi bukan 100%.**

`english.txt` adalah hasil dump **seluruh isi bank teks** `CONFIG/TEXT/AMERICAN.IMG`
(218 file, 10.847 baris). Itu memang tempat mayoritas teks game — menu, dialog,
subtitle, item, misi, tips. Tapi setelah memindai seluruh ISO, ditemukan
**11 kalimat yang ditulis langsung di dalam script** (`SCRIPTS/SCRIPTS.IMG`),
di luar bank teks, sehingga tidak ikut ter-dump.

---

## Hasil pemindaian seluruh ISO

| Sumber | Isi | Tercakup `english.txt`? |
|---|---|---|
| `CONFIG/TEXT/AMERICAN.IMG` | 218 file, **10.847 baris** teks | ✅ ya, ini sumbernya |
| `SCRIPTS/SCRIPTS.IMG` — `TextPrintString` | 12 dialog/pesan tampil | ⚠️ **11 belum** |
| `SCRIPTS/SCRIPTS.IMG` — `print`/`dbg_print` | 14 log debug | ❌ tidak perlu |
| `CONFIG/DAT/*.DAT` | komentar konfigurasi | ❌ tidak tampil |
| `SLUS_212.69` (ELF) | pesan error internal | ❌ tidak tampil |
| `AUDIO/PLAYLIST/SPEECH.BIN` | 818 MB suara | ❌ audio, bukan teks |
| `TXD/*` | tekstur | ❌ gambar |

Pemindaian dilakukan atas **248 file** di dalam ISO, menyaring string yang
mirip kalimat manusia, lalu membandingkannya dengan isi bank teks.

---

## 11 kalimat yang belum tercakup

Ini teks yang ditulis langsung di script Lua, bukan di bank teks:

| Kalimat | Jenis | Dampak kalau tidak diterjemah |
|---|---|---|
| `Jimmy: Maybe we can steal that bike and crash it against the barricade!` | dialog misi 5_06 | subtitle adegan itu tetap Inggris |
| `LOLA: Wow Jimmy, you really are FAST.` | dialog misi | idem |
| `Ms. Phillips: Nice work Jimmy, you're quite the photographer.` | dialog kelas fotografi | idem |
| `Hey you ! What the hell you think you are doing ! Get out of my here !` | teriakan NPC | idem |
| `You got home in time for curfew` | pesan sistem | idem |
| `Go Find Edna's Bike.` | tujuan misi | idem |
| `Try to stay out of the water` | pesan gagal misi | idem |
| ` Now we can open the main door` | dialog | idem |
| `Your made $` + ` in profit` | pesan hasil misi | idem |
| `You win!` | pesan minigame | idem |
| `run NIS` | debug yang ikut tampil | idem |

Sisanya (14 kalimat) adalah log developer (`deprecated`, `PLACEHOLDER`,
`Creating Line-up`, `PlayNPC Test Mode`, dll) yang **tidak muncul** ke pemain
normal dan **tidak perlu** diterjemahkan.

---

## Kenapa ini tidak menghalangi proyek

Urutan dampaknya kecil: **11 kalimat dari ~10.858** (~0,1%). Alur utama
(`english.txt` → `indonesian.txt` → `inject` → `push`) tetap menangani
seluruh bank teks, termasuk semua menu, item, misi, dan mayoritas dialog.

Pilihan penanganan:

1. **Biarkan** (disarankan untuk sekarang). 11 kalimat itu tetap Inggris,
   sisanya Indonesia. Pemain hanya melihatnya sesekali.
2. **Terjemah belakangan** dengan menyunting `SCRIPTS.IMG` langsung. Ini
   pekerjaan terpisah: file itu berisi 269 file bytecode Lua terkompilasi,
   dan panjang string tidak boleh berubah sembarangan karena offset bytecode
   di dalamnya. Perlu tool sendiri, belum dibuat.

Kalau nanti ingin mengejar 100%, langkahnya: buat tool `scripts_text.py`
yang bisa mengganti string literal di `SCRIPTS.IMG` dengan panjang **sama
atau lebih pendek** (padding NUL), lalu uji satu per satu di PCSX2.

---

## Cara memverifikasi ulang

Pemindaian ini dilakukan sekali dan hasilnya dicatat di sini. Kalau ISO
berubah (misal setelah `expand`), cakupan teks **tidak** berubah — `expand`
hanya memindahkan `AMERICAN.IMG`, tidak menyentuh `SCRIPTS.IMG`.

Untuk memeriksa ulang secara manual:

```bash
# apakah sebuah kalimat ada di bank teks?
python -c "import sys;sys.path.insert(0,'tools');import bully_text as B;d=open('work/AMERICAN.DIR','rb').read();i=open('work/AMERICAN.IMG','rb').read();b=' '.join(t.decode('utf-8','replace') for f in B.parse_img(d,i) for _h,t in f['ents']).lower();print('ADA' if 'nice work jimmy' in b else 'TIDAK ADA')"
```
