import re
import unicodedata

KARAKTER_TAK_TERLIHAT = re.compile(r"[​-‏⁠-⁤﻿­]")
HURUF_TERPISAH = re.compile(r"(?<![a-z0-9])(?:[a-z0-9] ){3,}[a-z0-9](?![a-z0-9])")
HURUF_BERULANG = re.compile(r"([a-vx-z])\1{2,}")
TOKEN_CAMPURAN = re.compile(r"\b[a-z][a-z0-9@$]*\d[a-z0-9@$]*\b")
SPASI_BERLEBIH = re.compile(r"[ \t]+")

PETA_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s"})

POLA_TAUTAN = re.compile(r"https?://\S+|www\.\S+")
POLA_UANG = re.compile(r"\brp\.?\s?\d[\d.,]*(?:\s?(?:rb|ribu|jt|juta|k)\b)?")
POLA_TELEPON = re.compile(r"(?:\+62|\b62|\b0)8\d[\d\s-]{6,12}\d")
POLA_PERSEN = re.compile(r"\d+(?:[.,]\d+)?\s?%")
POLA_ANGKA = re.compile(r"\d+")
POLA_KATA = re.compile(r"[a-z]+")

KATA_UMUM = {
    "yang", "dan", "di", "ke", "dari", "ini", "itu", "untuk", "utk", "dengan", "dgn", "ada",
    "akan", "pada", "juga", "atau", "karena", "krn", "jadi", "kalau", "kalo", "klo", "sudah",
    "udah", "sdh", "bisa", "saja", "aja", "sih", "dong", "deh", "nih", "ya", "yg", "tp",
    "tapi", "lagi", "lg", "sama", "kita", "kami", "dia", "mereka", "nya", "pun", "lah",
    "kah", "oleh", "dalam", "agar", "supaya", "bahwa", "the", "and", "to", "of", "is",
}


UANG_RUPIAH = re.compile(r"rp\d.*")


def _rapikan_leet(cocok):
    kata = cocok.group(0)
    if UANG_RUPIAH.fullmatch(kata):
        return kata
    jumlah_angka = sum(ch.isdigit() for ch in kata)
    jumlah_huruf = sum(ch.isalpha() for ch in kata)
    if jumlah_angka > jumlah_huruf:
        return kata
    hasil = kata.translate(PETA_LEET)
    return hasil if hasil.isalpha() else kata


def _gabung_huruf_terpisah(cocok):
    return cocok.group(0).replace(" ", "")


def bersihkan(teks):
    teks = unicodedata.normalize("NFKC", teks or "")
    teks = KARAKTER_TAK_TERLIHAT.sub("", teks)
    teks = teks.lower()
    teks = SPASI_BERLEBIH.sub(" ", teks)
    teks = HURUF_TERPISAH.sub(_gabung_huruf_terpisah, teks)
    teks = HURUF_BERULANG.sub(r"\1", teks)
    teks = TOKEN_CAMPURAN.sub(_rapikan_leet, teks)
    return teks.strip()


def tokenisasi(teks):
    teks = bersihkan(teks)
    teks = POLA_TAUTAN.sub(" tkntautan ", teks)
    teks = POLA_UANG.sub(" tknuang ", teks)
    teks = POLA_TELEPON.sub(" tkntelepon ", teks)
    teks = POLA_PERSEN.sub(" tknpersen ", teks)
    teks = POLA_ANGKA.sub(" tknangka ", teks)
    return [kata for kata in POLA_KATA.findall(teks) if len(kata) > 1 and kata not in KATA_UMUM]
