import re
from dataclasses import dataclass, field

POLA_PERINGATAN = re.compile(
    r"\b(?:(?:jangan|jgn)\b(?!\s+(?:khawatir|takut|panik|ragu|lupa|cemas|bingung|sungkan))|tidak\s+pernah|tdk\s+pernah|tak\s+pernah|tidak\s+akan\s+pernah|waspada|"
    r"hati-hati|hati2|awas|hindari)\b"
)
BATAS_KALIMAT = re.compile(r"[.!?]\s|\n")


@dataclass
class Aturan:
    kode: str
    nama: str
    bobot: int
    pola: list
    penjelasan: str
    saran: str
    contoh: str
    kritis: bool = False
    pengecualian: list = field(default_factory=list)
    regex: list = field(init=False, repr=False)
    regex_pengecualian: list = field(init=False, repr=False)

    def __post_init__(self):
        self.regex = [re.compile(p) for p in self.pola]
        self.regex_pengecualian = [re.compile(p) for p in self.pengecualian]

    def cari(self, teks):
        if any(regex.search(teks) for regex in self.regex_pengecualian):
            return None
        for regex in self.regex:
            for cocok in regex.finditer(teks):
                if kalimat_peringatan(teks, cocok.start()):
                    continue
                return cocok.group(0)
        return None


@dataclass
class TemuanAturan:
    aturan: Aturan
    bukti: str

    @property
    def bobot(self):
        return self.aturan.bobot


def kalimat_peringatan(teks, awal):
    batas = 0
    for cocok in BATAS_KALIMAT.finditer(teks, 0, awal):
        batas = cocok.end()
    potongan = teks[max(batas, awal - 80):awal]
    return bool(POLA_PERINGATAN.search(potongan))


SEBUTAN_KELUARGA = r"(?:mama|mamah|mami|papa|papah|papi|ayah|ibu|bunda|bapak|pak|bu|om|tante|kakak|kak|adik|anak|nak|mas|mbak)"
LEMBAGA = r"(?:bank|bca|bri|bni|mandiri|bsi|dana|ovo|gopay|shopee|tokopedia|bpjs|pln|pajak|ojk|telkomsel|kantor\s+pos|whatsapp)"
KURIR = r"(?:j&t|j\s?&\s?t|jnt|jne|sicepat|anteraja|ninja|wahana|lion\s+parcel|pos\s+indonesia)"

