import pytest

from gakkelewat.penipuan.detektor import AMAN, BAHAYA, DetektorPenipuan
from gakkelewat.penipuan.tautan import PemeriksaTautan, ekstrak_tautan, jarak_levenshtein


@pytest.fixture(scope="module")
def detektor():
    return DetektorPenipuan()


@pytest.fixture(scope="module")
def pemeriksa():
    return PemeriksaTautan()


def test_levenshtein():
    assert jarak_levenshtein("tokopedia", "tokopedla") == 1
    assert jarak_levenshtein("kitten", "sitting") == 3


def test_ekstrak_tautan_tanpa_email_dan_nama_file():
    hasil = ekstrak_tautan("cek bit.ly/abc dan https://shopee.co.id/x, email cs@bca.co.id, file foto.apk")
    assert hasil == ["https://shopee.co.id/x", "bit.ly/abc"]


def test_domain_resmi_aman(pemeriksa):
    assert pemeriksa.periksa("https://www.klikbca.com/login").resmi


def test_domain_tiruan_dan_salah_ketik(pemeriksa):
    assert pemeriksa.periksa("bca-verifikasi-akun.xyz").kritis
    assert pemeriksa.periksa("tokopedla.com").kritis
    assert pemeriksa.periksa("http://103.45.67.89/lacak").skor >= 35


def test_apk_bahaya(detektor):
    assert detektor.periksa("Lihat Foto Paket.apk").tingkat == BAHAYA


def test_minta_otp_bahaya_tapi_sms_otp_resmi_tidak(detektor):
    assert detektor.periksa("Mohon sebutkan kode OTP yang barusan masuk untuk membatalkan transaksi").tingkat == BAHAYA
    assert detektor.periksa("Kode OTP Anda 482913. JANGAN BERIKAN kode ini kepada siapa pun.").tingkat != BAHAYA


def test_pesan_biasa_aman(detektor):
    assert detektor.periksa("Ma, aku udah sampai kos ya, besok kuliah pagi").tingkat == AMAN


@pytest.mark.parametrize("url, alasan", [
    ("http://login@bca-verifikasi.xyz/akun", "tanda @"),
    ("https://xn--tokpedia-9ya.com/promo", "punycode"),
    ("https://drive-share.site/Undangan_Pernikahan.apk", ".apk"),
])
def test_ciri_link_berbahaya(pemeriksa, url, alasan):
    hasil = pemeriksa.periksa(url)
    assert any(alasan in a for a in hasil.alasan)
    assert hasil.skor >= 30
