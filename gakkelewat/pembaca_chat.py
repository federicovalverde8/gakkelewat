import io
import json
import re
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

KARAKTER_ARAH = re.compile(r"[‎‏‪-‮⁦-⁩﻿]")
POLA_ANDROID = re.compile(
    r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4}),?\s+(\d{1,2})[.:](\d{2})(?:[.:](\d{2}))?\s*([AaPp][Mm])?\s+-\s+(.*)$"
)
POLA_IPHONE = re.compile(
    r"^\[(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4}),?\s+(\d{1,2})[.:](\d{2})(?:[.:](\d{2}))?\s*([AaPp][Mm])?\]\s+(.*)$"
)
PENANDA_MEDIA = (
    "<media tidak disertakan>", "<media omitted>", "gambar tidak disertakan", "image omitted",
    "video tidak disertakan", "video omitted", "stiker tidak disertakan", "sticker omitted",
    "audio tidak disertakan", "audio omitted", "dokumen tidak disertakan", "document omitted",
    "gif tidak disertakan", "gif omitted",
)
PENANDA_DIHAPUS = ("pesan ini telah dihapus", "this message was deleted", "anda menghapus pesan ini", "you deleted this message")
POLA_NAMA_BERKAS = [
    re.compile(r"chat whatsapp dengan (.+)", re.IGNORECASE),
    re.compile(r"whatsapp chat (?:with|-) (.+)", re.IGNORECASE),
]


@dataclass
class Pesan:
    waktu: datetime
    pengirim: str
    teks: str
    grup: str = ""
    media: bool = False

    @property
    def kosong(self):
        return self.media and not self.teks.strip()


def nama_grup_dari_berkas(nama_berkas):
    nama = Path(nama_berkas).stem
    for pola in POLA_NAMA_BERKAS:
        cocok = pola.search(nama)
        if cocok:
            return cocok.group(1).strip()
    return nama


def _cocokkan_baris(baris):
    baris = KARAKTER_ARAH.sub("", baris)
    return POLA_IPHONE.match(baris) or POLA_ANDROID.match(baris)


def _tebak_urutan_tanggal(daftar_cocok):
    for cocok in daftar_cocok:
        pertama, kedua = int(cocok.group(1)), int(cocok.group(2))
        if pertama > 12:
            return "hari_bulan"
        if kedua > 12:
            return "bulan_hari"
    return "hari_bulan"


def _buat_waktu(cocok, urutan):
    a, b, tahun = int(cocok.group(1)), int(cocok.group(2)), int(cocok.group(3))
    hari, bulan = (a, b) if urutan == "hari_bulan" else (b, a)
    if tahun < 100:
        tahun += 2000
    jam, menit = int(cocok.group(4)), int(cocok.group(5))
    detik = int(cocok.group(6) or 0)
    ampm = (cocok.group(7) or "").lower()
    if ampm == "pm" and jam < 12:
        jam += 12
    if ampm == "am" and jam == 12:
        jam = 0
    return datetime(tahun, bulan, hari, jam, menit, detik)


def baca_ekspor_whatsapp(isi, grup=""):
    if isinstance(isi, bytes):
        isi = isi.decode("utf-8", errors="replace")
    semua_baris = isi.splitlines()
    cocok_awal = [c for c in (_cocokkan_baris(b) for b in semua_baris) if c]
    urutan = _tebak_urutan_tanggal(cocok_awal)

    daftar_pesan = []
    for baris in semua_baris:
        cocok = _cocokkan_baris(baris)
        if not cocok:
            if daftar_pesan and baris.strip():
                daftar_pesan[-1].teks += "\n" + KARAKTER_ARAH.sub("", baris)
            continue
        sisa = cocok.group(8)
        if ": " not in sisa:
            continue
        pengirim, teks = sisa.split(": ", 1)
        try:
            waktu = _buat_waktu(cocok, urutan)
        except ValueError:
            continue
        daftar_pesan.append(Pesan(waktu=waktu, pengirim=pengirim.strip(), teks=teks, grup=grup))

    hasil = []
    for pesan in daftar_pesan:
        teks_kecil = pesan.teks.strip().lower()
        if teks_kecil in PENANDA_DIHAPUS:
            continue
        if any(penanda in teks_kecil for penanda in PENANDA_MEDIA):
            pesan.media = True
            for penanda in PENANDA_MEDIA:
                pesan.teks = re.sub(re.escape(penanda), "", pesan.teks, flags=re.IGNORECASE)
            pesan.teks = pesan.teks.strip()
        if not pesan.kosong:
            hasil.append(pesan)
    return hasil


def _teks_telegram(nilai):
    if isinstance(nilai, str):
        return nilai
    if isinstance(nilai, list):
        return "".join(bagian if isinstance(bagian, str) else bagian.get("text", "") for bagian in nilai)
    return ""


def baca_ekspor_telegram(isi):
    if isinstance(isi, bytes):
        isi = isi.decode("utf-8", errors="replace")
    data = json.loads(isi)
    grup = data.get("name", "Telegram")
    hasil = []
    for pesan in data.get("messages", []):
        if pesan.get("type") != "message":
            continue
        teks = _teks_telegram(pesan.get("text", ""))
        if not teks.strip():
            continue
        waktu = datetime.fromisoformat(pesan["date"])
        hasil.append(Pesan(waktu=waktu, pengirim=pesan.get("from") or "Tanpa nama", teks=teks, grup=grup))
    return hasil


def baca_teks_tempel(teks, waktu=None, grup="Tempelan", pengirim="Tanpa nama"):
    waktu = waktu or datetime.now()
    hasil = baca_ekspor_whatsapp(teks, grup)
    if hasil:
        return hasil
    potongan = [p.strip() for p in re.split(r"\n\s*\n", teks or "") if p.strip()]
    return [Pesan(waktu=waktu, pengirim=pengirim, teks=p, grup=grup) for p in potongan]


def baca_berkas(nama_berkas, isi):
    nama_kecil = nama_berkas.lower()
    if nama_kecil.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(isi)) as arsip:
            daftar_txt = [n for n in arsip.namelist() if n.lower().endswith(".txt")]
            if not daftar_txt:
                raise ValueError("Tidak ada file .txt di dalam zip.")
            utama = max(daftar_txt, key=lambda n: arsip.getinfo(n).file_size)
            grup = nama_grup_dari_berkas(nama_berkas if utama == "_chat.txt" else utama)
            return baca_ekspor_whatsapp(arsip.read(utama), grup)
    if nama_kecil.endswith(".json"):
        return baca_ekspor_telegram(isi)
    if nama_kecil.endswith(".txt"):
        return baca_ekspor_whatsapp(isi, nama_grup_dari_berkas(nama_berkas))
    raise ValueError("Format belum didukung. Pakai .txt atau .zip dari WhatsApp, atau result.json dari Telegram.")
