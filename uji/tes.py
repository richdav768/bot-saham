"""Tes satuan: teks sama dengan contoh yang disetujui, aturan, pembacaan kalimat, dan keamanan catatan.

    python uji/tes.py
"""
import datetime as dt
import io
import json
import os
import re
import sys
import tempfile

SINI = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [SINI, os.path.dirname(SINI)]
from PIL import Image  # noqa: E402

import ai  # noqa: E402
import alasan as A  # noqa: E402
import angka  # noqa: E402
import berita as B  # noqa: E402
import broker as Z  # noqa: E402
import catatan  # noqa: E402
import contoh  # noqa: E402
import gambar  # noqa: E402
import perintah  # noqa: E402
import pesan as T  # noqa: E402
import waktu  # noqa: E402
import yahoo  # noqa: E402
import data  # noqa: E402
import pemantau  # noqa: E402
import telegram  # noqa: E402
from telegram import polos  # noqa: E402

D, LULUS, GAGAL = dt.date, [], []
waktu._jam_uji = lambda: dt.datetime(2026, 12, 31, 10, 0, tzinfo=waktu.WIB)


def sama(nama, a, b):
    (LULUS if a == b else GAGAL).append(nama)
    if a != b:
        print(f"GAGAL {nama}\n  dapat : {a!r}\n  harus : {b!r}")


def rapi(s):
    return re.sub(r"\n+", "\n", polos(s)).strip()


# ================================================================ 1. teks sama dengan contoh yang disetujui
SETUJU = json.load(open(os.path.join(SINI, "contoh_disetujui.json"), encoding="utf-8"))
# Yang berbeda karena memakai sumber gratis, dan sudah dijelaskan sebelum disetujui: link per halaman tidak bisa, sumber tanda bahaya dari berita
GANTI = ((r"Laporan keuangan, hal\. \d+", "Laporan keuangan"), (r"Keterbukaan informasi, hal\. \d+", "Sumber berita"),
         (r"di penjelasan", "dari laba per saham"), (r"Cek sendiri di hal\. 12", "Cek sendiri di laporannya"))


def setuju(berkas, i):
    s = SETUJU[berkas][i]
    for a, b in GANTI:
        s = re.sub(a, b, s)
    return s


def tes_teks():
    c = {j: t for j, t, _ in contoh.semua()}
    for jenis, berkas, i in (("rusak", "1-notif-otomatis", 0), ("bahaya", "1-notif-otomatis", 1), ("jual", "1-notif-otomatis", 2), ("berita", "2-berita-berdampak", 0),
                             ("rekap", "3-rekap-mingguan", 0), ("rapor", "3-rekap-mingguan", 1), ("saham", "5-cek-satu-saham", 0),
                             ("cek", "7-perlu-dicek-dan-zombie", 0), ("zombie", "7-perlu-dicek-dan-zombie", 2)):
        sama("teks " + jenis, rapi(c[jenis]), setuju(berkas, i))
    sama("teks daftar", rapi(T.daftar({"rusak": ["ABCD"], "cek": ["IJKL", "MNOP"], "aman": "EFGH QRST UVWX BCDE FGHI JKLM NOPQ RSTU VWXY".split()})), setuju("3-rekap-mingguan", 2))
    for i, t in enumerate((T.tanya_alasan("ABCD"), T.TANYA_JUAL, T.TANYA_LOT, T.mulai_dipantau("ABCD", 3, None), T.dihapus("QRST"))):
        sama(f"teks tambah {i}", rapi(t), setuju("4-tambah-saham", i))
    sama("teks keluar", rapi(T.keluar("ABCD", 5e7, {"harian": 2e8, "porsi": 0.25, "tertekan": 2.0})), setuju("6-keluar-broker-zombie", 0))
    sama("teks broker", rapi(T.rapor_broker("XX", "ABCD", 5, 5, 3, "+4%", "Januari 2025", "")), setuju("6-keluar-broker-zombie", 1))
    sama("teks zombie aktif", rapi(T.daftar_zombie([("EFGH", "XX", 8, .18), ("UVWX", "YY", 11, .12)], "")), setuju("6-keluar-broker-zombie", 2))
    sama("teks ragu", rapi(T.tidak_yakin("IJKL", (210e9, "Di tabel", 201e9, "dari laba per saham"), "Rp", "https://a.b")), setuju("7-perlu-dicek-dan-zombie", 1))
    sama("teks komoditas", rapi(T.saham([("utang di bawah 0,5x modal", "aman", ""), ("dividen dibagi tiap tahun", "aman", "")], "belum terjadi",
                                        "target produksi tercapai 4 dari 5 tahun terakhir", "tidak ada", True)), setuju("8-cek-saham-komoditas", 0))
    for j, t, png in contoh.semua():
        sama(f"panjang {j}", len(polos(t)) < 1024, True)
        if png:
            sama(f"gambar {j}", Image.open(io.BytesIO(png)).width, 1080)


