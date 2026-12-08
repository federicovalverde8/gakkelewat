from datetime import datetime, timedelta
from types import SimpleNamespace

from gakkelewat.pembaca_chat import Pesan
from gakkelewat.validasi import hitung_validasi

AWAL = datetime(2026, 12, 1, 8)


def hasil(menit, grup="Angkatan", penting=False, kategori="OBROLAN", teks="isi pesan"):
    pesan = Pesan(AWAL + timedelta(minutes=menit), "Anggota", teks, grup)
    return SimpleNamespace(pesan=pesan, penting=penting, kategori=kategori)


def agenda(*jumlah_sumber):
    return [SimpleNamespace(jumlah_sumber=n) for n in jumlah_sumber]


def test_pesan_per_hari_dan_persen_penting():
    daftar = [hasil(i * 60) for i in range(8)]
    daftar += [hasil(24 * 60 + 1, penting=True, kategori="TUGAS"), hasil(24 * 60 + 2, penting=True, kategori="RAPAT")]
    data = hitung_validasi(daftar, [])
    assert data.total_pesan == 10
    assert data.jumlah_hari == 2
    assert data.pesan_per_hari == 5.0
    assert data.total_penting == 2
    assert data.persen_penting == 20.0


def test_pesan_penting_tertimbun_dihitung_per_grup_dalam_24_jam():
    daftar = [hasil(0, penting=True, kategori="TUGAS")]
    daftar += [hasil(1 + i) for i in range(25)]
    daftar += [hasil(5 + i, grup="Kelas") for i in range(5)]
    daftar += [hasil(25 * 60 + i) for i in range(3)]
    daftar += [hasil(26 * 60, penting=True, kategori="RAPAT"), hasil(26 * 60 + 1)]
    data = hitung_validasi(daftar, [])
    assert data.tertimbun == [25, 1]
    assert data.rata_tertimbun == 13.0
    assert data.persen_tertimbun == 50.0


def test_urutan_masukan_tidak_berpengaruh():
    daftar = [hasil(0, penting=True, kategori="TUGAS")] + [hasil(1 + i) for i in range(30)]
    assert hitung_validasi(list(reversed(daftar)), []).tertimbun == [30]


def test_agenda_yang_diingatkan_lebih_dari_sekali():
    data = hitung_validasi([hasil(0, penting=True, kategori="TUGAS")], agenda(3, 1, 2))
    assert data.total_agenda == 3
    assert data.agenda_diulang == 2
    assert round(data.persen_diulang, 1) == 66.7


def test_spam_dan_jam_tersibuk():
    daftar = [hasil(13 * 60 + i) for i in range(4)] + [hasil(60, kategori="SPAM")]
    data = hitung_validasi(daftar, [])
    assert data.total_spam == 1
    assert data.jam_tersibuk == 21


def test_data_kosong_tidak_error():
    data = hitung_validasi([], [])
    assert data.total_pesan == 0
    assert data.persen_penting == 0.0
    assert data.rata_tertimbun == 0.0
    assert "| Jumlah pesan | 0 |" in data.ke_markdown()


def test_tabel_markdown_memakai_format_angka_indonesia():
    daftar = [hasil(0, penting=True, kategori="TUGAS")] + [hasil(1 + i) for i in range(1999)]
    teks = hitung_validasi(daftar, agenda(2)).ke_markdown()
    assert "| Ukuran | Hasil |" in teks
    assert "2.000" in teks
    assert "0,1%" in teks


def test_pertanyaan_ulang_soal_info_dihitung():
    daftar = [
        hasil(0, teks="deadline TK1 Kalkulus kapan ya?"),
        hasil(1, teks="guys kelas DDP besok ruangannya di mana?"),
        hasil(2, teks="ada yang tau link form oprec nya ga"),
        hasil(3, teks="info rapat kelompok dong"),
        hasil(4, teks="makan siang dimana enak?"),
        hasil(5, teks="wkwk iya"),
        hasil(6, teks="Kuis DDP Rabu jam 10.00 di lab", penting=True, kategori="TUGAS"),
        hasil(7, teks="kapan-kapan main yuk"),
    ]
    data = hitung_validasi(daftar, [])
    assert data.tanya_info == 4
    assert data.persen_tanya_info == 50.0
    assert "| Pertanyaan yang menanyakan ulang info (kapan, di mana, link) | 4 (50,0%) |" in data.ke_markdown()
