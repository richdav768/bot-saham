"""Membaca alasan beli dan kondisi jual yang kamu tulis, lalu mengukurnya dengan angka laporan.

Contoh: "Laba tumbuh di atas 10%" -> {"u": "laba_tumbuh", "a": ">", "b": 10}
"""
import math
import re

import analisis
import waktu
from angka import ANGKA, baca, baca_uang, harga, kali, persen, uang

# u = ukuran, a = arah, b = batas, n = berapa kali berturut-turut, p = "tahun" atau "kuartal"
NAMA_UKURAN = {
    "laba_tumbuh": "laba tumbuh", "pendapatan_tumbuh": "pendapatan tumbuh", "laba": "laba", "roe": "ROE", "margin": "margin laba",
    "utang": "utang", "kas": "arus kas", "per": "PER", "pbv": "PBV", "yield": "dividen per harga saham", "npl": "kredit macet",
    "car": "modal bank (CAR)", "dividen": "dividen dibagi", "dividen_tumbuh": "dividen naik", "tanpa_dividen": "dividen tidak dibagi",
    "rugi": "rugi", "laba_turun": "laba turun", "harga": "harga saham", "harga_ubah": "perubahan harga", "bahaya": "tanda bahaya",
}
TAHUNAN = ("dividen", "dividen_tumbuh", "tanpa_dividen")       # hanya bisa dinilai setahun sekali
HARIAN = ("harga", "harga_ubah")                               # dinilai dari harga penutupan
SEMUA_LAPORAN = tuple(u for u in NAMA_UKURAN if u not in TAHUNAN + HARIAN + ("bahaya",))

_ATAS = r"di ?atas|lebih (?:dari|besar|tinggi|banyak)|melebihi|melewati|menembus|tembus|minimal|minimum|min\.?\b|paling (?:sedikit|rendah|kecil)|>"
_BAWAH = r"di ?bawah|kurang dari|lebih (?:kecil|rendah|sedikit)|tidak (?:lebih|sampai)|maksimal|maksimum|maks\.?\b|max\b|paling (?:banyak|tinggi|besar)|jatuh ke|turun (?:ke|sampai)|<"
_SAMA = r"minimal|minimum|min\.?\b|maksimal|maksimum|maks\.?\b|max\b|paling|tidak lebih|>=|<=|≥|≤"
_NAIK = r"tumbuh|bertumbuh|naik|meningkat|kenaikan|pertumbuhan|bertambah|growth"
_TURUN = r"turun|menurun|anjlok|merosot|berkurang|jatuh|penurunan|negatif|minus"
_BILANG = {"satu": 1, "se": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5}


def _berturut(t):
    """'2 tahun berturut-turut' -> (2, 'tahun')"""
    m = re.search(r"(\d+|satu|dua|tiga|empat|lima)\s*(?:x|kali)?\s*(tahun|kuartal|triwulan)", t)
    if not m or not (re.search(r"berturut|beruntun|terus", t) or re.search(r"\b(rugi|merugi|turun|menurun|negatif)\b", t)):
        return None, None
    n = _BILANG.get(m.group(1)) or int(m.group(1))
    return min(n, 5), "tahun" if m.group(2) == "tahun" else "kuartal"


def _angka(t):
    """Angka pertama yang bukan bagian dari '2 tahun berturut-turut'. (nilai, satuan)"""
    t = re.sub(rf"({ANGKA})\s*(tahun|kuartal|triwulan|bulan)", " ", t)
    m = re.search(rf"({ANGKA})\s*(%|persen|x\b|kali)?", t)
    if not m:
        return None, None
    return baca(m.group(1)), "%" if m.group(2) in ("%", "persen") else "x" if m.group(2) else None


def _arah(t, bawaan):
    t = t.replace("≥", ">=").replace("≤", "<=")
    a = "<" if re.search(_BAWAH, t) else ">" if re.search(_ATAS, t) else bawaan
    return a + ("=" if re.search(_SAMA, t) else "")


