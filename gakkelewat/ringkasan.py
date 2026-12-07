from collections import Counter
from dataclasses import dataclass, field

from .agenda import kelompokkan
from .klasifikasi import KATEGORI


@dataclass
class Ringkasan:
    total_pesan: int = 0
    total_penting: int = 0
    total_agenda: int = 0
    total_spam: int = 0
    per_kategori: Counter = field(default_factory=Counter)
    per_jam: Counter = field(default_factory=Counter)
    per_tanggal: Counter = field(default_factory=Counter)
    per_grup: Counter = field(default_factory=Counter)
    pengirim_teraktif: list = field(default_factory=list)
    awal: object = None
    akhir: object = None

    @property
    def persen_penting(self):
        return 100 * self.total_penting / self.total_pesan if self.total_pesan else 0.0

    @property
    def jam_tersibuk(self):
        return self.per_jam.most_common(1)[0][0] if self.per_jam else None


def buat_ringkasan(daftar_hasil, agenda=()):
    ringkasan = Ringkasan()
    pengirim = Counter()
    for hasil in daftar_hasil:
        pesan = hasil.pesan
        ringkasan.total_pesan += 1
        ringkasan.per_kategori[hasil.kategori] += 1
        ringkasan.per_jam[pesan.waktu.hour] += 1
        ringkasan.per_tanggal[pesan.waktu.date()] += 1
        ringkasan.per_grup[pesan.grup or "Tanpa nama"] += 1
        pengirim[pesan.pengirim] += 1
        if hasil.penting:
            ringkasan.total_penting += 1
        if hasil.kategori == "SPAM":
            ringkasan.total_spam += 1
        if ringkasan.awal is None or pesan.waktu < ringkasan.awal:
            ringkasan.awal = pesan.waktu
        if ringkasan.akhir is None or pesan.waktu > ringkasan.akhir:
            ringkasan.akhir = pesan.waktu
    ringkasan.pengirim_teraktif = pengirim.most_common(5)
    ringkasan.total_agenda = len(agenda)
    return ringkasan


def teks_ringkasan(ringkasan, agenda, acuan, maksimal_per_kelompok=5):
    baris = [
        "📌 Ringkasan GakKelewat",
        f"Dari {ringkasan.total_pesan} pesan, hanya {ringkasan.total_penting} yang penting "
        f"({ringkasan.persen_penting:.1f}%), jadi {ringkasan.total_agenda} agenda.",
    ]
    if ringkasan.total_spam:
        baris.append(f"⚠️ {ringkasan.total_spam} pesan spam atau penipuan sudah disaring.")
    kelompok = kelompokkan(agenda, acuan)
    if not kelompok:
        baris.append("\nTidak ada agenda ke depan. Aman 🎉")
    for nama, isi in kelompok.items():
        baris.append(f"\n{nama.upper()}")
        for item in isi[:maksimal_per_kelompok]:
            baris.append(item.ke_teks(acuan))
        if len(isi) > maksimal_per_kelompok:
            baris.append(f"   …dan {len(isi) - maksimal_per_kelompok} lainnya")
    return "\n".join(baris)


def tabel_kategori(ringkasan):
    return [
        {"Kategori": f"{KATEGORI[k][0]} {KATEGORI[k][1]}", "Jumlah": n}
        for k, n in sorted(ringkasan.per_kategori.items(), key=lambda x: -x[1])
    ]


def peta_anonim(daftar_pesan):
    peta = {}
    for pesan in daftar_pesan:
        if pesan.pengirim not in peta:
            peta[pesan.pengirim] = f"Anggota {len(peta) + 1}"
    return peta
