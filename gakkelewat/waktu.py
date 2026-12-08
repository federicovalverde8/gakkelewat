import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

BULAN = {
    "jan": 1, "januari": 1, "feb": 2, "februari": 2, "pebruari": 2, "mar": 3, "maret": 3,
    "apr": 4, "april": 4, "mei": 5, "may": 5, "jun": 6, "juni": 6, "jul": 7, "juli": 7,
    "agu": 8, "agt": 8, "aug": 8, "agustus": 8, "sep": 9, "sept": 9, "september": 9,
    "okt": 10, "oct": 10, "oktober": 10, "nov": 11, "nop": 11, "november": 11,
    "des": 12, "dec": 12, "desember": 12,
}
HARI = {
    "senin": 0, "selasa": 1, "rabu": 2, "kamis": 3, "jumat": 4, "jum'at": 4, "jumaat": 4,
    "sabtu": 5, "minggu": 6, "ahad": 6,
}
RELATIF = {
    "hari ini": 0, "hr ini": 0, "today": 0, "malam ini": 0, "nanti malam": 0, "nanti malem": 0,
    "ntar malem": 0, "ntar malam": 0, "sore ini": 0, "siang ini": 0, "pagi ini": 0, "tonight": 0,
    "besok": 1, "bsk": 1, "besoknya": 1, "esok": 1, "tomorrow": 1, "lusa": 2,
    "kemarin": -1, "kemaren": -1, "kmrn": -1, "kemarin lusa": -2,
}
KATA_TENGGAT = re.compile(
    r"\b(?:deadline|dl|tenggat|batas(?:\s+(?:akhir|waktu))?|paling\s+lambat|palingg?\s+telat|maks(?:imal)?|max|"
    r"sebelum|sampai|hingga|dikumpul\w*|pengumpulan|ditutup|tutup|close[ds]?|terakhir|due)\b"
)

POLA_BULAN = "|".join(sorted(BULAN, key=len, reverse=True))
POLA_HARI = r"jum'?at|jumaat|senin|selasa|rabu|kamis|sabtu|minggu|ahad"

REGEX_TANGGAL_ANGKA = re.compile(r"(?<![\d.,/])(\d{1,2})[/\-](\d{1,2})(?:[/\-](\d{4}|\d{2}))?(?![\d/])")
REGEX_PECAHAN = re.compile(r"\s*(?:jam|porsi|bagian|lusin|kilo|kg|liter)\b")
REGEX_TANGGAL_TITIK = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{4})(?![\d.])")
REGEX_TANGGAL_NAMA = re.compile(rf"\b(\d{{1,2}})(?:\s*[-–]\s*\d{{1,2}})?\s+({POLA_BULAN})\b\.?(?:\s+(\d{{4}}))?")
REGEX_TANGGAL_SAJA = re.compile(rf"\b(?:tanggal|tgl\.?|tg\.?)\s*(\d{{1,2}})\b(?![/\-.]\d)(?!\s*(?:{POLA_BULAN})\b)")
REGEX_AKHIR_BULAN = re.compile(r"\bakhir\s+bulan(?:\s+ini)?\b")
REGEX_WAKTU_SHOLAT = re.compile(
    r"\b(?:ba'?da|bakda|habis|abis|setelah|sesudah)\s+(subuh|shubuh|dzuhur|zuhur|dhuhur|ashar|asar|maghrib|magrib|isya'?|isha)\b"
)
JAM_SHOLAT = {
    "subuh": time(5, 0), "shubuh": time(5, 0), "dzuhur": time(12, 30), "zuhur": time(12, 30), "dhuhur": time(12, 30),
    "ashar": time(15, 30), "asar": time(15, 30), "maghrib": time(18, 15), "magrib": time(18, 15),
    "isya": time(19, 30), "isya'": time(19, 30), "isha": time(19, 30),
}
REGEX_RELATIF = re.compile(r"\b(" + "|".join(sorted((re.escape(k) for k in RELATIF), key=len, reverse=True)) + r")\b")
ANGKA_KATA = {
    "satu": 1,
    "dua": 2,
    "tiga": 3,
    "empat": 4,
    "lima": 5,
    "enam": 6,
    "tujuh": 7,
    "delapan": 8,
    "sembilan": 9,
    "sepuluh": 10,
}