def baca_alasan(teks, jual=False):
    """Mengubah satu kalimat jadi ukuran. None kalau tidak bisa diukur."""
    t = " " + re.sub(r"\s+", " ", teks.lower().strip()) + " "
    n, per = _berturut(t)
    x, satuan = _angka(t)
    if x is None and re.search(r"(dua|double) digit", t):
        x, satuan = 10.0, "%"
    kabur = x is None and re.search(r"tinggi|besar|cepat|pesat|kencang|signifikan|bagus|kuat|lumayan|digit", t)
    kebalikan = (lambda a: ("<" if a == ">" else ">")) if jual else (lambda a: a)

    def hasil(u, a=None, b=None, **lain):
        return {"u": u, "a": a, "b": b, **{k: v for k, v in lain.items() if v is not None}}

    def ukur(u, arah_beli, batas=None):
        b = x if batas is None else batas
        return None if b is None else hasil(u, _arah(t, kebalikan(arah_beli)), b)

    # ---- tanda bahaya
    for pola, jenis in ((r"suspen|digembok", "suspensi"), (r"rights? ?issue|hmetd", "rights issue"),
                        (r"opini|disclaimer|auditor", "opini auditor"), (r"terpusat|terkonsentrasi|\bhsc\b", "kepemilikan terpusat")):
        if re.search(pola, t):
            return hasil("bahaya", None, jenis) if jual else None
    # ---- khusus bank
    if re.search(r"\bnpl\b|(kredit|pinjaman) (macet|bermasalah)", t):
        return ukur("npl", "<")
    if re.search(r"\bcar\b|kecukupan modal|rasio modal", t):
        return ukur("car", ">")
    # ---- dividen
    if re.search(r"dividen|deviden|dividend|yield", t):
        if x is not None and (satuan == "%" or "yield" in t) and not re.search(_NAIK + "|" + _TURUN, t):
            return ukur("yield", ">")
        if re.search(r"(tidak|tak|gak|ga|nggak|stop|berhenti|dihentikan|dihapus|batal|absen)\b", t):
            return hasil("tanpa_dividen")
        if re.search(_NAIK, t):
            return hasil("dividen_tumbuh", _arah(t, ">"), x or 0)
        if re.search(_TURUN, t):
            return hasil("dividen_tumbuh", "<", -abs(x or 0))
        return hasil("dividen") if re.search(r"bagi|rutin|tiap|setiap|konsisten|selalu|ada|tahun", t) and not jual else None
    # ---- rasio
    if re.search(r"\broe\b|return on equity", t):
        return ukur("roe", ">")
    if "margin" in t:
        return ukur("margin", ">")
    if re.search(r"\bpbv\b|\bpb\b|p/b|price to book", t):
        return ukur("pbv", "<")
    if re.search(r"\bper\b(?!\s*(?:tahun|kuartal|bulan|saham|lembar|hari|unit))|\bpe\b|p/e", t):
        return ukur("per", "<")
    if re.search(r"\bh?utang\b|\bder\b|liabilitas", t):
        return ukur("utang", "<", x / 100 if x is not None and satuan == "%" else None)
    # ---- arus kas
    if re.search(r"arus kas|cash ?flow|kas operasi", t):
        minus = re.search(r"negatif|minus", t)
        if minus and re.search(r"tidak|tak|bukan", t):
            minus = None
        return hasil("kas", "<" if minus else ">", 0, n=n, p=per)
    # ---- rugi dan laba
    if re.search(r"\b(me)?rugi\b", t):
        if re.search(r"(tidak|tak|gak|ga|belum)( pernah)? (me)?rugi", t):
            return hasil("laba", ">", 0)
        return hasil("rugi", n=n or 1, p=per or "tahun")
    for pola, u in ((r"laba|profit|keuntungan|\blaba bersih\b|earning", "laba"), (r"pendapatan|penjualan|omzet|omset|revenue|sales", "pendapatan")):
        if not re.search(pola, t):
            continue
        naik, turun = re.search(_NAIK, t), re.search(_TURUN, t)
        if turun and not naik:
            if n and n > 1 and u == "laba":
                return hasil("laba_turun", n=n, p=per)
            return hasil(u + "_tumbuh", "<", -abs(x) if x is not None and satuan == "%" else 0)
        if naik and kabur:                                    # "laba tumbuh pesat": pesat itu berapa?
            return None
        if naik:
            return hasil(u + "_tumbuh", _arah(t, kebalikan(">") if x is not None else ">"), x if x is not None and satuan != "x" else 0)
        if u == "laba" and re.search(r"positif|untung|surplus", t):
            return hasil("laba", ">", 0)
        if x is not None and satuan == "%":                  # "laba di atas 10%" maksudnya pertumbuhan
            return hasil(u + "_tumbuh", _arah(t, kebalikan(">")), x)
        if u == "laba" and re.search(r"triliun|miliar|\bt\b|\bm\b", t):
            return hasil("laba", _arah(t, kebalikan(">")), baca_uang(re.sub(r"^.*?(?=\d)", "", t)))
        return None
    # ---- harga saham (kondisi jual)
    if jual and re.search(r"harga|cut ?loss|turun|naik|saham|untung|cuan", t):
        naik, turun = re.search(_NAIK + r"|untung|cuan", t), re.search(_TURUN + r"|cut ?loss", t)
        if x is not None and satuan == "%":
            return hasil("harga_ubah", ">", x) if naik and not turun else hasil("harga_ubah", "<", -abs(x))
        if x is not None:
            return hasil("harga", _arah(t, "<"), x)
    return None


