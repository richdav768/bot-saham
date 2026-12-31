"""Harga, dividen, dan laporan keuangan dari Yahoo Finance lewat pustaka yfinance.

Yahoo hanya memberi sekitar 4 laporan tahunan dan 5 laporan kuartal terakhir. Supaya lama-lama lengkap,
semua periode yang pernah terbaca disimpan di catatan bot (lihat gabung()).
"""
import bisect
import datetime as dt
import logging
import math
import time

import emiten
import waktu


class GagalAmbil(Exception):
    """Sumber data sedang tidak bisa dibaca. Dicoba lagi di putaran berikutnya."""


JEDA = (3, 8)                   # detik, jeda sebelum mencoba lagi
_memo = {}

LABA_RUGI = {
    "laba": ("NetIncome", "NetIncomeCommonStockholders"),
    "laba_pemilik": ("NetIncomeCommonStockholders",),
    "pendapatan": ("TotalRevenue", "OperatingRevenue"),
    "pokok": ("CostOfRevenue", "ReconciledCostOfRevenue"),
    "usaha": ("OperatingExpense", "SellingGeneralAndAdministration"),
    "bunga": ("InterestExpense", "InterestExpenseNonOperating"),
    "pajak": ("TaxProvision",),
    "eps": ("BasicEPS", "DilutedEPS"),
    "saham_rata": ("BasicAverageShares", "DilutedAverageShares"),
}
NERACA = {
    "ekuitas": ("StockholdersEquity", "CommonStockEquity"),
    "modal": ("TotalEquityGrossMinorityInterest", "StockholdersEquity", "CommonStockEquity"),
    "utang": ("TotalLiabilitiesNetMinorityInterest",),
    "saham": ("OrdinarySharesNumber", "ShareIssued"),
}
KAS = {"kas": ("OperatingCashFlow", "CashFlowFromContinuingOperatingActivities")}


class Harga:
    """Riwayat harga penutupan harian (sudah disesuaikan stock split, belum dikurangi dividen)."""

    def __init__(self, tgl, tutup, volume, dividen=None, split=None, mata="IDR"):
        self.tgl, self.tutup, self.volume = tgl, tutup, volume
        self.dividen, self.split, self.mata = dividen or {}, split or {}, mata

    @property
    def akhir(self):
        return self.tutup[-1]

    @property
    def tgl_akhir(self):
        return self.tgl[-1]

    def pada(self, d):
        """Penutupan terakhir pada atau sebelum tanggal d. None kalau belum ada harga."""
        i = bisect.bisect_right(self.tgl, d)
        return self.tutup[i - 1] if i else None

    def mulai(self, d):
        """(tanggal, penutupan) pertama pada atau setelah tanggal d."""
        i = bisect.bisect_left(self.tgl, d)
        return (self.tgl[i], self.tutup[i]) if i < len(self.tgl) else (None, None)

    def potong(self, a, b):
        """Daftar (tanggal, penutupan) dari a sampai b."""
        i, j = bisect.bisect_left(self.tgl, a), bisect.bisect_right(self.tgl, b)
        return list(zip(self.tgl[i:j], self.tutup[i:j]))

    def nilai_harian(self, n=20):
        """Rata-rata nilai transaksi harian, n hari bursa terakhir."""
        x = [c * v for c, v in zip(self.tutup[-n:], self.volume[-n:])]
        return sum(x) / len(x) if x else 0

    def gerak_harian(self, n=60):
        """Rata-rata gerak harian (volatilitas) dalam persen, n hari bursa terakhir."""
        c = self.tutup[-n - 1:]
        r = [math.log(b / a) for a, b in zip(c, c[1:]) if a > 0 and b > 0]
        if len(r) < 10:
            return None
        m = sum(r) / len(r)
        return math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1)) * 100

    def split_setelah(self, d):
        """Perkalian jumlah saham karena stock split setelah tanggal d (1 kalau tidak ada)."""
        k = 1.0
        for t, r in self.split.items():
            if t > d and r > 0:
                k *= r
        return k


def bersihkan():
    """Lupakan data di memori, supaya putaran berikutnya mengambil yang baru."""
    _memo.clear()


def _ticker(simbol):
    import yfinance as yf
    yf.config.debug.hide_exceptions = False
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    return yf.Ticker(simbol)


def _coba(kerja, apa):
    """Menjalankan kerja() dengan beberapa kali percobaan. None kalau Yahoo memang tidak punya datanya."""
    from yfinance.exceptions import YFDataException, YFRateLimitError, YFTickerMissingError
    salah = None
    for i in range(len(JEDA) + 1):
        try:
            return kerja()
        except YFTickerMissingError:
            return None
        except YFRateLimitError as e:
            salah = e
        except YFDataException as e:
            salah = e
        except Exception as e:                       # koneksi putus, jawaban rusak, dan sejenisnya
            if "Empty fundamentals" in str(e):
                return None
            salah = e
        if i < len(JEDA):
            time.sleep(JEDA[i])
    raise GagalAmbil(f"{apa}: {type(salah).__name__}: {str(salah)[:160]}")