# ================================================================ 2. membaca alasan beli dan kondisi jual
BELI = {
    "Laba tumbuh di atas 10%": ("laba_tumbuh", ">", 10), "laba bersih naik minimal 15% per tahun": ("laba_tumbuh", ">=", 15), "Laba tumbuh tiap tahun": ("laba_tumbuh", ">", 0),
    "ROE di atas 15%": ("roe", ">", 15), "roe > 20": ("roe", ">", 20), "ROE 15%": ("roe", ">", 15), "Dividen dibagi tiap tahun": ("dividen", None, None),
    "rutin bagi dividen": ("dividen", None, None), "dividen yield di atas 5%": ("yield", ">", 5), "dividen di atas 5%": ("yield", ">", 5),
    "dividen naik tiap tahun": ("dividen_tumbuh", ">", 0), "Utang di bawah 0,5x modal": ("utang", "<", 0.5), "utang maksimal 1x modal": ("utang", "<=", 1),
    "DER di bawah 50%": ("utang", "<", 0.5), "DER kurang dari 1": ("utang", "<", 1), "PER di bawah 15": ("per", "<", 15), "PBV di bawah 1,5x": ("pbv", "<", 1.5),
    "PER 10x": ("per", "<", 10), "arus kas positif": ("kas", ">", 0), "NPL di bawah 3%": ("npl", "<", 3), "kredit macet maksimal 2,5%": ("npl", "<=", 2.5),
    "CAR di atas 20%": ("car", ">", 20), "margin laba di atas 10%": ("margin", ">", 10), "pendapatan tumbuh di atas 8%": ("pendapatan_tumbuh", ">", 8),
    "tidak pernah rugi": ("laba", ">", 0), "laba di atas 1 triliun": ("laba", ">", 1e12), "laba tumbuh 10% per tahun": ("laba_tumbuh", ">", 10),
    "laba di atas 10%": ("laba_tumbuh", ">", 10), "Pertumbuhan laba dua digit": ("laba_tumbuh", ">", 10), "laba tumbuh pesat": None, "perusahaannya bagus": None, "manajemennya jujur": None, "utang kecil": None, "laba stabil": None, "pemimpin pasar": None,
}
JUAL = {
    "Rugi 2 tahun berturut-turut": ("rugi", None, None, 2, "tahun"), "utang di atas 2x modal": ("utang", ">", 2), "utang 2x modal": ("utang", ">", 2),
    "laba turun 2 tahun berturut-turut": ("laba_turun", None, None, 2, "tahun"), "laba turun 2 kuartal berturut-turut": ("laba_turun", None, None, 2, "kuartal"),
    "laba turun lebih dari 20%": ("laba_tumbuh", "<", -20), "laba turun": ("laba_tumbuh", "<", 0), "harga turun 30%": ("harga_ubah", "<", -30),
    "cut loss 20%": ("harga_ubah", "<", -20), "sudah untung 50%": ("harga_ubah", ">", 50), "harga di bawah 1.000": ("harga", "<", 1000),
    "harga di atas 5.000": ("harga", ">", 5000), "dividen tidak dibagi": ("tanpa_dividen", None, None), "ROE di bawah 10%": ("roe", "<", 10), "PER di atas 30": ("per", ">", 30),
    "kena suspensi": ("bahaya", None, "suspensi"), "kalau ada rights issue": ("bahaya", None, "rights issue"), "kredit macet di atas 5%": ("npl", ">", 5),
    "arus kas negatif 2 tahun berturut-turut": ("kas", "<", 0, 2, "tahun"), "laba tumbuh di bawah 5%": ("laba_tumbuh", "<", 5), "kalau bosan": None,
}