def pecah(teks):
    """Memecah pesan jadi beberapa alasan: per baris, per nomor, atau dipisah titik koma dan koma."""
    baris = [b for b in re.split(r"\n|;|(?:^|\s)\d+[.)]\s+", teks) if b and b.strip(" .-•*")]
    hasil = []
    for b in baris:
        b = re.sub(r"^\d+[.)]\s+", "", b.strip(" .-•*\t"))
        bagian = re.split(r",\s+(?=[a-zA-Z])|\s+(?:dan|serta|&)\s+", b)
        if len(bagian) > 1 and all(baca_alasan(x) for x in bagian):
            hasil += [x.strip() for x in bagian]
        else:
            hasil.append(b)
    return hasil


# ================================================================ mengukur
class Hasil:
    """Hasil mengukur satu alasan pada satu laporan."""

    def __init__(self, lolos, label, ringkas, asli="", nilai=None):
        self.lolos, self.label, self.ringkas, self.asli, self.nilai = lolos, label, ringkas, asli, nilai


def _banding(x, a, b):
    if a.startswith(">"):
        return x >= b - 1e-9 if a == ">=" else x > b + 1e-9
    return x <= b + 1e-9 if a == "<=" else x < b - 1e-9


def _tumbuh(kini, lalu):
    if kini is None or lalu is None:
        return None
    if lalu <= 0:
        return math.inf if kini > 0 else -math.inf
    return (kini / lalu - 1) * 100


def teks_tumbuh(g):
    if g == math.inf:
        return "berbalik untung"
    if g == -math.inf:
        return "masih rugi"
    return "tidak berubah" if persen(abs(g)) == "0%" else ("tumbuh " if g > 0 else "turun ") + persen(abs(g))


# Di Yahoo, angka kuartal berarti kuartal itu saja. Angka yang kamu ketik dihitung sejak Januari, seperti yang tertulis di laporannya.
# Keduanya sama untuk kuartal 1 dan laporan tahunan, tapi berbeda untuk kuartal 2 dan 3, jadi tidak boleh dicampur.
ALIRAN = ("laba", "pendapatan", "pokok", "usaha", "bunga", "pajak", "kas")


def _pertama(*x):
    return next((v for v in x if v is not None), None)


def _dulu(periode):
    return waktu.tahun_lalu(waktu.dari_iso(periode)).isoformat()


def _campur(jenis, periode):
    """True untuk kuartal 2 dan 3, yang angka kuartalnya berbeda dari angka sejak Januari."""
    return jenis == "kuartal" and waktu.dari_iso(periode).month > 3


