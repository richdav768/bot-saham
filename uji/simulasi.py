"""Simulasi 13 bulan: 31 Desember 2026 sampai akhir Januari 2028, dengan bursa, berita, AI, dan Telegram tiruan.

Tiap putaran membuka catatan terkunci dari awal, persis seperti saat dijalankan GitHub.

    python uji/simulasi.py [folder untuk menyimpan semua pesan]
"""
import datetime as dt
import json
import os
import sys
import tempfile
import time

SINI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [SINI, os.path.dirname(SINI)]
from dunia import BURSA, D, Dunia, Emiten, WIB, jalur  # noqa: E402

import pemantau  # noqa: E402
import perintah  # noqa: E402
import telegram  # noqa: E402
import yahoo  # noqa: E402
from catatan import Catatan  # noqa: E402

LULUS, GAGAL = [], []


def periksa(nama, benar, ket=""):
    (LULUS if benar else GAGAL).append(nama)
    print(("  ok    " if benar else "  GAGAL ") + nama + (f"  [{ket}]" if ket and not benar else ""))


# ================================================================ dunia tiruan
w = Dunia()
M = 1e9
Q = [D(2025, 3, 31), D(2025, 6, 30), D(2025, 9, 30), D(2025, 12, 31), D(2026, 3, 31), D(2026, 6, 30), D(2026, 9, 30), D(2026, 12, 31), D(2027, 3, 31), D(2027, 6, 30), D(2027, 9, 30)]


def terbit(q):
    return D(q.year + 1, 3, 29) if q.month == 12 else q + dt.timedelta(days=29)


def isi(e, laba_q, laba_t, ekuitas, utang, jual=10, kas=1.1, tanpa=(), skala=1):
    """laba_q: laba 11 kuartal sejak Q1 2025, laba_t: laba tahunan sejak 2021 (miliar)"""
    M = 1e9 * skala
    for i, (q, x) in enumerate(zip(Q, laba_q)):
        if q not in tanpa:
            e.lapor("kuartal", q, terbit(q), x * M, abs(laba_q[0]) * jual * (1 + .02 * i) * M, (ekuitas + 15 * i) * M, utang * (ekuitas + 15 * i) * M, abs(x) * kas * M)
    for t, x in zip(range(2021, 2028), laba_t):
        n = (t - 2025) * 60 + ekuitas
        if D(t, 12, 31) not in tanpa:
            e.lapor("tahun", D(t, 12, 31), D(t + 1, 3, 29), x * M, abs(laba_t[0]) * jual * (1 + .05 * (t - 2021)) * M, n * M, utang * n * M, abs(x) * kas * M)
    return e


def dividen(per_saham, *lewat):
    return {next(d for d in BURSA if d >= D(t, 6, 14)): per_saham for t in range(2021, 2028) if t not in lewat}


stabil = [36, 37, 38, 41, 40, 42, 43, 47, 46, 48, 50]
w.emiten["ABCD"] = isi(Emiten(jalur(1100, {D(2023, 1, 2): 1300, D(2026, 12, 31): 1600, D(2027, 7, 29): 1750, D(2028, 1, 31): 1500}, benih=1), dividen=dividen(40)),
                       [36, 37, 38, 41, 40, 42, 43, 47, 41.6, 43.3, 50], [100, 111, 123, 136, 152, 172], 900, .8)
w.emiten["EFGH"] = isi(Emiten(jalur(500, {D(2025, 12, 31): 500, D(2026, 3, 2): 610, D(2026, 6, 30): 427, D(2027, 1, 29): 430, D(2027, 2, 12): 447, D(2028, 1, 31): 520}, .004, 2), 3e6,
                              sektor="Industrials", industri="Specialty Industrial Machinery", dividen=dividen(10)), stabil, [100, 111, 123, 136, 152, 172], 900, .6)
w.emiten["IJKL"] = isi(Emiten(jalur(2000, {D(2026, 12, 31): 2500}, benih=3), sektor="Healthcare", industri="Drug Manufacturers - General", dividen=dividen(30)),
                       stabil, [100, 111, 123, 136, 152, 172], 900, .4)
