import ipaddress
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from ..jalur import DOMAIN_RESMI

POLA_URL_LENGKAP = re.compile(r"(?:https?://|www\.)[^\s<>\"']+")
POLA_DOMAIN_POLOS = re.compile(r"(?<![@\w.-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,})(/[^\s<>\"']*)?")
TANDA_BACA_UJUNG = ".,;:!?)]}'\""

TLD_DIKENAL = {
    "com", "id", "net", "org", "info", "xyz", "top", "icu", "buzz", "click", "link", "site",
    "online", "shop", "store", "vip", "live", "cc", "tk", "ml", "ga", "cf", "gq", "me", "ly",
    "io", "app", "co", "biz", "pro", "club", "fun", "space", "website", "asia", "cloud",
    "digital", "world", "life", "today", "win", "bid", "loan", "work", "rest", "sbs", "cfd",
    "lol", "monster", "pw", "uk", "my", "sg", "to", "gl", "gd", "gy", "at", "ee", "be", "tv",
}
TLD_MURAH = {
    "xyz", "top", "icu", "buzz", "click", "link", "site", "online", "vip", "live", "cc", "tk",
    "ml", "ga", "cf", "gq", "club", "fun", "space", "website", "win", "bid", "loan", "work",
    "rest", "sbs", "cfd", "lol", "monster", "pw", "shop",
}
AKHIRAN_DUA_TINGKAT = {
    "co.id", "ac.id", "go.id", "or.id", "web.id", "my.id", "sch.id", "biz.id", "net.id",
    "mil.id", "desa.id", "ponpes.id", "co.uk", "com.sg", "com.my",
}
PEMENDEK_LINK = {
    "bit.ly", "s.id", "tinyurl.com", "cutt.ly", "shorturl.at", "rb.gy", "t.ly", "is.gd",
    "ow.ly", "tiny.cc", "v.gd", "shorturl.asia", "lnkd.in", "heylink.me", "bitly.ws", "t.co",
}
KATA_PANCINGAN = {
    "login", "masuk", "verifikasi", "verify", "update", "hadiah", "klaim", "claim", "bonus",
    "promo", "undian", "gratis", "aktivasi", "blokir", "secure", "akun", "account", "reward",
    "poin", "tarif", "cek-resi", "lacak",
}
IMBUHAN_MEREK = {
    "klik", "my", "m", "mobile", "login", "promo", "hadiah", "id", "co", "online", "official",
    "resmi", "cs", "care", "help", "app", "web", "ku", "update", "verif", "verifikasi",
    "bonus", "poin", "point", "info", "layanan", "pusat", "net", "secure",
}
PETA_HOMOGLIF = [("rn", "m"), ("vv", "w"), ("0", "o"), ("1", "l"), ("3", "e"), ("5", "s")]


@dataclass
class HasilTautan:
    url: str
    host: str
    domain: str
    skor: int = 0
    alasan: list = field(default_factory=list)
    resmi: bool = False
    merek_resmi: str = ""
    kritis: bool = False

    @property
    def tingkat(self):
        if self.resmi:
            return "Resmi"
        if self.skor >= 60:
            return "Berbahaya"
        if self.skor >= 25:
            return "Mencurigakan"
        return "Tidak dikenal"


def muat_domain_resmi(path=None):
    path = Path(path) if path else DOMAIN_RESMI
    with open(path, encoding="utf-8") as berkas:
        return json.load(berkas)


def jarak_levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    baris_sebelum = list(range(len(b) + 1))
    for i, huruf_a in enumerate(a, start=1):
        baris_kini = [i]
        for j, huruf_b in enumerate(b, start=1):
            hapus = baris_sebelum[j] + 1
            sisip = baris_kini[j - 1] + 1
            ganti = baris_sebelum[j - 1] + (huruf_a != huruf_b)
            baris_kini.append(min(hapus, sisip, ganti))
        baris_sebelum = baris_kini
    return baris_sebelum[-1]


def domain_utama(host):
    label = host.split(".")
    if len(label) >= 3 and ".".join(label[-2:]) in AKHIRAN_DUA_TINGKAT:
        return ".".join(label[-3:])
    return ".".join(label[-2:])


def ratakan_homoglif(teks):
    for asal, ganti in PETA_HOMOGLIF:
        teks = teks.replace(asal, ganti)
    return teks


def _rapikan_url(url):
    return url.rstrip(TANDA_BACA_UJUNG)


def ekstrak_tautan(teks):
    teks = unicodedata.normalize("NFKC", teks or "").lower()
    teks = re.sub(r"[​-‏⁠-⁤﻿]", "", teks)
    hasil = []
    rentang_terpakai = []
    for cocok in POLA_URL_LENGKAP.finditer(teks):
        hasil.append(_rapikan_url(cocok.group(0)))
        rentang_terpakai.append(cocok.span())
    for cocok in POLA_DOMAIN_POLOS.finditer(teks):
        awal, akhir = cocok.span()
        if any(a <= awal < b for a, b in rentang_terpakai):
            continue
        host = cocok.group(1)
        if host.rsplit(".", 1)[-1] not in TLD_DIKENAL:
            continue
        hasil.append(_rapikan_url(cocok.group(0)))
    return list(dict.fromkeys(hasil))


