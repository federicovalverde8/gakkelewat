from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

JENDELA_TIMBUN = timedelta(hours=24)
BATAS_LAYAR = 20


def _angka(nilai, desimal=0):
    teks = f"{nilai:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


@dataclass
class DataValidasi:
    total_pesan: int = 0
    jumlah_hari: int = 0
    total_penting: int = 0
    total_spam: int = 0
    tertimbun: list = field(default_factory=list)
    total_agenda: int = 0
    agenda_diulang: int = 0
    jam_tersibuk: int = None
    batas_layar: int = BATAS_LAYAR

    @property
    def pesan_per_hari(self):
        return self.total_pesan / self.jumlah_hari if self.jumlah_hari else 0.0

    @property
    def persen_penting(self):
        return 100 * self.total_penting / self.total_pesan if self.total_pesan else 0.0

    @property
    def rata_tertimbun(self):
        return sum(self.tertimbun) / len(self.tertimbun) if self.tertimbun else 0.0

    @property
    def persen_tertimbun(self):
        if not self.tertimbun:
            return 0.0
        return 100 * sum(1 for n in self.tertimbun if n > self.batas_layar) / len(self.tertimbun)

    @property
    def persen_diulang(self):
        return 100 * self.agenda_diulang / self.total_agenda if self.total_agenda else 0.0

    def ke_markdown(self):
        jumlah = _angka(self.total_pesan)
        if self.total_pesan:
            jumlah += f" dalam {self.jumlah_hari} hari ({_angka(self.pesan_per_hari, 1)} per hari)"
        jam = f"{self.jam_tersibuk:02d}.00 sampai {(self.jam_tersibuk + 1) % 24:02d}.00" if self.jam_tersibuk is not None else "-"
        baris = [
            "| Ukuran | Hasil |",
            "|---|---|",
            f"| Jumlah pesan | {jumlah} |",
            f"| Pesan penting | {_angka(self.total_penting)} ({_angka(self.persen_penting, 1)}%) |",
            f"| Pesan spam atau penipuan | {_angka(self.total_spam)} |",
            f"| Rata-rata pesan lain yang masuk 24 jam setelah pesan penting | {_angka(self.rata_tertimbun, 1)} |",
            f"| Pesan penting yang tertimbun lebih dari {self.batas_layar} pesan dalam 24 jam | {_angka(self.persen_tertimbun, 1)}% |",
            f"| Agenda yang diingatkan lebih dari sekali | {_angka(self.agenda_diulang)} dari {_angka(self.total_agenda)} ({_angka(self.persen_diulang, 1)}%) |",
            f"| Jam paling ramai | {jam} |",
        ]
        return "\n".join(baris)


def _hitung_tertimbun(daftar_hasil, jendela):
    per_grup = defaultdict(list)
    for hasil in daftar_hasil:
        per_grup[hasil.pesan.grup].append(hasil)
    tertimbun = []
    for isi in per_grup.values():
        isi.sort(key=lambda h: h.pesan.waktu)
        waktu = [h.pesan.waktu for h in isi]
        for posisi, hasil in enumerate(isi):
            if hasil.penting:
                tertimbun.append(bisect_right(waktu, hasil.pesan.waktu + jendela) - posisi - 1)
    return tertimbun


def hitung_validasi(daftar_hasil, agenda, jendela=JENDELA_TIMBUN, batas_layar=BATAS_LAYAR):
    data = DataValidasi(batas_layar=batas_layar)
    if not daftar_hasil:
        return data
    urut = sorted(daftar_hasil, key=lambda h: h.pesan.waktu)
    data.total_pesan = len(urut)
    data.jumlah_hari = (urut[-1].pesan.waktu.date() - urut[0].pesan.waktu.date()).days + 1
    data.total_penting = sum(1 for h in urut if h.penting)
    data.total_spam = sum(1 for h in urut if h.kategori == "SPAM")
    data.tertimbun = _hitung_tertimbun(urut, jendela)
    data.total_agenda = len(agenda)
    data.agenda_diulang = sum(1 for item in agenda if item.jumlah_sumber > 1)
    data.jam_tersibuk = Counter(h.pesan.waktu.hour for h in urut).most_common(1)[0][0]
    return data


def validasi_pesan(mesin, daftar_pesan, kata_kunci=None):
    from .agenda import susun_agenda

    klasifikator = mesin.klasifikator(kata_kunci)
    hasil = [klasifikator.klasifikasi(pesan, pesan.waktu) for pesan in daftar_pesan]
    return hitung_validasi(hasil, susun_agenda(hasil))