DAFTAR_ATURAN = [
    Aturan(
        kode="FILE_APK",
        nama="File aplikasi .apk yang menyamar",
        bobot=70,
        kritis=True,
        pola=[r"\S*\.(?:apk|xapk|apks)\b"],
        penjelasan="Ada file berakhiran .apk. Itu file aplikasi Android, bukan foto, undangan, atau surat. "
        "Kalau dipasang, aplikasi ini bisa membaca SMS berisi kode OTP lalu menguras rekening.",
        saran="Jangan unduh atau pasang file .apk dari chat. Hapus pesannya lalu blokir nomornya.",
        contoh="Lihat Foto Paket.apk, Surat Undangan Pernikahan Digital.apk, Surat Tilang.apk",
        pengecualian=[r"jangan\s+(?:\w+\s+){0,3}(?:buka|unduh|download|install|instal|pasang|klik)\w*\s+(?:\S+\s+){0,4}\.?apk"],
    ),
    Aturan(
        kode="MINTA_OTP",
        nama="Meminta kode OTP",
        bobot=60,
        kritis=True,
        pola=[
            r"\b(?:kode\s+)?otp\b",
            r"kode\s+(?:verifikasi|aktivasi|konfirmasi|keamanan|unik)",
            r"kode\s+(?:6|enam|4|empat)\s*(?:digit|angka)",
            r"\b(?:kirim|sebut|beri|bagi|kasih|forward|teruskan)\w*\s+(?:\w+\s+){0,3}kode",
            r"kode\s+(?:yang\s+)?(?:masuk|dikirim|terkirim|muncul)",
        ],
        penjelasan="Pesan ini meminta kode OTP atau kode verifikasi. Kode itu adalah kunci akun. "
        "Bank, dompet digital, dan WhatsApp tidak pernah memintanya.",
        saran="Jangan pernah memberikan kode OTP ke siapa pun, termasuk yang mengaku petugas.",
        contoh="Mohon kirimkan 6 digit kode yang masuk ke SMS Bapak untuk verifikasi.",
        pengecualian=[
            r"jangan\s+(?:\w+\s+){0,3}(?:berikan|bagikan|beri|kasih|beritahu\w*|sebar\w*|share)\s+(?:\w+\s+){0,3}(?:kode|otp)",
            r"(?:tidak|tak)\s+(?:pernah|akan)\s+(?:\w+\s+){0,2}(?:meminta|minta|menanyakan)\s+(?:\w+\s+){0,3}(?:kode|otp)",
        ],
    ),
    Aturan(
        kode="DATA_RAHASIA",
        nama="Meminta data rahasia",
        bobot=55,
        kritis=True,
        pola=[
            r"\bpin\b(?!\s*(?:lokasi|loc|maps|chat|pesan|point))",
            r"\bm-?pin\b",
            r"password|kata\s*sandi",
            r"nama\s+(?:gadis\s+)?ibu\s+kandung",
            r"\bcvv\b|\bcvc\b",
            r"(?:nomor|no\.?)\s+kartu\s+(?:atm|kredit|debit)",
            r"masa\s+berlaku\s+kartu",
            r"(?:foto|kirim|upload)\s+(?:e-?)?ktp|selfie\s+(?:dengan|sama|pegang)\s+(?:e-?)?ktp",
        ],
        penjelasan="Pesan ini meminta data rahasia seperti PIN, kata sandi, nomor kartu, atau foto KTP. "
        "Data ini bisa dipakai untuk membobol rekening atau mengajukan pinjaman atas namamu.",
        saran="Jangan kirim PIN, kata sandi, nomor kartu, atau foto KTP lewat chat.",
        contoh="Untuk pembaruan data, kirimkan nomor kartu ATM, PIN, dan nama ibu kandung.",
        pengecualian=[
            r"(?:tidak|tak)\s+(?:pernah|akan)\s+(?:\w+\s+){0,2}(?:meminta|minta|menanyakan)",
            r"jangan\s+(?:\w+\s+){0,3}(?:berikan|bagikan|beritahu\w*|sebar\w*|kirim\w*)\s+(?:\w+\s+){0,3}(?:pin|password|kata\s*sandi|data)",
        ],
    ),
    Aturan(
        kode="HADIAH",
        nama="Iming-iming hadiah atau undian",
        bobot=35,
        pola=[
            r"selamat[,!]?\s+(?:\w+\s+){0,3}(?:terpilih|mendapat(?:kan)?|memenangkan|pemenang|beruntung)",
            r"pemenang\s+(?:undian|program|hadiah|giveaway|kuis)",
            r"undian\s+(?:berhadiah|resmi|program|tahunan)",
            r"(?:klaim|ambil|tukar|cairkan)\w*\s+(?:\w+\s+){0,2}hadiah",
            r"hadiah\s+(?:langsung|utama|uang|tunai|mobil|motor|rp)",
            r"cek\s*tunai",
            r"\bgiveaway\b",
        ],
        penjelasan="Pesan menjanjikan hadiah atau menang undian yang tidak pernah kamu ikuti. "
        "Biasanya ujungnya diminta bayar pajak hadiah atau biaya pengiriman.",
        saran="Undian resmi tidak pernah meminta bayaran di depan. Cek ke akun atau nomor resmi perusahaannya.",
        contoh="Selamat! Nomor Anda terpilih sebagai pemenang undian berhadiah mobil.",
    ),
    Aturan(
        kode="ANCAMAN_AKUN",
        nama="Menakut-nakuti soal akun atau tarif",
        bobot=35,
        pola=[
            r"(?:rekening|akun|kartu|atm|nomor|whatsapp|wa)\s+(?:\w+\s+){0,3}(?:akan\s+)?(?:diblokir|ditutup|dibekukan|dinonaktifkan|terblokir|suspend)",
            r"tarif\s+(?:transfer|transaksi|baru)",
            r"(?:perubahan|penyesuaian)\s+(?:tarif|biaya)",
            r"biaya\s+(?:transfer|admin(?:istrasi)?)\s+(?:\w+\s+){0,3}(?:rp|per\s*bulan|\d)",
            r"\b(?:hangus|kedaluwarsa|expired)\b",
        ],
        penjelasan="Pesan menakut-nakuti bahwa akun akan diblokir atau ada tarif baru, "
        "supaya kamu panik dan langsung menuruti perintahnya.",
        saran="Cek langsung lewat aplikasi resmi atau datang ke kantor cabang, bukan lewat link di pesan.",
        contoh="Nasabah Yth, mulai besok tarif transfer menjadi Rp150.000 per bulan. Jika tidak setuju isi formulir.",
    ),
    Aturan(
        kode="DESAKAN_WAKTU",
        nama="Desakan waktu",
        bobot=15,
        pola=[
            r"\bsegera\b",
            r"1\s*x\s*24\s*jam|\b24\s*jam\b",
            r"hari\s+ini\s+juga",
            r"batas\s+(?:waktu|akhir)",
            r"secepatnya|\bburuan\b",
            r"kesempatan\s+terakhir|terakhir\s+hari\s+ini",
            r"sebelum\s+(?:jam|pukul)",
        ],
        penjelasan="Pesan membuat kamu terburu-buru. Penipu sengaja memberi batas waktu supaya kamu tidak sempat berpikir.",
        saran="Tarik napas dulu. Pesan resmi tidak akan merugikanmu hanya karena kamu mengecek dulu.",
        contoh="Segera konfirmasi dalam 1x24 jam atau akun Anda dinonaktifkan.",
    ),
    Aturan(
        kode="MINTA_UANG",
        nama="Meminta transfer atau biaya",
        bobot=25,
        pola=[
            r"(?:tolong|mohon|bisa|bantu|minta)\s+(?:\w+\s+){0,3}(?:transfer(?:in)?|tf|kirim(?:in|kan)?\s+(?:uang|dana|duit|pulsa|saldo))",
            r"transfer\s+(?:\w+\s+){0,4}(?:ke\s+)?(?:rekening|rek\b|no\.?\s*rek|nomor\s+(?:rekening|ini)|dana\b|ovo|gopay|shopeepay)",
            r"(?:transfer|tf|dp|uang\s+muka|tanda\s+jadi)\s+(?:\S+\s+){0,3}dulu",
            r"(?:biaya|uang)\s+(?:admin|pengiriman|ongkir|pajak|asuransi|pendaftaran|registrasi|aktivasi|pencairan|jaminan|administrasi)",
            r"pajak\s+hadiah",
            r"(?:top\s*up|isi)\s+(?:saldo|pulsa)\s+(?:\w+\s+){0,2}(?:dulu|terlebih)",
        ],
        penjelasan="Pesan meminta kamu mengirim uang, pulsa, atau membayar biaya tertentu.",
        saran="Pastikan dulu lewat telepon atau bertemu langsung. Cek nomor rekening tujuan di cekrekening.id.",
        contoh="Untuk mencairkan dana, silakan transfer biaya administrasi Rp250.000 ke rekening berikut.",
    ),
    Aturan(
        kode="NGAKU_KELUARGA",
        nama="Mengaku kenalan dengan nomor atau rekening baru",
        bobot=40,
        pola=[
            rf"\bini\s+{SEBUTAN_KELUARGA}\b(?:\s+\w+){{0,3}}\s+(?:ganti|pakai|pake|pinjam)\s*(?:nomor|no\b|hp)",
            r"(?:ganti|nomor|no)\s+(?:nomor|no\.?|hp)\s*baru",
            r"(?:hp|handphone|nomor)\s+(?:\w+\s+){0,2}(?:rusak|hilang|mati|kecemplung|jatuh|dicuri)",
            rf"{SEBUTAN_KELUARGA}\s+(?:minta|butuh|perlu)\s+(?:tolong|pulsa|uang|transfer|bantuan)",
            r"jangan\s+bilang\s+(?:siapa|ke|sama|mama|papa|ayah|ibu)",
            r"(?:rekening|rek)\s+(?:\w+\s+){0,2}(?:baru|lama\s+(?:bermasalah|diblokir|error))",
        ],
        penjelasan="Pengirim mengaku keluarga atau kenalan, memakai nomor atau rekening baru, lalu biasanya minta pulsa atau uang.",
        saran="Telepon nomor lama orang tersebut atau tanya hal pribadi yang hanya dia yang tahu.",
        contoh="Nak ini mama, hp mama rusak jadi pakai nomor ini. Tolong belikan pulsa dulu ya.",
    ),
    Aturan(
        kode="BAYAR_DI_MUKA",
        nama="Jual beli dengan bayar di muka",
        bobot=30,
        pola=[
            r"(?:transfer|tf|bayar|dp)\s+(?:\S+\s+){0,4}(?:dulu|terlebih\s+dahulu)\b.{0,80}?(?:nanti|baru|setelah\s+itu)\s+(?:\S+\s+){0,3}(?:dikirim|kirim|kukirim|diantar|dikasih)",
            r"(?:kamar|stok|slot|tiket|unit)\s+(?:\w+\s+){0,2}(?:tinggal|sisa)\s+(?:1|satu)\b",
            r"harga\s+(?:miring|normal|murah\s+banget|di\s+bawah\s+pasaran)",
            r"(?:gajadi|ga\s+jadi|gak\s+jadi|nggak\s+jadi|batal)\s+(?:nonton|berangkat|pakai|dipakai)",
        ],
        penjelasan="Penjual meminta transfer dulu sebelum barang, tiket, atau kunci kamar kamu terima. "
        "Penipuan transaksi belanja adalah modus yang paling banyak dilaporkan ke Indonesia Anti-Scam Centre.",
        saran="Lihat langsung barang atau kamarnya, pakai fitur pembayaran di marketplace resmi, "
        "dan cek rekening penjual di cekrekening.id.",
        contoh="Tiket konser harga normal, aku gajadi nonton. Transfer dulu ya, nanti e-tiket aku kirim.",
    ),
    Aturan(
        kode="LOWONGAN_PALSU",
        nama="Lowongan kerja atau tugas berbayar palsu",
        bobot=35,
        pola=[
            r"kerja\s+(?:paruh\s+waktu|part\s*time|sampingan|dari\s+rumah|online)",
            r"(?:like|subscribe|follow|review|rating|ulasan)\s+(?:\w+\s+){0,3}(?:dibayar|komisi|bayaran|gaji|dapat\s+(?:rp|uang))",
            r"gaji\s+(?:\w+\s+){0,2}(?:per\s*hari|harian)",
            r"komisi\s+(?:\d|rp|hingga|sampai|per)",
            r"tugas\s+(?:sederhana|mudah|ringan)",
            r"penghasilan\s+(?:tambahan|harian)",
            r"daily\s+(?:salary|income|commission)",
            r"simple\s+task|part\s*time\s+job",
        ],
        penjelasan="Tawaran kerja yang terlalu mudah dengan bayaran tinggi. Awalnya dibayar kecil, "
        "lalu kamu diminta setor uang untuk tugas berikutnya.",
        saran="Perusahaan asli tidak merekrut lewat chat acak dan tidak meminta setoran.",
        contoh="Dibutuhkan kerja paruh waktu, cukup like video YouTube dibayar Rp50.000 per tugas.",
    ),
    Aturan(
        kode="INVESTASI_BODONG",
        nama="Investasi bodong",
        bobot=35,
        pola=[
            r"(?:profit|untung|keuntungan|cuan|return)\s+(?:\w+\s+){0,2}(?:pasti|tetap|harian|dijamin|\d+\s*%)",
            r"\d+\s*%\s+(?:per|setiap|tiap)\s+(?:hari|minggu|bulan)",
            r"modal\s+(?:kecil|receh|minim)",
            r"tanpa\s+(?:risiko|resiko|rugi)",
            r"(?:robot|bot)\s+trading",
            r"passive\s+income",
            r"(?:dijamin|pasti)\s+(?:balik\s+modal|untung|profit|cuan)",
            r"(?:gandakan|melipatgandakan)\s+(?:uang|dana|saldo)",
        ],
        penjelasan="Menjanjikan keuntungan pasti dan besar dalam waktu singkat. Investasi asli selalu punya risiko.",
        saran="Cek izin perusahaannya di situs ojk.go.id sebelum menyetor uang.",
        contoh="Modal 500 ribu, profit pasti 10% per hari tanpa risiko.",
    ),
    Aturan(
        kode="JUDI_ONLINE",
        nama="Promosi judi online",
        bobot=45,
        pola=[
            r"gacor",
            r"maxwin",
            r"\brtp\b",
            r"\btogel\b",
            r"scatter",
            r"slot\s*(?:online|88|777|terpercaya)",
            r"situs\s+(?:slot|judi)",
            r"deposit\s+(?:pulsa|via|minimal|\d)",
        ],
        penjelasan="Ini promosi judi online. Judi online ilegal di Indonesia dan banyak yang berujung kehilangan uang.",
        saran="Abaikan dan laporkan kontennya ke aduankonten.id.",
        contoh="Situs slot gacor hari ini, deposit 10rb pasti maxwin!",
    ),
    Aturan(
        kode="PINJOL_ILEGAL",
        nama="Pinjaman online ilegal",
        bobot=30,
        pola=[
            r"pinjaman\s+(?:\w+\s+){0,2}(?:cepat|kilat|tanpa\s+(?:jaminan|agunan|bi\s*checking|slik))",
            r"(?:dana|pinjaman)\s+(?:\w+\s+){0,2}cair\s+(?:dalam|hari|cepat|\d)",
            r"bunga\s+(?:0|nol)\b",
            r"tanpa\s+(?:bi\s*checking|slik|survei|survey)",
            r"limit\s+(?:pinjaman|kredit)",
        ],
        penjelasan="Tawaran pinjaman yang terlalu mudah lewat chat biasanya dari pinjol ilegal "
        "dengan bunga mencekik dan penagihan kasar.",
        saran="Hanya pinjam dari layanan yang terdaftar di OJK.",
        contoh="Butuh dana cepat? Pinjaman tanpa jaminan cair dalam 5 menit, bunga 0%.",
    ),
    Aturan(
        kode="SALAH_TRANSFER",
        nama="Modus salah transfer",
        bobot=35,
        pola=[
            r"salah\s+(?:kirim|transfer|tf|isi)\b(?!\s+(?:pesan|chat|stiker|foto|gambar|file|grup|link))",
            r"(?:tolong|mohon)\s+(?:\w+\s+){0,2}(?:kembalikan|balikin|dikembalikan)",
            r"(?:dana|uang|saldo|pulsa)\s+(?:\w+\s+){0,3}masuk\s+(?:ke\s+)?(?:rekening|nomor|akun)\s+(?:anda|kamu|bapak|ibu)",
        ],
        penjelasan="Pengirim mengaku salah transfer lalu meminta uang dikembalikan, sering ke rekening yang berbeda. "
        "Kadang uang yang masuk itu justru pinjaman atas namamu.",
        saran="Jangan kirim balik sendiri. Laporkan ke bank supaya bank yang memproses pengembaliannya.",
        contoh="Maaf kak tadi saya salah transfer 500 ribu ke rekening kakak, tolong dikembalikan ya.",
    ),
    Aturan(
        kode="NGAKU_PETUGAS",
        nama="Mengaku petugas, kurir, atau instansi",
        bobot=20,
        pola=[
            rf"(?:customer\s+service|\bcs\b|petugas|pihak|staf|admin|perwakilan|call\s+center)\s+(?:\w+\s+){{0,2}}{LEMBAGA}",
            rf"(?:kurir|ekspedisi)\s+(?:\w+\s+){{0,2}}{KURIR}",
            r"\b(?:j&t|jnt|jne|sicepat)\b",
            r"(?:resi|paket)\s+(?:\w+\s+){0,2}(?:anda|bapak|ibu|kakak|kak)\b",
            r"surat\s+(?:tilang|tagihan|pemberitahuan|panggilan)",
            r"\b(?:tilang|etle)\b",
            r"(?:tagihan|tunggakan)\s+(?:pajak|bpjs|pln|listrik)",
        ],
        penjelasan="Pengirim mengaku dari bank, kurir, polisi, atau instansi. Instansi resmi tidak mengirim pesan "
        "dari nomor pribadi tanpa centang hijau.",
        saran="Hubungi instansinya lewat nomor yang tertulis di situs atau aplikasi resminya.",
        contoh="Selamat siang, kami dari J&T Express, paket Anda tertahan. Silakan cek foto paket berikut.",
    ),
    Aturan(
        kode="AJAKAN_KLIK",
        nama="Ajakan klik link atau isi formulir",
        bobot=20,
        pola=[
            r"klik\s+(?:link|tautan|di\s*sini|disini|tombol)",
            r"(?:isi|lengkapi)\s+(?:\w+\s+){0,2}(?:data|formulir|form)\b",
            r"(?:buka|kunjungi|akses)\s+(?:link|tautan|situs)\s+(?:berikut|ini|di\s+bawah)",
        ],
        penjelasan="Pesan mengarahkan kamu untuk klik link atau mengisi formulir. Di sinilah biasanya data dicuri.",
        saran="Jangan klik. Buka sendiri aplikasi atau situs resminya kalau mau mengecek.",
        contoh="Klik link berikut dan lengkapi data Anda untuk verifikasi.",
    ),
]

