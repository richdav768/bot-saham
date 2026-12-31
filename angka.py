"""Menulis dan membaca angka gaya Indonesia: koma untuk desimal, titik untuk ribuan."""
import re

SATUAN = ((1e12, "triliun"), (1e9, "miliar"), (1e6, "juta"), (1e3, "ribu"))


def rapi(x, desimal=0):
    """1234.5 -> 1.234,5 dan 3.0 -> 3"""
    s = f"{x:,.{desimal}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    if "," in s:
        s = s.rstrip("0").rstrip(",")
    return "0" if s in ("-0", "") else s


def persen(x):
    """3.4 -> 3,4% dan 22.4 -> 22%"""
    return rapi(x, 0 if abs(x) >= 9.95 else 1) + "%"


def bertanda(x):
    """+8%, −30%, 0%"""
    p = persen(abs(x))
    return p if p == "0%" else ("+" if x > 0 else "−") + p


def kali(x):
    """1.4 -> 1,4x dan 22.3 -> 22x"""
    return rapi(x, 0 if abs(x) >= 9.95 else 1) + "x"


def uang(x, mata="Rp"):
    """4.12e11 -> Rp412 miliar"""
    tanda, x = ("−" if x < 0 else ""), abs(x)
    for batas, nama in SATUAN:
        if x >= batas * 0.9995:
            n = x / batas
            return f"{tanda}{mata}{rapi(n, 0 if n >= 99.95 else 1 if n >= 9.995 else 2)} {nama}"
    return f"{tanda}{mata}{rapi(x)}"


def harga(x):
    return "Rp" + rapi(x)


def baca(s):
    """'1.500' -> 1500, '1,5' -> 1.5, '1.5' -> 1.5, '2.300,75' -> 2300.75"""
    s = s.strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{3}){2,}(\.\d+)?", s):
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


ANGKA = r"\d+(?:[.,]\d+)*"
_UANG = re.compile(rf"(?:rp\.?|idr)?\s*({ANGKA})\s*(triliun|trilyun|tril|tn|t|miliar|milyar|mil|m|juta|jt|j|ribu|rb|k)?(?![a-z])", re.I)
_KALI = {"t": 1e12, "tn": 1e12, "tril": 1e12, "triliun": 1e12, "trilyun": 1e12, "m": 1e9, "mil": 1e9, "miliar": 1e9, "milyar": 1e9,
         "j": 1e6, "jt": 1e6, "juta": 1e6, "k": 1e3, "rb": 1e3, "ribu": 1e3}


def baca_uang(s):
    """'50jt' -> 50000000, '1,5 miliar' -> 1500000000. None kalau tidak ada angkanya."""
    m = _UANG.search(s.strip())
    if not m:
        return None
    n = baca(m.group(1))
    return None if n is None else n * _KALI.get((m.group(2) or "").lower(), 1)


def kecil_awal(s):
    """Huruf pertama jadi kecil, kecuali singkatan seperti ROE."""
    return s if len(s) > 1 and s[1].isupper() else s[:1].lower() + s[1:]


def besar_awal(s):
    return s[:1].upper() + s[1:]
