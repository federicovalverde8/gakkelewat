import csv
import random
from collections import Counter
from datetime import datetime

from .jalur import FOLDER_DATA
from .klasifikasi import KlasifikasiPesan, latih_model_grup, muat_dataset_grup
from .penipuan.detektor import AMAN, DetektorPenipuan, latih_model_penipuan, muat_dataset_penipuan
from .penipuan.tautan import PemeriksaTautan
from .waktu import waktu_utama

PATH_UJI_TANGGAL = FOLDER_DATA / "uji_tanggal.csv"


def bagi_lipatan(jumlah, k=5, seed=42):
    indeks = list(range(jumlah))
    random.Random(seed).shuffle(indeks)
    return [indeks[i::k] for i in range(k)]


def metrik_biner(asli, tebakan, positif):
    tp = sum(a == positif and t == positif for a, t in zip(asli, tebakan))
    fp = sum(a != positif and t == positif for a, t in zip(asli, tebakan))
    fn = sum(a == positif and t != positif for a, t in zip(asli, tebakan))
    benar = sum(a == t for a, t in zip(asli, tebakan))
    presisi = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * presisi * recall / (presisi + recall) if presisi + recall else 0.0
    return {"akurasi": benar / len(asli), "presisi": presisi, "recall": recall, "f1": f1}


def f1_makro(asli, tebakan):
    label = sorted(set(asli))
    return sum(metrik_biner(asli, tebakan, l)["f1"] for l in label) / len(label)


def evaluasi_kategori(k=5):
    daftar_teks, daftar_label = muat_dataset_grup()
    asli, hanya_nb, gabungan = [], [], []
    salah = Counter()
    for uji in bagi_lipatan(len(daftar_teks), k):
        set_uji = set(uji)
        latih = [i for i in range(len(daftar_teks)) if i not in set_uji]
        model = latih_model_grup([daftar_teks[i] for i in latih], [daftar_label[i] for i in latih])
        klasifikator = KlasifikasiPesan(model=model, detektor=object())
        for i in uji:
            peluang = klasifikator.peluang_kategori(daftar_teks[i])
            asli.append(daftar_label[i])
            hanya_nb.append(model.prediksi(daftar_teks[i]))
            tebakan = max(peluang, key=peluang.get)
            gabungan.append(tebakan)
            if tebakan != daftar_label[i]:
                salah[(daftar_label[i], tebakan)] += 1
    biner = lambda daftar: ["OBROLAN" if x == "OBROLAN" else "PENTING" for x in daftar]
    return {
        "Naive Bayes saja": {"akurasi": sum(a == t for a, t in zip(asli, hanya_nb)) / len(asli), "f1_makro": f1_makro(asli, hanya_nb)},
        "Naive Bayes + kata sinyal": {"akurasi": sum(a == t for a, t in zip(asli, gabungan)) / len(asli), "f1_makro": f1_makro(asli, gabungan)},
        "Penting vs obrolan": metrik_biner(biner(asli), biner(gabungan), "PENTING"),
    }, salah


def evaluasi_penipuan(k=5):
    daftar_teks, daftar_label = muat_dataset_penipuan()
    pemeriksa_tautan = PemeriksaTautan()
    asli, aturan, nb, gabungan = [], [], [], []
    for uji in bagi_lipatan(len(daftar_teks), k):
        set_uji = set(uji)
        latih = [i for i in range(len(daftar_teks)) if i not in set_uji]
        model = latih_model_penipuan([daftar_teks[i] for i in latih], [daftar_label[i] for i in latih])
        detektor = DetektorPenipuan(model=model, pemeriksa_tautan=pemeriksa_tautan)
        for i in uji:
            hasil = detektor.periksa(daftar_teks[i])
            bukti = 1 - (1 - hasil.skor_aturan) * (1 - hasil.skor_tautan)
            asli.append(daftar_label[i])
            aturan.append("penipuan" if bukti >= 0.35 else "aman")
            nb.append(model.prediksi(daftar_teks[i]))
            gabungan.append("penipuan" if hasil.tingkat != AMAN else "aman")
    return {
        "Aturan + cek link saja": metrik_biner(asli, aturan, "penipuan"),
        "Naive Bayes saja": metrik_biner(asli, nb, "penipuan"),
        "Gabungan (dipakai aplikasi)": metrik_biner(asli, gabungan, "penipuan"),
    }


def _sama(hasil, harapan):
    if harapan == "-":
        return hasil is None
    if hasil is None:
        return False
    if "T" in harapan:
        return hasil.ada_jam and hasil.waktu == datetime.fromisoformat(harapan)
    return hasil.waktu.date().isoformat() == harapan


def evaluasi_tanggal(path=PATH_UJI_TANGGAL):
    with open(path, encoding="utf-8", newline="") as berkas:
        kasus = list(csv.DictReader(berkas))
    gagal = []
    for baris in kasus:
        hasil = waktu_utama(baris["teks"], datetime.fromisoformat(baris["acuan"]), utamakan_tenggat=True)
        if not _sama(hasil, baris["harapan"]):
            gagal.append((baris["teks"], baris["harapan"], hasil.waktu.isoformat(timespec="minutes") if hasil else "-"))
    return (len(kasus) - len(gagal)) / len(kasus), len(kasus), gagal


def cetak_semua():
    print("1) Klasifikasi kategori pesan grup (validasi silang 5 lipatan)")
    hasil, salah = evaluasi_kategori()
    for nama in ("Naive Bayes saja", "Naive Bayes + kata sinyal"):
        m = hasil[nama]
        print(f"   {nama:28} akurasi {m['akurasi']:6.1%}   F1 makro {m['f1_makro']:6.1%}")
    m = hasil["Penting vs obrolan"]
    print(f"   {'Penting vs obrolan saja':28} akurasi {m['akurasi']:6.1%}   recall pesan penting {m['recall']:6.1%}")
    if salah:
        print("   Salah tebak paling sering:", ", ".join(f"{a}->{t} ({n})" for (a, t), n in salah.most_common(4)))

    print("\n2) Deteksi penipuan (validasi silang 5 lipatan)")
    for nama, m in evaluasi_penipuan().items():
        print(f"   {nama:28} akurasi {m['akurasi']:6.1%}   presisi {m['presisi']:6.1%}   recall {m['recall']:6.1%}   F1 {m['f1']:6.1%}")

    akurasi, jumlah, gagal = evaluasi_tanggal()
    print(f"\n3) Pembaca tanggal bahasa Indonesia: {akurasi:.1%} benar dari {jumlah} kasus uji")
    for teks, harapan, dapat in gagal:
        print(f"   gagal: \"{teks}\" -> harusnya {harapan}, terbaca {dapat}")


if __name__ == "__main__":
    cetak_semua()
