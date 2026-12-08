import csv
from datetime import datetime
from pathlib import Path

import pytest

from gakkelewat.waktu import cari_semua_waktu, waktu_utama

KASUS = list(csv.DictReader(open(Path(__file__).resolve().parent.parent / "data" / "uji_tanggal.csv", encoding="utf-8")))
BELUM_DIDUKUNG = {"kumpul dua hari lagi di sekre", "rapat Jumat minggu depan"}


def _sama(hasil, harapan):
    if harapan == "-":
        return hasil is None
    if hasil is None:
        return False
    if "T" in harapan:
        return hasil.ada_jam and hasil.waktu == datetime.fromisoformat(harapan)
    return hasil.waktu.date().isoformat() == harapan


@pytest.mark.parametrize("kasus", KASUS, ids=[k["teks"][:40] for k in KASUS])
def test_kasus_uji_tanggal(kasus):
    if kasus["teks"] in BELUM_DIDUKUNG:
        pytest.xfail("Batasan yang sudah diketahui, ditulis di README")
    hasil = waktu_utama(kasus["teks"], datetime.fromisoformat(kasus["acuan"]), utamakan_tenggat=True)
    assert _sama(hasil, kasus["harapan"])


def test_utamakan_tanggal_dekat_kata_deadline():
    teks = "Rapat Senin 14/12 jam 19.00. Form dikumpulkan paling lambat Jumat 11/12 jam 12.00"
    acuan = datetime(2026, 12, 7, 10)
    assert waktu_utama(teks, acuan, utamakan_tenggat=True).waktu == datetime(2026, 12, 11, 12, 0)
    assert waktu_utama(teks, acuan).waktu == datetime(2026, 12, 14, 19, 0)


def test_tahun_berikutnya_untuk_tanggal_awal_tahun():
    hasil = waktu_utama("libur sampai 5 Jan", datetime(2026, 12, 20, 9))
    assert hasil.waktu.year == 2027


def test_link_dan_nomor_telepon_tidak_dibaca_sebagai_tanggal():
    assert cari_semua_waktu("cek https://bit.ly/12-12-2026 atau 0812-1212-2026", datetime(2026, 12, 7)) == []