KOMBINASI = Aturan(
    kode="KOMBINASI",
    nama="Mengaku pihak tertentu lalu meminta sesuatu",
    bobot=25,
    pola=[],
    penjelasan="Pengirim mengaku sebagai pihak tertentu, lalu meminta uang, kode, data, atau memasang file. "
    "Ini pola klasik rekayasa sosial.",
    saran="Semakin meyakinkan pengakuannya, semakin penting untuk mengecek langsung ke pihak aslinya.",
    contoh="Kami dari bank, mohon sebutkan kode OTP untuk membatalkan transaksi.",
)

PENGAKU = {"NGAKU_PETUGAS", "NGAKU_KELUARGA"}
PERMINTAAN = {"MINTA_UANG", "MINTA_OTP", "DATA_RAHASIA", "FILE_APK", "AJAKAN_KLIK", "BAYAR_DI_MUKA"}


def cocokkan_aturan(teks_bersih, ada_tautan_kritis=False):
    temuan = []
    for aturan in DAFTAR_ATURAN:
        bukti = aturan.cari(teks_bersih)
        if bukti:
            temuan.append(TemuanAturan(aturan, bukti.strip()))
    kode = {t.aturan.kode for t in temuan}
    if kode & PENGAKU and (kode & PERMINTAAN or ada_tautan_kritis):
        temuan.append(TemuanAturan(KOMBINASI, ""))
    temuan.sort(key=lambda t: t.bobot, reverse=True)
    return temuan


def skor_gabungan(daftar_bobot):
    sisa = 1.0
    for bobot in daftar_bobot:
        sisa *= 1 - bobot / 100
    return 1 - sisa
