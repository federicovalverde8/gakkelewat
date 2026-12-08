import csv
import math
import re
from dataclasses import dataclass, field
from datetime import timedelta

from .jalur import DATASET_PESAN_GRUP
from .naive_bayes import NaiveBayes
from .penipuan.detektor import BAHAYA, WASPADA, DetektorPenipuan
from .teks import bersihkan
from .waktu import waktu_utama

KATEGORI = {
    "TUGAS": ("📝", "Tugas, Kuis & Ujian", 70),
    "JADWAL": ("🏫", "Perubahan Jadwal Kuliah", 70),
    "RAPAT": ("👥", "Rapat & Kumpul", 60),
    "BAYAR": ("💸", "Pembayaran & Iuran", 60),
    "PELUANG": ("🚀", "Oprec, Lomba & Peluang", 55),
    "INFO": ("📢", "Pengumuman Lain", 40),
    "OBROLAN": ("💬", "Obrolan", 0),
    "SPAM": ("⚠️", "Spam & Penipuan", 0),
}

SINYAL = {
    "TUGAS": r"\b(?:tugas|tk\s?\d*|pr|kuis|quiz|uts|uas|ujian|lab\s?\d+|pcq\s?\d*|ltm\s?\d*|deadline|dikumpul\w*|pengumpulan|submit|"
             r"laporan\s+praktikum|esai|makalah|final\s+project|proyek\s+akhir|presentasi\s+kelompok)\b",
    "JADWAL": r"\b(?:kuliah\s+pengganti|kelas\s+pengganti|ditiadakan|dibatalkan|kelas\s+kosong|dipindah|pindah\s+(?:ke\s+)?ruang|"
              r"diundur|dimajukan|asistensi|responsi|libur|jadwal\s+(?:kuliah|uas|uts)|kelas\s+\w+\s+(?:online|hybrid))\b",
    "RAPAT": r"\b(?:rapat|kumpul|meeting|briefing|gladi|pleno|koordinasi|technical\s+meeting|merapat|weekly)\b",
    "PELUANG": r"\b(?:oprec|open\s+recruitment|lomba|kompetisi|hackathon|beasiswa|magang|internship|webinar|seminar|workshop|"
               r"bootcamp|volunteer|exchange|mentoring|lowongan|kelas\s+gratis)\b",
    "BAYAR": r"\b(?:iuran|kas|bayar|pembayaran|lunas|pelunasan|dp|patungan|bendahara|rekening|qris|ukt|refund)\b",
    "INFO": r"\b(?:info|pengumuman|ralat|perhatian|diumumkan|mohon\s+perhatian)\b",
    "OBROLAN": r"^(?:w+k+[wk]*|h+a+h+a+[ha]*|lol|anjir|anjay|otw|siap|oke|ok|sip|noted|mantap|aamiin|makasih|thanks)\b",
}
REGEX_SINYAL = {kategori: re.compile(pola) for kategori, pola in SINYAL.items()}
REGEX_PENGUMUMAN = re.compile(
    r"^\s*(?:\[|\*|📢|📣|‼|❗|⚠)|\b(?:pengumuman|info\s+penting|reminder|halo\s+(?:semua|teman|kelas)|teman-teman|dear\s+all|"
    r"@semua|@all|@everyone|wajib|jangan\s+lupa)\b"
)
REGEX_FORMULIR = re.compile(r"forms\.gle|docs\.google\.com/forms|bit\.ly|s\.id/|linktr\.ee|form\b")
BONUS_SINYAL = math.log(4)


@dataclass
class PesanTerklasifikasi:
    pesan: object
    kategori: str
    peluang: dict
    skor_penting: int
    penting: bool
    waktu: object = None
    cek_penipuan: object = None
    alasan: list = field(default_factory=list)

    @property
    def emoji(self):
        return KATEGORI[self.kategori][0]

    @property
    def nama_kategori(self):
        return KATEGORI[self.kategori][1]


def muat_dataset_grup(path=DATASET_PESAN_GRUP):
    with open(path, encoding="utf-8", newline="") as berkas:
        baris = list(csv.DictReader(berkas))
    return [b["teks"] for b in baris], [b["kategori"] for b in baris]