def tes_alasan():
    for daftar, jual in ((BELI, False), (JUAL, True)):
        for t, h in daftar.items():
            r = A.baca_alasan(t, jual)
            sama("baca: " + t, None if r is None else (r["u"], r["a"], r["b"]) + ((r["n"], r["p"]) if "n" in r else ()), h)
    tiga = ["Laba tumbuh di atas 10%", "ROE di atas 15%", "Dividen dibagi tiap tahun"]
    sama("pecah baris bernomor", A.pecah("1. Laba tumbuh di atas 10%\n2. ROE di atas 15%\n3. Dividen dibagi tiap tahun"), tiga)
    sama("pecah satu baris bernomor", A.pecah("1. Laba tumbuh di atas 10% 2. ROE di atas 15% 3. Dividen dibagi tiap tahun"), tiga)
    sama("pecah koma", A.pecah("laba tumbuh 10%, ROE di atas 15%"), ["laba tumbuh 10%", "ROE di atas 15%"])
    sama("pecah dan", A.pecah("laba tumbuh di atas 10% dan roe di atas 15%"), ["laba tumbuh di atas 10%", "roe di atas 15%"])
    sama("koma desimal tidak dipecah", A.pecah("utang di bawah 0,5x modal"), ["utang di bawah 0,5x modal"])


def tes_isian():
    f = perintah.baca_isian
    sama("isian laba", f("laba 412 miliar, tahun lalu 400 miliar"), {"laba": 412e9, "laba_lalu": 400e9})
    sama("isian lengkap", f("laba 1,2 triliun, laba lalu 1,1 triliun, modal 9 triliun, utang 4,5 triliun"), {"laba": 1.2e12, "laba_lalu": 1.1e12, "modal": 9e12, "utang": 4.5e12})
    sama("isian bank", f("npl 2,1%, car 24%"), {"npl": 2.1, "car": 24.0})
    sama("isian rugi", f("rugi 50 miliar, laba lalu 20 m"), {"laba": -50e9, "laba_lalu": 20e9})
    sama("isian pendapatan", f("Pendapatan Rp5 T; pendapatan lalu Rp4,8 T"), {"pendapatan": 5e12, "pendapatan_lalu": 4.8e12})
    sama("isian bukan angka", f("halo apa kabar"), {})
    g = perintah.baca_target
    sama("target nominal", g("target laba 2027 5 triliun"), {"apa": "laba", "tahun": 2027, "target": 5e12, "hasil": None})
    sama("target tumbuh", g("Target laba 2027 tumbuh 10%"), {"apa": "laba", "tahun": 2027, "tumbuh": 10.0, "hasil": None})
    sama("target tercapai", g("target produksi 2025 tercapai"), {"apa": "produksi", "tahun": 2025, "hasil": True})
    sama("target meleset", g("target produksi 2024 tidak tercapai"), {"apa": "produksi", "tahun": 2024, "hasil": False})
    sama("bukan target", g("laba 5 triliun"), None)
    j = [{"apa": "laba", "tahun": t, "hasil": h} for t, h in ((2021, False), (2022, True), (2023, False), (2024, True), (2025, False))]
    sama("ringkas janji", perintah.ringkas_janji(j), "target laba tercapai 2 dari 5 tahun terakhir")


# ================================================================ 3. angka dan tanggal
def tes_angka():
    for x, h in ((4.12e11, "Rp412 miliar"), (4.6e12, "Rp4,6 triliun"), (2e12, "Rp2 triliun"), (2e8, "Rp200 juta"), (5e7, "Rp50 juta"), (999.7e9, "Rp1 triliun"), (-5e10, "−Rp50 miliar"), (1500, "Rp1,5 ribu")):
        sama(f"uang {x}", angka.uang(x), h)
    for x, h in ((3.0, "3%"), (3.4, "3,4%"), (22.4, "22%"), (0.04, "0%"), (9.97, "10%")):
        sama(f"persen {x}", angka.persen(x), h)
    for s, h in (("50jt", 5e7), ("50 juta", 5e7), ("1,5 miliar", 1.5e9), ("Rp 2 m", 2e9), ("1.500.000", 1.5e6), ("200rb", 2e5), ("abc", None)):
        sama(f"baca uang {s}", angka.baca_uang(s), h)
    for s, h in (("1.500", 1500), ("1,5", 1.5), ("1.5", 1.5), ("12.345,67", 12345.67), ("0,5", .5)):
        sama(f"baca {s}", angka.baca(s), h)
    sama("kuartal lalu", waktu.kuartal_lalu(D(2027, 3, 31)), D(2026, 12, 31))
    sama("kuartal terakhir", [waktu.kuartal_terakhir(d) for d in (D(2027, 1, 1), D(2027, 3, 31), D(2027, 4, 1), D(2026, 12, 31))], [D(2026, 12, 31), D(2026, 12, 31), D(2027, 3, 31), D(2026, 9, 30)])
    sama("batas laporan", [waktu.batas_laporan(d) for d in (D(2026, 12, 31), D(2027, 3, 31), D(2027, 6, 30), D(2027, 9, 30))], [D(2027, 3, 31), D(2027, 4, 30), D(2027, 7, 31), D(2027, 10, 31)])
    sama("geser bulan", waktu.geser_bulan(D(2027, 1, 31), 1), D(2027, 2, 28))


