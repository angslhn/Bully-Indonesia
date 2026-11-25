# PROMPT.md — Prompt siap pakai

Tiga prompt untuk tiga peran berbeda:

| Peran | Siapa | Tugas |
|---|---|---|
| **A. Penerjemah** | model lain (mis. Nemotron 3 Ultra) | isi `ID:` di satu batch |
| **B. Penggabung** | agent di sesi ini | validasi + merge + inject |
| **C. Pemeriksa** | model lain, opsional | audit hasil terjemahan |
| **D. Penerjemah fase 2** | model lain | 27 baris di `SCRIPTS.IMG` |

Aturan lengkap ada di `RULES.md` (prosedur) dan `TRANSLATE.md` (bahasa).
Prompt di bawah sengaja pendek supaya hemat token — detailnya sudah ada di
file, jadi tidak perlu diulang di prompt.

---

## A. Prompt penerjemah (untuk model lain)

Salin apa adanya. Ganti hanya `N` pada baris tugas.

```
Kamu penerjemah subtitle game. Proyek: terjemahan Bully (PS2) ke Bahasa
Indonesia.

BACA DULU, WAJIB, berurutan:
1. RULES.md    -> prosedur kerja & batasan tugasmu
2. TRANSLATE.md -> aturan bahasa, glosarium, arti tiap tag

TUGAS: isi semua baris "ID:" di file text/batch/indonesian_batch_N.txt

CARA KERJA:
- Baca seluruh isi file itu dulu untuk memahami konteks adegannya, baru
  terjemahkan. Jangan menerjemah baris per baris terpisah tanpa konteks.
- Ubah HANYA isi baris "ID:". Baris ">>>", "EN:", dan ";" jangan disentuh.
- Jangan mengubah urutan, jumlah baris, atau nama file.
- Jangan menjalankan perintah apa pun. Jangan menyentuh file lain.

RINGKASAN ATURAN (detail di RULES.md + TRANSLATE.md):
- Yang diterjemahkan hanya teks terbaca. Semua tag ~...~ dan simbol tombol
  wajib dipertahankan, jumlah & jenisnya sama dengan "EN:".
- ~i~ ~a~ ~f~ ~z~ adalah variabel angka/nama, bukan gaya huruf. Jangan hapus.
- Bahasa Indonesia baku, gaya subtitle film. Sesuai nada aslinya, jangan
  dilembutkan, jangan ditambah sapaan.
- "kau"/-mu untuk dialog, "kamu"/-mu untuk menu/UI.
- ASCII saja. Dilarang é ñ ü, kutip keriting, em dash.
- Jangan terjemahkan nama orang/tempat (Jimmy, Bullworth, dll).
- Konsisten dengan glosarium. Teks kembar = terjemahan sama.
- Ragu? Biarkan "ID:" kosong. Baris kosong = pakai teks Inggris, aman.

SETELAH SELESAI:
- Simpan file apa adanya.
- BERHENTI. Jangan lanjut ke batch lain.
- Laporkan: nama file, jumlah baris diterjemahkan, jumlah yang dikosongkan
  beserta alasannya, dan istilah baru yang kamu tetapkan.
```

### Kalau ingin 10 batch sekaligus

Jalankan prompt di atas **10 kali terpisah** (satu per batch, sesi baru tiap
kali). Jangan menyuruh satu sesi mengerjakan 10 file — kualitas turun dan
konteks hilang di tengah jalan.

---

## B. Prompt penggabung (untuk agent di sesi ini)

Pakai ini setelah semua batch selesai. Ini yang menghemat token: agent tidak
perlu membaca isi terjemahan, cukup membaca **laporan validasi**.

```
Batch terjemahan sudah selesai dikerjakan model lain dan ada di
text/batch/indonesian_batch_*.txt.

Lakukan berurutan, hentikan kalau ada yang gagal:

1. python tools/batch.py check
   -> menampilkan per batch: jumlah terisi, tag salah, non-ASCII, non-baku,
      kata ganti salah, dan baris kosong.
   -> kalau ada "MASALAH KERAS", JANGAN lanjut. Laporkan nomor entrinya saja
      (format: FILE #NOMOR), jangan tempel isi teksnya.

2. python tools/batch.py merge
   -> menggabungkan semua batch ke text/indonesian.txt.
   -> hanya baris yang terisi yang ditimpa, jadi batch kosong tidak
      menghapus hasil yang sudah ada.

3. python tools/bully_text.py inject --dry-run
   -> validasi akhir terhadap data game asli.

4. Kalau bersih: python tools/bully_text.py inject
   lalu python tools/bully_text.py push
   lalu python tools/bully_text.py verify

5. Laporkan ringkas: berapa baris terisi, berapa yang masih kosong, dan
   hasil akhir tiap perintah. Jangan tampilkan isi terjemahan.
```

---

## C. Prompt pemeriksa (opsional, untuk audit kualitas)

