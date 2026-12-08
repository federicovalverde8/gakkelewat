from gakkelewat.naive_bayes import NaiveBayes


def test_latih_prediksi_simpan_muat(tmp_path):
    model = NaiveBayes().latih(
        ["deadline tugas kamis", "kuis besok pagi", "wkwk lucu", "siap kak makasih"],
        ["TUGAS", "TUGAS", "OBROLAN", "OBROLAN"],
    )
    assert model.prediksi("deadline kuis") == "TUGAS"
    assert abs(sum(model.prediksi_peluang("halo").values()) - 1) < 1e-9
    path = tmp_path / "model.json"
    model.simpan(path)
    salinan = NaiveBayes.muat(path)
    assert salinan.prediksi_peluang("deadline kuis") == model.prediksi_peluang("deadline kuis")


def test_belajar_satu_contoh():
    model = NaiveBayes().latih(["rapat besok", "wkwk"], ["RAPAT", "OBROLAN"])
    model.latih_satu("gladi bersih", "RAPAT", bobot=3)
    assert model.prediksi("gladi bersih") == "RAPAT"
