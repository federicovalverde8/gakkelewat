from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
FOLDER_DATA = FOLDER_PROYEK / "data"
DATASET_PESAN_GRUP = FOLDER_DATA / "dataset_pesan_grup.csv"
DATASET_PENIPUAN = FOLDER_DATA / "dataset_penipuan.csv"
DOMAIN_RESMI = FOLDER_DATA / "domain_resmi.json"
DATABASE = FOLDER_DATA / "gakkelewat.db"
FOLDER_CONTOH = FOLDER_DATA / "contoh"
