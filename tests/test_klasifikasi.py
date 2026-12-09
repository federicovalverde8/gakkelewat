from datetime import datetime

import pytest

from gakkelewat.klasifikasi import KlasifikasiPesan
from gakkelewat.pembaca_chat import Pesan

ACUAN = datetime(2026, 12, 7, 13)


@pytest.fixture(scope="module")
def klasifikator():
    return KlasifikasiPesan()


def periksa(klasifikator, teks, **opsi):
    return klasifikator.klasifikasi(Pesan(ACUAN, "Citra", teks, "Angkatan"), ACUAN)


def test_deadline_tugas_penting(klasifikator):
    hasil = periksa(klasifikator, "Reminder: deadline TK1 Kalkulus Kamis 10/12 jam 23.59 dikumpulkan di SCELE")
    assert hasil.kategori == "TUGAS"
    assert hasil.penting
    assert hasil.waktu.waktu == datetime(2026, 12, 10, 23, 59)


def test_rapat_dan_jadwal(klasifikator):
    assert periksa(klasifikator, "Rapat pleno besok jam 7 malam di ruang A.2.03, wajib hadir").kategori == "RAPAT"
    assert periksa(klasifikator, "Kuliah pengganti MD1 hari Sabtu jam 08.00 di ruang A.2.03").kategori == "JADWAL"


def test_obrolan_tidak_penting(klasifikator):
    for teks in ["wkwk iya bener", "siap kak makasih", "ada yang di kantin? nitip es teh dong"]:
        hasil = periksa(klasifikator, teks)
        assert not hasil.penting


def test_file_apk_jadi_spam(klasifikator):
    hasil = periksa(klasifikator, "Kami harap kehadirannya\nSurat Undangan Pernikahan Digital.apk")
    assert hasil.kategori == "SPAM"
    assert not hasil.penting


def test_kata_kunci_menaikkan_skor():
    teks = "Asistensi lab Rabu jam 16.00 di ruang 1106"
    biasa = KlasifikasiPesan().klasifikasi(Pesan(ACUAN, "A", teks), ACUAN)
    pribadi = KlasifikasiPesan(kata_kunci=["asistensi"]).klasifikasi(Pesan(ACUAN, "A", teks), ACUAN)
    assert pribadi.skor_penting > biasa.skor_penting


def test_kategori_dibisukan_tidak_masuk_agenda():
    teks = "Iuran kas angkatan 20 ribu paling lambat tanggal 10 ya, transfer ke bendahara"
    hasil = KlasifikasiPesan(kategori_dibisukan=["BAYAR"]).klasifikasi(Pesan(ACUAN, "A", teks), ACUAN)
    assert hasil.kategori == "BAYAR"
    assert not hasil.penting


def test_acara_yang_sudah_lewat_turun_skornya(klasifikator):
    lewat = periksa(klasifikator, "Rapat divisi Kamis 3 Desember jam 19.30 di Discord, wajib hadir")
    assert not lewat.penting
