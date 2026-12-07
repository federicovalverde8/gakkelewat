from dataclasses import dataclass
from datetime import datetime

from .agenda import susun_agenda
from .klasifikasi import KlasifikasiPesan, latih_model_grup
from .pembaca_chat import baca_berkas, baca_teks_tempel
from .penipuan.detektor import DetektorPenipuan
from .ringkasan import buat_ringkasan


@dataclass
class HasilProses:
    terklasifikasi: list
    agenda: list
    ringkasan: object
    acuan: datetime

    @property
    def penting(self):
        return [h for h in self.terklasifikasi if h.penting]


class GakKelewat:
    def __init__(self, model=None, detektor=None):
        self.model = model or latih_model_grup()
        self.detektor = detektor or DetektorPenipuan()

    def klasifikator(self, kata_kunci=None, kategori_dibisukan=None):
        return KlasifikasiPesan(self.model, self.detektor, kata_kunci, kategori_dibisukan)

    def proses(self, daftar_pesan, acuan=None, kata_kunci=None, kategori_dibisukan=None):
        acuan = acuan or datetime.now()
        klasifikator = self.klasifikator(kata_kunci, kategori_dibisukan)
        hasil = [klasifikator.klasifikasi(pesan, acuan) for pesan in daftar_pesan]
        agenda = susun_agenda(hasil)
        return HasilProses(hasil, agenda, buat_ringkasan(hasil, agenda), acuan)

    def proses_berkas(self, nama_berkas, isi, acuan=None, **pengaturan):
        return self.proses(baca_berkas(nama_berkas, isi), acuan, **pengaturan)

    def proses_teks(self, teks, acuan=None, grup="Tempelan", **pengaturan):
        acuan = acuan or datetime.now()
        return self.proses(baca_teks_tempel(teks, acuan, grup), acuan, **pengaturan)