w.emiten["IJKL"].kuartal[D(2027, 3, 31)][1]["BasicEPS"] = 39.0          # laba 46 miliar, tapi laba per sahamnya berarti 39 miliar
w.emiten["MNOP"] = isi(Emiten(jalur(300, {D(2026, 12, 31): 250}, benih=4), sektor="Real Estate", industri="Real Estate - Development"), stabil, [100, 111, 123, 136, 152, 172], 900, .9)
w.emiten["NOPQ"] = isi(Emiten(jalur(800, {D(2026, 12, 31): 900, D(2027, 9, 30): 650}, benih=5), sektor="Industrials", industri="Engineering & Construction", dividen=dividen(8)),
                       stabil, [100, 111, 123, 136, 152, 172], 900, 1.8)
for q in Q[7:]:
    w.emiten["NOPQ"].kuartal[q][1].update(TotalLiabilitiesNetMinorityInterest=4.6e12, TotalEquityGrossMinorityInterest=2e12, StockholdersEquity=2e12)
w.emiten["NOPQ"].tahun[D(2026, 12, 31)][1].update(TotalLiabilitiesNetMinorityInterest=4.6e12, TotalEquityGrossMinorityInterest=2e12, StockholdersEquity=2e12)
w.emiten["PTBA"] = isi(Emiten(jalur(2200, {D(2026, 12, 31): 2900}, benih=6), sektor="Energy", industri="Thermal Coal", dividen=dividen(200)),
                       [30, 32, 35, 43, 50, 55, 60, 65, 60, 58, 55], [180, 120, 90, 100, 140, 230], 800, .3)
w.emiten["BBCA"] = isi(Emiten(jalur(6000, {D(2026, 12, 31): 8000}, benih=7), sektor="Financial Services", industri="Banks - Regional", dividen=dividen(250)), stabil, [100, 111, 123, 136, 152, 172], 800, 6)
usd = Emiten(jalur(20000, {D(2026, 12, 31): 24000}, benih=8), saham=1.1e9, sektor="Energy", industri="Thermal Coal", mata="USD", dividen=dividen(1500))
w.emiten["ITMG"] = isi(usd, stabil, [100, 111, 123, 136, 152, 172], 900, .3, skala=2e-3)
w.emiten["QRST"] = isi(Emiten(jalur(1000, {D(2026, 12, 31): 1200, D(2027, 6, 1): 1200}, benih=9), dividen=dividen(20, 2027), split={D(2027, 6, 2): 5},
                              sektor="Consumer Cyclical", industri="Specialty Retail"), stabil, [100, 111, 123, 136, 152, 172], 900, .5, tanpa=(D(2027, 3, 31), D(2027, 9, 30)))
w.emiten["RUGI"] = isi(Emiten(jalur(100, {D(2026, 12, 31): 60}, benih=10), sektor="Technology", industri="Software - Application"),
                       [-5] * 11, [-30, -40, -10, -15, -20, -20], 300, .2)
w.emiten["SEPI"] = Emiten(jalur(100, {}, benih=11), sektor="Technology", industri="Software - Application")      # Yahoo tidak punya laporannya
w.seri = {"^JKSE": jalur(6000, {D(2026, 12, 31): 6300, D(2027, 6, 30): 6600, D(2028, 1, 31): 7000}, .006, 20),
          "IDR=X": jalur(15000, {D(2026, 12, 31): 16500, D(2027, 1, 29): 17010, D(2027, 6, 30): 17000}, .002, 21),
          "GC=F": jalur(2000, {D(2026, 12, 31): 4000, D(2027, 4, 30): 4100, D(2027, 5, 31): 4500}, .004, 22), "BZ=F": jalur(80, {}, .01, 23), "^TNX": jalur(4, {}, .004, 24)}


def broker_biasa(d):
    r = (d.toordinal() * 37) % 100 / 100
    return {"YP": (900e6 * (1 + r), 880e6 * (1 + r)), "PD": (700e6, 720e6 * (1 + r)), "CC": (500e6, 500e6), "BK": (300e6 * r, 310e6)}


def broker_efgh(d):
    b = broker_biasa(d)
    if D(2026, 1, 1) <= d <= D(2026, 3, 31):
        b["XX"] = (700e6, 20e6)                                         # dulu pembeli besar
    elif D(2027, 2, 8) <= d <= D(2027, 2, 12):
        b["XX"] = (620e6, 5e6)                                          # bangun lagi
    elif d.day == 10:
        b["XX"] = (2e6, 1e6)
    if d >= D(2027, 2, 15) and d.day <= 5:
        b["AI"] = (900e6, 0)                                            # AI selalu aktif di bulan-bulan lain, jadi bukan zombie
    b.setdefault("AI", (80e6, 60e6))
    return b


