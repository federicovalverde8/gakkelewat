from datetime import datetime, timedelta

from .agenda import format_tanggal, item_dari_pesan, kelompokkan
from .database import Database
from .klasifikasi import KATEGORI
from .pembaca_chat import Pesan
from .proses import GakKelewat

KODE_KATEGORI = {nama.lower(): kode for kode, (_, nama, _) in KATEGORI.items()}
KODE_KATEGORI.update({kode.lower(): kode for kode in KATEGORI})
KODE_KATEGORI.update({
    "tugas": "TUGAS", "kuis": "TUGAS", "ujian": "TUGAS", "jadwal": "JADWAL", "kuliah": "JADWAL", "rapat": "RAPAT",
    "kumpul": "RAPAT", "bayar": "BAYAR", "pembayaran": "BAYAR", "iuran": "BAYAR", "peluang": "PELUANG", "oprec": "PELUANG",
    "lomba": "PELUANG", "info": "INFO", "pengumuman": "INFO",
})


class LayananBot:
    def __init__(self, db=None, mesin=None):
        self.db = db or Database()
        self.mesin = mesin or GakKelewat()

    def _klasifikator(self, chat_id):
        atur = self.db.pengaturan(chat_id)
        return self.mesin.klasifikator(atur["kata_kunci"], atur["dibisukan"])

    def terima_pesan_grup(self, chat_id, nama_grup, pengirim, teks, waktu):
        self.db.daftarkan_obrolan(chat_id, "grup", nama_grup)
        hasil = self._klasifikator(chat_id).klasifikasi(Pesan(waktu, pengirim, teks, nama_grup), waktu)
        self.db.catat_statistik(chat_id, waktu.date(), 1, int(hasil.penting))
        baru = self.db.simpan_agenda(chat_id, [item_dari_pesan(hasil)]) if hasil.penting else []
        return hasil, baru

    def _simpan_hasil(self, chat_id, hasil):
        baru = self.db.simpan_agenda(chat_id, hasil.agenda)
        for tanggal, jumlah in hasil.ringkasan.per_tanggal.items():
            penting = sum(1 for h in hasil.terklasifikasi if h.penting and h.pesan.waktu.date() == tanggal)
            self.db.catat_statistik(chat_id, tanggal, jumlah, penting)
        return baru

    def terima_tempelan(self, chat_id, teks, waktu, nama=""):
        self.db.daftarkan_obrolan(chat_id, "pribadi", nama)
        atur = self.db.pengaturan(chat_id)
        hasil = self.mesin.proses_teks(teks, waktu, kata_kunci=atur["kata_kunci"], kategori_dibisukan=atur["dibisukan"])
        return hasil, self._simpan_hasil(chat_id, hasil)

    def terima_berkas(self, chat_id, nama_berkas, isi, acuan, nama=""):
        self.db.daftarkan_obrolan(chat_id, "pribadi", nama)
        atur = self.db.pengaturan(chat_id)
        hasil = self.mesin.proses_berkas(nama_berkas, isi, acuan, kata_kunci=atur["kata_kunci"], kategori_dibisukan=atur["dibisukan"])
        return hasil, self._simpan_hasil(chat_id, hasil)

    def teks_agenda(self, chat_id, acuan, sampai_hari=None):
        agenda = self.db.daftar_agenda(chat_id)
        if sampai_hari is not None:
            batas = (acuan + timedelta(days=sampai_hari)).date()
            agenda = [i for i in agenda if i.waktu and i.waktu.date() <= batas]
        kelompok = kelompokkan(agenda, acuan)
        if not kelompok:
            return "Belum ada agenda. Kirim export chat, tempel pesan, atau masukkan aku ke grup ya."
        baris = ["📌 Agenda kamu"]
        for nama, isi in kelompok.items():
            baris.append(f"\n{nama.upper()}")
            for item in isi:
                tambahan = f" · {item.jumlah_sumber}x diingatkan" if item.jumlah_sumber > 1 else ""
                baris.append(f"[{item.id}] {item.emoji} {item.judul}\n      🕒 {item.label_waktu(acuan)} · {item.grup}{tambahan}")
        baris.append("\nKetik /selesai <nomor> kalau sudah beres.")
        return "\n".join(baris)

    def ringkasan_pagi(self, chat_id, acuan):
        agenda = [i for i in self.db.daftar_agenda(chat_id) if i.waktu and acuan.date() <= i.waktu.date() <= (acuan + timedelta(days=7)).date()]
        if not agenda:
            return None
        statistik = {b["tanggal"]: (b["total"], b["penting"]) for b in self.db.statistik(chat_id, 2)}
        kemarin = statistik.get((acuan - timedelta(days=1)).date().isoformat())
        baris = [f"☀️ Ringkasan pagi · {format_tanggal(acuan, False)}"]
        if kemarin:
            baris.append(f"Kemarin ada {kemarin[0]} pesan, cuma {kemarin[1]} yang penting.")
        for nama, isi in kelompokkan(agenda, acuan, sertakan_terlewat=False).items():
            baris.append(f"\n{nama.upper()}")
            baris += [f"{item.emoji} {item.judul} · {item.label_waktu(acuan)}" for item in isi]
        return "\n".join(baris)

    def pengingat_jatuh_tempo(self, acuan):
        hasil = []
        for chat_id, item in self.db.semua_agenda_aktif():
            jenis = self._jenis_pengingat(item, acuan)
            if jenis and not self.db.sudah_diingatkan(item.id, jenis):
                hasil.append((chat_id, item, jenis))
        return hasil

    @staticmethod
    def _jenis_pengingat(item, acuan):
        if item.ada_jam:
            if item.waktu - timedelta(hours=2) <= acuan < item.waktu:
                return "2 jam lagi"
            if item.waktu - timedelta(hours=24) <= acuan < item.waktu - timedelta(hours=2):
                return "besok"
            return None
        if acuan.date() == item.waktu.date() - timedelta(days=1) and acuan.hour >= 19:
            return "besok"
        if acuan.date() == item.waktu.date() and acuan.hour >= 6:
            return "hari ini"
        return None

    @staticmethod
    def teks_pengingat(item, jenis, acuan):
        return f"⏰ Pengingat · {jenis}\n{item.emoji} {item.judul}\n🕒 {item.label_waktu(acuan)} · {item.grup}"

    def tandai_diingatkan(self, agenda_id, jenis):
        self.db.tandai_diingatkan(agenda_id, jenis)

    def tandai_selesai(self, chat_id, agenda_id):
        return self.db.tandai_selesai(chat_id, agenda_id)

    def atur_kata_kunci(self, chat_id, teks):
        kata = [k.strip() for k in teks.split(",") if k.strip()]
        self.db.atur(chat_id, kata_kunci=kata)
        return kata

    def bisukan(self, chat_id, nama_kategori):
        kode = KODE_KATEGORI.get(nama_kategori.strip().lower())
        if not kode:
            return None
        sekarang = set(self.db.pengaturan(chat_id)["dibisukan"])
        sekarang ^= {kode}
        self.db.atur(chat_id, dibisukan=sorted(sekarang))
        return kode, kode in sekarang

    def cek_pesan(self, teks, acuan=None):
        acuan = acuan or datetime.now()
        hasil = self.mesin.klasifikator().klasifikasi(Pesan(acuan, "Kamu", teks), acuan)
        baris = [f"{hasil.emoji} Kategori: {hasil.nama_kategori}", f"Skor penting: {hasil.skor_penting}/100"]
        if hasil.waktu:
            baris.append(f"Waktu terbaca: {format_tanggal(hasil.waktu.waktu, hasil.waktu.ada_jam)} (dari \"{hasil.waktu.potongan}\")")
        baris += [f"• {a}" for a in hasil.alasan]
        if hasil.cek_penipuan:
            baris += ["", hasil.cek_penipuan.ke_teks()]
        return "\n".join(baris)
