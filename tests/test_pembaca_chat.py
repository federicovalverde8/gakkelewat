import io
import json
import zipfile
from datetime import datetime

from gakkelewat.pembaca_chat import baca_berkas, baca_ekspor_telegram, baca_ekspor_whatsapp, baca_teks_tempel, nama_grup_dari_berkas

ANDROID = """01/12/26 07.00 - Pesan dan panggilan dienkripsi secara end-to-end.
01/12/26 09.12 - Citra: *[PENGUMUMAN]*
TK1 Kalkulus sudah rilis
Deadline Kamis 10/12 jam 23.59
01/12/26 09.15 - Andi: <Media tidak disertakan>
01/12/26 09.16 - Andi: Pesan ini telah dihapus
01/12/26 09.20 - Citra menambahkan Budi
01/12/26 21.30 - Budi: siap kak
"""


def test_format_android_dan_pesan_berbaris_banyak():
    pesan = baca_ekspor_whatsapp(ANDROID, "Angkatan")
    assert [p.pengirim for p in pesan] == ["Citra", "Budi"]
    assert pesan[0].waktu == datetime(2026, 12, 1, 9, 12)
    assert "Deadline Kamis 10/12 jam 23.59" in pesan[0].teks
    assert pesan[0].grup == "Angkatan"


def test_format_iphone_dengan_detik_dan_karakter_arah():
    teks = "‎[05/12/26 20.41.03] Laras: Iuran kas 20 ribu ya\n[05/12/26 20.42.10] Kevin: ‎image omitted\n"
    pesan = baca_ekspor_whatsapp(teks)
    assert len(pesan) == 1
    assert pesan[0].waktu == datetime(2026, 12, 5, 20, 41, 3)


def test_urutan_bulan_hari_format_amerika():
    teks = "12/25/26, 9:05 PM - Ana: Merry Christmas\n12/26/26, 10:00 AM - Ben: thanks\n"
    pesan = baca_ekspor_whatsapp(teks)
    assert pesan[0].waktu == datetime(2026, 12, 25, 21, 5)
    assert pesan[1].waktu == datetime(2026, 12, 26, 10, 0)


def test_nama_grup_dari_nama_berkas():
    assert nama_grup_dari_berkas("Chat WhatsApp dengan Angkatan Fasilkom 2026.txt") == "Angkatan Fasilkom 2026"
    assert nama_grup_dari_berkas("WhatsApp Chat with Kelas DDP C.txt") == "Kelas DDP C"


def test_baca_zip():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as arsip:
        arsip.writestr("Chat WhatsApp dengan Kelas C.txt", ANDROID)
    pesan = baca_berkas("Chat WhatsApp dengan Kelas C.zip", data.getvalue())
    assert len(pesan) == 2
    assert pesan[0].grup == "Kelas C"


def test_baca_json_telegram():
    data = {"name": "Panitia", "messages": [
        {"type": "message", "date": "2026-12-05T20:05:00", "from": "Nadia", "text": ["Rapat pleno ", {"type": "bold", "text": "Rabu"}, " jam 19.00"]},
        {"type": "service", "date": "2026-12-05T20:06:00"},
    ]}
    pesan = baca_ekspor_telegram(json.dumps(data))
    assert len(pesan) == 1
    assert pesan[0].teks == "Rapat pleno Rabu jam 19.00"
    assert pesan[0].grup == "Panitia"


def test_teks_tempel_tanpa_format_dipecah_per_paragraf():
    pesan = baca_teks_tempel("Rapat besok jam 7\n\nIuran kas 20 ribu", datetime(2026, 12, 7, 10))
    assert len(pesan) == 2


def test_format_berkas_yang_tidak_didukung():
    import pytest

    with pytest.raises(ValueError, match="Format belum didukung"):
        baca_berkas("catatan.docx", b"isi")


def test_zip_tanpa_txt_ditolak():
    import pytest

    wadah = io.BytesIO()
    with zipfile.ZipFile(wadah, "w") as arsip:
        arsip.writestr("foto.jpg", b"bukan chat")
    with pytest.raises(ValueError, match="Tidak ada file .txt"):
        baca_berkas("Chat WhatsApp dengan Kelas.zip", wadah.getvalue())


def test_telegram_lewat_baca_berkas_dan_teks_berformat():
    data = {"name": "Kelas DDP C", "messages": [
        {"type": "service", "date": "2026-12-01T08:00:00"},
        {"type": "message", "date": "2026-12-01T09:00:00", "from": "Citra", "text": ["Kuis DDP ", {"type": "bold", "text": "Rabu jam 10.00"}]},
        {"type": "message", "date": "2026-12-01T09:05:00", "from": None, "text": {"type": "tidak dikenal"}},
    ]}
    pesan = baca_berkas("result.json", json.dumps(data).encode("utf-8"))
    assert [(p.pengirim, p.teks, p.grup) for p in pesan] == [("Citra", "Kuis DDP Rabu jam 10.00", "Kelas DDP C")]
