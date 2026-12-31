"""Waktu dan tanggal dalam WIB."""
import calendar
import datetime as dt
from zoneinfo import ZoneInfo

WIB = ZoneInfo("Asia/Jakarta")
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember")
PENDEK = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")

_jam_uji = None                 # hanya dipakai saat pengujian


def kini():
    return _jam_uji() if _jam_uji else dt.datetime.now(WIB)


def hari_ini():
    return kini().date()


def tgl(d):
    """31 Des 2026"""
    return f"{d.day} {PENDEK[d.month - 1]} {d.year}"


def tgl_bulan(d):
    """14 Januari"""
    return f"{d.day} {BULAN[d.month - 1]}"


def bulan_tahun(tahun, bulan):
    """Januari 2025"""
    return f"{BULAN[bulan - 1]} {tahun}"


def dari_iso(s):
    try:
        return dt.date.fromisoformat(str(s)[:10])
    except (TypeError, ValueError):
        return None


def geser_bulan(d, n):
    """Tanggal n bulan setelah (atau sebelum) d."""
    i = d.year * 12 + d.month - 1 + n
    t, b = divmod(i, 12)
    return dt.date(t, b + 1, min(d.day, calendar.monthrange(t, b + 1)[1]))


def akhir_bulan(tahun, bulan):
    return dt.date(tahun, bulan, calendar.monthrange(tahun, bulan)[1])


def bulan_antara(a, b):
    """Daftar 'YYYY-MM' dari (tahun, bulan) a sampai b, termasuk keduanya."""
    i, j = a[0] * 12 + a[1] - 1, b[0] * 12 + b[1] - 1
    return [f"{k // 12}-{k % 12 + 1:02d}" for k in range(i, j + 1)]


# ------------------------------------------------------------------ laporan keuangan
def kuartal(d):
    return (d.month - 1) // 3 + 1


def nama_kuartal(d):
    """Kuartal 3"""
    return f"Kuartal {kuartal(d)}"


def kuartal_lalu(d):
    """Akhir kuartal sebelum d. 2026-09-30 -> 2026-06-30"""
    g = geser_bulan(d.replace(day=1), -3)
    return akhir_bulan(g.year, g.month)


def tahun_lalu(d):
    """Akhir kuartal yang sama tahun lalu."""
    return akhir_bulan(d.year - 1, d.month)


def kuartal_terakhir(d):
    """Akhir kuartal terakhir yang sudah selesai pada tanggal d."""
    b = (d.month - 1) // 3 * 3
    return akhir_bulan(d.year, b) if b else dt.date(d.year - 1, 12, 31)


def batas_laporan(akhir):
    """Batas penyampaian laporan ke BEI: 30 Apr, 31 Jul, 31 Okt, dan 31 Mar untuk laporan tahunan."""
    if akhir.month == 12:
        return dt.date(akhir.year + 1, 3, 31)
    g = geser_bulan(akhir.replace(day=1), 1)
    return akhir_bulan(g.year, g.month)
