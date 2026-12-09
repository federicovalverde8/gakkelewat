import html
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from gakkelewat.agenda import format_tanggal, kelompokkan
from gakkelewat.evaluasi import evaluasi_kategori, evaluasi_penipuan, evaluasi_tanggal
from gakkelewat.jalur import FOLDER_CONTOH
from gakkelewat.kalender import buat_ics
from gakkelewat.klasifikasi import KATEGORI
from gakkelewat.pembaca_chat import Pesan, baca_berkas
from gakkelewat.proses import GakKelewat
from gakkelewat.ringkasan import peta_anonim, teks_ringkasan

WARNA = {
    "TUGAS": "#E8553E", "JADWAL": "#2F7DD1", "RAPAT": "#7C5CD6", "BAYAR": "#1E9E82",
    "PELUANG": "#E0800F", "INFO": "#5B6478", "OBROLAN": "#9A9CB0", "SPAM": "#D62F45",
}
WARNA_TINGKAT = {"AMAN": "#1E9E82", "WASPADA": "#E0800F", "BAHAYA": "#D62F45"}
LINK_FIGMA = "https://www.figma.com/design/HYjQ607zqXCfS8kc9YNw0e"
LINK_ARSITEKTUR = "https://www.figma.com/board/ZMjS9ZU9Cnvl91sKW1mXak"

st.set_page_config(page_title="GakKelewat", page_icon="📌", layout="wide")


@st.cache_resource
def nyalakan_bot():
    try:
        token = str(st.secrets.get("TELEGRAM_BOT_TOKEN", "")).strip()
    except Exception:
        token = ""
    if not token:
        return None
    from bot_telegram import jalankan_di_latar
    return jalankan_di_latar(token)