# ================================================================ 4. Bandar Zombie, satu tes untuk tiap aturan
def _isi(aktif=(25, 30, 20), diam=8, kini=18, gerakan=0.1, dulu_besar=True):
    """Broker XX: pembeli besar, lalu diam, lalu masuk lagi."""
    bulan = waktu.bulan_antara((2025, 1), (2026, 11))
    isi = {b: {"t": 1000.0, "b": {"YP": [500, 480], "XX": [0, 0]}} for b in bulan}
    mulai = len(bulan) - diam - len(aktif)
    for i, x in enumerate(aktif):
        isi[bulan[mulai + i]]["b"]["XX"] = [x * 10 + 5, 5] if dulu_besar else [100, 98]
    for b in bulan[len(bulan) - diam:]:
        isi[b]["b"]["XX"] = [gerakan, 0]
    return {"bulan": isi, "jendela": {"dari": "2026-12-21", "sampai": "2026-12-30", "t": 1000.0, "b": {"XX": [kini * 10 + 1, 1], "YP": [400, 500]}}}


def _harga(naik=4):
    tgl = [D(2025, 1, 1) + dt.timedelta(days=i) for i in range(730)]
    aktif = waktu.dari_iso(waktu.bulan_antara((2025, 1), (2026, 11))[-11] + "-01")
    c = []
    for d in tgl:
        n = (d - aktif).days
        c.append(100.0 if n < 0 else 100 + 22 * min(n, 60) / 60 if n <= 60 else 122 * (1 - .3 * min(n - 60, 120) / 120))
    for i, d in enumerate(tgl):
        if d >= D(2026, 12, 21):
            c[i] = c[i - 1] if d == D(2026, 12, 21) else c[i]
    dasar = c[tgl.index(D(2026, 12, 20))]
    c = [dasar * (1 + naik / 100) if d >= D(2026, 12, 21) else x for d, x in zip(tgl, c)]
    return yahoo.Harga(tgl, c, [1e6] * len(tgl))


def tes_zombie():
    z = Z.cari_zombie(_isi(), _harga())
    sama("zombie ketemu", [(x["broker"], x["diam"], round(x["porsi"], 2), round(x["naik"])) for x in z], [("XX", 8, .18, 4)])
    sama("zombie terakhir aktif", (z[0]["kalimat"], tuple(z[0]["kartu"])), ("naik 22% dalam 2 bulan, lalu turun 30%", ("Terakhir aktif, naik lalu turun", "+22%, lalu −30%")))
    sama("zombie batang", len(z[0]["batang"]), 3 + 8 + 1)
    sama("aturan 1: diam 5 bulan", Z.cari_zombie(_isi(diam=5), _harga()), [])
    sama("aturan 1: diam 6 bulan", len(Z.cari_zombie(_isi(diam=6), _harga())), 1)
    sama("aturan 1: masih aktif sedikit-sedikit", Z.cari_zombie(_isi(gerakan=40), _harga()), [])
    sama("aturan 2: tidak pernah besar", Z.cari_zombie(_isi(dulu_besar=False), _harga()), [])
    sama("aturan 3: beli cuma 9%", Z.cari_zombie(_isi(kini=9), _harga()), [])
    sama("aturan 4: harga sudah naik 12%", Z.cari_zombie(_isi(), _harga(12)), [])
    sama("aturan 4: harga naik 9%", len(Z.cari_zombie(_isi(), _harga(9))), 1)
    r = Z.rapor(_isi(), _harga(), "XX", D(2026, 12, 31))
    sama("rapor broker: bulan beruntun dihitung satu kali", (r["kali"], r["selesai"], r["naik"]), (1, 1, 0))
    urut = Z.rencana({}, ["AAAA", "BBBB"], D(2026, 12, 31), [D(2026, 12, 30)])
    sama("rencana: dari bulan terbaru, saham pertama dulu", (urut[0], len(urut)), (("bulan", "AAAA", "2026-11"), 46))
    lengkap = {"bulan": {b: {} for b in Z.bulan_wajib(D(2026, 12, 31))}}
    bursa = [D(2026, 12, d) for d in (21, 22, 23, 28, 29, 30)]
    urut = Z.rencana({"AAAA": {**lengkap, "jendela": {"sampai": "2026-12-21"}}, "BBBB": {}}, ["AAAA", "BBBB"], D(2026, 12, 31), bursa)
    sama("rencana: jendela 5 hari didahulukan", urut[0], ("jendela", "AAAA", None))
    urut = Z.rencana({"AAAA": {**lengkap, "jendela": {"sampai": "2026-12-29"}}, "BBBB": {}}, ["AAAA", "BBBB"], D(2026, 12, 31), bursa)
    sama("rencana: selama belum lengkap, riwayat didahulukan", (urut[0][0], urut[-1]), ("bulan", ("jendela", "AAAA", None)))


