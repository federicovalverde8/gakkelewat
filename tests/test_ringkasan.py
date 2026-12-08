from datetime import datetime, timedelta

from gakkelewat.pembaca_chat import Pesan
from gakkelewat.proses import GakKelewat
from gakkelewat.ringkasan import Ringkasan, peta_anonim, tabel_kategori, teks_ringkasan

ACUAN = datetime(2026, 12, 7, 22)


def proses(daftar):
    pesan = [Pesan(ACUAN - timedelta(hours=10) + timedelta(minutes=i), f"Anggota {i % 3}", teks, "Angkatan") for i, teks in enumerate(daftar)]
    return GakKelewat().proses(pesan, ACUAN)


def test_ringkasan_kosong():
    ringkasan = Ringkasan()
    assert ringkasan.persen_penting == 0.0
    assert ringkasan.jam_tersibuk is None
    assert "Tidak ada agenda ke depan" in teks_ringkasan(ringkasan, [], ACUAN)


def test_ringkasan_menyebut_spam_dan_memotong_daftar():
    hasil = proses([
        "Kuis DDP Rabu 9 Desember jam 10.00 di lab, materi OOP",
        "Rapat kelompok proyek DDP besok jam 19.00 di ruang A.5.51, wajib hadir",
        "Kuliah pengganti Kalkulus Kamis 10 Desember jam 08.00 di ruang A.2.03",
        "SLOT GACOR hari ini, deposit 10rb langsung maxwin, daftar di bit.ly/gacor-maxwin",
        "wkwk iya bener",
    ])
    teks = teks_ringkasan(hasil.ringkasan, hasil.agenda, ACUAN, maksimal_per_kelompok=1)
    assert "spam atau penipuan" in teks
    assert "lainnya" in teks
    assert hasil.ringkasan.jam_tersibuk == 12
    assert sum(b["Jumlah"] for b in tabel_kategori(hasil.ringkasan)) == 5


def test_nama_pengirim_disamarkan_berurutan():
    pesan = [Pesan(ACUAN, nama, "halo", "Kelas") for nama in ["Budi", "Sari", "Budi"]]
    assert peta_anonim(pesan) == {"Budi": "Anggota 1", "Sari": "Anggota 2"}