nyalakan_bot()

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button, .stTextInput input, .stTextArea textarea {
  font-family: 'Plus Jakarta Sans', sans-serif;
}
[data-testid="stSidebar"] { background: #16182F; }
[data-testid="stSidebar"] * { color: #FFFFFF; }
[data-testid="stSidebar"] input, [data-testid="stSidebar"] textarea { color: #16182F !important; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] { background: rgba(255,255,255,0.06); border: 1.5px dashed rgba(255,255,255,0.35); }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button, [data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button * { color: #16182F !important; }
[data-testid="stSidebar"] .stButton button { background: #FFD84D; color: #16182F; border: none; font-weight: 700; width: 100%; }
[data-testid="stSidebar"] .stButton button * { color: #16182F; }
.logo { font-weight: 800; font-size: 26px; margin-bottom: 4px; }
.logo span { background: #FFD84D; color: #16182F !important; padding: 0 8px; border-radius: 7px; }
.tagline { opacity: .65; font-size: 13px; margin-bottom: 18px; }
.judul-halaman { font-weight: 800; font-size: 34px; color: #16182F; margin: 0; }
.sub-halaman { color: #6B6E85; font-size: 15px; margin: 4px 0 18px; }
.kepala-kolom { font-weight: 800; font-size: 17px; margin: 8px 0 10px; display: flex; align-items: center; gap: 8px; }
.lencana { background: #16182F; color: #FFD84D; font-size: 12px; padding: 1px 8px; border-radius: 999px; }
.kartu { background: #FFFFFF; border: 1px solid #E4E0D6; border-radius: 16px; padding: 14px 16px; margin-bottom: 12px;
  box-shadow: 0 2px 8px rgba(22,24,47,.06); }
.baris-atas { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 8px; }
.chip { display: inline-flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 999px; white-space: nowrap; }
.chip::before { content: ""; width: 7px; height: 7px; border-radius: 50%; background: currentColor; }
.waktu { font-weight: 700; font-size: 13px; color: #16182F; text-align: right; }
.judul-kartu { font-weight: 700; font-size: 16px; color: #16182F; line-height: 1.35; }
.meta { color: #6B6E85; font-size: 12.5px; margin-top: 6px; }
.peringatan { background: rgba(214,47,69,.08); color: #8E1C2C; font-size: 12.5px; padding: 6px 10px; border-radius: 10px; margin-top: 8px; }
details summary { cursor: pointer; color: #6B6E85; font-size: 12.5px; margin-top: 8px; }
.cuplikan { white-space: pre-wrap; font-size: 13px; color: #16182F; background: #F6F4EE; border-radius: 10px; padding: 10px; margin-top: 6px; }
.sorotan { background: #16182F; border-radius: 22px; padding: 26px 30px; display: flex; gap: 26px; align-items: center; margin-bottom: 16px; }
.sorotan .angka { color: #FFD84D; font-weight: 800; font-size: 64px; line-height: 1; }
.sorotan .teks-besar { color: #FFFFFF; font-weight: 700; font-size: 21px; }
.sorotan .teks-kecil { color: rgba(255,255,255,.65); font-size: 14.5px; margin-top: 6px; }
.metrik { background: #FFFFFF; border: 1px solid #E4E0D6; border-radius: 18px; padding: 18px 22px; }
.metrik .angka { font-weight: 800; font-size: 34px; }
.metrik .label { color: #6B6E85; font-weight: 600; font-size: 13.5px; }
.kotak-spam { background: rgba(214,47,69,.08); border-radius: 14px; padding: 14px 16px; margin-top: 8px; }
.kosong { background: #FFFFFF; border: 1.5px dashed #E4E0D6; border-radius: 18px; padding: 28px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


def penuh(fungsi, *args, **kwargs):
    try:
        return fungsi(*args, width="stretch", **kwargs)
    except Exception:
        return fungsi(*args, **kwargs)


def rgba(hex_warna, alpha):
    r, g, b = (int(hex_warna[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r},{g},{b},{alpha})"


def chip(kode):
    warna = WARNA[kode]
    return f'<span class="chip" style="color:{warna};background:{rgba(warna, .13)}">{html.escape(KATEGORI[kode][1])}</span>'


@st.cache_resource
def ambil_mesin():
    return GakKelewat()


@st.cache_data(show_spinner=False)
def baca_cache(nama, isi):
    return baca_berkas(nama, isi)


@st.cache_data(show_spinner=False)
def hasil_evaluasi():
    kategori, _ = evaluasi_kategori()
    akurasi_tanggal, jumlah, gagal = evaluasi_tanggal()
    return kategori, evaluasi_penipuan(), (akurasi_tanggal, jumlah, len(gagal))


def muat_contoh():
    return [(p.name, p.read_bytes()) for p in sorted(Path(FOLDER_CONTOH).glob("*.txt"))]


with st.sidebar:
    st.markdown('<div class="logo">Gak<span>Kelewat</span></div><div class="tagline">Info penting grup chat, gak ada yang kelewat.</div>', unsafe_allow_html=True)
    halaman = st.radio("Menu", ["Agenda", "Ringkasan", "Cek Pesan", "Tentang"], label_visibility="collapsed")
    st.markdown("---")
    unggahan = st.file_uploader("Unggah export chat", type=["txt", "zip", "json"], accept_multiple_files=True,
                                help="WhatsApp: buka grup → ⋮ → Lainnya → Ekspor chat → Tanpa media. Telegram Desktop: Export chat history → JSON.")
    if st.button("Coba pakai contoh chat"):
        st.session_state["pakai_contoh"] = True
    with st.expander("Pengaturan"):
        kata_kunci = st.text_input("Kata kunci pribadi", value="DDP, Kelas C", help="Pisahkan dengan koma. Pesan yang memuat kata ini dinaikkan skornya.")
        mode_acuan = st.radio("Hitung agenda dari", ["Waktu pesan terakhir", "Sekarang"], help="Pakai waktu pesan terakhir kalau menganalisis chat lama.")
        anonim = st.checkbox("Samarkan nama pengirim", value=True)
        dibisukan = st.multiselect("Sembunyikan kategori", [k for k in KATEGORI if k not in ("OBROLAN", "SPAM")],
                                   format_func=lambda k: KATEGORI[k][1])
    st.caption("Diproses di perangkatmu. Teks asli tidak disimpan ke mana pun.")

sumber = [(f.name, f.getvalue()) for f in unggahan] if unggahan else (muat_contoh() if st.session_state.get("pakai_contoh") else [])
semua_pesan = []
galat = []
for nama, isi in sumber:
    try:
        semua_pesan += baca_cache(nama, isi)
    except ValueError as kesalahan:
        galat.append(f"{nama}: {kesalahan}")
    except (zipfile.BadZipFile, UnicodeDecodeError):
        galat.append(f"{nama}: file rusak atau bukan export chat. Coba ekspor ulang dari WhatsApp atau Telegram.")
for pesan in galat:
    st.sidebar.error(pesan)

hasil = None
peta_nama = {}
acuan = datetime.now()
if semua_pesan:
    if mode_acuan == "Waktu pesan terakhir":
        acuan = max(p.waktu for p in semua_pesan) + timedelta(minutes=1)
    daftar_kunci = [k.strip() for k in kata_kunci.split(",") if k.strip()]
    hasil = ambil_mesin().proses(semua_pesan, acuan, kata_kunci=daftar_kunci, kategori_dibisukan=dibisukan)
    peta_nama = peta_anonim(semua_pesan) if anonim else {}


def nama_tampil(nama):
    return peta_nama.get(nama, nama) if anonim else nama


def kartu_agenda(item):
    sumber = f" · {item.jumlah_sumber}x diingatkan" if item.jumlah_sumber > 1 else ""
    peringatan = f'<div class="peringatan">{html.escape(item.peringatan)}</div>' if item.peringatan else ""
    tautan = "".join(f'<br><a href="{html.escape(t if t.startswith("http") else "https://" + t)}" target="_blank" rel="noopener">{html.escape(t)}</a>' for t in item.tautan[:3])
    return f"""
<div class="kartu">
  <div class="baris-atas">{chip(item.jenis)}<span class="waktu">{html.escape(item.label_waktu(acuan))}</span></div>
  <div class="judul-kartu">{html.escape(item.judul)}</div>
  <div class="meta">{html.escape(item.grup)}{sumber}</div>
  {peringatan}
  <details><summary>Lihat pesan asli</summary><div class="cuplikan">{html.escape(item.cuplikan)}{tautan}</div></details>
</div>"""


def tampilkan_kosong():
    st.markdown("""
<div class="kosong">
<h3 style="margin-top:0">Belum ada chat yang dianalisis</h3>
<p>Unggah export chat di panel kiri, atau tekan <b>Coba pakai contoh chat</b>.</p>
<p><b>Cara export dari WhatsApp:</b> buka grup → ketuk ⋮ (Android) atau nama grup (iPhone) → Lainnya → <b>Ekspor chat</b> → <b>Tanpa media</b>. Kirim file .txt atau .zip-nya ke laptop.</p>
<p><b>Dari Telegram Desktop:</b> buka grup → ⋮ → Export chat history → format <b>JSON</b>.</p>
</div>""", unsafe_allow_html=True)


if halaman == "Agenda":
    st.markdown('<p class="judul-halaman">Agenda kamu</p>', unsafe_allow_html=True)
    if not hasil:
        tampilkan_kosong()
    else:
        r = hasil.ringkasan
        st.markdown(
            f'<p class="sub-halaman">Dari {r.total_pesan} pesan di {len(r.per_grup)} grup, cuma {r.total_penting} yang penting. '
            f'Dihitung per {format_tanggal(acuan, True)}.</p>', unsafe_allow_html=True)
        kiri, kanan = st.columns([3, 1])
        with kiri:
            pilihan = st.multiselect("Tampilkan kategori", [k for k in KATEGORI if k not in ("OBROLAN", "SPAM")],
                                     default=[k for k in KATEGORI if k not in ("OBROLAN", "SPAM", *dibisukan)],
                                     format_func=lambda k: KATEGORI[k][1])
        with kanan:
            st.download_button("Unduh kalender .ics", buat_ics(hasil.agenda), file_name="agenda-gakkelewat.ics", mime="text/calendar")
        agenda = [i for i in hasil.agenda if i.jenis in pilihan]
        kelompok = kelompokkan(agenda, acuan)
        kolom = st.columns(3)
        for indeks, nama in enumerate(["Hari ini", "Besok", "7 hari ke depan"]):
            isi = kelompok.get(nama, [])
            with kolom[indeks]:
                st.markdown(f'<div class="kepala-kolom">{nama} <span class="lencana">{len(isi)}</span></div>', unsafe_allow_html=True)
                if not isi:
                    st.caption("Tidak ada. Santai dulu 🎉")
                for item in isi:
                    st.markdown(kartu_agenda(item), unsafe_allow_html=True)
        for nama in ["Nanti", "Tanpa tanggal", "Terlewat"]:
            isi = kelompok.get(nama, [])
            if isi:
                with st.expander(f"{nama} ({len(isi)})", expanded=nama == "Nanti"):
                    sub_kolom = st.columns(3)
                    for indeks, item in enumerate(isi):
                        with sub_kolom[indeks % 3]:
                            st.markdown(kartu_agenda(item), unsafe_allow_html=True)
        spam = [h for h in hasil.terklasifikasi if h.kategori == "SPAM"]
        if spam:
            baris = "".join(
                f"<li><b>{html.escape(h.cek_penipuan.modus)}</b> dari {html.escape(nama_tampil(h.pesan.pengirim))} di {html.escape(h.pesan.grup)}: "
                f"<i>{html.escape(h.pesan.teks[:90])}</i></li>" for h in spam)
            st.markdown(f'<div class="kotak-spam">{chip("SPAM")} <b>{len(spam)} pesan disaring. Jangan dibuka atau diklik.</b><ul>{baris}</ul></div>',
                        unsafe_allow_html=True)
        with st.expander("Teks ringkasan untuk dibagikan ke grup"):
            st.code(teks_ringkasan(r, hasil.agenda, acuan), language=None)

elif halaman == "Ringkasan":
    st.markdown('<p class="judul-halaman">Ringkasan</p>', unsafe_allow_html=True)
    if not hasil:
        tampilkan_kosong()
    else:
        r = hasil.ringkasan
        grup = ", ".join(r.per_grup)
        st.markdown(f'<p class="sub-halaman">{html.escape(grup)} · {format_tanggal(r.awal, False)} sampai {format_tanggal(r.akhir, False)}</p>', unsafe_allow_html=True)
        persen_obrolan = 100 - r.persen_penting
        st.markdown(f"""
<div class="sorotan"><div class="angka">{persen_obrolan:.1f}%</div>
<div><div class="teks-besar">pesan di grup kalian bukan info penting.</div>
<div class="teks-kecil">Tanpa GakKelewat, kamu harus membaca {r.total_pesan} pesan untuk menemukan {r.total_penting} info yang benar-benar penting.</div></div></div>
""", unsafe_allow_html=True)
        kolom = st.columns(4)
        for k, (angka, label, warna) in zip(kolom, [
            (r.total_pesan, "Total pesan", "#16182F"), (r.total_penting, "Pesan penting", WARNA["TUGAS"]),
            (r.total_agenda, "Agenda dibuat", WARNA["JADWAL"]), (r.total_spam, "Spam disaring", WARNA["SPAM"]),
        ]):
            k.markdown(f'<div class="metrik"><div class="angka" style="color:{warna}">{angka}</div><div class="label">{label}</div></div>', unsafe_allow_html=True)
        st.write("")
        kiri, kanan = st.columns(2)
        with kiri:
            st.markdown("**Pesan penting per kategori**")
            data = pd.DataFrame([
                {"Kategori": KATEGORI[k][1], "Kode": k, "Jumlah": sum(1 for h in hasil.penting if h.kategori == k)}
                for k in KATEGORI if k not in ("OBROLAN", "SPAM")
            ])
            grafik = alt.Chart(data).mark_bar(cornerRadiusEnd=6, size=18).encode(
                x=alt.X("Jumlah:Q", title=None, axis=alt.Axis(tickMinStep=1)),
                y=alt.Y("Kategori:N", sort="-x", title=None),
                color=alt.Color("Kode:N", scale=alt.Scale(domain=list(WARNA), range=list(WARNA.values())), legend=None),
                tooltip=["Kategori", "Jumlah"],
            ).properties(height=260)
            penuh(st.altair_chart, grafik)
        with kanan:
            st.markdown("**Jam paling ramai**")
            jam_puncak = r.jam_tersibuk
            data_jam = pd.DataFrame([{"Jam": f"{j:02d}.00", "Pesan": r.per_jam.get(j, 0), "Puncak": j == jam_puncak} for j in range(24)])
            grafik_jam = alt.Chart(data_jam).mark_bar(cornerRadiusEnd=4).encode(
                x=alt.X("Jam:N", title=None, axis=alt.Axis(labelAngle=0, values=["00.00", "06.00", "12.00", "18.00", "23.00"])),
                y=alt.Y("Pesan:Q", title=None),
                color=alt.condition("datum.Puncak", alt.value("#FFD84D"), alt.value("#D4D3DA")),
                tooltip=["Jam", "Pesan"],
            ).properties(height=260)
            penuh(st.altair_chart, grafik_jam)
            if jam_puncak is not None:
                st.caption(f"Puncaknya jam {jam_puncak:02d}.00. Pengumuman yang dikirim di jam ramai paling gampang tenggelam.")
        st.markdown("**Semua pesan penting**")
        tabel = pd.DataFrame([{
            "Dikirim": h.pesan.waktu.strftime("%d/%m %H.%M"),
            "Grup": h.pesan.grup,
            "Pengirim": nama_tampil(h.pesan.pengirim),
            "Kategori": KATEGORI[h.kategori][1],
            "Skor": h.skor_penting,
            "Waktu terbaca": format_tanggal(h.waktu.waktu, h.waktu.ada_jam) if h.waktu else "-",
            "Pesan": h.pesan.teks[:120],
        } for h in hasil.penting])
        penuh(st.dataframe, tabel, hide_index=True)

elif halaman == "Cek Pesan":
    st.markdown('<p class="judul-halaman">Cek satu pesan</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-halaman">Tempel satu pesan. GakKelewat menebak kategorinya, membaca tanggalnya, dan mengecek tanda penipuan.</p>', unsafe_allow_html=True)
    contoh = "Rapat kelompok proyek DDP besok jam 7 malam di ruang A.5.51, wajib hadir semua anggota"
    teks = st.text_area("Pesan", value=contoh, height=140)
    if st.button("Cek sekarang", type="primary") and teks.strip():
        sekarang = datetime.now()
        h = ambil_mesin().klasifikator([k.strip() for k in kata_kunci.split(",") if k.strip()]).klasifikasi(Pesan(sekarang, "Kamu", teks), sekarang)
        kiri, kanan = st.columns(2)
        with kiri:
            st.markdown(f"**Kategori** &nbsp; {chip(h.kategori)}", unsafe_allow_html=True)
            st.progress(h.skor_penting / 100, text=f"Skor penting {h.skor_penting}/100 · {'masuk agenda' if h.penting else 'tidak masuk agenda'}")
            if h.waktu:
                st.markdown(f"**Waktu terbaca:** {format_tanggal(h.waktu.waktu, h.waktu.ada_jam, sekarang)} &nbsp;·&nbsp; dari kata *\"{html.escape(h.waktu.potongan)}\"*")
            else:
                st.markdown("**Waktu terbaca:** tidak ada")
            for alasan in h.alasan:
                st.markdown(f"- {alasan}")
            peluang = pd.DataFrame([{"Kategori": KATEGORI[k][1], "Peluang": round(v * 100, 1)} for k, v in sorted(h.peluang.items(), key=lambda x: -x[1])])
            penuh(st.dataframe, peluang, hide_index=True)
        with kanan:
            cek = h.cek_penipuan
            if cek:
                warna = WARNA_TINGKAT[cek.tingkat]
                st.markdown(f'<div class="kartu" style="border-left:6px solid {warna}"><div class="judul-kartu" style="color:{warna}">{cek.emoji} {cek.tingkat} ({cek.skor}/100)</div>'
                            f'<div class="meta">{html.escape(cek.judul)} · Modus: {html.escape(cek.modus)}</div></div>', unsafe_allow_html=True)
                st.markdown("**Kenapa?**")
                for a in cek.alasan:
                    st.markdown(f"- {a}")
                st.markdown("**Saran**")
                for s in cek.saran:
                    st.markdown(f"- {s}")
            else:
                st.info("Pesan terlalu pendek untuk dicek penipuan.")

else:
    st.markdown('<p class="judul-halaman">Tentang GakKelewat</p>', unsafe_allow_html=True)
    st.markdown("""
**Masalahnya.** Mahasiswa ikut banyak grup: angkatan, kelas, kepanitiaan, organisasi. Dalam seminggu bisa ada ratusan pesan,
tapi yang benar-benar penting cuma segelintir. Deadline, kuliah pengganti, dan oprec gampang tenggelam di antara obrolan dan stiker.

**Cara kerjanya.**
1. **Pembaca chat** mengubah file export WhatsApp (Android dan iPhone), JSON Telegram, atau teks tempelan menjadi daftar pesan.
2. **Klasifikasi** memakai Naive Bayes buatan sendiri ditambah kata sinyal untuk menebak kategori pesan.
3. **Pembaca tanggal** memahami bahasa santai: *besok jam 7 malam*, *Jumat depan*, *lusa*, *ba'da isya*, *21/12 jam 13.00*.
4. **Detektor penipuan** menggabungkan aturan modus, pemeriksa link palsu, dan Naive Bayes kedua.
5. **Agenda** dibuat dari pesan penting, pengingat yang berulang digabung jadi satu.
6. Hasilnya tampil di web ini, dikirim bot Telegram tiap pagi, dan bisa diunduh sebagai kalender .ics.
""")
    st.markdown(f"Desain antarmuka: [Figma]({LINK_FIGMA}) · Diagram arsitektur: [FigJam]({LINK_ARSITEKTUR})")
    st.markdown("**Seberapa akurat?** (validasi silang 5 lipatan pada dataset buatan tim)")
    kategori, penipuan, tanggal = hasil_evaluasi()
    kolom = st.columns(3)
    kolom[0].metric("Penting vs obrolan", f"{kategori['Penting vs obrolan']['akurasi']:.1%}")
    kolom[1].metric("Deteksi penipuan (F1)", f"{penipuan['Gabungan (dipakai aplikasi)']['f1']:.1%}")
    kolom[2].metric("Pembaca tanggal", f"{tanggal[0]:.1%}", help=f"{tanggal[1]} kasus uji")
    st.caption(f"Ketepatan menebak 7 kategori: {kategori['Naive Bayes + kata sinyal']['akurasi']:.1%}. Dataset masih kecil, jadi angka di chat sungguhan bisa lebih rendah.")
    st.markdown("""
**Privasi.** File diproses di memori saat itu juga. Web ini tidak menyimpan teks chat. Bot Telegram hanya menyimpan agenda
(judul dan cuplikan pendek pesan penting), bukan seluruh obrolan.

**Batasan.** WhatsApp tidak menyediakan bot gratis resmi, jadi grup WhatsApp dibaca lewat file export. Pembaca tanggal belum
paham angka yang ditulis dengan huruf (*dua hari lagi*). Hasil tetap perlu dicek, terutama untuk deadline penting.
""")