# ================================================================ 5. angka kuartal tidak dicampur dengan angka sejak Januari
def _data(kw, isian=None, tahun=None):
    """kw: {'2026-09-30': 43, ...} laba tiap kuartal di Yahoo (miliar). isian: angka yang diketik, sejak Januari."""
    def lap(x):
        return {p: ({"laba": v * 1e9, "pendapatan": v * 1e10, "ekuitas": 1e12, "modal": 1e12} if not isinstance(v, dict) else v) for p, v in x.items()}
    i = {j: {p: {**{k: x * 1e9 for k, x in v.items()}, "bulan": int(p[5:7])} for p, v in y.items()} for j, y in (isian or {}).items()}
    return data.Data("ABCD", _harga(), {"kuartal": lap(kw), "tahun": lap(tahun or {})}, {}, i)


K26 = {"2026-03-31": 40, "2026-06-30": 42, "2026-09-30": 43, "2026-12-31": 47}


def tes_kumulatif():
    u = {"u": "laba_tumbuh", "a": ">", "b": 10}

    def hasil(d, p, u=u, jenis="kuartal"):
        h = A.ukur(u, d, jenis, p)
        return h.lolos, h.ringkas, h.asli
    sama("dua-duanya dari Yahoo", hasil(_data({**K26, "2027-09-30": 50}), "2027-09-30"), (True, "tumbuh 16%", "Rp50 miliar, tahun lalu Rp43 miliar"))
    sama("kuartal 3 diketik: dibandingkan dengan 9 bulan tahun lalu", hasil(_data(K26, {"kuartal": {"2027-09-30": {"laba": 130}}}), "2027-09-30"),
         (False, "tumbuh 4%", "Rp130 miliar, tahun lalu Rp125 miliar"))
    sama("kuartal 3 diketik lengkap", hasil(_data({}, {"kuartal": {"2027-09-30": {"laba": 150, "laba_lalu": 125}}}), "2027-09-30")[:2], (True, "tumbuh 20%"))
    kurang = {k: v for k, v in K26.items() if k != "2026-06-30"}
    sama("9 bulan tahun lalu tidak lengkap: tidak menebak", hasil(_data(kurang, {"kuartal": {"2027-09-30": {"laba": 130}}}), "2027-09-30")[0], None)
    sama("kuartal 1 diketik: sama saja", hasil(_data(K26, {"kuartal": {"2027-03-31": {"laba": 41}}}), "2027-03-31")[:2], (False, "tumbuh 2,5%"))
    sama("tahun ini dari Yahoo, tahun lalu diketik sejak Januari", hasil(_data({"2027-03-31": 46, "2027-06-30": 48}, {"kuartal": {"2027-06-30": {"laba_lalu": 82}}}), "2027-06-30")[:2], (True, "tumbuh 15%"))
    sama("laporan tahunan diketik", hasil(_data({}, {"tahun": {"2027-12-31": {"laba": 180}}}, {"2026-12-31": 172}), "2027-12-31", jenis="tahun")[:2], (False, "tumbuh 4,7%"))
    d = _data({**K26, "2027-03-31": 46}, {"kuartal": {"2027-06-30": {"laba": 60, "modal": 1000}, "2027-09-30": {"laba": 50, "modal": 1000}}})
    sama("rugi 2 kuartal dilihat per kuartal", hasil(d, "2027-09-30", {"u": "rugi", "a": None, "b": None, "n": 2, "p": "kuartal"})[:2], (False, "rugi 1 kuartal berturut-turut"))
    sama("ROE dari ketikan memakai 12 bulan terakhir", hasil(_data(K26, {"kuartal": {"2027-09-30": {"laba": 130, "modal": 1000}}}, {"2026-12-31": 172}), "2027-09-30", {"u": "roe", "a": ">", "b": 15})[1], "18%")
    campur = _data({"2027-06-30": {"laba": 48e9}}, {"kuartal": {"2027-06-30": {"pendapatan": 940}}})
    sama("margin tidak mencampur kuartal dengan 6 bulan", hasil(campur, "2027-06-30", {"u": "margin", "a": ">", "b": 5})[0], None)
    campur = _data({}, {"kuartal": {"2027-06-30": {"laba": 94, "pendapatan": 940}}})
    sama("margin dari ketikan", hasil(campur, "2027-06-30", {"u": "margin", "a": ">", "b": 5})[:2], (True, "10%"))
    d = _data(K26)
    sama("yang diminta hanya yang kurang", [k for k in ("laba", "laba_lalu", "modal", "npl") if not A.tersedia(d, "kuartal", "2027-09-30", k)], ["laba", "modal", "npl"])
    d = _data(kurang)
    sama("9 bulan tahun lalu tidak lengkap: ikut diminta", [k for k in ("laba", "laba_lalu") if not A.tersedia(d, "kuartal", "2027-09-30", k)], ["laba", "laba_lalu"])
    pesan = polos(T.minta_angka("ABCD", "Laporan kuartal 3 2027", "laba 412 miliar", True))
    sama("minta angka kuartal 3 menyebut sejak Januari", "sejak Januari" in pesan and "sejak Januari" not in polos(T.minta_angka("ABCD", "x", "y")), True)


