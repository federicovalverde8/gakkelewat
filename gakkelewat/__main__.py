import argparse
import sys
from datetime import datetime
from pathlib import Path

from .kalender import buat_ics
from .pembaca_chat import baca_berkas
from .proses import GakKelewat
from .ringkasan import teks_ringkasan


PESAN_KOSONG = "Tidak ada pesan yang terbaca. Pastikan file berasal dari fitur Export Chat WhatsApp atau Telegram."


def baca_semua(daftar_berkas):
    semua_pesan = []
    for path in daftar_berkas:
        path = Path(path)
        semua_pesan += baca_berkas(path.name, path.read_bytes())
    return semua_pesan


def perintah_ringkas(argumen):
    semua_pesan = baca_semua(argumen.berkas)
    if not semua_pesan:
        print(PESAN_KOSONG)
        return 1
    mesin = GakKelewat()
    if argumen.acuan == "terakhir":
        acuan = max(p.waktu for p in semua_pesan)
    elif argumen.acuan:
        acuan = datetime.fromisoformat(argumen.acuan)
    else:
        acuan = datetime.now()
    kata_kunci = [k.strip() for k in argumen.kata_kunci.split(",")] if argumen.kata_kunci else []
    hasil = mesin.proses(semua_pesan, acuan, kata_kunci=kata_kunci)
    print(teks_ringkasan(hasil.ringkasan, hasil.agenda, acuan, maksimal_per_kelompok=20))
    if argumen.ics:
        Path(argumen.ics).write_text(buat_ics(hasil.agenda), encoding="utf-8")
        print(f"\nKalender tersimpan di {argumen.ics}. Impor ke Google Calendar lewat Setelan > Impor.")
    return 0


def perintah_cek(argumen):
    from .layanan import LayananBot
    from .database import Database

    layanan = LayananBot(db=Database(":memory:"))
    print(layanan.cek_pesan(" ".join(argumen.teks)))
    return 0


def perintah_validasi(argumen):
    from .validasi import validasi_pesan

    semua_pesan = baca_semua(argumen.berkas)
    if not semua_pesan:
        print(PESAN_KOSONG)
        return 1
    kata_kunci = [k.strip() for k in argumen.kata_kunci.split(",")] if argumen.kata_kunci else []
    tabel = validasi_pesan(GakKelewat(), semua_pesan, kata_kunci).ke_markdown()
    print(f"Data validasi dari {len(argumen.berkas)} file export chat:\n")
    print(tabel)
    if argumen.simpan:
        Path(argumen.simpan).write_text(tabel + "\n", encoding="utf-8")
        print(f"\nTabel tersimpan di {argumen.simpan}. Isi chat tidak ikut disimpan, hanya angka.")
    return 0


def perintah_evaluasi(_):
    from .evaluasi import cetak_semua

    cetak_semua()
    return 0


def main(argv=None):
    pengurai = argparse.ArgumentParser(prog="python -m gakkelewat", description="GakKelewat: saring info penting dari grup chat.")
    sub = pengurai.add_subparsers(dest="perintah", required=True)

    ringkas = sub.add_parser("ringkas", help="Ringkas file export chat menjadi agenda")
    ringkas.add_argument("berkas", nargs="+", help="File .txt/.zip WhatsApp atau result.json Telegram")
    ringkas.add_argument("--acuan", default="", help='Waktu acuan, "terakhir" atau format 2026-12-07T22:30. Default: sekarang')
    ringkas.add_argument("--kata-kunci", default="", help="Kata kunci pribadi dipisah koma, misalnya DDP,Kelas C")
    ringkas.add_argument("--ics", default="", help="Simpan agenda ke file kalender .ics")
    ringkas.set_defaults(fungsi=perintah_ringkas)

    cek = sub.add_parser("cek", help="Cek satu pesan: kategori, waktu, dan penipuan")
    cek.add_argument("teks", nargs="+")
    cek.set_defaults(fungsi=perintah_cek)

    validasi = sub.add_parser("validasi", help="Hitung data pendukung masalah dari export grup chat")
    validasi.add_argument("berkas", nargs="+", help="File .txt/.zip WhatsApp atau result.json Telegram")
    validasi.add_argument("--kata-kunci", default="", help="Kata kunci pribadi dipisah koma")
    validasi.add_argument("--simpan", default="", help="Simpan tabel Markdown ke file ini")
    validasi.set_defaults(fungsi=perintah_validasi)

    evaluasi = sub.add_parser("evaluasi", help="Hitung akurasi semua model")
    evaluasi.set_defaults(fungsi=perintah_evaluasi)

    argumen = pengurai.parse_args(argv)
    return argumen.fungsi(argumen)


if __name__ == "__main__":
    sys.exit(main())