w.broker = {k: broker_biasa for k in w.emiten}
w.broker["EFGH"] = broker_efgh


# ------------------------------------------------------------------ berita
def jam_(d, j, m=0):
    return dt.datetime(d.year, d.month, d.day, j, m, tzinfo=WIB)


for d in [D(2026, 12, 31) + dt.timedelta(days=i) for i in range(396)]:
    for j, teks in ((6, "Harga cabai di pasar induk"), (10, "Rekomendasi saham hari ini"), (14, "Kementerian gelar rapat koordinasi"), (18, "Penumpang kereta ramai")):
        w.kabar(jam_(d, j, d.day % 50), f"{teks} {d.isoformat()}")
rupiah = {"skala": 4, "judul": "Rupiah melemah", "seri": "rupiah", "poin": ["Rupiah turun"], "tertekan": [{"sektor": "Farmasi", "kuat": "kuat"}, {"sektor": "Importir", "kuat": "sedang"}],
          "terbantu": [{"sektor": "Batu bara", "kuat": "kuat"}, {"sektor": "Sawit", "kuat": "sedang"}], "saham": [{"kode": "IJKL", "laba_persen": -5, "keyakinan": "sedang"}]}
w.kabar(jam_(D(2027, 1, 28), 10), "Rupiah Ditutup Melemah, Tembus Level Baru", ai={"berita": [rupiah]})
w.kabar(jam_(D(2027, 1, 4), 9), "MNOP Gelar Rights Issue Rp500 Miliar", "PT MNOP Tbk menerbitkan saham baru 25%, periode perdagangan HMETD sampai 14 Januari.",
        {"bahaya": [{"kode": "MNOP", "jenis": "rights issue", "saham_baru_persen": 25, "batas": "2027-01-14", "yakin": True}]})
w.kabar(jam_(D(2027, 1, 6), 9), "Jadwal Rights Issue MNOP, Cek Harga Pelaksanaannya", ai={"bahaya": [{"kode": "MNOP", "jenis": "rights issue", "yakin": True}]})
nikel = {"skala": 5, "judul": "Pemerintah pangkas kuota ekspor batu bara", "seri": None, "poin": ["Kuota ekspor dipotong 10% mulai Maret", "Aturan berlaku sampai akhir tahun"],
         "tertekan": [{"sektor": "Batu bara", "kuat": "kuat"}], "terbantu": [], "saham": [{"kode": "PTBA", "laba_persen": -8, "keyakinan": "rendah"}, {"kode": "ITMG", "laba_persen": -10, "keyakinan": "sedang"}]}
w.kabar(jam_(D(2027, 2, 16), 13), "Kuota Ekspor Batu Bara Dipangkas", ai={"berita": [nikel]})
for i, j in enumerate((6, 9, 12, 17)):                                   # satu hari dengan 4 berita besar sekaligus
    w.kabar(jam_(D(2027, 5, 31), j), f"Berita besar nomor {i}", ai={"berita": [{**nikel, "judul": f"Berita besar nomor {i}"}]})
w.kabar(jam_(D(2027, 6, 21), 10), "BEI Suspensi Saham BBCA dan QRST", ai={"bahaya": [{"kode": "QRST", "jenis": "suspensi", "yakin": True}]})
w.kabar(jam_(D(2027, 8, 9), 10), "Bos ABCD Bicara Soal Rights Issue Pesaing", ai={})
w.jawaban_ai["laba tumbuh pesat"] = {"u": "laba_tumbuh", "a": ">", "b": 10}
w.jawaban_ai["bagian laba dari jualan minimal 10"] = {"u": "margin", "a": ">", "b": 10}

# ================================================================ menjalankan bot
FOLDER = tempfile.mkdtemp()
kesalahan, tidur = [], []
asli_kirim = pemantau.Bot.kirim


def kirim(self, jenis, teks, png=None, kode=None):
    n = len(w.pesan)
    ok = asli_kirim(self, jenis, teks, png, kode)
    for p in w.pesan[n:]:                                                # kosong kalau Telegram sedang mati
        p["jenis"] = jenis
    return ok


pemantau.Bot.kirim = kirim
for modul in (telegram, yahoo, pemantau, perintah):
    if hasattr(modul, "time"):
        modul.time = type("Waktu", (), {"time": staticmethod(time.time), "sleep": staticmethod(tidur.append)})


