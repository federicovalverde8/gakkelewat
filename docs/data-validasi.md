# Data validasi masalah

Selain data publik di README, kami mengumpulkan data sendiri dengan dua cara: survei singkat ke mahasiswa baru, dan alat untuk mengukur grup chat langsung dari file export.

## 1. Survei ke 27 mahasiswa baru

### Cara

- Google Form berisi 5 pertanyaan pilihan ganda, semuanya wajib diisi, kurang dari 1 menit.
- Disebar lewat chat pribadi hanya ke mahasiswa baru angkatan 2026, pada 9 Desember 2026.
- Tanpa nama, email, atau login. Yang disimpan di sini hanya rekap jumlah jawaban.
- Terkumpul 27 jawaban.

Ini survei kecil, jadi hasilnya kami pakai sebagai bukti pendukung, bukan gambaran semua mahasiswa. Dengan 27 jawaban, persentase di bawah bisa meleset sekitar 19 poin persen.

### Hasil

**Berapa grup chat (kuliah, kepanitiaan, organisasi) yang kamu ikuti?**

| Jawaban | Jumlah | Persen |
|---|---|---|
| 1 sampai 5 | 7 | 25,9% |
| 6 sampai 10 | 8 | 29,6% |
| 11 sampai 20 | 7 | 25,9% |
| Lebih dari 20 | 5 | 18,5% |

**Dalam sebulan terakhir, berapa kali kamu ketinggalan info penting dari grup (deadline, pindah ruang, rapat)?**

| Jawaban | Jumlah | Persen |
|---|---|---|
| Tidak pernah | 5 | 18,5% |
| 1 kali | 0 | 0,0% |
| 2 sampai 3 kali | 13 | 48,1% |
| Lebih dari 3 kali | 9 | 33,3% |

**Apa yang paling sering kamu lakukan supaya tidak ketinggalan info?**

| Jawaban | Jumlah | Persen |
|---|---|---|
| Baca semua pesan satu per satu | 10 | 37,0% |
| Pakai fitur cari di chat | 1 | 3,7% |
| Pin atau bintangi pesan | 2 | 7,4% |
| Catat sendiri di kalender atau catatan | 8 | 29,6% |
| Tanya teman | 6 | 22,2% |

**Pernah dapat pesan penipuan di grup (link aneh, file .apk, minta transfer)?**

| Jawaban | Jumlah | Persen |
|---|---|---|
| Tidak pernah | 14 | 51,9% |
| Pernah, tapi tidak saya klik | 10 | 37,0% |
| Pernah, dan hampir atau sudah tertipu | 3 | 11,1% |

**Kalau ada aplikasi yang otomatis mengubah pesan penting di grup jadi agenda dan pengingat, kamu mau pakai?**

| Jawaban | Jumlah | Persen |
|---|---|---|
| Ya | 17 | 63,0% |
| Mungkin | 7 | 25,9% |
| Tidak | 3 | 11,1% |

### Kesimpulan

- 22 dari 27 (81%) ketinggalan info penting dari grup minimal 2 kali dalam sebulan.
- 20 dari 27 (74%) ikut 6 grup chat atau lebih.
- 13 dari 27 (48%) pernah mendapat pesan penipuan di grup, dan 3 orang hampir atau sudah tertipu.
- Hanya 3 dari 27 (11%) yang memakai fitur bawaan seperti cari atau pin. Sisanya mengandalkan cara manual: membaca semua pesan, mencatat sendiri, atau bertanya ke teman.
- 24 dari 27 (89%) mau atau mungkin mau memakai aplikasi seperti GakKelewat.

## 2. Mengukur grup chat sendiri

Perintah `validasi` mengukur seberapa ramai sebuah grup dan seberapa dalam pesan penting tertimbun, langsung dari file export. Siapa pun bisa menjalankannya pada grupnya sendiri.

1. Ekspor grup dari WhatsApp (Ekspor chat, Tanpa media).
2. Jalankan di laptop sendiri:

   ```bash
   python -m gakkelewat validasi "Chat WhatsApp dengan Kelas DDP C.txt" "Chat WhatsApp dengan Angkatan.txt" --simpan hasil.md
   ```

3. `hasil.md` hanya berisi tabel angka. Isi chat, nama, dan nomor HP tidak ikut tersimpan.

Setiap pesan dinilai memakai waktu pesan itu dikirim sebagai acuan, jadi pengumuman lama tetap dihitung penting pada saat ia muncul.

| Ukuran | Artinya |
|---|---|
| Pesan per hari | Seberapa ramai grup yang harus dibaca setiap hari |
| Pesan penting | Berapa persen pesan yang benar-benar perlu ditindaklanjuti |
| Pesan lain yang masuk 24 jam setelah pesan penting | Seberapa dalam pesan penting tertimbun obrolan lain |
| Pertanyaan yang menanyakan ulang info | Tanda langsung ada yang ketinggalan pengumuman, misalnya "deadline-nya kapan ya?" |
| Pesan penting yang tertimbun lebih dari 20 pesan | Kira-kira lebih dari dua layar HP harus di-scroll ke atas untuk menemukannya lagi |
| Agenda yang diingatkan lebih dari sekali | Tanda bahwa pengumuman pertama tidak cukup dan harus diulang |

Contoh hasilnya bisa dicoba pada file contoh di folder `data/contoh`:

```bash
python -m gakkelewat validasi "data/contoh/Chat WhatsApp dengan Kelas DDP C 2026.txt" "data/contoh/Chat WhatsApp dengan Angkatan Fasilkom 2026.txt"
```

File contoh itu dibuat tim untuk demo, jadi angkanya hanya menunjukkan cara kerja alat, bukan data penelitian.
