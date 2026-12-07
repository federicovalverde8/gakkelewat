import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from .agenda import ItemAgenda, _token_set, mirip_agenda
from .jalur import DATABASE

SKEMA = """
CREATE TABLE IF NOT EXISTS obrolan (
    chat_id INTEGER PRIMARY KEY,
    jenis TEXT NOT NULL,
    nama TEXT,
    kata_kunci TEXT NOT NULL DEFAULT '',
    dibisukan TEXT NOT NULL DEFAULT '',
    umumkan INTEGER NOT NULL DEFAULT 1,
    ringkasan_pagi INTEGER NOT NULL DEFAULT 1,
    dibuat TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agenda (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id INTEGER NOT NULL,
    sidik TEXT NOT NULL,
    jenis TEXT NOT NULL,
    judul TEXT NOT NULL,
    waktu TEXT,
    ada_jam INTEGER NOT NULL,
    grup TEXT,
    pengirim TEXT,
    waktu_pesan TEXT NOT NULL,
    cuplikan TEXT,
    tautan TEXT NOT NULL DEFAULT '[]',
    skor INTEGER NOT NULL,
    jumlah_sumber INTEGER NOT NULL DEFAULT 1,
    peringatan TEXT NOT NULL DEFAULT '',
    selesai INTEGER NOT NULL DEFAULT 0,
    dibuat TEXT NOT NULL,
    UNIQUE (chat_id, sidik)
);
CREATE TABLE IF NOT EXISTS pengingat (
    agenda_id INTEGER NOT NULL,
    jenis TEXT NOT NULL,
    dikirim TEXT NOT NULL,
    PRIMARY KEY (agenda_id, jenis)
);
CREATE TABLE IF NOT EXISTS statistik_harian (
    chat_id INTEGER NOT NULL,
    tanggal TEXT NOT NULL,
    total INTEGER NOT NULL DEFAULT 0,
    penting INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (chat_id, tanggal)
);
"""

KOLOM_PENGATURAN = {"kata_kunci", "dibisukan", "umumkan", "ringkasan_pagi", "nama"}


def _waktu_ke_teks(waktu):
    return waktu.isoformat(timespec="minutes") if waktu else None


def _teks_ke_waktu(teks):
    return datetime.fromisoformat(teks) if teks else None