def putaran():
    yahoo.bersihkan()
    b = pemantau.Bot(telegram.Telegram(w.TOKEN, w.CHAT), Catatan(FOLDER, w.TOKEN, True), "KUNCI-AI", "KUNCI-BROKER")
    b.tulis = lambda s: (b.log.append(s), kesalahan.append((w.kini, s)) if "kesalahan" in s or "gagal" in s.lower() else None)
    j = perintah.Penjawab(b)
    perintah.pasang_menu(b)
    j.layani(0)
    b.jalankan_tugas()
    j.layani(0)
    b.c.simpan()
    return b


def bicara(teks, balas=None):
    """Mengirim satu pesan lalu mengembalikan semua balasannya."""
    n = len(w.pesan)
    w.ketik(teks, balas)
    putaran()
    return [p for p in w.pesan[n:] if "jenis" not in p]


def tambah(kode, alasan, jual, lot):
    hasil = [bicara(f"/tambah {kode}"), bicara(alasan), bicara(jual), bicara(lot)]
    return [x[0]["polos"] if x else "" for x in hasil]


print("== percakapan")
periksa("start menampilkan 7 perintah", bicara("/start")[0]["polos"].count("/") == 7)
periksa("menu 7 perintah terpasang", [x["command"] for x in w.menu] == ["tambah", "daftar", "saham", "keluar", "broker", "zombie", "hapus"])
w.ketik("/daftar", chat="999")
n = len(w.pesan)
putaran()
periksa("orang lain tidak dijawab", len(w.pesan) == n)
periksa("daftar kosong", "Belum ada saham" in bicara("/daftar")[0]["polos"])
periksa("kode salah", "tidak ditemukan" in bicara("/tambah ZZZZ")[0]["polos"])
x = tambah("ABCD", "1. Laba tumbuh di atas 10%\n2. ROE di atas 15%\n3. Dividen dibagi tiap tahun", "Rugi 2 tahun berturut-turut", "400 lot di 1.500")
periksa("tambah ABCD", x[3].startswith("✅ ABCD mulai dipantau") and "3 alasan beli tersimpan" in x[3] and "Tidak ikut" not in x[3], x)
bicara("/tambah EFGH")
periksa("alasan kabur ditolak", "belum bisa diukur" in bicara("perusahaannya bagus")[0]["polos"])
periksa("alasan lebih dari 3 ditolak", "Maksimal 3" in bicara("ROE 10%\nPER 15\nPBV 1\nlaba tumbuh 5%")[0]["polos"])
periksa("alasan tanpa angka tetap ditolak walau AI menebak", "belum bisa diukur" in bicara("laba tumbuh pesat")[0]["polos"])
periksa("alasan dibantu AI diberitahukan", "Saya baca sebagai" in bicara("bagian laba dari jualan minimal 10")[0]["polos"], w.pesan[-1]["polos"])
bicara("/tambah EFGH")
bicara("ROE di atas 10%")
periksa("kondisi jual kabur ditolak", "belum bisa diukur" in bicara("kalau bosan")[0]["polos"])
bicara("harga turun 30%")
periksa("lewati lot", "Tidak ikut dihitung" in bicara("lewati")[0]["polos"])
tambah("IJKL", "laba tumbuh di atas 10%", "ROE di bawah 5%", "100 lot 2500")
tambah("MNOP", "ROE di atas 10%", "kena suspensi", "lewati")
tambah("NOPQ", "Laba tumbuh tiap tahun, dividen dibagi tiap tahun", "Utang di atas 2x modal", "200 lot di harga 900")
tambah("PTBA", "Utang di bawah 0,5x modal\nDividen dibagi tiap tahun", "laba turun 2 tahun berturut-turut", "50 lot di 2.900")
periksa("utang ditolak untuk bank", bicara("/tambah BBCA") and "Untuk bank" in bicara("utang di bawah 1x modal")[0]["polos"])
bicara("ROE di atas 10%, NPL di bawah 3%"), bicara("kredit macet di atas 5%"), bicara("10 lot di 8000")
tambah("ITMG", "PBV di bawah 3", "harga di bawah 15.000", "lewati")
tambah("QRST", "Laba tumbuh di atas 5%", "dividen tidak dibagi", "100 lot di 1.200")
tambah("RUGI", "pendapatan tumbuh di atas 1%", "rugi 2 tahun berturut-turut", "lewati")
s = bicara("/daftar")[0]["polos"]
periksa("RUGI langsung ketahuan, sisanya aman", "10 SAHAM DIPANTAU" in s and "Alasan rusak (1)\nRUGI (kondisi jual)" in s and "Aman (9)" in s, s)
s = bicara("/saham ABCD")[0]
periksa("saham: gambar dan teks", s["foto"] and s["polos"].startswith("🎯 Alasan beli: 3 dari 3 masih aman") and "belum ada di berita" in s["polos"], s["polos"])
s = bicara("/saham PTBA")[0]["polos"]
periksa("saham komoditas dinilai dari PBV", "dinilai dari PBV, bukan PER" in s, s)
s = bicara("/saham ITMG")[0]
periksa("saham dolar: PBV dihitung dengan kurs", s["foto"] is not None and "✅ PBV di bawah 3" in s["polos"], s["polos"])
periksa("saham tidak dikenal", "tidak ditemukan" in bicara("/saham ZZZZ")[0]["polos"])
periksa("Yahoo kosong untuk saham yang pasti ada: bukan salah kodenya", "sedang tidak bisa dibaca dari Yahoo" in bicara("/saham TLKM")[0]["polos"], w.pesan[-1]["polos"])
bicara("/tambah SEPI"), bicara("ROE di atas 10%"), bicara("harga turun 30%")
s = bicara("lewati")
periksa("saham tanpa laporan: diberi tahu", len(s) == 2 and "belum ada di Yahoo" in s[1]["polos"], [x["polos"] for x in s])
s = bicara("/saham SEPI")[0]
periksa("saham tanpa laporan: /saham tetap menjawab", s["foto"] and s["polos"].startswith("🎯 Alasan beli: belum bisa dicek\n➖ ROE di atas 10%, belum ada data"), s["polos"])
bicara("/hapus SEPI")
s = bicara("/saham BBCA")[0]
periksa("bank diminta npl", "npl 2,1%" in s["polos"])
s2 = bicara("npl 1,8%, car 28%", balas=s["id"])
periksa("npl tersimpan dari balasan", "Kredit macet: 1,8%" in s2[0]["polos"], [x["polos"] for x in s2])
s = bicara("ABCD target laba 2026 170 miliar")[0]["polos"]
periksa("target tersimpan", "Target laba 2026 Rp170 miliar: menunggu laporannya" in s, s)
s = bicara("ABCD target laba 2025 160 miliar")[0]["polos"]
periksa("target tahun lalu langsung dinilai", "tidak tercapai" in s, s)
s = bicara("/keluar ABCD 50jt")[0]["polos"]
periksa("keluar", s.startswith("🚪 JUAL ABCD Rp50 JUTA") and "Volume harian: Rp3," in s, s)
periksa("keluar tanpa jumlah", "/keluar ABCD 50jt" in bicara("/keluar ABCD")[0]["polos"])
periksa("broker belum ada data", "sedang dikumpulkan" in bicara("/broker XX EFGH")[0]["polos"])
periksa("zombie belum lengkap", "Data broker baru terkumpul" in bicara("/zombie")[0]["polos"])
periksa("teks bebas dijawab bantuan", "Yang bisa kamu ketik" in bicara("halo")[0]["polos"])