Jalankan hanya kalau ingin memeriksa kualitas bahasa, bukan cuma format.
Beri satu batch saja, jangan semuanya.

```
Kamu pemeriksa kualitas terjemahan. JANGAN menerjemahkan ulang dari nol.

Baca RULES.md dan TRANSLATE.md. Lalu periksa file
text/batch/indonesian_batch_N.txt terhadap baris "EN:" di file yang sama.

Laporkan HANYA masalah nyata, dengan format: NOMOR BARIS - masalah - usulan.
Kategori yang diperiksa:
1. Tag ~...~ hilang, tertambah, atau berubah jenis/jumlah
2. Huruf non-ASCII
3. Kata ganti salah jenis teks (kau di menu, atau kamu di dialog)
4. Istilah tidak konsisten dengan glosarium
5. Nama diri / tempat yang ikut diterjemahkan
6. Makna bergeser, nada dilembutkan, atau ada informasi ditambahkan
7. Bentuk non-baku (nggak, gimana, udah, aja, dong, gue, lu)
8. Fragmen kalimat dipaksa jadi kalimat penuh, atau spasi tepi hilang

Jangan mengubah file. Cukup laporkan.
```

---

## D. Prompt penerjemah fase 2 (27 baris di `SCRIPTS.IMG`)

Pakai hanya kalau fase 1 sudah jalan. Bisa juga dikerjakan lebih dulu karena
tidak bergantung pada fase 1.

```
Kamu penerjemah subtitle game. Proyek: terjemahan Bully (PS2) ke Bahasa
Indonesia, fase 2.

BACA DULU, WAJIB: RULES.md bagian 9 (aturan khusus fase 2) dan TRANSLATE.md.

TUGAS: isi semua baris "ID:" di file text/scripts_english.txt (27 baris).

BATAS TEKNIS YANG PALING PENTING:
Terjemahan TIDAK BOLEH lebih panjang dari teks Inggris. Lihat len= di tiap
penanda; itu batas byte. Lebih panjang = ditolak. Ringkaslah.
Contoh benar untuk len=25: "Hei kalian, pisah sana!" (22 byte).
Contoh salah: "Hei kalian berdua, sudahi ini!" (30 byte).

Aturan bahasa sama dengan fase 1: baku gaya subtitle film, "kau" untuk
dialog, ASCII saja, nama diri jangan diterjemahkan, tag ~...~ dipertahankan.

Tiga baris punya spasi di awal ( Your made $ / in profit / Now we can open
the main door) karena disambung game. Pertahankan spasi itu.

Setelah selesai: simpan file apa adanya, lalu berhenti dan laporkan jumlah
baris yang terisi dan yang dikosongkan.
```

Validasi hasilnya:

```
python tools/scripts_text.py check     # menangkap yang kepanjangan / non-ASCII
python tools/scripts_text.py inject --dry-run
python tools/scripts_text.py inject    # tulis ke ISO, ukuran tidak berubah
```

---

## Kenapa cara ini aman

Kekhawatiran wajar: "kalau model lain mengerjakan, bagaimana kalau hasilnya
rusak?" Yang melindungi bukan kualitas modelnya, tapi **tiga lapis
pemeriksaan** yang tidak bergantung pada model mana pun:

| Lapis | Alat | Menangkap |
|---|---|---|
| 1 | `batch.py check` | tag hilang, non-ASCII, bentuk non-baku, kata ganti salah, baris kosong |
| 2 | `bully_text.py inject --dry-run` | tag beda dari data game asli, id tidak cocok, IMG meluap |
| 3 | `push` + `verify` | hasil tulis di ISO tidak sesuai |

Lapis 1 dan 2 membandingkan hasil **terhadap data game asli**, bukan terhadap
teks Inggris di file batch. Jadi kalau model lain mengubah `EN:` atau
`>>>` sekalipun, tetap ketahuan.

Dan yang terpenting: **baris yang rusak selalu bisa dibiarkan kosong.**
Baris `ID:` kosong berarti game memakai teks Inggris — tidak merusak apa pun.
Kamu bisa mengulang batch tertentu kapan saja tanpa kehilangan pekerjaan lain.

### Batas aman yang perlu kamu tahu

- `batch.py check` **tidak menilai mutu bahasa.** Ia hanya memastikan format
  dan aturan mekanis. Terjemahan yang tata bahasanya aneh tetap lolos.
- Untuk mutu bahasa, pakai prompt **C** (pemeriksa) atau periksa sendiri
  beberapa baris secara acak.
- Model yang lebih kecil/cepat lebih sering melanggar aturan tag. Kalau
  `check` menunjukkan `tag_salah` tinggi, pertimbangkan model lain atau
  pecah batch lebih kecil.
- Belum ada yang diuji di PCSX2. Setelah batch 1 digabung dan di-push,
  jalankan game dan buka menu — itu uji nyata pertama.