def _sejak_januari(d, jenis, periode, kolom):
    """Angka sejak Januari: yang kamu ketik, atau jumlah kuartal-kuartalnya di Yahoo. None kalau belum lengkap."""
    ketikan = d.isian.get(jenis, {}).get(periode, {}).get(kolom)
    if ketikan is None:
        ketikan = d.isian.get(jenis, {}).get(waktu.akhir_bulan(int(periode[:4]) + 1, int(periode[5:7])).isoformat(), {}).get(kolom + "_lalu")
    if ketikan is not None:
        return ketikan
    if jenis == "tahun":
        return d.lap.get("tahun", {}).get(periode, {}).get(kolom)
    t, total = waktu.dari_iso(periode), 0
    for _ in range(waktu.kuartal(t)):
        x = d.lap.get("kuartal", {}).get(t.isoformat(), {}).get(kolom)
        if x is None:
            return None
        total += x
        t = waktu.kuartal_lalu(t)
    return total


def angka_periode(d, jenis, periode):
    """Angka satu laporan beserta pembandingnya tahun lalu: laba, laba_lalu, pendapatan, pendapatan_lalu, dan seterusnya.

    Setiap pasangan (tahun ini dan tahun lalu) selalu dihitung dengan cara yang sama.
    """
    v, dulu = dict(d.angka(jenis, periode)), _dulu(periode)
    yahoo, yahoo0 = d.lap.get(jenis, {}).get(periode, {}), d.lap.get(jenis, {}).get(dulu, {})
    for k in ALIRAN:
        pasangan = yahoo.get(k), yahoo0.get(k)
        if None in pasangan:
            januari = _sejak_januari(d, jenis, periode, k), _sejak_januari(d, jenis, dulu, k)
            pasangan = januari if _campur(jenis, periode) else tuple(map(_pertama, pasangan, januari))
        v[k], v[k + "_lalu"] = pasangan if None not in pasangan else (v.get(k), None)
    return {k: x for k, x in v.items() if x is not None}


def satu_sumber(d, jenis, periode, *kolom):
    """Beberapa angka dari laporan yang sama dengan cara hitung yang sama. None kalau ada yang belum ada."""
    yahoo = d.lap.get(jenis, {}).get(periode, {})
    x = [yahoo.get(k) for k in kolom]
    if None in x:
        campur = _campur(jenis, periode)
        x = [_sejak_januari(d, jenis, periode, k) if campur else _pertama(y, _sejak_januari(d, jenis, periode, k)) for k, y in zip(kolom, x)]
    return None if None in x else x


def tersedia(d, jenis, periode, kolom):
    """Apakah angka ini sudah ada, dalam bentuk yang bisa dipasangkan dengan angka ketikanmu?"""
    if kolom in ("modal", "ekuitas"):
        v = d.angka(jenis, periode)
        return _pertama(v.get("modal"), v.get("ekuitas")) is not None
    if kolom.removesuffix("_lalu") not in ALIRAN:
        return d.angka(jenis, periode).get(kolom) is not None
    p = _dulu(periode) if kolom.endswith("_lalu") else periode
    return _sejak_januari(d, jenis, p, kolom.removesuffix("_lalu")) is not None


def _kuartal_saja(d, periode, kolom):
    """Angka satu kuartal saja. Angka ketikanmu dikurangi angka sejak Januari di kuartal sebelumnya."""
    x = d.lap.get("kuartal", {}).get(periode, {}).get(kolom)
    if x is not None:
        return x
    kini, t = _sejak_januari(d, "kuartal", periode, kolom), waktu.dari_iso(periode)
    if kini is None or t.month == 3:
        return kini
    lalu = _sejak_januari(d, "kuartal", waktu.kuartal_lalu(t).isoformat(), kolom)
    return None if lalu is None else kini - lalu


