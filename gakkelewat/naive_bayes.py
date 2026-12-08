import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from .teks import tokenisasi


def buat_fitur(token, pakai_bigram=True):
    fitur = list(token)
    if pakai_bigram:
        fitur += [f"{a}_{b}" for a, b in zip(token, token[1:])]
    return fitur


class NaiveBayes:
    def __init__(self, alpha=1.0, pakai_bigram=True):
        self.alpha = alpha
        self.pakai_bigram = pakai_bigram
        self.label = []
        self.jumlah_dokumen = Counter()
        self.jumlah_kata = defaultdict(Counter)
        self.total_kata = Counter()
        self.kosakata = set()

    def fitur(self, teks):
        return buat_fitur(tokenisasi(teks), self.pakai_bigram)

    def latih_satu(self, teks, label, bobot=1):
        fitur = self.fitur(teks)
        self.jumlah_dokumen[label] += bobot
        for kata in fitur:
            self.jumlah_kata[label][kata] += bobot
        self.total_kata[label] += len(fitur) * bobot
        self.kosakata.update(fitur)
        self.label = sorted(self.jumlah_dokumen)

    def latih(self, daftar_teks, daftar_label):
        for teks, label in zip(daftar_teks, daftar_label):
            self.latih_satu(teks, label)
        return self

    def _log_peluang_kata(self, kata, label):
        pembilang = self.jumlah_kata[label][kata] + self.alpha
        penyebut = self.total_kata[label] + self.alpha * len(self.kosakata)
        return math.log(pembilang / penyebut)

    def log_skor(self, teks):
        fitur = [kata for kata in self.fitur(teks) if kata in self.kosakata]
        total_dokumen = sum(self.jumlah_dokumen.values())
        skor = {}
        for label in self.label:
            nilai = math.log(self.jumlah_dokumen[label] / total_dokumen)
            for kata in fitur:
                nilai += self._log_peluang_kata(kata, label)
            skor[label] = nilai
        return skor

    @staticmethod
    def softmax(skor):
        tertinggi = max(skor.values())
        eksponen = {label: math.exp(nilai - tertinggi) for label, nilai in skor.items()}
        total = sum(eksponen.values())
        return {label: nilai / total for label, nilai in eksponen.items()}

    def prediksi_peluang(self, teks):
        return self.softmax(self.log_skor(teks))

    def prediksi(self, teks):
        peluang = self.prediksi_peluang(teks)
        return max(peluang, key=peluang.get)

    def kata_berpengaruh(self, teks, label_target, jumlah=5):
        lawan = [label for label in self.label if label != label_target]
        if not lawan or label_target not in self.label:
            return []
        pengaruh = {}
        for kata in set(tokenisasi(teks)):
            if kata.startswith("tkn") or kata not in self.kosakata:
                continue
            terbaik_lawan = max(self._log_peluang_kata(kata, label) for label in lawan)
            selisih = self._log_peluang_kata(kata, label_target) - terbaik_lawan
            if selisih > 0:
                pengaruh[kata] = selisih
        return sorted(pengaruh, key=pengaruh.get, reverse=True)[:jumlah]

    def ke_dict(self):
        return {
            "alpha": self.alpha,
            "pakai_bigram": self.pakai_bigram,
            "jumlah_dokumen": dict(self.jumlah_dokumen),
            "jumlah_kata": {label: dict(kata) for label, kata in self.jumlah_kata.items()},
        }

    @classmethod
    def dari_dict(cls, data):
        model = cls(alpha=data["alpha"], pakai_bigram=data["pakai_bigram"])
        model.jumlah_dokumen = Counter(data["jumlah_dokumen"])
        for label, kata in data["jumlah_kata"].items():
            model.jumlah_kata[label] = Counter(kata)
            model.total_kata[label] = sum(kata.values())
            model.kosakata.update(kata)
        model.label = sorted(model.jumlah_dokumen)
        return model

    def simpan(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as berkas:
            json.dump(self.ke_dict(), berkas, ensure_ascii=False)

    @classmethod
    def muat(cls, path):
        with open(path, encoding="utf-8") as berkas:
            return cls.dari_dict(json.load(berkas))