class PemeriksaTautan:
    def __init__(self, domain_resmi=None):
        self.domain_resmi = domain_resmi if domain_resmi is not None else muat_domain_resmi()
        self.daftar_resmi = []
        self.kata_merek = []
        for merek, info in self.domain_resmi.items():
            for domain in info["domain"]:
                self.daftar_resmi.append((domain, merek))
            for kata in info["kata"]:
                self.kata_merek.append((kata, merek))
        self.kata_merek.sort(key=lambda pasangan: len(pasangan[0]), reverse=True)
        self.inti_resmi = {}
        for domain, merek in self.daftar_resmi:
            inti = domain_utama(domain).split(".")[0]
            self.inti_resmi.setdefault(inti, (domain, merek))

    def cari_merek_resmi(self, host):
        for domain, merek in self.daftar_resmi:
            if host == domain or host.endswith("." + domain):
                return merek
        return ""

    def _domain_resmi_merek(self, merek):
        return ", ".join(self.domain_resmi[merek]["domain"])

    def _token_cocok_merek(self, token, kata):
        if token == kata:
            return True
        if len(kata) <= 4:
            if token.startswith(kata) and token[len(kata):].isdigit():
                return True
            return any(token == imbuhan + kata or token == kata + imbuhan for imbuhan in IMBUHAN_MEREK)
        return (token.startswith(kata) or token.endswith(kata)) and len(token) <= len(kata) + 8

    def cari_merek_tiruan(self, host):
        domain = domain_utama(host)
        akhiran = domain.split(".", 1)[1] if "." in domain else ""
        bagian_nama = host[: len(host) - len(akhiran)].strip(".") if akhiran else host
        token = [t for t in re.split(r"[.\-_]", bagian_nama) if t]
        for kata, merek in self.kata_merek:
            if any(self._token_cocok_merek(t, kata) for t in token):
                return merek
        return ""

    def cari_salah_ketik(self, host):
        domain = domain_utama(host)
        inti = domain.split(".")[0]
        if len(inti) < 5:
            return None
        inti_rata = ratakan_homoglif(inti)
        for inti_asli, (domain_asli, merek) in self.inti_resmi.items():
            if len(inti_asli) < 5 or inti == inti_asli:
                continue
            if inti_rata == inti_asli:
                return domain_asli, merek
            batas = 1 if len(inti_asli) <= 6 else 2
            if abs(len(inti_rata) - len(inti_asli)) <= batas and 0 < jarak_levenshtein(inti_rata, inti_asli) <= batas:
                return domain_asli, merek
        return None

    def cari_akhiran_beda(self, host):
        inti = domain_utama(host).split(".")[0]
        if inti in self.inti_resmi:
            return self.inti_resmi[inti]
        return None

    def periksa(self, url):
        url_lengkap = url if re.match(r"^[a-z]+://", url) else "http://" + url
        bagian = urlsplit(url_lengkap)
        lokasi = bagian.netloc
        ada_at = "@" in lokasi
        host = lokasi.rsplit("@", 1)[-1].split(":")[0].strip(".")
        hasil = HasilTautan(url=url, host=host, domain=domain_utama(host))

        merek = self.cari_merek_resmi(host)
        if merek and not ada_at:
            hasil.resmi = True
            hasil.merek_resmi = merek
            hasil.alasan.append(f"Domain resmi {merek}.")
            if bagian.path.lower().endswith(".apk"):
                hasil.skor = 40
                hasil.alasan.append("Tetap hati-hati: link ini mengunduh file aplikasi .apk.")
            return hasil

        def tambah(poin, alasan, kritis=False):
            hasil.skor += poin
            hasil.alasan.append(alasan)
            hasil.kritis = hasil.kritis or kritis

        if ada_at:
            tambah(35, "Ada tanda @ di alamat link. Ini trik untuk menyamarkan tujuan asli.", True)
        try:
            ipaddress.ip_address(host)
            tambah(35, "Link memakai alamat IP, bukan nama situs. Situs resmi hampir tidak pernah begini.")
        except ValueError:
            pass
        if "xn--" in host:
            tambah(30, "Nama situs memakai huruf asing yang mirip huruf biasa (punycode).", True)
        if host in PEMENDEK_LINK:
            tambah(25, "Link disingkat, jadi tujuan aslinya tersembunyi.")
        if bagian.path.lower().endswith(".apk"):
            tambah(50, "Link ini mengunduh file aplikasi .apk.", True)

        merek_tiruan = self.cari_merek_tiruan(host)
        salah_ketik = self.cari_salah_ketik(host)
        akhiran_beda = self.cari_akhiran_beda(host)
        if salah_ketik:
            domain_asli, merek_asli = salah_ketik
            tambah(50, f"Nama situs mirip sekali dengan {domain_asli} milik {merek_asli}, kemungkinan situs tiruan.", True)
        elif merek_tiruan:
            tambah(45, f"Memakai nama {merek_tiruan}, padahal situs resminya {self._domain_resmi_merek(merek_tiruan)}.", True)
        elif akhiran_beda:
            domain_asli, merek_asli = akhiran_beda
            tambah(30, f"Namanya sama dengan {merek_asli}, tapi akhiran situsnya bukan yang resmi ({domain_asli}).", True)

        tld = host.rsplit(".", 1)[-1]
        if tld in TLD_MURAH:
            tambah(15, f"Akhiran .{tld} murah dan sering dipakai situs penipuan.")
        teks_url = (host + bagian.path).lower()
        if any(kata in teks_url for kata in KATA_PANCINGAN):
            tambah(10, "Alamatnya berisi kata pancingan seperti login, hadiah, atau verifikasi.")
        if host.count("-") >= 2 or host.count(".") >= 4:
            tambah(10, "Nama situsnya panjang dan berbelit, ciri umum situs palsu.")
        if bagian.scheme == "http" and url.startswith("http://"):
            tambah(5, "Koneksi tidak aman (http, bukan https).")

        hasil.skor = min(hasil.skor, 100)
        return hasil

    def periksa_teks(self, teks):
        return [self.periksa(url) for url in ekstrak_tautan(teks)]
