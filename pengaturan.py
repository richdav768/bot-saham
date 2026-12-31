"""Semua angka Bot Saham ada di sini.

Bagian "SUDAH DISEPAKATI" mengikuti spesifikasi yang disetujui pada 31 Desember 2026.
Jangan diubah kecuali memang ingin mengganti aturannya.
"""
import os

NAMA = "Bot Saham"

# ================================================================ SUDAH DISEPAKATI
# Alasan beli dan kondisi jual
ALASAN_MAKS = 3                 # maksimal 3 alasan beli yang terukur, plus 1 kondisi jual
MELESET_BERUNTUN = 2            # 1 kuartal meleset = PERLU DICEK, 2 kuartal berturut-turut = ALASAN RUSAK
                                # (meleset di laporan tahunan langsung ALASAN RUSAK)

# Notif
SENYAP_MAKS = 3                 # notif tanpa suara: maksimal 3 per hari
BERBUNYI = ("rusak", "jual", "bahaya")   # alasan rusak, kondisi jual, tanda bahaya. Tidak kena batas harian.

# Batas whale, dihitung dari beli bersih dibanding volume
WHALE_TERASA = 0.10
WHALE_KUAT = 0.25

# Bandar Zombie
ZOMBIE_DIAM_BULAN = 6           # hampir tidak bertransaksi minimal 6 bulan
ZOMBIE_BELI_MIN = WHALE_TERASA  # beli bersih minimal 10% volume
ZOMBIE_HARI = 5                 # ... selama beberapa hari (5 hari bursa)
ZOMBIE_HARGA_MAKS = 10          # harga belum naik lebih dari 10%

# Rapor broker
RAPOR_BROKER_BULAN = 3          # hasil dilihat 3 bulan setelah akumulasi
BROKER_MULAI = (2025, 1)        # riwayat data broker mulai Januari 2025
BROKER_SEDIKIT = 10             # di bawah 10 kejadian: "Data masih sedikit, jangan jadi patokan"

# Rapor Bot: tepat = sahamnya tertinggal dari IHSG
RAPOR_BOT_BULAN = (6, 12)

# Kesehatan perusahaan, 5 hal
SEHAT_LABA = 5                  # laba tumbuh rata-rata minimal 5% per tahun dan tidak naik turun
SEHAT_ROE = 10                  # ROE minimal 10%
SEHAT_RUTIN = 0.8               # arus kas positif / dividen dibagi di minimal 80% tahun
SEHAT_UTANG = 1.0               # utang maksimal 1x modal
SEHAT_NPL = 3.0                 # khusus bank: kredit macet maksimal 3%
SEHAT_CAR = 14.0                # khusus bank: modal (CAR) minimal 14%

# Harga dibanding rata-rata 5 tahunnya sendiri
MURAH = 0.875                   # di bawah 87,5% rata-rata = MURAH
MAHAL = 1.125                   # di atas 112,5% rata-rata = MAHAL
LABA_TINGGI = 1.25              # khusus komoditas: laba 25% di atas rata-rata = "laba sedang tinggi"

# Jadwal (WIB)
JAM_ANTREAN = "07:00"                              # notif yang kemarin kena batas harian
JAM_BERITA = ("07:30", "11:30", "15:30", "19:00")  # berita dicek beberapa kali sehari
JAM_TUTUP = "16:45"                                # harga dan laporan keuangan, setelah bursa tutup
JAM_BROKER = "19:20"                               # data broker baru tersedia pukul 19.00
JAM_REKAP = "08:00"                                # Sabtu pagi. Rapor Bot ikut di Sabtu pertama tiap bulan.

# ================================================================ ATURAN KECIL
DIAM_PORSI = 0.005              # "hampir tidak bertransaksi" = di bawah 0,5% dari nilai transaksi bulan itu
ZOMBIE_AKTIF_HARI = 30          # lama satu Bandar Zombie tetap tampil di /zombie
ZOMBIE_ULANG_HARI = 90          # broker dan saham yang sama paling cepat dikirim lagi setelah 90 hari
BAHAYA_AKTIF_HARI = 30          # lama tanda bahaya membuat saham berstatus "perlu dicek"
BAHAYA_ULANG_HARI = 30          # tanda bahaya yang sama tidak diulang dalam 30 hari
RAGU_SELISIH = 0.05             # dua angka laba berbeda lebih dari 5% = bot tidak yakin
DATA_TELAT_HARI = 14            # laporan belum muncul 14 hari setelah batas waktu: minta angka ke kamu
BERITA_UMUR_JAM = 30            # berita yang lebih tua dari ini diabaikan
BERITA_SKALA_MIN = 3            # 1-5, hanya berita berdampak yang dikirim
BERITA_MAKS = 2                 # dari jatah 3 notif per hari, berita paling banyak 2, supaya Bandar Zombie dan PERLU DICEK kebagian
OBROLAN_JAM = 24                # percakapan /tambah yang ditinggal lebih dari 24 jam dibatalkan
TUNGGU_BALASAN = 180            # di GitHub: tetap menunggu 3 menit sejak pesan terakhir kamu
MAKS_JALAN = 600                # di GitHub: satu putaran paling lama 10 menit

# Pembanding "Deposito" di rekap: tingkat bunga penjaminan LPS untuk rupiah di bank umum,
# 4,25% per tahun (berlaku 1 Desember 2026 - 31 Januari 2027). Ubah kalau LPS menggantinya.
BUNGA_DEPOSITO = 4.25

# ================================================================ SUMBER DATA
RSS = [
    ("CNBC Indonesia", "https://www.cnbcindonesia.com/market/rss"),
    ("CNBC Indonesia", "https://www.cnbcindonesia.com/news/rss"),
    ("IDX Channel", "https://www.idxchannel.com/rss"),
    ("detikFinance", "https://finance.detik.com/rss"),
    ("ANTARA", "https://www.antaranews.com/rss/ekonomi.xml"),
]

# Seri untuk grafik di gambar berita: simbol Yahoo, nama, kata saat turun dan naik, dibalik atau tidak
SERI = {
    "rupiah": ("IDR=X", "Rupiah", "melemah", "menguat", True),
    "ihsg": ("^JKSE", "IHSG", "turun", "naik", False),
    "batubara": ("MTF=F", "Harga batu bara", "turun", "naik", False),
    "minyak": ("BZ=F", "Harga minyak", "turun", "naik", False),
    "emas": ("GC=F", "Harga emas", "turun", "naik", False),
    "tembaga": ("HG=F", "Harga tembaga", "turun", "naik", False),
    "cpo": ("CPO=F", "Harga CPO", "turun", "naik", False),
    "bunga_as": ("^TNX", "Imbal hasil obligasi AS", "turun", "naik", False),
}
SERI_MIN = 1.0                  # perubahan di bawah 1% terlalu kecil untuk dijadikan grafik

AI_ALAMAT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
AI_MODEL = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.6-flash", "gemini-3.8-flash"]
AI_JATAH = 40                   # paling banyak 40 permintaan per hari (jatah gratisnya lebih besar)

BROKER_ALAMAT = "https://api.indexalpha.id/stocks/broker-summary"
BROKER_JATAH = int(os.environ.get("BROKER_JATAH") or 5)   # paket gratis: 5 permintaan per hari = 5 saham

TELEGRAM_ALAMAT = os.environ.get("TELEGRAM_ALAMAT") or "https://api.telegram.org"