def _ingat(kunci, kerja):
    if kunci not in _memo:
        _memo[kunci] = kerja()
    return _memo[kunci]


# ------------------------------------------------------------------ harga
def harga(simbol, tahun=6):
    """Objek Harga, atau None kalau kodenya tidak dikenal Yahoo."""
    def ambil():
        mulai, akhir = waktu.geser_bulan(waktu.hari_ini(), -12 * tahun), waktu.hari_ini() + dt.timedelta(days=1)
        t = _ticker(simbol)
        df = _coba(lambda: t.history(start=mulai.isoformat(), end=akhir.isoformat(), interval="1d", auto_adjust=False, actions=True, timeout=25), f"harga {simbol}")
        if df is None or df.empty or "Close" not in df:
            return None
        df = df[df["Close"].notna() & (df["Close"] > 0)]
        if df.empty:
            return None
        tgl = [x.date() for x in df.index]

        def aksi(kolom):
            return {d: float(v) for d, v in zip(tgl, df[kolom]) if v == v and v > 0} if kolom in df else {}
        volume = [float(v) if v == v else 0.0 for v in df["Volume"]] if "Volume" in df else [0.0] * len(tgl)
        return Harga(tgl, [float(v) for v in df["Close"]], volume, aksi("Dividends"), aksi("Stock Splits"))
    return _ingat(("harga", simbol, tahun), ambil)


def saham(kode, tahun=6):
    h = harga(kode + ".JK", tahun)
    if h is None and emiten.dikenal(kode):            # sahamnya pasti ada, jadi yang bermasalah Yahoo-nya, bukan kodenya
        _memo.pop(("harga", kode + ".JK", tahun), None)
        raise GagalAmbil(f"harga {kode}: jawaban Yahoo kosong")
    return h


# ------------------------------------------------------------------ laporan keuangan
def _baris(df, peta, hasil):
    if df is None or df.empty:
        return
    for kolom in df.columns:
        periode = kolom.date().isoformat()
        for nama, calon in peta.items():
            for c in calon:
                if c in df.index:
                    v = df.at[c, kolom]
                    if v == v and v is not None:
                        hasil.setdefault(periode, {}).setdefault(nama, float(v))
                        break


def laporan(kode):
    """{'tahun': {'2025-12-31': {...}}, 'kuartal': {'2026-09-30': {...}}}. Isinya kosong kalau Yahoo tidak punya."""
    def ambil():
        t = _ticker(kode + ".JK")
        hasil = {}
        for nama, freq in (("tahun", "yearly"), ("kuartal", "quarterly")):
            isi = {}
            for fungsi, peta in ((t.get_income_stmt, LABA_RUGI), (t.get_balance_sheet, NERACA), (t.get_cash_flow, KAS)):
                _baris(_coba(lambda f=fungsi: f(freq=freq), f"laporan {kode}"), peta, isi)
            hasil[nama] = {p: v for p, v in isi.items() if "laba" in v}
        return hasil
    return _ingat(("laporan", kode), ambil)


def gabung(lama, baru):
    """Menambahkan periode baru ke laporan yang sudah tersimpan. Angka terbaru yang dipakai."""
    for jenis in ("tahun", "kuartal"):
        simpan = lama.setdefault(jenis, {})
        for p, v in baru.get(jenis, {}).items():
            simpan[p] = {**simpan.get(p, {}), **v}
        for p in sorted(simpan)[:-(8 if jenis == "tahun" else 20)]:
            del simpan[p]
    return lama


# ------------------------------------------------------------------ keterangan emiten
def info(kode):
    """Nama, sektor, dan mata uang laporan. {} kalau tidak terbaca (bot tetap jalan tanpa ini)."""
    def ambil():
        try:
            i = _coba(lambda: _ticker(kode + ".JK").get_info(), f"info {kode}") or {}
        except GagalAmbil:
            return {}
        return {"nama": i.get("longName") or i.get("shortName"), "sektor": i.get("sector"), "industri": i.get("industry"),
                "mata": i.get("financialCurrency"), "saham": i.get("sharesOutstanding")}
    return _ingat(("info", kode), ambil)


def jadwal_laporan(kode):
    """Perkiraan tanggal laporan keuangan berikutnya menurut Yahoo, atau None."""
    def ambil():
        try:
            k = _coba(lambda: _ticker(kode + ".JK").get_calendar(), f"jadwal {kode}") or {}
        except GagalAmbil:
            return None
        t = [x for x in (k.get("Earnings Date") or []) if isinstance(x, dt.date)]
        return min(t) if t else None
    return _ingat(("jadwal", kode), ambil)
