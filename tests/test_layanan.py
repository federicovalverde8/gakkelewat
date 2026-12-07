from datetime import datetime

import pytest

from gakkelewat.database import Database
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