REGEX_HARI_LAGI = re.compile(
    r"\b(\d{1,2}|satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh)"
    r"\s+(hari|minggu|pekan|bulan)\s+lagi\b"
)
HARI_PER_SATUAN = {"hari": 1, "minggu": 7, "pekan": 7, "bulan": 30}
REGEX_MINGGU_DEPAN = re.compile(r"\b(?:minggu|pekan)\s+depan\b|\bnext\s+week\b")
REGEX_HARI = re.compile(rf"\b(hari\s+)?({POLA_HARI})\b(?:\s+(depan|ini))?")

REGEX_JAM_KATA = re.compile(
    r"\b(?:jam|pukul|pkl|pk)\.?\s*(\d{1,2})(?:[.:](\d{2}))?(?:\s*(?:wib|wita|wit))?(?:\s+(pagi|siang|sore|malam|malem|subuh))?\b"
)
REGEX_JAM_ZONA = re.compile(r"(?<![\d.])(\d{1,2})[.:](\d{2})\s*(?:wib|wita|wit)\b(?:\s+(pagi|siang|sore|malam|malem))?")
REGEX_JAM_TITIK_DUA = re.compile(r"(?<![\d.:])(\d{1,2}):(\d{2})(?![\d:])(?:\s+(pagi|siang|sore|malam|malem))?")
REGEX_JAM_TITIK = re.compile(r"(?<![\d.,])(\d{1,2})\.(00|15|30|45|59)(?![\d.,])(?:\s+(pagi|siang|sore|malam|malem))?")

REGEX_TAUTAN = re.compile(r"https?://\S+|www\.\S+")
REGEX_TELEPON = re.compile(r"(?:\+62|\b62|\b0)8[\d\s-]{8,14}\d")


@dataclass
class HasilWaktu:
    waktu: datetime
    ada_jam: bool
    potongan: str
    posisi: int


@dataclass
class _Tanggal:
    awal: int
    akhir: int
    nilai: date
    kuat: bool


@dataclass
class _Jam:
    awal: int
    akhir: int
    nilai: time


def siapkan_teks(teks):
    teks = unicodedata.normalize("NFKC", teks or "").lower()
    for regex in (REGEX_TAUTAN, REGEX_TELEPON):
        teks = regex.sub(lambda cocok: " " * len(cocok.group(0)), teks)
    return teks.replace("’", "'")


def _tahun_masuk_akal(bulan, hari, acuan):
    for tahun in (acuan.year, acuan.year + 1):
        try:
            kandidat = date(tahun, bulan, hari)
        except ValueError:
            return None
        if kandidat >= acuan - timedelta(days=60):
            return kandidat
    return None


def _buat_tanggal(hari, bulan, tahun, acuan):
    if not (1 <= bulan <= 12 and 1 <= hari <= 31):
        return None
    if tahun:
        tahun = int(tahun)
        tahun = tahun + 2000 if tahun < 100 else tahun
        try:
            return date(tahun, bulan, hari)
        except ValueError:
            return None
    return _tahun_masuk_akal(bulan, hari, acuan)


def _hari_berikutnya(acuan, indeks_hari, keterangan):
    if keterangan == "depan":
        senin_depan = acuan - timedelta(days=acuan.weekday()) + timedelta(days=7)
        return senin_depan + timedelta(days=indeks_hari)
    selisih = (indeks_hari - acuan.weekday()) % 7
    return acuan + timedelta(days=selisih)


def _pecahan(teks, cocok):
    pembilang, penyebut = int(cocok.group(1)), int(cocok.group(2))
    return (
        not cocok.group(3) and pembilang < penyebut <= 4
        and bool(REGEX_PECAHAN.match(teks, cocok.end()))
    )


