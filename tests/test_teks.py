from gakkelewat.teks import tokenisasi


def test_nominal_rupiah_jadi_token_uang():
    assert "tknuang" in tokenisasi("iuran kas Rp10rb ya")
    assert "tknuang" in tokenisasi("transfer rp250.000 sekarang")


def test_angka_penyamaran_tetap_dirapikan():
    assert tokenisasi("SL0T G4C0R") == ["slot", "gacor"]
