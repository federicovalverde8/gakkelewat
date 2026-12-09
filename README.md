# GakKelewat 📌

[![Tes](https://github.com/federicovalverde8/gakkelewat/actions/workflows/tes.yml/badge.svg)](https://github.com/federicovalverde8/gakkelewat/actions/workflows/tes.yml)

**Info penting di grup chat, gak ada yang kelewat.**

GakKelewat membaca grup chat angkatan, kelas, dan kepanitiaan, lalu menyaring pesan yang benar-benar penting (deadline, kuliah pengganti, rapat, oprec, iuran) menjadi agenda yang rapi. Agenda bisa dilihat di web, dikirim bot Telegram setiap pagi lengkap dengan pengingat, dan diunduh sebagai kalender `.ics`. Pesan spam dan penipuan (judi online, file `.apk`, link palsu) ikut ditandai.

Proyek Kelompok **Dasar-Dasar Pemrograman 1**, Fakultas Ilmu Komputer Universitas Indonesia, Semester Gasal 2026/2027.

**Coba langsung:** buka [gakkelewat.streamlit.app](https://gakkelewat.streamlit.app), lalu tekan **Coba pakai contoh chat**. Bot Telegram-nya [@gakkelewat16_bot](https://t.me/gakkelewat16_bot), ikut menyala bersama web.

![Fondasi desain GakKelewat](docs/gambar/fondasi-desain.png)

Desain layar Agenda, Ringkasan, dan bot Telegram ada di [Figma](https://www.figma.com/design/HYjQ607zqXCfS8kc9YNw0e), diagram arsitektur di [FigJam](https://www.figma.com/board/ZMjS9ZU9Cnvl91sKW1mXak).

---

## Masalah

Mahasiswa baru biasanya tergabung di belasan grup sekaligus: angkatan, kelas, asistensi, kepanitiaan, organisasi. Dalam seminggu bisa masuk ratusan pesan, tapi yang benar-benar penting cuma segelintir. Pengumuman deadline, kuliah pengganti, dan oprec gampang tenggelam di antara obrolan, stiker, dan meme, terutama di jam ramai malam hari. Akibatnya ada yang telat mengumpulkan tugas, salah ruangan, atau ketinggalan oprec. Di grup yang ramai juga sering muncul promosi judi online dan file `.apk` palsu.

### Data pendukung dari sumber publik

| Temuan | Sumber |
|---|---|
| WhatsApp adalah aplikasi yang paling sering dipakai di Indonesia: 9 dari 10 orang aktif setiap bulan, rata-rata 1 jam 52 menit per hari | [We Are Social, Digital 2026: Indonesia](https://wearesocial.com/id/blog/2025/11/digital-2026-top-digital-and-social-media-trends-in-indonesia/) |
| Indonesia Anti-Scam Centre (OJK) mencatat 741.545 laporan penipuan digital dari November 2024 sampai Oktober 2026 | [Kontan, 17 November 2026](https://keuangan.kontan.co.id/news/iasc-terima-741545-laporan-scam-80-korban-lapor-setelah-12-jam) |
| Kerugian masyarakat akibat penipuan digital mencapai Rp9,1 triliun sampai 14 Januari 2026 | [detikFinance](https://finance.detik.com/moneter/d-8334182/terbongkar-rp-9-triliun-uang-warga-ri-dirampok-pelaku-scam) |
| 66% orang dewasa di Indonesia pernah mengalami percobaan penipuan online, rata-rata 55 kali setahun (Global Anti-Scam Alliance 2025) | [Katadata](https://katadata.co.id/amp/info/6ad4eb8b03e9b/saya-merasa-paling-bodoh-kala-pejabat-siber-jadi-korban-penipuan-online) |
| Modus file `.apk` berkedok undangan pernikahan disebar lewat WhatsApp | [Kementerian Keuangan, KPPN Wates](https://djpb.kemenkeu.go.id/kppn/wates/id/data-publikasi/berita-terbaru/3069-phising-penipuan-undangan-apk-paket.html) |

Penelitian tentang grup WhatsApp akademik hasilnya **belum seragam**. Studi di Universitas Medan Area menemukan bahwa mahasiswa memang terbantu, tetapi kelebihan informasi masih menjadi tantangan ([repositori UMA](https://repositori.uma.ac.id/handle/123456789/28553)). Sebaliknya, studi pada 75 mahasiswa Universitas Negeri Padang menemukan 88% merasa tidak terlambat mendapat informasi akademik dari grup ([PESHUM, Agustus 2026](https://al-haramjournal.co.id/PESHUM/article/download/19827/12651)). Karena itu kami tidak mau hanya mengandalkan asumsi, dan bertanya langsung ke pengguna sasaran kami.

### Survei ke 27 mahasiswa baru

Pada 9 Desember 2026 kami menyebar Google Form singkat (5 pertanyaan pilihan ganda, tanpa nama atau email) lewat chat pribadi ke mahasiswa baru angkatan 2026. Terkumpul 27 jawaban.

| Temuan | Jumlah |
|---|---|
| Ketinggalan info penting dari grup minimal 2 kali dalam sebulan terakhir | 22 dari 27 (81%) |
| Ikut 6 grup chat atau lebih | 20 dari 27 (74%) |
| Pernah mendapat pesan penipuan di grup | 13 dari 27 (48%), 3 di antaranya hampir atau sudah tertipu |
| Memakai fitur cari atau pin supaya tidak ketinggalan | 3 dari 27 (11%) |
| Mau atau mungkin mau memakai aplikasi seperti GakKelewat | 24 dari 27 (89%) |

Ini survei kecil, jadi kami memakainya sebagai bukti pendukung, bukan gambaran semua mahasiswa. Rekap lengkap per pertanyaan ada di [docs/data-validasi.md](docs/data-validasi.md).

### Alat untuk mengukur grup sendiri

Selain survei, kami membuat perintah `python -m gakkelewat validasi` supaya siapa pun bisa mengukur grup chat yang ia ikuti langsung dari file export. Perintah ini menghitung:

- berapa pesan masuk per hari dan berapa persen yang benar-benar penting,
- berapa pesan lain yang masuk dalam 24 jam setelah sebuah pesan penting, yaitu seberapa dalam pesan itu tertimbun,
- berapa pesan yang menanyakan ulang info yang sebenarnya sudah diumumkan, misalnya "deadline-nya kapan ya?" atau "ruangannya di mana?",
- berapa agenda yang sampai harus diingatkan lebih dari sekali.

Pertanyaan ulang dan pengingat berulang adalah bukti langsung bahwa ada anggota grup yang ketinggalan info. Hasilnya hanya angka, isi chat dan nama tidak ikut tersimpan. Cara menjalankannya ada di [docs/data-validasi.md](docs/data-validasi.md).

## Kenapa tidak memakai fitur yang sudah ada?

Sebelum membuat GakKelewat, kami membandingkan cara-cara yang sudah biasa dipakai mahasiswa.

| Cara yang sudah ada | Kekurangannya untuk masalah ini |
|---|---|
| Menyematkan (pin) pesan di grup WhatsApp | Paling banyak 4 pesan per chat dan ada batas waktunya. Di grup, admin bisa membatasi siapa yang boleh pin, dan anggota yang baru masuk tidak melihat pin lama ([WABetaInfo](https://wabetainfo.com/whatsapp-is-rolling-out-support-for-up-to-4-pinned-messages/), [Gizmodo](https://gizmodo.com.au/?p=1941747)) |
| Ringkasan Pesan dengan Meta AI di WhatsApp | Merangkum pesan yang belum dibaca di satu chat, sudah ada dalam Bahasa Indonesia tetapi diluncurkan bertahap dan harus diaktifkan sendiri ([Antara](https://jatim.antaranews.com/berita/988725/whatsapp-bawa-fitur-message-summaries-ke-indonesia), [WhatsApp](https://blog.whatsapp.com/catch-up-on-conversations-with-private-message-summaries?lang=id)). Ringkasannya berupa poin-poin, bukan agenda bertanggal yang menggabungkan banyak grup dan mengingatkan menjelang deadline |
| Membisukan grup atau membintangi pesan | Grup yang dibisukan membuat info penting ikut terlewat, sedangkan membintangi pesan harus dilakukan manual satu per satu |
| Notifikasi SCELE atau situs mata kuliah | Hanya berisi info resmi mata kuliah. Kuliah pengganti yang diumumkan kosma, rapat kepanitiaan, oprec, dan iuran tetap hanya ada di grup chat |
| Mencatat sendiri di Google Calendar atau aplikasi to-do | Harus disalin satu per satu, dan justru sering lupa dicatat saat grup sedang ramai |

Hasil survei kami sejalan dengan ini: hanya 3 dari 27 mahasiswa baru yang memakai fitur cari atau pin. Sisanya mengandalkan cara manual, yaitu membaca semua pesan satu per satu (10 orang), mencatat sendiri (8 orang), atau bertanya ke teman (6 orang).

GakKelewat mengisi celah di antara semuanya: membaca banyak grup sekaligus, mengubah pesan penting menjadi agenda bertanggal, menggabungkan pengingat yang dikirim berulang, mengingatkan sehari dan 2 jam sebelumnya, bisa masuk ke Google Calendar, dan menandai pesan penipuan. Semua diproses di perangkat sendiri.

## Cara kami memecahkan masalah

1. **Menemukan masalah.** Berawal dari pengalaman kami sendiri sebagai mahasiswa baru yang tergabung di banyak grup, lalu didiskusikan saat bimbingan dengan asisten dosen.
2. **Memvalidasi.** Mencari data publik, membandingkan penelitian yang hasilnya berbeda, menyurvei 27 mahasiswa baru, dan membandingkan fitur yang sudah ada (bagian di atas).
3. **Memecah masalah besar menjadi tiga.** Membaca chat (format WhatsApp dan Telegram berbeda-beda), memahami pesan (penting atau tidak, kapan waktunya, penipuan atau bukan), dan menyajikan hasil (agenda, pengingat, kalender). Pembagian tugas tim mengikuti tiga bagian ini.
4. **Memilih pendekatan yang bisa dijelaskan.** Kami sengaja tidak memakai layanan AI berbayar untuk menebak pesan penting. Naive Bayes dan aturan buatan sendiri bisa berjalan di laptop tanpa internet, isi chat tidak dikirim ke pihak lain, dan setiap keputusan bisa dijelaskan (misalnya "skor naik karena menyebut waktu dan bergaya pengumuman").
5. **Mengukur lalu memperbaiki.** Setiap model diuji dengan validasi silang. Contohnya, Naive Bayes saja hanya mencapai akurasi 67,0% untuk 7 kategori. Setelah ditambah kata sinyal tiap kategori, akurasi naik menjadi 76,3%. Kasus tanggal yang salah dibaca dijadikan kasus uji baru sebelum kodenya diperbaiki.
6. **Menguji setiap bagian.** Fungsi baru ditulis dengan pendekatan test driven development, dan tes dijalankan otomatis setiap kali ada push (bagian Pengujian).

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
| Data validasi | Perintah `validasi` mengubah export grup menjadi tabel angka untuk membuktikan masalahnya |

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

## Teknologi yang dipakai dan alasannya

| Teknologi | Dipakai untuk | Kenapa dipilih | Cara kerjanya |
|---|---|---|---|
| [Streamlit](https://streamlit.io) | Web dashboard (`app_web.py`) | Web bisa dibuat dengan Python saja, tanpa menulis HTML dan JavaScript. Flask atau Django butuh frontend terpisah dan terlalu besar untuk proyek ini | Seluruh skrip dijalankan ulang dari atas setiap kali pengguna menekan tombol atau mengunggah file. Data yang perlu bertahan disimpan di `st.session_state` |
| [Altair](https://altair-viz.github.io) | Grafik di halaman Ringkasan | Grafiknya interaktif dan langsung didukung Streamlit, berbeda dengan Matplotlib yang menghasilkan gambar diam | Kita cukup menjelaskan data dan pemetaan kolom ke sumbu dan warna. Altair mengubahnya menjadi spesifikasi Vega-Lite yang digambar oleh browser |
| [pandas](https://pandas.pydata.org) | Tabel untuk grafik di web | Format data yang diminta Streamlit dan Altair | Data disimpan sebagai DataFrame, yaitu tabel berkolom yang bisa difilter dan dikelompokkan |
| [python-telegram-bot](https://python-telegram-bot.org) | Bot Telegram (`bot_telegram.py`) | Telegram menyediakan Bot API gratis yang bisa membaca pesan grup, sedangkan WhatsApp Business API berbayar dan butuh verifikasi bisnis | Bot meminta pesan baru ke server Telegram terus-menerus (polling), lalu setiap perintah diteruskan ke fungsi handler dengan `async`/`await`. JobQueue menjalankan pengecekan pengingat setiap 5 menit dan ringkasan pagi jam 07.00 |
| SQLite (`sqlite3` bawaan Python) | Menyimpan agenda, pengaturan, dan status pengingat bot | Database satu file, tidak perlu server, sudah ada di Python. File JSON biasa rawan rusak kalau ditulis bersamaan | Data disimpan dalam tabel dan dibaca dengan perintah SQL. Agenda yang sama tidak disimpan dua kali karena dicek lewat sidik unik dan kemiripan kata |
| [pytest](https://pytest.org) dan [pytest-cov](https://pytest-cov.readthedocs.io) | Unit test dan coverage | Penulisan tes lebih singkat daripada `unittest`, ada fixture dan parametrize | pytest mencari semua fungsi berawalan `test_` lalu memeriksa setiap `assert`. pytest-cov memakai coverage.py untuk mencatat baris mana yang ikut dijalankan selama tes |
| [GitHub Actions](https://docs.github.com/actions) | Menjalankan tes otomatis | Gratis untuk repository publik dan langsung terhubung dengan GitHub | Setiap push memicu mesin virtual Ubuntu yang memasang Python, lalu menjalankan `pytest --cov`. Hasilnya tampil sebagai lencana di atas README |
| [Figma](https://figma.com) | Desain antarmuka | Standar industri dan bisa dikerjakan bersama | Warna disimpan sebagai variabel dan elemen yang dipakai berulang (Kartu Agenda, Chip Kategori, Sidebar) dibuat sebagai komponen, jadi mengubah komponen utama otomatis mengubah semua salinannya |
| Standar iCalendar (RFC 5545) | Ekspor kalender `.ics` | Format yang dibaca Google Calendar, Apple Calendar, dan Outlook | File teks berisi blok `VEVENT` per agenda, waktu dalam UTC, dan blok `VALARM` untuk alarm |

## Hal baru di luar materi kelas

- Machine learning dari nol: **Naive Bayes** dengan log probabilitas, Laplace smoothing, softmax, dan validasi silang 5 lipatan
- **Regular expression** tingkat lanjut untuk membaca tanggal dan jam bahasa Indonesia sehari-hari
- **Jarak Levenshtein** (pemrograman dinamis) untuk mendeteksi domain tiruan
- **Pencarian biner** (`bisect`) untuk menghitung pesan yang menimbun pesan penting
- **Streamlit** dan **Altair** untuk web dashboard
- **python-telegram-bot** (asynchronous, `async`/`await`), job queue untuk pengingat terjadwal, dan tombol inline
- **SQLite** untuk menyimpan agenda, status pengingat, dan statistik
- Standar **iCalendar (RFC 5545)** untuk ekspor kalender, termasuk alarm dan pelipatan baris
- Pembacaan berkas **zip** dan **JSON**
- **Test driven development**, **coverage**, dan **continuous integration** dengan GitHub Actions
- Desain antarmuka di **Figma** memakai variabel warna dan komponen

## Pengujian

```bash
pytest                 # jalankan semua tes
pytest --cov           # jalankan tes sekaligus mengukur coverage
```

- **131 tes** di folder `tests/`, dikelompokkan per modul, dan semuanya lulus.
- **Coverage sekitar 98%** dari baris kode di folder `gakkelewat/`. Batas minimum diatur 90% di `pyproject.toml`, jadi tes dianggap gagal kalau coverage turun di bawah itu. `app_web.py` dan `bot_telegram.py` tidak diukur karena hanya berisi tampilan. Semua logikanya dipindah ke `gakkelewat/layanan.py` dan `gakkelewat/proses.py` yang coverage-nya 100%.
- **Continuous integration.** Setiap push ke GitHub menjalankan semua tes secara otomatis lewat [GitHub Actions](.github/workflows/tes.yml).
- **Test driven development.** Fitur baru ditulis dengan urutan: tulis tes dulu sampai gagal, tulis kode sampai tes lulus, lalu rapikan. Contohnya fitur validasi data grup, terlihat dari urutan commit:
  1. [`e8ed9a9`](https://github.com/federicovalverde8/gakkelewat/commit/e8ed9a9) menulis `tests/test_validasi.py` saat `validasi.py` belum ada, jadi tes gagal
  2. [`e18d847`](https://github.com/federicovalverde8/gakkelewat/commit/e18d847) menulis `gakkelewat/validasi.py` sampai tes lulus
  3. [`a0427de`](https://github.com/federicovalverde8/gakkelewat/commit/a0427de) menulis tes perintah `validasi` di terminal yang belum ada
  4. [`4887c9d`](https://github.com/federicovalverde8/gakkelewat/commit/4887c9d) menambah perintahnya sampai tes lulus
- **Cara menambah fungsi baru:** buat tes di `tests/test_<modul>.py`, jalankan `pytest` dan pastikan gagal, tulis fungsinya, jalankan `pytest --cov` lagi sampai lulus dan coverage tidak turun.

## Seberapa akurat?

Jalankan `python -m gakkelewat evaluasi`. Hasil saat ini:

| Bagian | Metode | Hasil |
|---|---|---|
| Penting vs obrolan | Naive Bayes + kata sinyal | akurasi 96,0%, recall pesan penting 98,9% |
| 7 kategori | Naive Bayes saja | akurasi 67,0% |
| 7 kategori | Naive Bayes + kata sinyal | akurasi 76,3% |
| Deteksi penipuan | Aturan + cek link saja | F1 94,7% |
| Deteksi penipuan | Naive Bayes saja | F1 80,5% |
| Deteksi penipuan | Gabungan (dipakai aplikasi) | F1 95,1% |
| Pembaca tanggal | 46 kasus uji | 100% benar |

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
python -m gakkelewat cek "Rapat kelompok besok jam 7 malam di ruang A.5.51, wajib hadir"
python -m gakkelewat validasi data/contoh/*.txt --simpan hasil.md
python -m gakkelewat evaluasi
pytest --cov
```

### Bot Telegram

1. Chat **@BotFather** di Telegram, kirim `/newbot`, ikuti langkahnya, lalu salin token.
2. Supaya bot bisa membaca pesan di grup: di @BotFather kirim `/setprivacy`, pilih bot kalian, pilih **Disable**.
3. Salin `.env.contoh` menjadi `.env`, isi `TELEGRAM_BOT_TOKEN`.
4. Jalankan `python bot_telegram.py`.
5. Kirim `/start` ke bot, kirim file export chat, atau masukkan bot ke grup Telegram.

Di Streamlit Community Cloud, bot ikut menyala bersama web. Caranya: buka **Manage app → Settings → Secrets**, lalu isi `TELEGRAM_BOT_TOKEN = "token dari BotFather"`. Web menjalankan bot di latar belakang selama app aktif. Jangan jalankan `python bot_telegram.py` di laptop pada saat yang sama, karena Telegram hanya mengizinkan satu bot membaca pesan dalam satu waktu.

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
│   ├── validasi.py            data pendukung masalah dari grup sungguhan
│   ├── evaluasi.py            validasi silang semua model
│   ├── __main__.py            perintah terminal
│   └── penipuan/              aturan modus, cek link, detektor
├── data/                      dataset, contoh chat, kasus uji tanggal
├── docs/                      gambar dan data validasi
├── tests/                     unit test pytest
├── .github/workflows/         tes otomatis GitHub Actions
└── pyproject.toml             pengaturan pytest dan coverage
```

## Privasi

- Web memproses file di memori saat itu juga dan tidak menyimpan teks chat.
- Bot hanya menyimpan agenda (judul dan cuplikan pendek dari pesan penting), bukan seluruh obrolan.
- Nama pengirim bisa disamarkan di web, berguna saat presentasi.
- Perintah `validasi` hanya mengeluarkan angka, tidak ada isi pesan atau nama.
- Contoh chat di `data/contoh/` adalah data buatan, bukan chat orang sungguhan.

## Batasan

- WhatsApp tidak menyediakan bot gratis resmi, jadi grup WhatsApp dibaca lewat file export. Pemantauan langsung hanya bisa di grup Telegram.
- Pembaca tanggal sudah lulus 46 kasus uji, tapi bahasa chat sangat beragam. Bentuk seperti *sehari lagi* atau tanggal yang ditulis huruf seluruhnya belum dikenali.
- Jam tanpa keterangan (*jam 7*) bisa berarti pagi atau malam. GakKelewat memakai tebakan: jam 1 sampai 5 dianggap sore, dan malam kalau ada kata *malam* di pesan.
- Dataset latih masih kecil dan dibuat oleh tim.

## Tim

| Nama | NPM | Bagian |
|---|---|---|
| Aldiano Kautsar Fadillah | 2606887430 | Presentasi slide 10 dan 13 di video |
| Arya Setyo Prabowo | 2606858954 | Machine learning, klasifikasi, deteksi penipuan, evaluasi, demo bot di video |
| Frederico Antonio Thamrin | 2606748295 | Pembaca chat, pembaca tanggal, agenda, web, bot Telegram, kalender, validasi data, survei, desain Figma |

Kelompok 16 · Asisten dosen pembimbing: RND

## Penggunaan AI

Sesuai panduan proyek yang memperbolehkan penggunaan AI, kami memakai asisten AI untuk membandingkan pilihan library dan framework, membuat kerangka awal kode, dan merapikan dokumentasi. Alasan setiap pilihan dan cara kerjanya kami tulis di bagian Teknologi. Setiap anggota memeriksa, menguji, dan memahami bagian yang menjadi tanggung jawabnya.

## Lisensi

MIT