def _setahun(d, jenis, periode, kolom):
    """Angka 12 bulan yang berakhir di periode itu. Kalau kuartalnya belum lengkap, disetahunkan."""
    if jenis == "tahun":
        return d.angka("tahun", periode).get(kolom)
    total = analisis.empat_kuartal(d.lap.get("kuartal", {}), periode, kolom)
    if total is None:
        t = waktu.dari_iso(periode)
        kini, lalu = _sejak_januari(d, "kuartal", periode, kolom), _sejak_januari(d, "kuartal", _dulu(periode), kolom)
        setahun_lalu = d.angka("tahun", f"{t.year - 1}-12-31").get(kolom)
        if None not in (kini, lalu, setahun_lalu):
            return setahun_lalu + kini - lalu                # setahun penuh lalu, ditambah tahun ini, dikurangi bulan yang sama tahun lalu
        satu = d.lap.get("kuartal", {}).get(periode, {}).get(kolom)
        total = kini * 12 / t.month if kini is not None else satu * 4 if satu is not None else None
    return total


def label_laporan(jenis, periode):
    return "Laporan tahunan" if jenis == "tahun" else waktu.nama_kuartal(waktu.dari_iso(periode))


def ukur(u, d, jenis, periode):
    """Mengukur satu alasan pada laporan tertentu. Hasil dengan lolos=None berarti datanya belum ada."""
    k, a, b = u["u"], u.get("a"), u.get("b")
    label = label_laporan(jenis, periode)
    v = angka_periode(d, jenis, periode)
    m = d.mata
    kosong = Hasil(None, label, "belum ada data")

    if k in ("laba_tumbuh", "pendapatan_tumbuh"):
        kolom = k.split("_")[0]
        kini, lalu = v.get(kolom), v.get(kolom + "_lalu")
        g = _tumbuh(kini, lalu)
        if g is None:
            return kosong
        return Hasil(_banding(g, a, b), label, teks_tumbuh(g), f"{uang(kini, m)}, tahun lalu {uang(lalu, m)}", g)
    if k == "laba":
        x = _setahun(d, jenis, periode, "laba") if b else v.get("laba")
        if x is None:
            return kosong
        return Hasil(_banding(x * (d.ke_rupiah() if b else 1), a, b), label, ("laba " if x > 0 else "rugi ") + uang(abs(x), m), "", x)
    if k == "roe":
        laba, e = _setahun(d, jenis, periode, "laba"), v.get("ekuitas") or v.get("modal")
        if laba is None or not e:
            return kosong
        x = laba / e * 100 if e > 0 else -100
        return Hasil(_banding(x, a, b), label, persen(x), f"laba setahun {uang(laba, m)}, modal {uang(e, m)}", x)
    if k == "margin":
        laba, jual = satu_sumber(d, jenis, periode, "laba", "pendapatan") or (None, None)
        if not jual:
            return kosong
        x = laba / jual * 100
        return Hasil(_banding(x, a, b), label, persen(x), f"laba {uang(laba, m)}, pendapatan {uang(jual, m)}", x)
    if k == "utang":
        utang, modal = v.get("utang"), v.get("modal") or v.get("ekuitas")
        if utang is None or modal is None:
            return kosong
        x = utang / modal if modal > 0 else math.inf
        return Hasil(_banding(x, a, b), label, kali(x) + " modal" if modal > 0 else "modal minus", f"utang {uang(utang, m)}, modal {uang(modal, m)}", x)
    if k == "kas":
        if u.get("n", 1) > 1:
            return _beruntun(u, d, "kas", label, lambda q: q["kas"] < 0, "arus kas minus")
        x = _setahun(d, jenis, periode, "kas") if jenis == "kuartal" else v.get("kas")
        if x is None:
            return kosong
        return Hasil(_banding(x, a, b), label, ("masuk " if x > 0 else "keluar ") + uang(abs(x), m), "", x)
    if k in ("npl", "car"):
        x = v.get(k)
        return kosong if x is None else Hasil(_banding(x, a, b), label, persen(x), "", x)
    if k in ("per", "pbv", "yield"):
        w = analisis.valuasi(d) if k != "yield" else None
        if k == "yield":
            awal = waktu.geser_bulan(d.h.tgl_akhir, -12)
            total = sum(x for t, x in d.h.dividen.items() if t > awal)
            x = total / d.h.akhir * 100
            return Hasil(_banding(x, a, b), "12 bulan terakhir", persen(x), f"dividen {harga(total)}, harga {harga(d.h.akhir)}", x)
        x = (w or {}).get(k)
        if x is None:
            return Hasil(False, label, "masih rugi") if k == "per" and w else kosong
        return Hasil(_banding(x, a, b), label, kali(x), f"harga {harga(d.h.akhir)}", x)
    if k == "rugi":
        if u.get("n", 1) == 1:
            x = d.angka(u["p"], periode).get("laba") if u["p"] == jenis else None
            return kosong if x is None else Hasil(x < 0, label, ("rugi " if x < 0 else "laba ") + uang(abs(x), m), "", x)
        return _beruntun(u, d, "laba", label, lambda q: q["laba"] < 0, "rugi")
    if k == "laba_turun":
        def turun(q):
            return q.get("laba_lalu") is not None and q["laba"] < q["laba_lalu"]
        return _beruntun(u, d, "laba", label, turun, "laba turun")
    return kosong


