from gakkelewat.evaluasi import bagi_lipatan, cetak_semua, evaluasi_kategori, evaluasi_penipuan, evaluasi_tanggal, f1_makro, metrik_biner


def test_bagi_lipatan_membagi_semua_indeks_tanpa_dobel():
    lipatan = bagi_lipatan(23, k=5)
    semua = [i for isi in lipatan for i in isi]
    assert len(lipatan) == 5
    assert sorted(semua) == list(range(23))
    assert bagi_lipatan(23, k=5) == lipatan


def test_metrik_biner_dihitung_manual():
    asli = ["penipuan", "penipuan", "aman", "aman"]
    tebakan = ["penipuan", "aman", "penipuan", "aman"]
    m = metrik_biner(asli, tebakan, "penipuan")
    assert m == {"akurasi": 0.5, "presisi": 0.5, "recall": 0.5, "f1": 0.5}
    assert metrik_biner(["aman"], ["aman"], "penipuan")["f1"] == 0.0


def test_f1_makro_rata_rata_tiap_label():
    assert f1_makro(["A", "B"], ["A", "B"]) == 1.0
    assert f1_makro(["A", "B"], ["A", "A"]) == (2 / 3 + 0) / 2


def test_evaluasi_kategori_lebih_baik_dari_tebakan_acak():
    hasil, salah = evaluasi_kategori()
    assert hasil["Naive Bayes + kata sinyal"]["akurasi"] >= hasil["Naive Bayes saja"]["akurasi"]
    assert hasil["Penting vs obrolan"]["recall"] > 0.9
    assert all(isinstance(k, tuple) for k in salah)


def test_evaluasi_penipuan_dan_tanggal():
    hasil = evaluasi_penipuan()
    assert hasil["Gabungan (dipakai aplikasi)"]["f1"] > 0.85
    akurasi, jumlah, gagal = evaluasi_tanggal()
    assert jumlah >= 40 and akurasi > 0.9 and len(gagal) == round(jumlah * (1 - akurasi))


def test_cetak_semua(capsys):
    cetak_semua()
    keluaran = capsys.readouterr().out
    assert "Klasifikasi kategori" in keluaran and "Deteksi penipuan" in keluaran and "Pembaca tanggal" in keluaran
