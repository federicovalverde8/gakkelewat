import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .klasifikasi import KATEGORI
from .penipuan.tautan import ekstrak_tautan
from .teks import tokenisasi

NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
SAPAAN = re.compile(
    r"^(?:(?:halo|hai|hi|hello|selamat\s+(?:pagi|siang|sore|malam)|assalamu'?alaikum(?:\s+\w+){0,3}|dear\s+all|guys|gaes|"
    r"teman-teman|temen-temen|rekan-rekan|permisi|maaf\s+mengganggu|info|pengumuman|reminder|\[\w+(?:\s\w+)*\])[\s,!.:-]*)+",
    re.IGNORECASE,
)
KATA_RELATIF = re.compile(
    r"\b(?:hari\s+ini|besok|bsk|lusa|nanti\s+malam|nanti\s+malem|malam\s+ini|nanti|minggu\s+depan|pekan\s+depan)\b",
    re.IGNORECASE,
)
URUTAN_KELOMPOK = ["Terlewat", "Hari ini", "Besok", "7 hari ke depan", "Nanti", "Tanpa tanggal"]
BATAS_MIRIP = 0.5
BATAS_MIRIP_JAM_SAMA = 0.3


def bersihkan_hiasan(teks):
    hasil = []
    for ch in teks:
        kategori = unicodedata.category(ch)
        if kategori in ("So", "Sk", "Cf") or ch in "️*_~`|•▪►":
            hasil.append(" ")
        else:
            hasil.append(ch)
    return re.sub(r"\s+", " ", "".join(hasil)).strip()


def buat_judul(teks, panjang_maks=70):
    kandidat = ""
    for baris in teks.splitlines():
        bersih = SAPAAN.sub("", bersihkan_hiasan(baris)).strip(" -:,.")
        if len(bersih) >= 8:
            kandidat = bersih
            break
    if not kandidat:
        kandidat = bersihkan_hiasan(teks)
    kandidat = re.sub(r"\s{2,}", " ", KATA_RELATIF.sub("", kandidat)).strip(" ,.-")
    titik = re.search(r"[.!?](?:\s|$)", kandidat)
    if titik and titik.start() >= 15:
        kandidat = kandidat[:titik.start()]
    if len(kandidat) > panjang_maks:
        kandidat = kandidat[:panjang_maks].rsplit(" ", 1)[0] + "…"
    return kandidat[:1].upper() + kandidat[1:]


def format_tanggal(waktu, ada_jam=True, acuan=None):
    if waktu is None:
        return "Tanpa tanggal"
    jam = f" {waktu:%H.%M}" if ada_jam else ""
    if acuan:
        selisih = (waktu.date() - acuan.date()).days
        if selisih == 0:
            return f"Hari ini{jam}"
        if selisih == 1:
            return f"Besok{jam}"
        if selisih == -1:
            return f"Kemarin{jam}"
    return f"{NAMA_HARI[waktu.weekday()]}, {waktu.day} {NAMA_BULAN[waktu.month - 1]}{jam}"


@dataclass
class ItemAgenda:
    jenis: str
    judul: str
    waktu: datetime
    ada_jam: bool
    grup: str
    pengirim: str
    waktu_pesan: datetime
    cuplikan: str
    tautan: list = field(default_factory=list)
    skor_penting: int = 0
    sidik: str = ""
    jumlah_sumber: int = 1
    peringatan: str = ""
    id: int = None
    selesai: bool = False

    @property
    def emoji(self):
        return KATEGORI[self.jenis][0]

    @property
    def nama_jenis(self):
        return KATEGORI[self.jenis][1]

    @property
    def batas(self):
        if self.waktu is None:
            return None
        return self.waktu if self.ada_jam else self.waktu.replace(hour=23, minute=59)

    def label_waktu(self, acuan=None):
        return format_tanggal(self.waktu, self.ada_jam, acuan)

    def kelompok(self, acuan):
        if self.batas is None:
            return "Tanpa tanggal"
        if self.batas < acuan:
            return "Terlewat"
        selisih = (self.waktu.date() - acuan.date()).days
        if selisih <= 0:
            return "Hari ini"
        if selisih == 1:
            return "Besok"
        if selisih <= 7:
            return "7 hari ke depan"
        return "Nanti"

    def ke_teks(self, acuan=None):
        sumber = f" · {self.jumlah_sumber}x diingatkan" if self.jumlah_sumber > 1 else ""
        return f"{self.emoji} {self.judul}\n   🕒 {self.label_waktu(acuan)} · {self.grup}{sumber}"


