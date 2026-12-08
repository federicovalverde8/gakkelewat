import csv
from dataclasses import dataclass, field

from ..jalur import DATASET_PENIPUAN
from ..naive_bayes import NaiveBayes
from ..teks import bersihkan
from .pola import cocokkan_aturan, skor_gabungan
from .tautan import PemeriksaTautan

AMAN = "AMAN"
WASPADA = "WASPADA"
BAHAYA = "BAHAYA"

LABEL_TINGKAT = {
    AMAN: ("🟢", "Kemungkinan aman"),
    WASPADA: ("🟡", "Waspada, cek dulu"),
    BAHAYA: ("🔴", "Bahaya, kemungkinan besar penipuan"),
}

SARAN_UMUM = {
    BAHAYA: [
        "Jangan klik link, jangan unduh file, dan jangan transfer apa pun.",
        "Kalau sudah telanjur transfer atau memberi kode, segera telepon bank lalu lapor ke iasc.ojk.go.id "
        "atau Kontak OJK 157.",
    ],
    WASPADA: ["Pastikan langsung ke orangnya atau ke nomor resmi di situs resminya, bukan nomor dari pesan ini."],
    AMAN: ["Tidak ditemukan ciri penipuan yang kami kenal, tapi tetap jangan pernah berikan kode OTP ke siapa pun."],
}


def muat_dataset_penipuan(path=DATASET_PENIPUAN):
    with open(path, encoding="utf-8", newline="") as berkas:
        baris = list(csv.DictReader(berkas))
    return [b["teks"] for b in baris], [b["label"] for b in baris]


def latih_model_penipuan(daftar_teks=None, daftar_label=None):
    if daftar_teks is None:
        daftar_teks, daftar_label = muat_dataset_penipuan()
    return NaiveBayes().latih(daftar_teks, daftar_label)


@dataclass
class HasilCekPenipuan:
    skor: int
    tingkat: str
    modus: str
    alasan: list = field(default_factory=list)
    saran: list = field(default_factory=list)
    tautan: list = field(default_factory=list)
    skor_aturan: float = 0.0
    skor_tautan: float = 0.0
    peluang_ml: float = 0.0

    @property
    def emoji(self):
        return LABEL_TINGKAT[self.tingkat][0]

    @property
    def judul(self):
        return LABEL_TINGKAT[self.tingkat][1]

    def ke_teks(self):
        baris = [f"{self.emoji} {self.tingkat} ({self.skor}/100): {self.judul}"]
        if self.tingkat != AMAN:
            baris.append(f"Modus: {self.modus}")
        baris += ["", "Kenapa?"] + [f"• {a}" for a in self.alasan]
        baris += ["", "Saran:"] + [f"• {s}" for s in self.saran]
        return "\n".join(baris)


class DetektorPenipuan:
    BOBOT_BUKTI = 0.65
    BOBOT_ML = 0.35
    SKOR_MINIMUM_KRITIS = 0.75
    POTONGAN_LINK_RESMI = 0.1
    BATAS_WASPADA = 35
    BATAS_BAHAYA = 65

    def __init__(self, model=None, pemeriksa_tautan=None):
        self.model = model or latih_model_penipuan()
        self.pemeriksa_tautan = pemeriksa_tautan or PemeriksaTautan()

    def tentukan_tingkat(self, skor):
        if skor >= self.BATAS_BAHAYA:
            return BAHAYA
        if skor >= self.BATAS_WASPADA:
            return WASPADA
        return AMAN

    def periksa(self, teks):
        hasil_tautan = self.pemeriksa_tautan.periksa_teks(teks)
        tautan_kritis = any(t.kritis for t in hasil_tautan)
        skor_tautan = max((t.skor for t in hasil_tautan), default=0) / 100

        temuan = cocokkan_aturan(bersihkan(teks), tautan_kritis)
        skor_aturan = skor_gabungan([t.bobot for t in temuan])
        peluang_ml = self.model.prediksi_peluang(teks).get("penipuan", 0.0)

        skor_bukti = 1 - (1 - skor_aturan) * (1 - skor_tautan)
        nilai = self.BOBOT_BUKTI * skor_bukti + self.BOBOT_ML * peluang_ml
        if hasil_tautan and all(t.resmi and t.skor == 0 for t in hasil_tautan):
            nilai = max(nilai - self.POTONGAN_LINK_RESMI, 0)
        if tautan_kritis or any(t.aturan.kritis for t in temuan):
            nilai = max(nilai, self.SKOR_MINIMUM_KRITIS)
        skor = round(nilai * 100)
        tingkat = self.tentukan_tingkat(skor)

        return HasilCekPenipuan(
            skor=skor,
            tingkat=tingkat,
            modus=self._tentukan_modus(temuan, hasil_tautan, tingkat),
            alasan=self._susun_alasan(temuan, hasil_tautan, peluang_ml, tingkat, teks),
            saran=self._susun_saran(temuan, tingkat),
            tautan=hasil_tautan,
            skor_aturan=skor_aturan,
            skor_tautan=skor_tautan,
            peluang_ml=peluang_ml,
        )

    @staticmethod
    def _tentukan_modus(temuan, hasil_tautan, tingkat):
        if tingkat == AMAN:
            return "Tidak terdeteksi"
        utama = [t for t in temuan if t.aturan.kode != "KOMBINASI"]
        terburuk = max(hasil_tautan, key=lambda t: t.skor, default=None)
        if terburuk and terburuk.kritis and (not utama or terburuk.skor >= utama[0].bobot):
            return "Link palsu (phishing)"
        if utama:
            return utama[0].aturan.nama
        return "Gaya bahasa mirip pesan penipuan"

    def _susun_alasan(self, temuan, hasil_tautan, peluang_ml, tingkat, teks):
        if tingkat == AMAN and temuan:
            nama = ", ".join(t.aturan.nama.lower() for t in temuan)
            alasan = [f"Ada ciri kecil ({nama}) yang juga sering muncul di pesan biasa."]
        else:
            alasan = [t.aturan.penjelasan for t in temuan]
        for t in hasil_tautan:
            if t.skor >= 20:
                alasan.append(f"Link {t.url}: " + " ".join(t.alasan))
            elif t.resmi:
                alasan.append(f"Link {t.url} mengarah ke domain resmi {t.merek_resmi}.")
        if peluang_ml >= 0.6:
            kata = self.model.kata_berpengaruh(teks, "penipuan")
            teks_kata = f" (kata paling berpengaruh: {', '.join(kata)})" if kata else ""
            alasan.append(f"Model machine learning menilai gaya bahasanya {round(peluang_ml * 100)}% mirip pesan penipuan{teks_kata}.")
        return alasan or ["Tidak ditemukan ciri penipuan yang kami kenal."]

    @staticmethod
    def _susun_saran(temuan, tingkat):
        if tingkat == AMAN:
            return SARAN_UMUM[AMAN]
        saran = []
        for t in temuan:
            if t.aturan.saran not in saran:
                saran.append(t.aturan.saran)
        return saran + SARAN_UMUM[tingkat]
