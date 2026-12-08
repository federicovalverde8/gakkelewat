import runpy
import sys

import pytest

import gakkelewat.evaluasi
from gakkelewat.__main__ import main
from gakkelewat.jalur import FOLDER_CONTOH

CONTOH = sorted(str(p) for p in FOLDER_CONTOH.glob("*.txt"))


def test_ringkas_contoh_dan_simpan_kalender(tmp_path, capsys):
    kalender = tmp_path / "agenda.ics"
    assert main(["ringkas", *CONTOH, "--acuan", "terakhir", "--kata-kunci", "DDP, Kelas C", "--ics", str(kalender)]) == 0
    keluaran = capsys.readouterr().out
    assert "Ringkasan GakKelewat" in keluaran
    assert "BEGIN:VCALENDAR" in kalender.read_text(encoding="utf-8")


@pytest.mark.parametrize("acuan", ["2026-12-07T22:30", ""])
def test_ringkas_dengan_acuan_tertentu(acuan, capsys):
    assert main(["ringkas", CONTOH[0], "--acuan", acuan]) == 0
    assert "pesan" in capsys.readouterr().out


@pytest.mark.parametrize("perintah", ["ringkas", "validasi"])
def test_berkas_tanpa_pesan(perintah, tmp_path, capsys):
    kosong = tmp_path / "kosong.txt"
    kosong.write_text("ini bukan export chat", encoding="utf-8")
    assert main([perintah, str(kosong)]) == 1
    assert "Tidak ada pesan" in capsys.readouterr().out


def test_cek_satu_pesan(capsys):
    assert main(["cek", "Rapat", "kelompok", "besok", "jam", "7", "malam", "di", "ruang", "A.5.51"]) == 0
    assert "Kategori" in capsys.readouterr().out


def test_evaluasi_memanggil_cetak_semua(monkeypatch, capsys):
    monkeypatch.setattr(gakkelewat.evaluasi, "cetak_semua", lambda: print("evaluasi jalan"))
    assert main(["evaluasi"]) == 0
    assert "evaluasi jalan" in capsys.readouterr().out


def test_validasi_mencetak_dan_menyimpan_tabel(tmp_path, capsys):
    hasil = tmp_path / "validasi.md"
    assert main(["validasi", *CONTOH, "--simpan", str(hasil)]) == 0
    keluaran = capsys.readouterr().out
    assert "| Ukuran | Hasil |" in keluaran
    assert "| Jumlah pesan |" in hasil.read_text(encoding="utf-8")


def test_bisa_dijalankan_dengan_python_m(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["gakkelewat", "cek", "Kuis DDP Rabu jam 10.00"])
    monkeypatch.delitem(sys.modules, "gakkelewat.__main__", raising=False)
    with pytest.raises(SystemExit) as keluar:
        runpy.run_module("gakkelewat", run_name="__main__", alter_sys=True)
    assert keluar.value.code == 0
    assert "Skor penting" in capsys.readouterr().out
