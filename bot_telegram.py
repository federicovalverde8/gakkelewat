import asyncio
import io
import logging
import os
import threading
import zipfile
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatType
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes, MessageHandler, filters

from gakkelewat.kalender import buat_ics
from gakkelewat.layanan import LayananBot
from gakkelewat.penipuan.detektor import AMAN
from gakkelewat.ringkasan import teks_ringkasan

ZONA = ZoneInfo("Asia/Jakarta")
BATAS_PESAN = 4000
BATAS_BERKAS = 20 * 1024 * 1024
BANTUAN = """👋 Halo, aku GakKelewat.
Aku menyaring info penting dari grup chat supaya deadline, rapat, dan oprec gak kelewat.

Cara pakai:
1. Kirim file export chat WhatsApp (.txt atau .zip) atau result.json Telegram ke sini
2. Atau tempel pesan penting yang mau dicatat
3. Atau masukkan aku ke grup Telegram, nanti aku catat otomatis

Perintah:
/agenda  semua agenda ke depan
/hariini  agenda hari ini
/besok  agenda sampai besok
/ringkasan  ringkasan 7 hari ke depan
/selesai 12  tandai agenda nomor 12 selesai
/cek <pesan>  cek kategori, tanggal, dan penipuan
/katakunci DDP, Kelas C  kata kunci pribadi
/bisukan Pembayaran  sembunyikan atau tampilkan lagi satu kategori
/senyap  di grup: berhenti atau mulai lagi mengumumkan agenda baru

Aku kirim ringkasan tiap jam 07.00 dan pengingat H-1 serta 2 jam sebelum acara."""

PERINTAH = [
    ("agenda", "Semua agenda ke depan"), ("hariini", "Agenda hari ini"), ("besok", "Agenda sampai besok"),
    ("ringkasan", "Ringkasan 7 hari ke depan"), ("selesai", "Tandai agenda selesai"), ("cek", "Cek satu pesan"),
    ("katakunci", "Atur kata kunci pribadi"), ("bisukan", "Sembunyikan satu kategori"), ("senyap", "Atur pengumuman di grup"),
    ("bantuan", "Cara pakai"),
]

layanan = None


def muat_env(path=".env"):
    berkas = Path(path)
    if not berkas.exists():
        return
    for baris in berkas.read_text(encoding="utf-8").splitlines():
        if "=" in baris and not baris.strip().startswith("#"):
            kunci, nilai = baris.split("=", 1)
            os.environ.setdefault(kunci.strip(), nilai.strip().strip('"').strip("'"))


def sekarang():
    return datetime.now(ZONA).replace(tzinfo=None)


def waktu_pesan(pesan):
    return pesan.date.astimezone(ZONA).replace(tzinfo=None)


def tombol_selesai(agenda_id):
    return InlineKeyboardMarkup([[InlineKeyboardButton("✅ Tandai selesai", callback_data=f"selesai:{agenda_id}")]])


async def balas_panjang(pesan, teks, **opsi):
    while len(teks) > BATAS_PESAN:
        potong = teks.rfind("\n", 0, BATAS_PESAN)
        potong = potong if potong > 0 else BATAS_PESAN
        await pesan.reply_text(teks[:potong])
        teks = teks[potong:].lstrip("\n")
    await pesan.reply_text(teks, **opsi)


async def mulai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(BANTUAN)


async def agenda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await balas_panjang(update.effective_message, layanan.teks_agenda(update.effective_chat.id, sekarang()))