def _beruntun(u, d, kolom, label, syarat, kata):
    """Terjadi n kali berturut-turut? Dinilai dari n laporan terakhir."""
    def angka(p):
        v = angka_periode(d, u["p"], p)
        if u["p"] == "kuartal" and u["u"] != "laba_turun":       # rugi atau tidaknya dilihat dari kuartal itu saja
            v[kolom] = _kuartal_saja(d, p, kolom)
        return v
    semua = [(p, angka(p)) for p in d.periode(u["p"])]
    ps, q = [list(x) for x in zip(*[(p, v) for p, v in semua if v.get(kolom) is not None][-u["n"]:])] or ([], [])
    if len(ps) < u["n"]:
        return Hasil(None, label, "belum ada data")
    kena = [bool(syarat(x)) for x in q]
    kali_ = 0
    for x in reversed(kena):
        if not x:
            break
        kali_ += 1
    asli = ", ".join(f"{p[:4] if u['p'] == 'tahun' else waktu.nama_kuartal(waktu.dari_iso(p)).lower()} {uang(x[kolom], d.mata)}" for p, x in zip(ps, q))
    satuan = "tahun" if u["p"] == "tahun" else "kuartal"
    return Hasil(all(kena), label, f"{kata} {kali_} {satuan} berturut-turut" if kali_ else f"tidak {kata}", asli, kali_)


def ukur_tahunan(u, h, tahun):
    """Dividen dinilai per tahun kalender yang sudah selesai."""
    total = {t: sum(x for d, x in h.dividen.items() if d.year == t) for t in (tahun - 1, tahun)}
    label = f"Tahun {tahun}"
    if h.tgl[0].year > tahun - (1 if u["u"] == "dividen_tumbuh" else 0) or (h.tgl[0].year == tahun and h.tgl[0].month > 3):
        return Hasil(None, label, "belum ada data")
    if u["u"] == "dividen_tumbuh":
        g = _tumbuh(total[tahun], total[tahun - 1])
        if total[tahun - 1] == 0:
            return Hasil(None, label, "belum ada data")
        return Hasil(_banding(g, u["a"], u["b"]), label, teks_tumbuh(g), f"{harga(total[tahun])} per saham, tahun lalu {harga(total[tahun - 1])}", g)
    ada = total[tahun] > 0
    return Hasil(ada if u["u"] == "dividen" else not ada, label, f"dibagi {harga(total[tahun])} per saham" if ada else "tidak dibagi", "", total[tahun])


def ukur_harian(u, h, dasar):
    """Kondisi jual dari harga. dasar: harga belimu, atau harga saat mulai dipantau."""
    x = h.akhir
    if u["u"] == "harga":
        return Hasil(_banding(x, u["a"], u["b"]), "Harga sekarang", harga(x), "", x)
    if not dasar:
        return Hasil(None, "Harga sekarang", harga(x))
    g = (x / dasar - 1) * 100
    return Hasil(_banding(g, u["a"], u["b"]), "Harga sekarang", f"{harga(x)}, {teks_tumbuh(g).replace('tumbuh', 'naik')}", f"harga awal {harga(dasar)}", g)