class Database:
    def __init__(self, path=DATABASE):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.koneksi = sqlite3.connect(self.path, check_same_thread=False)
        self.koneksi.row_factory = sqlite3.Row
        self.koneksi.executescript(SKEMA)

    def tutup(self):
        self.koneksi.close()

    def daftarkan_obrolan(self, chat_id, jenis, nama=""):
        self.koneksi.execute(
            "INSERT OR IGNORE INTO obrolan (chat_id, jenis, nama, dibuat) VALUES (?, ?, ?, ?)",
            (chat_id, jenis, nama, datetime.now().isoformat(timespec="seconds")),
        )
        self.koneksi.commit()

    def pengaturan(self, chat_id):
        baris = self.koneksi.execute("SELECT * FROM obrolan WHERE chat_id = ?", (chat_id,)).fetchone()
        if not baris:
            return {"kata_kunci": [], "dibisukan": [], "umumkan": True, "ringkasan_pagi": True, "nama": ""}
        return {
            "kata_kunci": [k for k in baris["kata_kunci"].split(",") if k],
            "dibisukan": [k for k in baris["dibisukan"].split(",") if k],
            "umumkan": bool(baris["umumkan"]),
            "ringkasan_pagi": bool(baris["ringkasan_pagi"]),
            "nama": baris["nama"] or "",
        }

    def atur(self, chat_id, **nilai):
        for kolom, isi in nilai.items():
            if kolom not in KOLOM_PENGATURAN:
                raise ValueError(f"Pengaturan {kolom} tidak dikenal")
            if isinstance(isi, (list, tuple, set)):
                isi = ",".join(isi)
            if isinstance(isi, bool):
                isi = int(isi)
            self.koneksi.execute(f"UPDATE obrolan SET {kolom} = ? WHERE chat_id = ?", (isi, chat_id))
        self.koneksi.commit()

    def obrolan_ringkasan_pagi(self):
        return [b["chat_id"] for b in self.koneksi.execute("SELECT chat_id FROM obrolan WHERE ringkasan_pagi = 1")]

    def _ke_item(self, baris):
        return ItemAgenda(
            jenis=baris["jenis"],
            judul=baris["judul"],
            waktu=_teks_ke_waktu(baris["waktu"]),
            ada_jam=bool(baris["ada_jam"]),
            grup=baris["grup"] or "",
            pengirim=baris["pengirim"] or "",
            waktu_pesan=_teks_ke_waktu(baris["waktu_pesan"]),
            cuplikan=baris["cuplikan"] or "",
            tautan=json.loads(baris["tautan"]),
            skor_penting=baris["skor"],
            sidik=baris["sidik"],
            jumlah_sumber=baris["jumlah_sumber"],
            peringatan=baris["peringatan"],
            id=baris["id"],
            selesai=bool(baris["selesai"]),
        )

    def daftar_agenda(self, chat_id, termasuk_selesai=False):
        sql = "SELECT * FROM agenda WHERE chat_id = ?" + ("" if termasuk_selesai else " AND selesai = 0")
        item = [self._ke_item(b) for b in self.koneksi.execute(sql, (chat_id,))]
        return sorted(item, key=lambda i: (i.batas is None, i.batas or datetime.max))

    def ambil_agenda(self, chat_id, agenda_id):
        baris = self.koneksi.execute("SELECT * FROM agenda WHERE chat_id = ? AND id = ?", (chat_id, agenda_id)).fetchone()
        return self._ke_item(baris) if baris else None

    def _cari_kembaran(self, chat_id, item):
        token = _token_set(item.cuplikan)
        for lama in self.daftar_agenda(chat_id, termasuk_selesai=True):
            if lama.sidik == item.sidik or mirip_agenda(lama, item, _token_set(lama.cuplikan), token):
                return lama
        return None

    def simpan_agenda(self, chat_id, daftar_item):
        baru = []
        for item in daftar_item:
            kembar = self._cari_kembaran(chat_id, item)
            if kembar:
                self.koneksi.execute(
                    "UPDATE agenda SET jumlah_sumber = jumlah_sumber + ? WHERE id = ?", (item.jumlah_sumber, kembar.id)
                )
                continue
            kursor = self.koneksi.execute(
                "INSERT INTO agenda (chat_id, sidik, jenis, judul, waktu, ada_jam, grup, pengirim, waktu_pesan, cuplikan, "
                "tautan, skor, jumlah_sumber, peringatan, dibuat) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    chat_id, item.sidik, item.jenis, item.judul, _waktu_ke_teks(item.waktu), int(item.ada_jam),
                    item.grup, item.pengirim, _waktu_ke_teks(item.waktu_pesan), item.cuplikan,
                    json.dumps(item.tautan), item.skor_penting, item.jumlah_sumber, item.peringatan,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            item.id = kursor.lastrowid
            baru.append(item)
        self.koneksi.commit()
        return baru

    def tandai_selesai(self, chat_id, agenda_id, selesai=True):
        kursor = self.koneksi.execute(
            "UPDATE agenda SET selesai = ? WHERE chat_id = ? AND id = ?", (int(selesai), chat_id, agenda_id)
        )
        self.koneksi.commit()
        return kursor.rowcount > 0

    def hapus_agenda(self, chat_id, agenda_id):
        kursor = self.koneksi.execute("DELETE FROM agenda WHERE chat_id = ? AND id = ?", (chat_id, agenda_id))
        self.koneksi.commit()
        return kursor.rowcount > 0

    def catat_statistik(self, chat_id, tanggal, total, penting):
        self.koneksi.execute(
            "INSERT INTO statistik_harian (chat_id, tanggal, total, penting) VALUES (?, ?, ?, ?) "
            "ON CONFLICT (chat_id, tanggal) DO UPDATE SET total = total + excluded.total, penting = penting + excluded.penting",
            (chat_id, tanggal.isoformat(), total, penting),
        )
        self.koneksi.commit()

    def statistik(self, chat_id, jumlah_hari=7):
        batas = (datetime.now().date() - timedelta(days=jumlah_hari)).isoformat()
        return self.koneksi.execute(
            "SELECT tanggal, total, penting FROM statistik_harian WHERE chat_id = ? AND tanggal >= ? ORDER BY tanggal",
            (chat_id, batas),
        ).fetchall()

    def sudah_diingatkan(self, agenda_id, jenis):
        return self.koneksi.execute(
            "SELECT 1 FROM pengingat WHERE agenda_id = ? AND jenis = ?", (agenda_id, jenis)
        ).fetchone() is not None

    def tandai_diingatkan(self, agenda_id, jenis):
        self.koneksi.execute(
            "INSERT OR IGNORE INTO pengingat (agenda_id, jenis, dikirim) VALUES (?, ?, ?)",
            (agenda_id, jenis, datetime.now().isoformat(timespec="seconds")),
        )
        self.koneksi.commit()

    def semua_agenda_aktif(self):
        hasil = []
        for baris in self.koneksi.execute("SELECT * FROM agenda WHERE selesai = 0 AND waktu IS NOT NULL"):
            hasil.append((baris["chat_id"], self._ke_item(baris)))
        return hasil