async def hari_ini(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await balas_panjang(update.effective_message, layanan.teks_agenda(update.effective_chat.id, sekarang(), sampai_hari=0))


async def besok(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await balas_panjang(update.effective_message, layanan.teks_agenda(update.effective_chat.id, sekarang(), sampai_hari=1))


async def ringkasan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teks = layanan.ringkasan_pagi(update.effective_chat.id, sekarang())
    await balas_panjang(update.effective_message, teks or "Belum ada agenda untuk 7 hari ke depan. Aman 🎉")


async def selesai(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not context.args[0].isdigit():
        await update.effective_message.reply_text("Tulis nomornya ya, contoh: /selesai 12. Nomor ada di /agenda.")
        return
    berhasil = layanan.tandai_selesai(update.effective_chat.id, int(context.args[0]))
    await update.effective_message.reply_text("✅ Ditandai selesai." if berhasil else "Nomor itu tidak ada di agendamu.")


async def cek(update: Update, context: ContextTypes.DEFAULT_TYPE):
    teks = " ".join(context.args)
    balasan = update.effective_message.reply_to_message
    if not teks and balasan:
        teks = balasan.text or balasan.caption or ""
        if balasan.document and balasan.document.file_name:
            teks = f"{teks}\n{balasan.document.file_name}".strip()
    if not teks:
        await update.effective_message.reply_text("Balas sebuah pesan dengan /cek, atau ketik /cek lalu isi pesannya.")
        return
    await balas_panjang(update.effective_message, layanan.cek_pesan(teks, sekarang()))


async def kata_kunci(update: Update, context: ContextTypes.DEFAULT_TYPE):
    layanan.db.daftarkan_obrolan(update.effective_chat.id, str(update.effective_chat.type), update.effective_chat.title or "")
    kata = layanan.atur_kata_kunci(update.effective_chat.id, " ".join(context.args))
    teks = f"Kata kunci disimpan: {', '.join(kata)}" if kata else "Kata kunci dikosongkan. Contoh: /katakunci DDP, Kelas C, Kalkulus"
    await update.effective_message.reply_text(teks)


async def bisukan(update: Update, context: ContextTypes.DEFAULT_TYPE):
    layanan.db.daftarkan_obrolan(update.effective_chat.id, str(update.effective_chat.type), update.effective_chat.title or "")
    hasil = layanan.bisukan(update.effective_chat.id, " ".join(context.args))
    if not hasil:
        await update.effective_message.reply_text("Kategori tidak dikenal. Pilih: Tugas, Jadwal, Rapat, Bayar, Peluang, Info.")
        return
    kode, dibisukan = hasil
    await update.effective_message.reply_text(f"Kategori {kode} {'disembunyikan' if dibisukan else 'ditampilkan lagi'}.")


async def senyap(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    layanan.db.daftarkan_obrolan(chat.id, str(chat.type), chat.title or "")
    umumkan = not layanan.db.pengaturan(chat.id)["umumkan"]
    layanan.db.atur(chat.id, umumkan=umumkan)
    await update.effective_message.reply_text("Aku akan mengumumkan agenda baru di sini." if umumkan else "Oke, aku diam. Agenda tetap dicatat, cek dengan /agenda.")


async def terima_berkas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pesan = update.effective_message
    dokumen = pesan.document
    if dokumen.file_size and dokumen.file_size > BATAS_BERKAS:
        await pesan.reply_text("File terlalu besar (maksimal 20 MB). Export ulang dengan pilihan Tanpa media.")
        return
    await pesan.reply_text("Sebentar, aku baca dulu chatnya…")
    berkas = await dokumen.get_file()
    isi = bytes(await berkas.download_as_bytearray())
    try:
        hasil, baru = layanan.terima_berkas(update.effective_chat.id, dokumen.file_name, isi, sekarang(), nama=update.effective_chat.first_name or "")
    except (ValueError, zipfile.BadZipFile, UnicodeDecodeError) as kesalahan:
        await pesan.reply_text(f"Maaf, file ini tidak bisa dibaca: {kesalahan}")
        return
    if not hasil.terklasifikasi:
        await pesan.reply_text("Tidak ada pesan yang terbaca. Pastikan file berasal dari fitur Ekspor chat WhatsApp atau Export Telegram.")
        return
    await balas_panjang(pesan, teks_ringkasan(hasil.ringkasan, hasil.agenda, hasil.acuan) + f"\n\n{len(baru)} agenda baru disimpan. Lihat semua dengan /agenda.")
    if hasil.agenda:
        await pesan.reply_document(
            document=io.BytesIO(buat_ics(hasil.agenda).encode("utf-8")),
            filename="agenda-gakkelewat.ics",
            caption="Buka file ini untuk memasukkan semua agenda ke kalender HP-mu.",
        )


def teks_peringatan_penipuan(hasil):
    cek_penipuan = hasil.cek_penipuan
    return f"⚠️ Hati-hati, pesan ini terdeteksi {cek_penipuan.modus.lower()} ({cek_penipuan.skor}/100). Jangan klik link, unduh file, atau transfer."


async def terima_teks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pesan = update.effective_message
    chat = update.effective_chat
    teks = pesan.text or pesan.caption or ""
    if pesan.document and pesan.document.file_name:
        teks = f"{teks}\n{pesan.document.file_name}".strip()
    if not teks:
        return

    if chat.type == ChatType.PRIVATE:
        hasil, baru = layanan.terima_tempelan(chat.id, teks, waktu_pesan(pesan), nama=chat.first_name or "")
        baris = []
        if baru:
            baris.append("📌 Dicatat:")
            baris += [f"[{item.id}] {item.emoji} {item.judul}\n      🕒 {item.label_waktu(sekarang())}" for item in baru]
            baris.append("\nAku ingatkan H-1 dan 2 jam sebelumnya.")
        elif hasil.penting:
            baris.append("Info ini sudah ada di agendamu, aku tandai sebagai pengingat ulang.")
        else:
            baris.append("Aku tidak menemukan info penting di pesan ini. Coba /cek untuk melihat alasannya.")
        for h in hasil.terklasifikasi:
            if h.cek_penipuan and h.cek_penipuan.tingkat != AMAN:
                baris.append("\n" + h.cek_penipuan.ke_teks())
        opsi = {"reply_markup": tombol_selesai(baru[0].id)} if len(baru) == 1 else {}
        await balas_panjang(pesan, "\n".join(baris), **opsi)
        return

    pengirim = pesan.from_user.full_name if pesan.from_user else "Tanpa nama"
    hasil, baru = layanan.terima_pesan_grup(chat.id, chat.title or "Grup Telegram", pengirim, teks, waktu_pesan(pesan))
    if hasil.kategori == "SPAM":
        await pesan.reply_text(teks_peringatan_penipuan(hasil))
    elif baru and layanan.db.pengaturan(chat.id)["umumkan"]:
        item = baru[0]
        await pesan.reply_text(f"📌 Dicatat: {item.emoji} {item.judul}\n🕒 {item.label_waktu(sekarang())}", reply_markup=tombol_selesai(item.id))


async def tekan_tombol(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kueri = update.callback_query
    await kueri.answer()
    agenda_id = int(kueri.data.split(":")[1])
    berhasil = layanan.tandai_selesai(kueri.message.chat.id, agenda_id)
    akhiran = "\n\n✅ Ditandai selesai" if berhasil else "\n\nAgenda ini sudah tidak ada."
    await kueri.edit_message_text((kueri.message.text or "") + akhiran)


async def cek_pengingat(context: ContextTypes.DEFAULT_TYPE):
    acuan = sekarang()
    for chat_id, item, jenis in layanan.pengingat_jatuh_tempo(acuan):
        try:
            await context.bot.send_message(chat_id, layanan.teks_pengingat(item, jenis, acuan), reply_markup=tombol_selesai(item.id))
        except Exception:
            logging.exception("Gagal mengirim pengingat ke %s", chat_id)
        layanan.tandai_diingatkan(item.id, jenis)


async def kirim_ringkasan_pagi(context: ContextTypes.DEFAULT_TYPE):
    acuan = sekarang()
    for chat_id in layanan.db.obrolan_ringkasan_pagi():
        teks = layanan.ringkasan_pagi(chat_id, acuan)
        if not teks:
            continue
        try:
            await context.bot.send_message(chat_id, teks)
        except Exception:
            logging.exception("Gagal mengirim ringkasan ke %s", chat_id)


async def setelah_mulai(aplikasi):
    await aplikasi.bot.set_my_commands([BotCommand(nama, keterangan) for nama, keterangan in PERINTAH])


def buat_aplikasi(token):
    global layanan
    layanan = LayananBot()
    aplikasi = Application.builder().token(token).post_init(setelah_mulai).build()
    aplikasi.add_handler(CommandHandler(["start", "bantuan", "help"], mulai))
    aplikasi.add_handler(CommandHandler("agenda", agenda))
    aplikasi.add_handler(CommandHandler("hariini", hari_ini))
    aplikasi.add_handler(CommandHandler("besok", besok))
    aplikasi.add_handler(CommandHandler("ringkasan", ringkasan))
    aplikasi.add_handler(CommandHandler("selesai", selesai))
    aplikasi.add_handler(CommandHandler("cek", cek))
    aplikasi.add_handler(CommandHandler("katakunci", kata_kunci))
    aplikasi.add_handler(CommandHandler("bisukan", bisukan))
    aplikasi.add_handler(CommandHandler("senyap", senyap))
    ekspor = filters.Document.FileExtension("txt") | filters.Document.FileExtension("zip") | filters.Document.FileExtension("json")
    aplikasi.add_handler(MessageHandler(filters.ChatType.PRIVATE & ekspor, terima_berkas))
    aplikasi.add_handler(MessageHandler((filters.TEXT | filters.CAPTION | filters.Document.ALL) & ~filters.COMMAND, terima_teks))
    aplikasi.add_handler(CallbackQueryHandler(tekan_tombol, pattern=r"^selesai:\d+$"))
    if aplikasi.job_queue is None:
        raise SystemExit('Fitur pengingat butuh job queue. Install: pip install "python-telegram-bot[job-queue]"')
    aplikasi.job_queue.run_repeating(cek_pengingat, interval=300, first=15)
    aplikasi.job_queue.run_daily(kirim_ringkasan_pagi, time=time(7, 0, tzinfo=ZONA))
    return aplikasi


def jalankan_di_latar(token):
    def jalan():
        asyncio.set_event_loop(asyncio.new_event_loop())
        buat_aplikasi(token).run_polling(allowed_updates=Update.ALL_TYPES, stop_signals=None, close_loop=False)

    utas = threading.Thread(target=jalan, name="bot-telegram", daemon=True)
    utas.start()
    return utas


def main():
    logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
    muat_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN belum diisi. Salin .env.contoh menjadi .env lalu isi token dari @BotFather.")
    buat_aplikasi(token).run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