print("== 13 bulan")
mulai, hari = time.time(), D(2026, 12, 31)
JAM = [(6, 50), (7, 5), (7, 35), (8, 5), (11, 35), (15, 35), (16, 50), (19, 6), (19, 25), (21, 0)]
while hari <= D(2028, 1, 29):
    w.matikan = set()
    if hari in (D(2027, 3, 8), D(2027, 3, 9)):
        w.matikan |= {"yahoo", "ai"}
    if hari == D(2027, 3, 10):
        w.matikan |= {"rss"}
    for j, m in JAM:
        t = jam_(hari, j, m)
        if t <= w.kini:
            continue
        w.kini = t
        if hari == D(2027, 7, 29):                                       # Telegram mati tepat saat alarm ABCD dikirim
            w.matikan = {"telegram"} if (j, m) == (16, 50) else set()
        b = putaran()
        if hari == D(2027, 5, 17) and (j, m) == (21, 0):                 # QRST tidak punya laporan kuartal 1 di Yahoo, jadi angkanya diketik sendiri
            minta = [p for p in w.pesan if "ANGKA BELUM ADA: QRST" in p["polos"]]
            periksa("bot meminta angka QRST", len(minta) == 1 and minta[0]["waktu"].date() == D(2027, 5, 14), [str(p["waktu"]) for p in minta])
            jawab = bicara("laba 41 miliar, tahun lalu 40 miliar", balas=minta[0]["id"] if minta else None)
            periksa("angka QRST tersimpan", "Kuartal 1 2027" in jawab[0]["polos"], jawab[0]["polos"])
        if hari == D(2027, 11, 15) and (j, m) == (21, 0):                # kuartal 3 diketik: angkanya sejak Januari
            minta = [p for p in w.pesan if "ANGKA BELUM ADA: QRST" in p["polos"]]
            periksa("bot meminta angka QRST kuartal 3, hanya laba tahun ini", len(minta) == 2 and "laba 412 miliar\nPakai angka sejak Januari" in minta[-1]["polos"], minta[-1]["polos"])
            jawab = bicara("laba 130 miliar", balas=minta[-1]["id"])
            periksa("angka QRST kuartal 3 tersimpan", "Kuartal 3 2027, dihitung sejak Januari" in jawab[0]["polos"], jawab[0]["polos"])
        if hari == D(2027, 2, 13) and (j, m) == (21, 0):
            periksa("rapor broker XX", "Akumulasi 1 kali sejak Januari 2025" in bicara("/broker XX EFGH")[0]["polos"], w.pesan[-1]["polos"])
            periksa("zombie aktif", "EFGH, broker XX" in bicara("/zombie")[0]["polos"], w.pesan[-1]["polos"])
        if hari == D(2027, 8, 1) and (j, m) == (21, 0):
            tengah = bicara("/saham ABCD")[0]["polos"], bicara("/daftar")[0]["polos"]
        if hari == D(2027, 12, 1) and (j, m) == (21, 0):
            akhir = bicara("/saham ABCD")[0]["polos"], bicara("/daftar")[0]["polos"]
    hari += dt.timedelta(days=1)