def latih_model_grup(daftar_teks=None, daftar_label=None):
    if daftar_teks is None:
        daftar_teks, daftar_label = muat_dataset_grup()
    return NaiveBayes().latih(daftar_teks, daftar_label)


class KlasifikasiPesan:
    BATAS_PENTING = 50
    BATAS_PERINGATAN_PENIPUAN = 50
    PANJANG_MINIMUM_TANPA_WAKTU = 60

    def __init__(self, model=None, detektor=None, kata_kunci=None, kategori_dibisukan=None):
        self.model = model or latih_model_grup()
        self.detektor = detektor or DetektorPenipuan()
        self.kata_kunci = [k.strip().lower() for k in (kata_kunci or []) if k.strip()]
        self.kategori_dibisukan = set(kategori_dibisukan or [])

    def peluang_kategori(self, teks):
        teks_bersih = bersihkan(teks)
        skor = self.model.log_skor(teks)
        for kategori, regex in REGEX_SINYAL.items():
            if kategori in skor:
                jumlah = len(regex.findall(teks_bersih))
                skor[kategori] += BONUS_SINYAL * min(jumlah, 2)
        if len(teks_bersih) < 25 and "OBROLAN" in skor:
            skor["OBROLAN"] += BONUS_SINYAL
        return NaiveBayes.softmax(skor)

    def klasifikasi(self, pesan, acuan=None):
        acuan = acuan or pesan.waktu
        teks = pesan.teks
        teks_bersih = bersihkan(teks)
        peluang = self.peluang_kategori(teks)
        kategori = max(peluang, key=peluang.get)

        cek = self.detektor.periksa(teks) if len(teks_bersih) >= 20 else None
        if cek and cek.tingkat == BAHAYA:
            kategori = "SPAM"

        utamakan_tenggat = kategori in ("TUGAS", "BAYAR", "PELUANG")
        waktu = waktu_utama(teks, pesan.waktu, utamakan_tenggat) if kategori not in ("OBROLAN", "SPAM") else None

        skor, alasan = self._hitung_skor_penting(kategori, teks, teks_bersih, waktu, acuan)
        if cek and cek.tingkat == WASPADA and cek.skor >= self.BATAS_PERINGATAN_PENIPUAN:
            alasan.append("Ada ciri penipuan, cek dulu sebelum klik atau transfer")
        penting = skor >= self.BATAS_PENTING and kategori not in self.kategori_dibisukan
        return PesanTerklasifikasi(pesan, kategori, peluang, skor, penting, waktu, cek, alasan)

    def _hitung_skor_penting(self, kategori, teks, teks_bersih, waktu, acuan):
        skor = KATEGORI[kategori][2]
        alasan = []
        if skor == 0:
            return 0, alasan
        if waktu:
            batas = waktu.waktu if waktu.ada_jam else waktu.waktu + timedelta(days=1)
            if batas >= acuan - timedelta(hours=1):
                skor += 15
                alasan.append(f"Menyebut waktu: {waktu.potongan}")
            else:
                skor -= 30
                alasan.append("Waktunya sudah lewat")
        gaya_pengumuman = bool(REGEX_PENGUMUMAN.search(teks_bersih) or len(teks) >= 120 or teks.count("\n") >= 2)
        if gaya_pengumuman:
            skor += 10
            alasan.append("Bergaya pengumuman")
        cocok_kunci = [k for k in self.kata_kunci if k in teks_bersih]
        if cocok_kunci:
            skor += 15
            alasan.append(f"Cocok dengan kata kuncimu: {', '.join(cocok_kunci)}")
        if REGEX_FORMULIR.search(teks_bersih):
            skor += 5
            alasan.append("Ada link formulir atau pendaftaran")
        if len(teks_bersih) < 25:
            skor -= 25
        if not waktu and not gaya_pengumuman and len(teks_bersih) < self.PANJANG_MINIMUM_TANPA_WAKTU:
            skor = min(skor, self.BATAS_PENTING - 10)
        return max(0, min(skor, 100)), alasan