# ------------------------------------------------------------------ kenapa meleset
def sebab(d, jenis, periode, target=None):
    """Penyebab terbesar menurut angka laporan, atau None kalau rinciannya tidak ada. target: pertumbuhan laba yang kamu harapkan."""
    v, v0 = d.lap.get(jenis, {}).get(periode, {}), d.lap.get(jenis, {}).get(_dulu(periode), {})
    kini, lalu = v.get("pendapatan"), v0.get("pendapatan")
    if not kini or not lalu or kini <= 0 or lalu <= 0:
        return None
    calon = []
    if kini < lalu:
        kotor = (lalu - (v0.get("pokok") or 0)) / lalu
        calon.append(((lalu - kini) * max(kotor, 0.1), f"penjualan turun {persen((1 - kini / lalu) * 100)}"))
    for kolom, nama in (("pokok", "beban pokok"), ("usaha", "beban usaha"), ("bunga", "beban bunga"), ("pajak", "pajak")):
        a, b = v.get(kolom), v0.get(kolom)
        if a is None or b is None or b <= 0 or a <= b:
            continue
        lebih = a - b * (kini / lalu)                     # naik lebih cepat daripada penjualan
        if lebih > 0:
            calon.append((lebih, f"{nama} naik {persen((a / b - 1) * 100)}"))
    if calon and max(calon)[0] > 0.002 * kini:
        return max(calon)[1]
    tumbuh = (kini / lalu - 1) * 100
    return f"penjualan hanya tumbuh {persen(tumbuh)}" if target is not None and 0 <= tumbuh < target else None


# ------------------------------------------------------------------ bot tidak yakin
def ragu(d, jenis, periode, selisih):
    """(angka 1, keterangan 1, angka 2, keterangan 2) kalau dua angka laba yang seharusnya sama ternyata berbeda."""
    yahoo_, isian = d.lap.get(jenis, {}).get(periode, {}), d.isian.get(jenis, {}).get(periode, {})

    def beda(a, b):
        return a is not None and b is not None and max(abs(a), abs(b)) > 0 and abs(a - b) / max(abs(a), abs(b)) > selisih
    laba = yahoo_.get("laba")
    kw = d.lap.get("kuartal", {})
    if isian.get("laba") is not None and laba is not None:
        pembanding = laba
        if jenis == "kuartal" and (isian.get("bulan") or 3) > 3:       # yang kamu isi kumulatif sejak Januari
            t, bagian = waktu.dari_iso(periode), []
            for _ in range(isian["bulan"] // 3):
                bagian.append(kw.get(t.isoformat(), {}).get("laba"))
                t = waktu.kuartal_lalu(t)
            pembanding = None if None in bagian else sum(bagian)
        if beda(isian["laba"], pembanding):
            return isian["laba"], "Yang kamu isi", pembanding, "di Yahoo"
    if jenis == "tahun":
        empat = analisis.empat_kuartal(kw, periode, "laba")
        if beda(laba, empat):
            return laba, "Di laporan tahunan", empat, "jumlah 4 kuartalnya"
    eps, n = yahoo_.get("eps"), yahoo_.get("saham_rata")
    if laba and eps and n and abs(eps) >= 10:
        dari_eps = eps * n
        # laba per saham kuartalan kadang ditulis kumulatif sejak Januari, jadi dua-duanya dicocokkan
        cocok, t, total = [laba], waktu.dari_iso(periode), 0
        if jenis == "kuartal":
            for _ in range(waktu.kuartal(t)):
                q = kw.get(t.isoformat(), {}).get("laba")
                if q is None:
                    return None
                total += q
                t = waktu.kuartal_lalu(t)
            cocok.append(total)
        if all(beda(x, dari_eps) for x in cocok):
            return laba, "Di tabel", dari_eps, "dari laba per saham"
    return None