print(f"  {len(w.pesan)} pesan, {time.time() - mulai:.0f} detik, permintaan {w.minta}")


# ================================================================ pemeriksaan
def cari(kata):
    return [p for p in w.pesan if kata in p["polos"] and "jenis" in p]


def tgl(p):
    return p["waktu"].date()


print("== hasil")
periksa("tidak ada kesalahan program", not [k for k in kesalahan if "kesalahan" in k[1]], [k for k in kesalahan if "kesalahan" in k[1]][:2])
notif = [p for p in w.pesan if "jenis" in p]
periksa("hanya 3 jenis yang berbunyi", all(p["bunyi"] == (p["jenis"] in ("rusak", "jual", "bahaya")) for p in notif))
periksa("balasan perintah tidak berbunyi", not any(p["bunyi"] for p in w.pesan if "jenis" not in p))
per_hari = {}
for p in notif:
    if not p["bunyi"]:
        per_hari.setdefault(tgl(p), []).append(p["jenis"])
periksa("notif tanpa suara maksimal 3 per hari", max(map(len, per_hari.values())) <= 3, {str(k): v for k, v in per_hari.items() if len(v) > 3})
r = [p for p in cari("PERLU DICEK: ABCD") if "Kuartal" in p["polos"]]
periksa("ABCD kuartal 1 meleset: PERLU DICEK", len(r) == 1 and "Kuartal 1: tumbuh 4%" in r[0]["polos"] and tgl(r[0]) == D(2027, 4, 29), [(str(tgl(p)), p["polos"]) for p in r])
r = cari("ALASAN BELI RUSAK: ABCD")
periksa("ABCD kuartal 2 meleset lagi: ALASAN RUSAK", len(r) == 1 and "Kuartal 1: tumbuh 4%" in r[0]["polos"] and "Kuartal 2: tumbuh 3,1%" in r[0]["polos"]
        and "Meleset 2 kuartal berturut-turut" in r[0]["polos"] and "Angka asli: Rp43,3 miliar, tahun lalu Rp42 miliar" in r[0]["polos"], [p["polos"] for p in r])
