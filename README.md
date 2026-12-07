# GakKelewat 📌

**Info penting di grup chat, gak ada yang kelewat.**

GakKelewat membaca grup chat angkatan, kelas, dan kepanitiaan, lalu menyaring pesan yang benar-benar penting (deadline, kuliah pengganti, rapat, oprec, iuran) menjadi agenda yang rapi. Agenda bisa dilihat di web, dikirim bot Telegram setiap pagi lengkap dengan pengingat, dan diunduh sebagai kalender `.ics`. Pesan spam dan penipuan (judi online, file `.apk`, link palsu) ikut ditandai.

Proyek Kelompok **Dasar-Dasar Pemrograman 1**, Fakultas Ilmu Komputer Universitas Indonesia, Semester Gasal 2026/2027.

| Agenda | Ringkasan | Bot Telegram |
|---|---|---|
| ![Halaman agenda](docs/gambar/web-agenda.png) | ![Halaman ringkasan](docs/gambar/web-ringkasan.png) | ![Bot Telegram](docs/gambar/bot-telegram.png) |

Desain lengkap ada di [Figma](https://www.figma.com/design/HYjQ607zqXCfS8kc9YNw0e) dan diagram arsitektur di [FigJam](https://www.figma.com/board/ZMjS9ZU9Cnvl91sKW1mXak).

---

## Masalah

Mahasiswa baru biasanya tergabung di belasan grup sekaligus: angkatan, kelas, asistensi, kepanitiaan, organisasi. Dalam seminggu bisa masuk ratusan pesan, tapi yang benar-benar penting cuma segelintir. Pengumuman deadline, kuliah pengganti, dan oprec gampang tenggelam di antara obrolan, stiker, dan meme, terutama di jam ramai malam hari. Akibatnya ada yang telat mengumpulkan tugas, salah ruangan, atau ketinggalan oprec.

Di grup yang ramai juga sering muncul promosi judi online dan file `.apk` palsu ("Surat Undangan Pernikahan.apk", "Lihat Foto Paket.apk"). Penipuan seperti ini nyata: Indonesia Anti-Scam Centre (OJK) mencatat lebih dari 741 ribu laporan penipuan sejak November 2024 sampai Oktober 2026.

> Ganti bagian ini dengan data dari grup kalian sendiri: jalankan GakKelewat pada export grup angkatan kalian dan tulis berapa persen pesan yang ternyata cuma obrolan. Hasil survei singkat ke teman seangkatan ("pernah kelewat info penting?") juga sangat membantu.

## Solusi

| Fitur | Keterangan |
|---|---|
| Baca semua format chat | Export WhatsApp Android dan iPhone (`.txt` atau `.zip`), export Telegram (`result.json`), atau teks tempelan |
| Klasifikasi pesan | 7 kategori: Tugas & Ujian, Jadwal Kuliah, Rapat, Pembayaran, Oprec & Lomba, Pengumuman, Obrolan |
| Pembaca tanggal bahasa santai | Paham *besok jam 7 malam*, *Jumat depan*, *lusa*, *21/12 jam 13.00*, *tgl 15*, *ba'da isya*, *2 minggu lagi* |
| Skor penting 0 sampai 100 | Menimbang kategori, ada tidaknya waktu, gaya pengumuman, kata kunci pribadi, dan link formulir |
| Gabung pengingat berulang | "Reminder TK1" yang dikirim 3 kali jadi satu agenda bertanda *3x diingatkan* |
| Deteksi spam dan penipuan | Aturan modus, pemeriksa link palsu (salah ketik domain, meniru bank), dan model kedua |
| Web dashboard | Agenda per hari, ringkasan statistik, cek satu pesan |
| Bot Telegram | Ringkasan pagi jam 07.00, pengingat H-1 dan 2 jam sebelum acara, tombol *Tandai selesai* |
| Kalender `.ics` | Sekali unduh, semua agenda masuk Google Calendar lengkap dengan alarm |

## Cara kerja

```mermaid
flowchart LR
  A["Export WhatsApp / Telegram / tempelan"] --> B["pembaca_chat.py"]
  B --> C["klasifikasi.py<br/>Naive Bayes + kata sinyal"]
  C --> D["waktu.py<br/>pembaca tanggal"]
  C --> E["penipuan/<br/>aturan + link + Naive Bayes"]
  D --> F["Skor penting"]
  E --> F
  F -->|pesan penting| G["agenda.py<br/>judul + gabung duplikat"]
  G --> H["Web Streamlit"]
  G --> I["Kalender .ics"]
  G --> J[("SQLite")]
  J --> K["Bot Telegram<br/>ringkasan + pengingat"]
```

1. **Pembaca chat** mengenali format export WhatsApp (urutan tanggal Indonesia maupun Amerika, format 24 jam maupun AM/PM, pesan berbaris banyak) dan membuang pesan sistem, media, serta pesan yang dihapus.
2. **Klasifikasi** memakai Multinomial Naive Bayes yang kami tulis sendiri (unigram dan bigram, Laplace smoothing). Skornya digabung dengan bonus kata sinyal tiap kategori, lalu dinormalisasi dengan softmax.
3. **Pembaca tanggal** mencari semua penyebutan tanggal dan jam dengan regular expression, memasangkan jam dengan tanggal terdekat, lalu memilih waktu yang paling dekat dengan kata *deadline*, *paling lambat*, atau *ditutup*.
4. **Detektor penipuan** menggabungkan 16 aturan modus, pemeriksa link (jarak Levenshtein ke domain resmi, punycode, IP, pemendek link, TLD murah), dan Naive Bayes kedua.
5. **Agenda** dibuat dari pesan penting. Judul diambil dari baris pertama yang bermakna, sapaan dan emoji dibuang, lalu pengingat yang mirip digabung memakai koefisien tumpang tindih kata.

## Hal baru di luar materi kelas

- Machine learning dari nol: **Naive Bayes** dengan log probabilitas, Laplace smoothing, softmax, dan validasi silang 5 lipatan
- **Regular expression** tingkat lanjut untuk membaca tanggal dan jam bahasa Indonesia sehari-hari
- **Jarak Levenshtein** (pemrograman dinamis) untuk mendeteksi domain tiruan
- **Streamlit** dan **Altair** untuk web dashboard
- **python-telegram-bot** (asynchronous, `async`/`await`), job queue untuk pengingat terjadwal, dan tombol inline
- **SQLite** untuk menyimpan agenda, status pengingat, dan statistik
- Standar **iCalendar (RFC 5545)** untuk ekspor kalender, termasuk alarm dan pelipatan baris
- Pembacaan berkas **zip** dan **JSON**
- **Unit test** dengan pytest (76 tes)
- Desain antarmuka di **Figma** memakai variabel warna dan komponen

## Seberapa akurat?

Jalankan `python -m gakkelewat evaluasi`. Hasil saat ini:

| Bagian | Metode | Hasil |
|---|---|---|
| Penting vs obrolan | Naive Bayes + kata sinyal | akurasi 96,0%, recall pesan penting 98,9% |
| 7 kategori | Naive Bayes saja | akurasi 65,6% |
| 7 kategori | Naive Bayes + kata sinyal | akurasi 74,1% |
| Deteksi penipuan | Aturan + cek link saja | F1 94,7% |
| Deteksi penipuan | Naive Bayes saja | F1 80,5% |
| Deteksi penipuan | Gabungan (dipakai aplikasi) | F1 95,1% |
| Pembaca tanggal | 45 kasus uji | 95,6% benar |

Semua angka dihitung dengan validasi silang 5 lipatan pada dataset buatan tim (`data/dataset_pesan_grup.csv` berisi 224 pesan, `data/dataset_penipuan.csv` berisi 160 pesan). Dataset ini masih kecil, jadi akurasi pada chat sungguhan bisa lebih rendah. Menambah contoh asli dari grup sendiri adalah cara termudah untuk meningkatkan akurasi.

## Cara menjalankan

Butuh Python 3.10 atau lebih baru.

```bash
git clone https://github.com/federicovalverde8/gakkelewat.git
cd gakkelewat
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Web

```bash
streamlit run app_web.py
```

Buka `http://localhost:8501`, lalu unggah export chat atau tekan **Coba pakai contoh chat**.

### Dari terminal

```bash
python -m gakkelewat ringkas data/contoh/*.txt --acuan terakhir --kata-kunci DDP --ics agenda.ics
python -m gakkelewat cek "Rapat pleno besok jam 7 malam di gedung A, wajib hadir"
python -m gakkelewat evaluasi
python -m pytest
```

### Bot Telegram

1. Chat **@BotFather** di Telegram, kirim `/newbot`, ikuti langkahnya, lalu salin token.
2. Supaya bot bisa membaca pesan di grup: di @BotFather kirim `/setprivacy`, pilih bot kalian, pilih **Disable**.
3. Salin `.env.contoh` menjadi `.env`, isi `TELEGRAM_BOT_TOKEN`.
4. Jalankan `python bot_telegram.py`.
5. Kirim `/start` ke bot, kirim file export chat, atau masukkan bot ke grup Telegram.

### Cara export chat

- **WhatsApp:** buka grup → ⋮ (Android) atau nama grup (iPhone) → Lainnya → **Ekspor chat** → **Tanpa media**.
- **Telegram Desktop:** buka grup → ⋮ → **Export chat history** → format **JSON**.

## Struktur folder

```
gakkelewat/
├── app_web.py                 web Streamlit
├── bot_telegram.py            bot Telegram
├── gakkelewat/
│   ├── pembaca_chat.py        baca export WhatsApp, Telegram, tempelan
│   ├── waktu.py               pembaca tanggal dan jam bahasa Indonesia
│   ├── teks.py                normalisasi teks dan tokenisasi
│   ├── naive_bayes.py         model Naive Bayes buatan sendiri
│   ├── klasifikasi.py         kategori dan skor penting
│   ├── agenda.py              item agenda, judul, gabung duplikat
│   ├── ringkasan.py           statistik dan teks ringkasan
│   ├── kalender.py            ekspor iCalendar .ics
│   ├── proses.py              alur utama dari pesan sampai agenda
│   ├── database.py            SQLite untuk bot
│   ├── layanan.py             logika bot: agenda, pengingat, pengaturan
│   ├── evaluasi.py            validasi silang semua model
│   ├── __main__.py            perintah terminal
│   └── penipuan/              aturan modus, cek link, detektor
├── data/                      dataset, contoh chat, kasus uji tanggal
├── docs/                      gambar dan desain
└── tests/                     unit test pytest
```

## Privasi

- Web memproses file di memori saat itu juga dan tidak menyimpan teks chat.
- Bot hanya menyimpan agenda (judul dan cuplikan pendek dari pesan penting), bukan seluruh obrolan.
- Nama pengirim bisa disamarkan di web, berguna saat presentasi.
- Contoh chat di `data/contoh/` adalah data buatan, bukan chat orang sungguhan.

## Batasan

- WhatsApp tidak menyediakan bot gratis resmi, jadi grup WhatsApp dibaca lewat file export. Pemantauan langsung hanya bisa di grup Telegram.
- Pembaca tanggal belum paham angka yang ditulis huruf (*dua hari lagi*) dan gabungan seperti *Jumat minggu depan*.
- Jam tanpa keterangan (*jam 7*) bisa berarti pagi atau malam. GakKelewat memakai tebakan: jam 1 sampai 5 dianggap sore, dan malam kalau ada kata *malam* di pesan.
- Dataset latih masih kecil dan dibuat oleh tim.

## Tim

| Nama | NPM | Bagian |
|---|---|---|
| Aldiano Kautsar Fadillah | 2606887430 | Pembaca chat dan pembaca tanggal |
| Arya Setyo Prabowo | 2606858954 | Machine learning, klasifikasi, deteksi penipuan, evaluasi |
| Frederico Antonio Thamrin | 2606748295 | Agenda, web, bot Telegram, kalender, desain Figma |

Kelompok 16 · Asisten dosen pembimbing: RND

## Penggunaan AI

Sesuai panduan proyek yang memperbolehkan penggunaan AI, sebagian kode dan dokumentasi dibuat dengan bantuan asisten AI. Setiap anggota memeriksa, menguji, dan memahami bagian yang menjadi tanggung jawabnya.

## Lisensi

MIT
