# Data validasi dari grup chat kami sendiri

## Cara mengukur

1. Setiap anggota mengekspor grup kuliah dan angkatan yang benar-benar ia ikuti (WhatsApp: Ekspor chat, Tanpa media).
2. File export dijalankan di laptop sendiri:

   ```bash
   python -m gakkelewat validasi "Chat WhatsApp dengan Kelas DDP C.txt" "Chat WhatsApp dengan Angkatan.txt" --simpan hasil.md
   ```

3. Yang disalin ke sini hanya tabel angka dari `hasil.md`. Isi chat, nama, dan nomor HP tidak pernah diunggah ke repository.

Setiap pesan dinilai memakai waktu pesan itu dikirim sebagai acuan, jadi pengumuman lama tetap dihitung penting pada saat ia muncul.

## Arti tiap ukuran

| Ukuran | Artinya |
|---|---|
| Pesan per hari | Seberapa ramai grup yang harus dibaca setiap hari |
| Pesan penting | Berapa persen pesan yang benar-benar perlu ditindaklanjuti |
| Pesan lain yang masuk 24 jam setelah pesan penting | Seberapa dalam pesan penting tertimbun obrolan lain |
| Pertanyaan yang menanyakan ulang info | Tanda langsung ada yang ketinggalan pengumuman, misalnya "deadline-nya kapan ya?" |
| Pesan penting yang tertimbun lebih dari 20 pesan | Kira-kira lebih dari dua layar HP harus di-scroll ke atas untuk menemukannya lagi |
| Agenda yang diingatkan lebih dari sekali | Tanda bahwa pengumuman pertama tidak cukup dan harus diulang |

## Hasil

Diisi setelah semua anggota menjalankan perintah di atas.
