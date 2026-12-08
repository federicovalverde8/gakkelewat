from datetime import datetime, timedelta

import pytest

from gakkelewat.agenda import ItemAgenda
from gakkelewat.database import Database
from gakkelewat.jalur import FOLDER_CONTOH
from gakkelewat.layanan import LayananBot


@pytest.fixture
def layanan():
    return LayananBot(db=Database(":memory:"))


def test_pesan_grup_tersimpan_sekali(layanan):
    waktu = datetime(2026, 12, 7, 10)
    teks = "Rapat pleno panitia angkatan Rabu 9 Desember jam 19.00 di ruang A.2.03, wajib hadir semua divisi"
    _, baru = layanan.terima_pesan_grup(-1, "Angkatan", "Kevin", teks, waktu)
    _, lagi = layanan.terima_pesan_grup(-1, "Angkatan", "Nadia", "reminder rapat pleno panitia angkatan Rabu 9 Desember jam 19.00 wajib hadir", waktu)
    agenda = layanan.db.daftar_agenda(-1)
    assert len(baru) == 1 and lagi == []
    assert len(agenda) == 1 and agenda[0].jumlah_sumber == 2


def test_pengingat_h1_dan_2_jam(layanan):
    layanan.terima_tempelan(1, "Rapat pleno Rabu 9 Desember jam 19.00 di ruang A.2.03, wajib hadir", datetime(2026, 12, 7, 10))
    assert [j for _, _, j in layanan.pengingat_jatuh_tempo(datetime(2026, 12, 8, 12))] == []
    jatuh_tempo = layanan.pengingat_jatuh_tempo(datetime(2026, 12, 8, 20))
    assert [j for _, _, j in jatuh_tempo] == ["besok"]
    _, item, jenis = jatuh_tempo[0]
    layanan.tandai_diingatkan(item.id, jenis)
    assert layanan.pengingat_jatuh_tempo(datetime(2026, 12, 8, 21)) == []
    assert [j for _, _, j in layanan.pengingat_jatuh_tempo(datetime(2026, 12, 9, 17, 30))] == ["2 jam lagi"]


def test_tandai_selesai_dan_pengaturan(layanan):
    _, baru = layanan.terima_tempelan(1, "Kuis DDP Rabu 9 Desember jam 10.00 di lab, materi OOP", datetime(2026, 12, 7, 10))
    assert layanan.tandai_selesai(1, baru[0].id)
    assert layanan.db.daftar_agenda(1) == []
    assert layanan.atur_kata_kunci(1, "DDP, Kelas C") == ["DDP", "Kelas C"]
    assert layanan.bisukan(1, "Pembayaran") == ("BAYAR", True)


def test_terima_berkas_dan_teks_agenda(layanan):
    path = sorted(FOLDER_CONTOH.glob("*.txt"))[0]
    acuan = datetime(2026, 12, 7, 8)
    hasil, baru = layanan.terima_berkas(5, path.name, path.read_bytes(), acuan)
    assert baru and hasil.ringkasan.total_pesan > 0
    semua = layanan.teks_agenda(5, acuan)
    sehari = layanan.teks_agenda(5, acuan, sampai_hari=1)
    assert semua.startswith("📌 Agenda kamu") and "/selesai" in semua
    assert len(sehari) <= len(semua)
    assert "Belum ada agenda" in layanan.teks_agenda(999, acuan)


def test_ringkasan_pagi_menyebut_statistik_kemarin(layanan):
    sekarang = datetime.now().replace(hour=7, minute=0, second=0, microsecond=0)
    layanan.terima_tempelan(7, "Rapat kelompok proyek DDP besok jam 19.00 di ruang A.5.51, wajib hadir semua anggota", sekarang)
    layanan.db.catat_statistik(7, (sekarang - timedelta(days=1)).date(), 50, 3)
    teks = layanan.ringkasan_pagi(7, sekarang)
    assert "Ringkasan pagi" in teks and "Kemarin ada 50 pesan" in teks
    assert layanan.ringkasan_pagi(8, sekarang) is None


def test_pengingat_untuk_agenda_tanpa_jam():
    item = ItemAgenda("TUGAS", "Laporan praktikum", datetime(2026, 12, 10), False, "Kelas C", "Citra", datetime(2026, 12, 7), "")
    jenis = LayananBot._jenis_pengingat
    assert jenis(item, datetime(2026, 12, 9, 20)) == "besok"
    assert jenis(item, datetime(2026, 12, 10, 7)) == "hari ini"
    assert jenis(item, datetime(2026, 12, 8, 20)) is None
    assert "Pengingat · besok" in LayananBot.teks_pengingat(item, "besok", datetime(2026, 12, 9, 20))


def test_pengingat_berjam_di_luar_jendela():
    item = ItemAgenda("RAPAT", "Rapat", datetime(2026, 12, 10, 19), True, "Kelas C", "Citra", datetime(2026, 12, 7), "")
    assert LayananBot._jenis_pengingat(item, datetime(2026, 12, 8, 19)) is None


def test_bisukan_bolak_balik_dan_nama_asing(layanan):
    layanan.db.daftarkan_obrolan(3, "pribadi")
    assert layanan.bisukan(3, "oprec") == ("PELUANG", True)
    assert layanan.bisukan(3, "lomba") == ("PELUANG", False)
    assert layanan.bisukan(3, "gosip") is None


def test_cek_pesan_menampilkan_waktu_dan_penipuan(layanan):
    acuan = datetime(2026, 12, 7, 10)
    biasa = layanan.cek_pesan("Kuis DDP Rabu 9 Desember jam 10.00 di lab", acuan)
    tipuan = layanan.cek_pesan("Selamat! Nomor Anda menang hadiah Rp50 juta dari BRI. Klik bit.ly/hadiah-bri dan transfer biaya admin 250rb", acuan)
    assert "Waktu terbaca" in biasa
    assert "BAHAYA" in tipuan or "WASPADA" in tipuan