def _cari_tanggal(teks, acuan):
    hasil = []

    for cocok in REGEX_TANGGAL_NAMA.finditer(teks):
        nilai = _buat_tanggal(
            int(cocok.group(1)),
            BULAN[cocok.group(2)],
            cocok.group(3),
            acuan
        )
        if nilai:
            hasil.append(_Tanggal(cocok.start(), cocok.end(), nilai, True))

    for regex in (REGEX_TANGGAL_ANGKA, REGEX_TANGGAL_TITIK):
        for cocok in regex.finditer(teks):
            if _pecahan(teks, cocok):
                continue

            nilai = _buat_tanggal(
                int(cocok.group(1)),
                int(cocok.group(2)),
                cocok.group(3),
                acuan
            )
            if nilai:
                hasil.append(_Tanggal(cocok.start(), cocok.end(), nilai, True))

    for cocok in REGEX_TANGGAL_SAJA.finditer(teks):
        hari = int(cocok.group(1))
        if not 1 <= hari <= 31:
            continue

        bulan, tahun = acuan.month, acuan.year

        try:
            nilai = date(tahun, bulan, hari)
        except ValueError:
            continue

        if nilai < acuan - timedelta(days=7):
            bulan, tahun = (1, tahun + 1) if bulan == 12 else (bulan + 1, tahun)
            try:
                nilai = date(tahun, bulan, hari)
            except ValueError:
                continue

        hasil.append(_Tanggal(cocok.start(), cocok.end(), nilai, True))

    for cocok in REGEX_RELATIF.finditer(teks):
        hasil.append(_Tanggal(
            cocok.start(),
            cocok.end(),
            acuan + timedelta(days=RELATIF[cocok.group(1)]),
            True
        ))

    for cocok in REGEX_HARI_LAGI.finditer(teks):
        jumlah = cocok.group(1)
        jumlah = int(jumlah) if jumlah.isdigit() else ANGKA_KATA[jumlah]
        selisih = jumlah * HARI_PER_SATUAN[cocok.group(2)]

        hasil.append(_Tanggal(
            cocok.start(),
            cocok.end(),
            acuan + timedelta(days=selisih),
            cocok.group(2) == "hari"
        ))
    
    for cocok in REGEX_HARI.finditer(teks):
        nama = cocok.group(2).replace("'", "")

        if nama == "minggu" and not _minggu_berarti_hari(teks, cocok):
            continue

        keterangan = cocok.group(3)

        if not keterangan and re.match(
            r"\s+minggu\s+depan\b", teks[cocok.end():]
        ):
            keterangan = "depan"

        nilai = _hari_berikutnya(acuan, HARI[nama], keterangan)
        hasil.append(_Tanggal(cocok.start(), cocok.end(), nilai, False))

    for cocok in REGEX_AKHIR_BULAN.finditer(teks):
        bulan_depan = date(
            acuan.year + (acuan.month == 12),
            acuan.month % 12 + 1,
            1
        )
        hasil.append(_Tanggal(
            cocok.start(),
            cocok.end(),
            bulan_depan - timedelta(days=1),
            True
        ))

    for cocok in REGEX_MINGGU_DEPAN.finditer(teks):
        sebelum = teks[:cocok.start()]

        if re.search(rf"\b(?:{POLA_HARI})\s+$", sebelum):
            continue

        if not any(t.awal <= cocok.start() < t.akhir for t in hasil):
            hasil.append(_Tanggal(
                cocok.start(),
                cocok.end(),
                acuan + timedelta(days=7),
                False
            ))

    return _buang_tumpang_tindih(hasil)



def _minggu_berarti_hari(teks, cocok):
    if cocok.group(1):
        return True
    if cocok.group(3):
        return False
    setelah = teks[cocok.end():cocok.end() + 15]
    if re.match(r"\s*(?:lalu|kemarin|kemaren|ke-?\d|pertama|kedua|terakhir|ini|depan)", setelah):
        return False
    return bool(re.match(r"\s*(?:[,(]\s*)?(?:\d|pagi|siang|sore|malam|malem|jam|pukul)", setelah))


def _buang_tumpang_tindih(daftar):
    daftar.sort(key=lambda t: (t.awal, -(t.akhir - t.awal)))
    hasil = []
    for item in daftar:
        if hasil and item.awal < hasil[-1].akhir:
            continue
        hasil.append(item)
    kuat = [t for t in hasil if t.kuat]
    lemah_dekat_kuat = {
        id(t) for t in hasil if not t.kuat
        and any(abs(t.awal - k.akhir) <= 15 or abs(k.awal - t.akhir) <= 15 for k in kuat)
    }
    return [t for t in hasil if id(t) not in lemah_dekat_kuat]