# ================================================================ 6. pengiriman
class TgPalsu(telegram.Telegram):
    def __init__(self):
        super().__init__("1:A", "5")
        self.kirim, self.mati, self.tolak = [], False, False

    def panggil(self, metode, isi=None, berkas=None, tunggu=30):
        if self.mati:
            raise telegram.GagalKirim("Telegram tidak bisa dihubungi (ConnectionError)")
        if self.tolak and (isi or {}).get("parse_mode"):
            raise telegram.GagalKirim("400 Bad Request: can't parse entities")
        self.kirim.append((metode, isi))
        return {"message_id": len(self.kirim)}


def tes_kirim():
    with tempfile.TemporaryDirectory() as f:
        tg, c = TgPalsu(), catatan.Catatan(f, "1:A", True)
        b = pemantau.Bot(tg, c)
        b.TUGAS = ()
        keluar, sys.stdout = sys.stdout, io.StringIO()
        try:
            for k in ("ABCD", "EFGH"):
                c["saham"][k] = {}
            tg.mati = True
            sama("alarm saat Telegram mati tidak hilang", (b.kirim("rusak", "satu", kode="ABCD"), b.kirim("jual", "dua", kode="EFGH"), len(c["tertunda"]), tg.kirim), (True, True, 2, []))
            b.jalankan_tugas()
            sama("masih mati: tetap disimpan", [x["teks"] for x in c["tertunda"]], ["satu", "dua"])
            tg.mati = False
            b.jalankan_tugas()
            sama("alarm tertunda terkirim berurutan dan berbunyi", ([(m, i["text"], i["disable_notification"]) for m, i in tg.kirim], c["tertunda"]),
                 ([("sendMessage", "satu", False), ("sendMessage", "dua", False)], []))
            catatan_log = sys.stdout.getvalue()
        finally:
            sys.stdout = keluar
        sama("kode saham disamarkan di log GitHub", ("ABCD" in catatan_log, "A***" in catatan_log), (False, True))
        tg.kirim.clear()
        tg.foto(b"x", "<b>" + "a" * 1000 + "</b>")
        tg.foto(b"x", "<b>" + "a" * 1100 + "</b>")
        sama("teks foto yang kepanjangan dikirim terpisah", [(m, "caption" in i) for m, i in tg.kirim], [("sendPhoto", True), ("sendPhoto", False), ("sendMessage", False)])
        tg.kirim.clear()
        tg.tolak = True
        tg.teks("<b>isi & lain</b>")
        sama("format ditolak: isinya tetap sampai", [(m, i["text"], "parse_mode" in i) for m, i in tg.kirim], [("sendMessage", "isi & lain", False)])
        c.simpan()
        lama = os.stat(c.terkunci).st_mtime_ns, open(c.terkunci, "rb").read()
        c.simpan()
        catatan.Catatan(f, "1:A", True).simpan()
        sama("catatan yang tidak berubah tidak ditulis ulang", (os.stat(c.terkunci).st_mtime_ns, open(c.terkunci, "rb").read()) == lama, True)
    sama("batas whale 25% = kuat", [T.porsi(x) for x in (.12, .18, .25, .4)], ["12% dari volume", "18% dari volume", "25% dari volume (kuat)", "40% dari volume (kuat)"])


