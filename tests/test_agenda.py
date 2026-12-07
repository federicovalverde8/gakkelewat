from datetime import datetime

from gakkelewat.agenda import buat_judul, kelompokkan
from gakkelewat.kalender import buat_ics
from gakkelewat.pembaca_chat import Pesan
from gakkelewat.proses import GakKelewat

ACUAN = datetime(2026, 12, 7, 22)


def proses(daftar):
    pesan = [Pesan(datetime(2026, 12, 7, 8 + i), "Citra", teks, "Angkatan") for i, teks in enumerate(daftar)]
    return GakKelewat().proses(pesan, ACUAN)


def test_pengingat_berulang_digabung():
    hasil = proses([
        "[PENGUMUMAN] TK1 Kalkulus sudah rilis di SCELE, dikerjakan per kelompok. Deadline Kamis 10 Desember jam 23.59",
        "reminder guys TK1 Kalkulus deadline Kamis jam 23.59, jangan lupa kumpul di SCELE per kelompok",
        "reminder TK1 Kalkulus dikumpulin Kamis 23.59 ya, yang belum dapet kelompok chat kosma",
        "Proyek akhir DDP dikumpulkan Kamis 10/12 jam 23.59, link GitHub dan YouTube",
    ])
    assert len(hasil.agenda) == 2
    tk1 = next(i for i in hasil.agenda if "Kalkulus" in i.judul)
    assert tk1.jumlah_sumber == 3


def test_judul_bersih_dari_sapaan_hiasan_dan_kata_relatif():
    assert buat_judul("📢 *Halo teman-teman*\nKelas DDP besok dipindah ke ruang A.5.51. Jam tetap") == "Kelas DDP dipindah ke ruang A.5.51"


def test_kelompok_waktu():
    hasil = proses(["Rapat pleno besok jam 19.00 di ruang A.2.03, wajib hadir semua divisi"])
    assert "Besok" in kelompokkan(hasil.agenda, ACUAN)


def test_ics_valid():
    hasil = proses([
        "Kuliah pengganti MD1 Sabtu 12 Desember 2026 pukul 08.00 WIB di ruang A.2.03",
        "Pendaftaran asisten dosen DDP dibuka, daftar paling lambat 15 Desember lewat bit.ly/oprec",
    ])
    ics = buat_ics(hasil.agenda, dibuat=ACUAN)
    assert ics.count("BEGIN:VEVENT") == 2
    assert "DTSTART:20261212T010000Z" in ics
    assert "DTSTART;VALUE=DATE:20261215" in ics
    assert all(len(baris.encode("utf-8")) <= 75 for baris in ics.split("\r\n"))