def _sesuaikan_jam(jam, menit, keterangan, pakai_kata_jam, teks_penuh):
    if jam == 24:
        return time(23, 59)
    if not 0 <= jam <= 23 or not 0 <= menit <= 59:
        return None
    if keterangan in ("malam", "malem"):
        if jam == 12:
            return time(23, 59)
        if 5 <= jam < 12:
            jam += 12
    elif keterangan == "sore" and jam < 12:
        jam += 12
    elif keterangan == "siang" and jam < 5:
        jam += 12
    elif not keterangan and pakai_kata_jam and jam < 12:
        if re.search(r"\b(?:malam|malem|nanti malam)\b", teks_penuh) and jam >= 5:
            jam += 12
        elif 1 <= jam <= 5:
            jam += 12
    return time(jam, menit)


def _cari_jam(teks):
    hasil = []
    sumber = [
        (REGEX_JAM_KATA, True),
        (REGEX_JAM_ZONA, False),
        (REGEX_JAM_TITIK_DUA, False),
        (REGEX_JAM_TITIK, False),
    ]
    for regex, pakai_kata_jam in sumber:
        for cocok in regex.finditer(teks):
            if any(j.awal <= cocok.start() < j.akhir for j in hasil):
                continue
            nilai = _sesuaikan_jam(int(cocok.group(1)), int(cocok.group(2) or 0), cocok.group(3), pakai_kata_jam, teks)
            if nilai:
                hasil.append(_Jam(cocok.start(), cocok.end(), nilai))
    for cocok in REGEX_WAKTU_SHOLAT.finditer(teks):
        if not any(j.awal <= cocok.start() < j.akhir for j in hasil):
            hasil.append(_Jam(cocok.start(), cocok.end(), JAM_SHOLAT[cocok.group(1)]))
    return sorted(hasil, key=lambda j: j.awal)


def _jarak(a, b):
    if a.akhir <= b.awal:
        return b.awal - a.akhir
    if b.akhir <= a.awal:
        return a.awal - b.akhir
    return 0


def cari_semua_waktu(teks, acuan):
    teks_siap = siapkan_teks(teks)
    tanggal_acuan = acuan.date()
    daftar_tanggal = _cari_tanggal(teks_siap, tanggal_acuan)
    daftar_jam = _cari_jam(teks_siap)

    hasil = []
    tanggal_terpakai = set()
    for jam in daftar_jam:
        terdekat = min(daftar_tanggal, key=lambda t: _jarak(t, jam), default=None)
        if terdekat and _jarak(terdekat, jam) <= 60:
            tanggal_terpakai.add(id(terdekat))
            awal, akhir = min(terdekat.awal, jam.awal), max(terdekat.akhir, jam.akhir)
            hasil.append(HasilWaktu(datetime.combine(terdekat.nilai, jam.nilai), True, teks_siap[awal:akhir].strip(), awal))
        elif not daftar_tanggal:
            hari = tanggal_acuan if jam.nilai >= acuan.time() else tanggal_acuan + timedelta(days=1)
            hasil.append(HasilWaktu(datetime.combine(hari, jam.nilai), True, teks_siap[jam.awal:jam.akhir].strip(), jam.awal))
    for tanggal in daftar_tanggal:
        if id(tanggal) not in tanggal_terpakai:
            hasil.append(HasilWaktu(datetime.combine(tanggal.nilai, time(0, 0)), False,
                                    teks_siap[tanggal.awal:tanggal.akhir].strip(), tanggal.awal))
    return sorted(hasil, key=lambda h: h.posisi)


def waktu_utama(teks, acuan, utamakan_tenggat=False):
    semua = cari_semua_waktu(teks, acuan)
    if not semua:
        return None
    if utamakan_tenggat:
        teks_siap = siapkan_teks(teks)
        posisi_tenggat = [c.end() for c in KATA_TENGGAT.finditer(teks_siap)]
        if posisi_tenggat:
            def jarak_ke_tenggat(h):
                jarak = [h.posisi - p for p in posisi_tenggat if 0 <= h.posisi - p <= 80]
                return min(jarak) if jarak else 10_000
            terbaik = min(semua, key=jarak_ke_tenggat)
            if jarak_ke_tenggat(terbaik) < 10_000:
                return terbaik
    batas = acuan - timedelta(hours=1)
    akan_datang = [h for h in semua if (h.waktu if h.ada_jam else h.waktu + timedelta(days=1)) >= batas]
    lengkap = [h for h in akan_datang if h.ada_jam]
    if lengkap:
        return lengkap[0]
    return akan_datang[0] if akan_datang else semua[0]