# ================================================================ 7. berita dan AI
def tes_berita():
    kode = ["ABCD", "MNOP", "WXYZ"]
    for judul, h in (("BEI Suspensi Saham ABCD Mulai Hari Ini", [("ABCD", "suspensi", True)]), ("BEI Cabut Suspensi Saham ABCD", []), ("Suspensi Dibuka, Saham ABCD Langsung ARA", []),
                     ("MNOP Gelar Rights Issue Rp5 Triliun", [("MNOP", "rights issue", True)]), ("MNOP Batalkan Rights Issue", []), ("Laba ABCD Naik 20%", []),
                     ("Auditor Tidak Menyatakan Pendapat atas Laporan Keuangan WXYZ", [("WXYZ", "opini auditor", True)]), ("Masuk Daftar HSC, Saham WXYZ Anjlok", [("WXYZ", "kepemilikan terpusat", True)])):
        sama("bahaya: " + judul, B.cari_bahaya({"judul": judul, "ringkas": ""}, kode), h)
    sama("bahaya di ringkasan saja = belum yakin", B.cari_bahaya({"judul": "Daftar Saham Kena Suspensi", "ringkas": "BEI menghentikan ABCD."}, kode), [("ABCD", "suspensi", False)])
    jahat = {"berita": [{"id": 99, "skala": 5, "judul": "tidak ada"}, "teks", {"id": 0, "skala": 9, "judul": "x" * 200, "seri": "bohong", "saham": [
        {"kode": "ZZZZ", "laba_persen": 5}, {"kode": "abcd", "laba_persen": "-999", "keyakinan": "yakin banget"}, {"kode": "ABCD", "laba_persen": 3}, None], "tertekan": [{"sektor": "<b>Bank</b>"}, 5], "poin": [None, "a"]}],
             "bahaya": [{"id": 0, "kode": "ABCD", "jenis": "meledak"}, {"id": 0, "kode": "MNOP", "jenis": "rights issue", "saham_baru_persen": "banyak", "batas": "besok", "yakin": "ya"}]}
    r = ai.saring(jahat, 1, set(kode))
    sama("AI ngawur disaring", (len(r["berita"]), r["berita"][0]["skala"], r["berita"][0]["seri"], r["berita"][0]["saham"], len(r["berita"][0]["judul"]), r["berita"][0]["poin"]), (1, 5, None, [("ABCD", -60, "rendah")], 70, ["a"]))
    sama("AI bahaya disaring", r["bahaya"], [{"id": 0, "kode": "MNOP", "jenis": "rights issue", "saham_baru": None, "batas": None, "yakin": False}])
    tgl = [D(2026, 12, 1) + dt.timedelta(days=i) for i in range(31)]
    h = yahoo.Harga([D(2026, 11, 30)] + tgl, [16000.0] + [16000 * (1 + .03 * (i + 1) / 31) for i in range(31)], [0] * 32)
    g = B.gerak_bulan_ini("rupiah", h)
    sama("rupiah melemah saat dolar naik", (g["ubah"] < 0, B.kalimat_seri("rupiah", g["ubah"], g["kapan"], angka.persen(abs(g["ubah"])))), (True, "Rupiah melemah 2,9% bulan ini"))


class Jawaban:
    def __init__(self, kode, isi):
        self.status_code, self.isi, self.text = kode, isi, json.dumps(isi)

    def json(self):
        return self.isi