periksa("alarm ABCD tetap sampai walau Telegram sempat mati", len(r) == 1 and r[0]["bunyi"] and r[0]["waktu"].strftime("%Y-%m-%d %H:%M") == "2027-07-29 19:06", [str(p["waktu"]) for p in r])
periksa("ABCD di /saham setelah rusak", "2 dari 3 masih aman" in tengah[0] and "❌ Laba tumbuh di atas 10%, meleset 2 kuartal" in tengah[0], tengah[0])
periksa("ABCD di /daftar setelah rusak", "Alasan rusak" in tengah[1] and "ABCD" in tengah[1].split("Alasan rusak")[1].split("🟡")[0], tengah[1])
periksa("ABCD pulih setelah kuartal 3 bagus", "3 dari 3 masih aman" in akhir[0], akhir[0])
periksa("target ABCD tercapai 1 dari 2", "target laba tercapai 1 dari 2 tahun terakhir" in tengah[0], tengah[0])
r = cari("KONDISI JUAL TERJADI: NOPQ")
periksa("NOPQ kondisi jual", len(r) == 1 and "Laporan tahunan: 2,3x modal" in r[0]["polos"] and "utang Rp4,6 triliun, modal Rp2 triliun" in r[0]["polos"] and tgl(r[0]) == D(2027, 3, 29), [(str(tgl(p)), p["polos"]) for p in r])
r = cari("KONDISI JUAL TERJADI: RUGI")
periksa("RUGI 2 tahun langsung ketahuan", len(r) == 1 and "rugi 2 tahun berturut-turut" in r[0]["polos"] and tgl(r[0]) == D(2026, 12, 31), [(str(tgl(p)), p["polos"]) for p in r])
r = cari("PERLU DICEK: IJKL")
periksa("IJKL kembali aman setelah kuartal 2 jelas", "IJKL" in tengah[1].split("🟢")[1], tengah[1])
periksa("berita ABCD soal pesaing: PERLU DICEK, tidak berbunyi", len([p for p in cari("PERLU DICEK: ABCD") if "rights issue" in p["polos"]]) == 1 and not cari("TANDA BAHAYA: ABCD"))
periksa("IJKL angka meragukan", len(r) == 1 and "Bot tidak yakin" in r[0]["polos"] and "Di tabel Rp46 miliar, dari laba per saham Rp39 miliar" in r[0]["polos"], [p["polos"] for p in r])
r = cari("TANDA BAHAYA: MNOP")
periksa("MNOP rights issue, sekali saja", len(r) == 1 and "Saham baru 25%" in r[0]["polos"] and "Batas ikut: 14 Januari" in r[0]["polos"], [p["polos"] for p in r])
r = cari("TANDA BAHAYA: QRST")
periksa("QRST suspensi", len(r) == 1 and "Jenis: suspensi" in r[0]["polos"])
periksa("BBCA suspensi tidak disebut AI: PERLU DICEK, tidak berbunyi", len(cari("PERLU DICEK: BBCA")) == 1 and not cari("TANDA BAHAYA: BBCA"))
r = cari("BANDAR ZOMBIE BANGUN")
periksa("zombie EFGH sekali", len(r) == 1 and "EFGH" in r[0]["polos"] and "setelah 10 bulan" in r[0]["polos"] and D(2027, 2, 8) <= tgl(r[0]) <= D(2027, 2, 15), [(str(tgl(p)), p["polos"]) for p in r])
r = cari("RUPIAH MELEMAH")
periksa("berita rupiah bergambar", len(r) == 1 and r[0]["foto"] and "RUPIAH MELEMAH 2,6% BULAN INI" in r[0]["polos"], [p["polos"] for p in r])
r = [p for p in notif if p["jenis"] == "berita" and tgl(p) == D(2027, 5, 31)]
periksa("berita maksimal 2 per hari", len(r) == 2, len(r))
r = [p for p in notif if p["jenis"] == "rekap"]
sabtu = [D(2027, 1, 2) + dt.timedelta(days=7 * i) for i in range(57)]
periksa("rekap tiap Sabtu pukul 08.00", [tgl(p) for p in r] == [d for d in sabtu if d <= D(2028, 1, 29)] and all(p["waktu"].hour == 8 for p in r), len(r))
periksa("agenda memuat batas rights issue", "batas rights issue MNOP (14 Januari)" in r[1]["polos"], r[1]["polos"])
periksa("agenda memuat laporan keuangan", "laporan keuangan" in next(p for p in r if tgl(p) == D(2027, 4, 24))["polos"])
r2 = cari("ANGKA BELUM ADA: BBCA")
periksa("bank: hanya kredit macet yang diminta", len(r2) == 3 and all("Kredit macet (NPL) tidak disediakan Yahoo\nLihat di laporan kuartal" in p["polos"] and "npl 2,1%" in p["polos"] for p in r2), [p["polos"] for p in r2])
periksa("untung dari harga beli ikut di rekap", "Dari harga belimu: " in r[0]["polos"], r[0]["polos"])
r = [p for p in notif if p["jenis"] == "rapor"]
periksa("Rapor Bot tiap Sabtu pertama", len(r) == 13 and all(tgl(p).day <= 7 for p in r), len(r))
periksa("Rapor Bot kosong 6 bulan pertama", "belum ada alarm yang cukup umur" in r[2]["polos"], r[2]["polos"])
periksa("Rapor Bot terisi", "dari" in r[-1]["polos"].split("\n")[1] and "Setelah 12 bulan" in r[-1]["polos"], r[-1]["polos"])
print("   ", r[-1]["polos"].replace("\n", " | "))
periksa("Index Alpha maksimal 5 permintaan per hari", max(w.broker_hari.values()) <= 5, max(w.broker_hari.values()))
periksa("data broker lengkap dalam sebulan", all(len(v["bulan"]) >= 24 for v in b.c["broker"].values()))
rahasia_ = [p for p in w.perintah_ai if "1.500" in p or "1500" in p or " lot" in p.lower()]
periksa("lot dan harga beli tidak dikirim ke AI", not rahasia_, rahasia_[:1])
gagal = [k for k in kesalahan if "gagal" in k[1].lower() and "RSS" not in k[1] and "TLKM" not in k[1]]
periksa("gangguan sumber tercatat dan bot pulih", bool(gagal) and all(k[0].date() in (D(2027, 3, 8), D(2027, 3, 9), D(2027, 3, 10)) for k in gagal), [(str(k[0]), k[1][:90]) for k in gagal if k[0].date() not in (D(2027, 3, 8), D(2027, 3, 9), D(2027, 3, 10))][:3])
q = b.c["saham"]["QRST"]
periksa("QRST: angka ketikan dinilai (tumbuh 2,5% < 5%)", q["alasan"][0]["riwayat"]["kuartal"].get("2027-03-31", {}).get("r") == "tumbuh 2,5%", q["alasan"][0]["riwayat"])
r = cari("PERLU DICEK: QRST")
periksa("QRST kuartal 3: 9 bulan dibanding 9 bulan", len([p for p in r if "Kuartal 3: tumbuh 4%" in p["polos"]]) == 1, [p["polos"] for p in r])
periksa("QRST: harga beli menyesuaikan stock split", abs(b.harga_dasar(q, yahoo.saham("QRST")) - 240) < 1, b.harga_dasar(q, yahoo.saham("QRST")))
periksa("QRST: dividen berhenti = kondisi jual", len(cari("KONDISI JUAL TERJADI: QRST")) == 1, [p["polos"] for p in cari("KONDISI JUAL TERJADI")])
periksa("hapus", bicara("/hapus QRST")[0]["polos"].startswith("🗑️ QRST") and "QRST" not in bicara("/daftar")[0]["polos"])
ukuran = os.path.getsize(os.path.join(FOLDER, "catatan.bin"))
periksa("catatan tetap kecil", ukuran < 1_000_000, ukuran)
print(f"\n{len(LULUS)} lulus, {len(GAGAL)} gagal. Catatan {ukuran // 1024} KB.")

if len(sys.argv) > 1:
    os.makedirs(sys.argv[1], exist_ok=True)
    with open(os.path.join(sys.argv[1], "pesan.txt"), "w", encoding="utf-8") as f:
        for i, p in enumerate(w.pesan):
            f.write(f"--- {i} {p['waktu']:%Y-%m-%d %H:%M} {p.get('jenis', 'balasan')} {'BUNYI' if p['bunyi'] else ''}{' [gambar]' if p['foto'] else ''}\n{p['polos']}\n\n")
            if p["foto"]:
                with open(os.path.join(sys.argv[1], f"{i:04d}-{p.get('jenis', 'balasan')}.png"), "wb") as g:
                    g.write(p["foto"])
    json.dump(b.c.isi, open(os.path.join(sys.argv[1], "catatan.json"), "w"), indent=1, ensure_ascii=False)
sys.exit(bool(GAGAL))
