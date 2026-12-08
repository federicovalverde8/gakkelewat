from datetime import datetime, timedelta
from types import SimpleNamespace

from gakkelewat.agenda import ItemAgenda, buat_judul, format_tanggal, gabungkan_duplikat, item_dari_pesan, kelompokkan, kemiripan
from gakkelewat.jalur import FOLDER_CONTOH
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


def item(judul, waktu, ada_jam=True, grup="Angkatan", cuplikan=None, jenis="TUGAS", menit=0):
    return ItemAgenda(jenis, judul, waktu, ada_jam, grup, "Citra", ACUAN - timedelta(hours=5) + timedelta(minutes=menit), cuplikan or judul)


def test_judul_cadangan_kalau_semua_baris_pendek():
    assert buat_judul("ok\nsiap") == "Ok siap"


def test_kelompok_dan_label_waktu():
    hari_ini = item("Kuis DDP", ACUAN.replace(hour=23, minute=30))
    tanpa_tanggal = item("Info beasiswa", None, ada_jam=False)
    lewat = item("Rapat lama", ACUAN - timedelta(days=1))
    assert hari_ini.kelompok(ACUAN) == "Hari ini"
    assert hari_ini.label_waktu(ACUAN) == "Hari ini 23.30"
    assert tanpa_tanggal.kelompok(ACUAN) == "Tanpa tanggal"
    assert tanpa_tanggal.label_waktu() == "Tanpa tanggal"
    assert lewat.kelompok(ACUAN) == "Terlewat"
    assert lewat.label_waktu(ACUAN) == "Kemarin 22.00"
    assert item("Kelas", ACUAN + timedelta(days=12)).kelompok(ACUAN) == "Nanti"
    assert format_tanggal(datetime(2026, 12, 10, 23, 59)) == "Kamis, 10 Des 23.59"


def test_kemiripan_himpunan_kosong():
    assert kemiripan(set(), {"ddp"}) == 0.0


def test_gabung_dari_grup_berbeda_dan_ambil_jam():
    tanpa_jam = item("TK1 Kalkulus dikumpulkan Kamis", datetime(2026, 12, 10), ada_jam=False, menit=0)
    dengan_jam = item("TK1 Kalkulus dikumpulkan Kamis jam 23.59", datetime(2026, 12, 10, 23, 59), grup="Kelas C", menit=5)
    hasil = gabungkan_duplikat([tanpa_jam, dengan_jam])
    assert len(hasil) == 1
    assert hasil[0].grup == "Angkatan, Kelas C"
    assert hasil[0].ada_jam and hasil[0].waktu.hour == 23
    assert hasil[0].ke_teks(ACUAN).endswith("2x diingatkan")


def test_agenda_selesai_tidak_ditampilkan():
    selesai = item("Kuis DDP", ACUAN + timedelta(days=1))
    selesai.selesai = True
    assert kelompokkan([selesai], ACUAN) == {}


def test_peringatan_penipuan_ikut_ke_agenda():
    cek = SimpleNamespace(tingkat="WASPADA", emoji="⚠️", modus="hadiah palsu")
    pesan = Pesan(ACUAN, "Anonim", "Selamat kamu dapat beasiswa, isi data di bit.ly/beasiswa-ui", "Angkatan")
    hasil = SimpleNamespace(pesan=pesan, waktu=None, kategori="PELUANG", skor_penting=55, cek_penipuan=cek)
    agenda = item_dari_pesan(hasil)
    assert "hadiah palsu" in agenda.peringatan
    assert agenda.tautan


def test_proses_berkas_contoh():
    path = sorted(FOLDER_CONTOH.glob("*.txt"))[0]
    hasil = GakKelewat().proses_berkas(path.name, path.read_bytes(), ACUAN)
    assert hasil.penting and all(h.penting for h in hasil.penting)
    assert hasil.ringkasan.total_pesan == len(hasil.terklasifikasi)