def tes_model_ai():
    """Bot ini dipakai bertahun-tahun, sedangkan model Gemini diganti beberapa kali setahun."""
    dicoba, asli = [], ai.requests
    ok = Jawaban(200, {"candidates": [{"content": {"parts": [{"text": '{"halo": "ya"}'}]}}]})

    class Palsu:
        RequestException = asli.RequestException
        jawab = None

        @staticmethod
        def post(alamat, **_):
            dicoba.append(alamat.split("/models/")[1].split(":")[0])
            return Palsu.jawab(dicoba[-1])

        @staticmethod
        def get(alamat, **_):
            nama = ("gemini-9-pro", "gemini-9-flash-image", "gemini-8.5-flash", "gemini-9-flash", "gemini-9-flash-lite", "gemini-9-flash-tts", "text-embedding-9", "gemini-9-neon")
            return Jawaban(200, {"models": [{"name": "models/" + n, "supportedGenerationMethods": ["generateContent"]} for n in nama]})
    ai.requests = Palsu
    try:
        Palsu.jawab = lambda m: ok if m == "gemini-9-flash" else Jawaban(404, {"error": {"message": "not found"}})
        sama("semua model lama pensiun: cari penggantinya", (ai.tanya("K", "x"), dicoba[len(ai.P.AI_MODEL):]), ({"halo": "ya"}, ["gemini-9-flash-lite", "gemini-9-flash"]))
        dicoba.clear()
        Palsu.jawab = lambda m: ok if m == ai.P.AI_MODEL[1] else Jawaban(429, {"error": {"message": "quota"}})
        sama("jatah satu model habis: pindah ke model berikutnya", (ai.tanya("K", "x"), len(dicoba)), ({"halo": "ya"}, 2))
        for kode, isi, kata in ((403, {"error": {"message": "x", "details": [{"reason": "FREE_TIER_VERIFICATION_REQUIRED"}]}}, "verifikasi HP"), (401, {"error": {"message": "bad"}}, "ditolak"),
                                (429, {"error": {"message": "quota"}}, "429")):
            Palsu.jawab = lambda m, j=Jawaban(kode, isi): j
            try:
                ai.tanya("K", "x")
                sama(f"gemini {kode}", "terjawab", "gagal")
            except ai.GagalAi as e:
                sama(f"gemini {kode}", kata in str(e), True)
    finally:
        ai.requests = asli


# ================================================================ 8. catatan
def tes_catatan():
    with tempfile.TemporaryDirectory() as f:
        c = catatan.Catatan(f, "111:AAA", True)
        c["saham"]["ABCD"] = {"lot": 400}
        c.simpan()
        sama("catatan terkunci: tidak terbaca orang lain", b"ABCD" in open(os.path.join(f, "catatan.bin"), "rb").read(), False)
        sama("catatan terkunci: terbuka dengan token yang sama", catatan.Catatan(f, "111:AAA", True)["saham"]["ABCD"]["lot"], 400)
        try:
            catatan.Catatan(f, "222:BBB", True)
            sama("catatan terkunci: token lain ditolak", "terbuka", "ditolak")
        except catatan.TerkunciLain:
            sama("catatan terkunci: token lain ditolak", 1, 1)
        c = catatan.Catatan(f, "111:AAA", False)                  # pindah dari GitHub ke server
        c.simpan()
        sama("pindah ke server", (catatan.Catatan(f, "", False)["saham"]["ABCD"]["lot"], sorted(os.listdir(f))), (400, ["catatan.bin.lama", "catatan.json"]))


def tes_gambar():
    ukuran = []
    for n in (1, 6, 7, 24, 25, 60):
        ukuran.append(Image.open(io.BytesIO(gambar.rekap("2 Jan 2027", [(f"A{i:03d}", "aman") for i in range(n)], [], []))).height)
    sama("rekap banyak saham tidak memanjang terus", ukuran[-1] == ukuran[-2] == ukuran[-3], True)
    for judul in ("BI", "Pemerintah resmi menaikkan tarif royalti pertambangan batu bara dan nikel mulai awal tahun depan", "A" * 60):
        sama("judul " + judul[:20], len(gambar.berita(judul, "31 Des 2026", [], [], None, ["poin " * 40])) > 1000, True)


if __name__ == "__main__":
    for nama, f in list(globals().items()):
        if nama.startswith("tes_"):
            f()
    print(f"{len(LULUS)} lulus, {len(GAGAL)} gagal")
    sys.exit(bool(GAGAL))