def _token_set(teks):
    return {t for t in tokenisasi(teks) if not t.startswith("tkn")}


def kemiripan(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def mirip_agenda(a, b, token_a, token_b):
    if a.jenis != b.jenis:
        return False
    if (a.waktu.date() if a.waktu else None) != (b.waktu.date() if b.waktu else None):
        return False
    jam_persis = a.ada_jam and b.ada_jam and a.waktu == b.waktu
    batas = BATAS_MIRIP_JAM_SAMA if jam_persis else BATAS_MIRIP
    return kemiripan(token_a, token_b) >= batas


def buat_sidik(jenis, waktu, teks):
    token = sorted(_token_set(teks))[:12]
    kunci = f"{jenis}|{waktu.date() if waktu else '-'}|{' '.join(token)}"
    return hashlib.sha1(kunci.encode("utf-8")).hexdigest()[:16]


def item_dari_pesan(hasil):
    pesan = hasil.pesan
    waktu = hasil.waktu.waktu if hasil.waktu else None
    ada_jam = hasil.waktu.ada_jam if hasil.waktu else False
    peringatan = ""
    if hasil.cek_penipuan and hasil.cek_penipuan.tingkat != "AMAN":
        peringatan = f"{hasil.cek_penipuan.emoji} Ada ciri penipuan ({hasil.cek_penipuan.modus}). Cek dulu sebelum klik atau transfer."
    return ItemAgenda(
        jenis=hasil.kategori,
        judul=buat_judul(pesan.teks),
        waktu=waktu,
        ada_jam=ada_jam,
        grup=pesan.grup,
        pengirim=pesan.pengirim,
        waktu_pesan=pesan.waktu,
        cuplikan=pesan.teks.strip()[:280],
        tautan=ekstrak_tautan(pesan.teks),
        skor_penting=hasil.skor_penting,
        sidik=buat_sidik(hasil.kategori, waktu, pesan.teks),
        peringatan=peringatan,
    )


def gabungkan_duplikat(daftar_item):
    hasil = []
    token_hasil = []
    for item in sorted(daftar_item, key=lambda i: i.waktu_pesan):
        token = _token_set(item.cuplikan)
        kembar = None
        for indeks, lama in enumerate(hasil):
            if mirip_agenda(lama, item, token_hasil[indeks], token):
                kembar = indeks
                break
        if kembar is None:
            hasil.append(item)
            token_hasil.append(token)
            continue
        lama = hasil[kembar]
        token_hasil[kembar] |= token
        lama.jumlah_sumber += 1
        if item.grup and item.grup not in lama.grup.split(", "):
            lama.grup = f"{lama.grup}, {item.grup}"
        if item.ada_jam and not lama.ada_jam:
            lama.waktu, lama.ada_jam = item.waktu, True
        lama.skor_penting = max(lama.skor_penting, item.skor_penting)
        lama.tautan = list(dict.fromkeys(lama.tautan + item.tautan))
    return hasil


def susun_agenda(daftar_hasil):
    item = [item_dari_pesan(h) for h in daftar_hasil if h.penting]
    agenda = gabungkan_duplikat(item)
    return sorted(agenda, key=lambda i: (i.batas is None, i.batas or datetime.max, -i.skor_penting))


def kelompokkan(agenda, acuan, sertakan_terlewat=True):
    kelompok = {nama: [] for nama in URUTAN_KELOMPOK}
    for item in agenda:
        if item.selesai:
            continue
        nama = item.kelompok(acuan)
        if nama == "Terlewat" and (not sertakan_terlewat or item.batas < acuan - timedelta(days=2)):
            continue
        kelompok[nama].append(item)
    return {nama: isi for nama, isi in kelompok.items() if isi}
