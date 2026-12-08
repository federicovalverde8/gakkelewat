from datetime import datetime, timedelta

import pytest

from gakkelewat.agenda import ItemAgenda
from gakkelewat.database import Database


def agenda(judul, hari):
    waktu = datetime(2026, 12, 7, 19) + timedelta(days=hari)
    return ItemAgenda("RAPAT", judul, waktu, True, "Kelas C", "Citra", datetime(2026, 12, 7, 9), judul, sidik=judul)


@pytest.fixture
def db(tmp_path):
    basis = Database(tmp_path / "folder" / "uji.db")
    yield basis
    basis.tutup()


def test_berkas_database_dibuat_di_folder_baru(tmp_path, db):
    assert (tmp_path / "folder" / "uji.db").exists()


def test_pengaturan_bawaan_untuk_obrolan_baru(db):
    assert db.pengaturan(123) == {"kata_kunci": [], "dibisukan": [], "umumkan": True, "ringkasan_pagi": True, "nama": ""}


def test_atur_pengaturan(db):
    db.daftarkan_obrolan(1, "grup", "Kelas DDP C")
    db.atur(1, kata_kunci=["DDP", "Kelas C"], ringkasan_pagi=False)
    atur = db.pengaturan(1)
    assert atur["kata_kunci"] == ["DDP", "Kelas C"] and atur["ringkasan_pagi"] is False
    assert db.obrolan_ringkasan_pagi() == []
    with pytest.raises(ValueError):
        db.atur(1, warna="kuning")


def test_ambil_dan_hapus_agenda(db):
    db.daftarkan_obrolan(1, "pribadi")
    simpan = db.simpan_agenda(1, [agenda("Rapat kelompok DDP", 1), agenda("Kuis Kalkulus", 2)])
    pertama = simpan[0].id
    assert db.ambil_agenda(1, pertama).judul == "Rapat kelompok DDP"
    assert db.ambil_agenda(2, pertama) is None
    assert db.hapus_agenda(1, pertama)
    assert not db.hapus_agenda(1, pertama)
    assert [i.judul for i in db.daftar_agenda(1)] == ["Kuis Kalkulus"]


def test_statistik_dijumlahkan_per_hari(db):
    hari_ini = datetime.now().date()
    db.catat_statistik(1, hari_ini, 40, 2)
    db.catat_statistik(1, hari_ini, 10, 1)
    db.catat_statistik(1, hari_ini - timedelta(days=30), 99, 9)
    baris = db.statistik(1)
    assert [(b["total"], b["penting"]) for b in baris] == [(50, 3)]
