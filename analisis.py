"""Kesehatan perusahaan, harga murah atau mahal, dan dampak menjual. Semuanya dihitung dari angka, tanpa AI."""
import datetime as dt
import math

import pengaturan as P
import waktu
from angka import kali, persen


# ------------------------------------------------------------------ kesehatan, 5 hal
def _tahun_dividen(h):
    """(berapa tahun dibagi, dari berapa tahun)"""
    kini = waktu.hari_ini().year
    ada = {d.year for d in h.dividen}
    akhir = kini if kini in ada else kini - 1
    awal = max(akhir - 4, h.tgl[0].year + (0 if h.tgl[0].month <= 3 else 1))
    tahun = list(range(awal, akhir + 1))
    return sum(t in ada for t in tahun), len(tahun)


def kesehatan(d):
    """{'butir': [(nama, teks, True/False/None)], 'lulus', 'dari', 'label'}. None pada butir = datanya belum ada."""
    lap, h, jenis = d.lap, d.h, d.jenis
    tahun = lap.get("tahun", {})
    ps = sorted(tahun)[-5:]
    laba = [tahun[p]["laba"] for p in ps]
    butir = []

    if len(laba) >= 2:
        turun = sum(b < a for a, b in zip(laba, laba[1:]))
        if min(laba) <= 0:
            butir.append(("Laba", "masih rugi" if laba[-1] <= 0 else "pernah rugi", False))
        elif turun >= 2:
            butir.append(("Laba", "naik turun", False))
        else:
            g = ((laba[-1] / laba[0]) ** (1 / (len(laba) - 1)) - 1) * 100
            butir.append(("Laba", ("+" if g >= 0 else "−") + persen(abs(g)) + " per tahun", g >= P.SEHAT_LABA))
    else:
        butir.append(("Laba", "belum ada data", None))

    v = tahun.get(ps[-1], {}) if ps else {}
    if v.get("ekuitas"):
        roe = v["laba"] / v["ekuitas"] * 100 if v["ekuitas"] > 0 else -100
        butir.append(("ROE", persen(roe) if v["ekuitas"] > 0 else "modal minus", roe >= P.SEHAT_ROE))
    else:
        butir.append(("ROE", "belum ada data", None))

    if jenis == "bank":
        npl, car = d.isian_akhir("npl"), d.isian_akhir("car")
        butir.append(("Kredit macet", "belum diisi" if npl is None else persen(npl), None if npl is None else npl <= P.SEHAT_NPL))
    else:
        kas = [tahun[p]["kas"] for p in ps if tahun[p].get("kas") is not None]
        n = sum(k > 0 for k in kas)
        butir.append(("Arus kas", f"positif {n}/{len(kas)} tahun" if kas else "belum ada data", n / len(kas) >= P.SEHAT_RUTIN if kas else None))

    n, dari = _tahun_dividen(h) if h else (0, 0)
    butir.append(("Dividen", f"dibagi {n}/{dari} tahun" if dari else "belum ada data", n / dari >= P.SEHAT_RUTIN if dari else None))

    if jenis == "bank":
        butir.append(("Modal (CAR)", "belum diisi" if car is None else persen(car), None if car is None else car >= P.SEHAT_CAR))
    else:
        r = [(p, tahun[p]["utang"] / tahun[p]["modal"]) for p in ps if tahun[p].get("utang") is not None and (tahun[p].get("modal") or 0) > 0]
        kw = lap.get("kuartal", {})
        for p in sorted(kw, reverse=True)[:1]:
            if p > (r[-1][0] if r else "") and kw[p].get("utang") is not None and (kw[p].get("modal") or 0) > 0:
                r.append((p, kw[p]["utang"] / kw[p]["modal"]))
        if r:
            x = r[-1][1]
            naik = len(r) > 1 and x > r[-2][1] * 1.1 and x > P.SEHAT_UTANG
            butir.append(("Utang", ("naik, " if naik else "") + kali(x) + " modal", x <= P.SEHAT_UTANG))
        else:
            butir.append(("Utang", "modal minus" if v.get("modal") is not None and v["modal"] <= 0 else "belum ada data",
                          False if v.get("modal") is not None and v["modal"] <= 0 else None))

    ada = [b for b in butir if b[2] is not None]
    lulus = sum(b[2] for b in ada)
    n = lulus / len(ada) if ada else 0
    label = None if len(ada) < 3 else "BAIK" if n >= 0.8 else "CUKUP" if n >= 0.6 else "BURUK"
    return {"butir": butir, "lulus": lulus, "dari": len(ada), "label": label}


def laba_tahunan(lap, n=5):
    """[(tahun, laba)] untuk grafik."""
    t = lap.get("tahun", {})
    return [(int(p[:4]), t[p]["laba"]) for p in sorted(t)[-n:]]


# ------------------------------------------------------------------ harga: MURAH, WAJAR, MAHAL
def laba_setahun(lap):
    """Laba 12 bulan terakhir: 4 kuartal terakhir kalau lengkap, kalau tidak laporan tahunan terakhir. (laba, periode)"""
    k, t = lap.get("kuartal", {}), lap.get("tahun", {})
    if k:
        akhir = max(k)
        n = empat_kuartal(k, akhir, "laba")
        if n is not None and akhir >= max(t, default=""):
            return n, akhir
    return (t[max(t)]["laba"], max(t)) if t else (None, None)


def empat_kuartal(k, akhir, kolom):
    """Jumlah 4 kuartal berturut-turut yang berakhir di `akhir`, None kalau tidak lengkap."""
    t, total = waktu.dari_iso(akhir), 0
    for _ in range(4):
        v = k.get(t.isoformat(), {}).get(kolom)
        if v is None:
            return None
        total += v
        t = waktu.kuartal_lalu(t)
    return total


def valuasi(d):
    """PER dan PBV sekarang dibanding rata-ratanya sendiri. None kalau datanya belum cukup.

    Hasil: {'per', 'per_rata', 'pbv', 'pbv_rata', 'tahun', 'ukuran', 'kini', 'rata', 'label', 'laba_tinggi'}
    """
    sh, lap, h, tahun = d.saham, d.lap, d.h, d.lap.get("tahun", {})
    if not sh or not tahun:
        return None
    n_kini, kini = d.saham_kini, h.tgl_akhir
    mcap = h.akhir * n_kini
    laba, _ = laba_setahun(lap)
    semua = {**tahun, **lap.get("kuartal", {})}
    neraca = [p for p in sorted(semua) if semua[p].get("ekuitas")]
    ekuitas = semua[neraca[-1]]["ekuitas"] if neraca else None
    per = mcap / (laba * d.ke_rupiah(kini)) if laba and laba > 0 else None
    pbv = mcap / (ekuitas * d.ke_rupiah(kini)) if ekuitas and ekuitas > 0 else None

    # riwayat: harga tiap bulan dibagi laba dan modal dari laporan tahunan yang saat itu sudah terbit
    pers, pbvs, bulan = [], [], 0
    t = waktu.geser_bulan(kini, -1)
    for _ in range(60):
        fy = [p for p in tahun if waktu.dari_iso(p) + dt.timedelta(days=90) <= t]
        c = h.pada(t)
        if not fy or c is None:
            break
        p, bulan = max(fy), bulan + 1
        n, v = sh.get(p, n_kini), tahun[p]
        if v["laba"] > 0:
            x = c * n / (v["laba"] * d.ke_rupiah(t))
            if x < 100:                              # PER ratusan kali karena laba nyaris nol tidak ikut dirata-rata
                pers.append(x)
        if (v.get("ekuitas") or 0) > 0:
            pbvs.append(c * n / (v["ekuitas"] * d.ke_rupiah(t)))
        t = waktu.geser_bulan(t, -1)
    per_rata = sum(pers) / len(pers) if len(pers) >= 12 else None
    pbv_rata = sum(pbvs) / len(pbvs) if len(pbvs) >= 12 else None

    ukuran = "PBV" if d.jenis == "komoditas" or per is None or per_rata is None else "PER"
    x, r = (pbv, pbv_rata) if ukuran == "PBV" else (per, per_rata)
    label = None if x is None or r is None else "MURAH" if x < r * P.MURAH else "MAHAL" if x > r * P.MAHAL else "WAJAR"
    rata_laba = sum(v["laba"] for v in tahun.values()) / len(tahun)
    return {"per": per, "per_rata": per_rata, "pbv": pbv, "pbv_rata": pbv_rata, "tahun": min(5, max(1, round(bulan / 12))), "ukuran": ukuran,
            "kini": x, "rata": r, "label": label, "laba_tinggi": bool(laba and rata_laba > 0 and laba > rata_laba * P.LABA_TINGGI)}


def catatan_valuasi(v, jenis):
    """Baris kecil di bawah garis murah-mahal."""
    if v["ukuran"] == "PER":
        s = "PBV " + kali(v["pbv"]) if v["pbv"] else ""
        return s + (f", rata-rata {v['tahun']} tahun {kali(v['pbv_rata'])}" if s and v["pbv_rata"] else "")
    if v["per"] is None:
        return "PER tidak bisa dihitung karena masih rugi"
    if jenis == "komoditas" and v["laba_tinggi"] and v["per_rata"] and v["per"] < v["per_rata"]:
        return f"PER {kali(v['per'])} terlihat murah karena laba sedang tinggi"
    return f"PER {kali(v['per'])}" + (f", rata-rata {v['tahun']} tahun {kali(v['per_rata'])}" if v["per_rata"] else "") + \
        (", laba sedang tinggi" if jenis == "komoditas" and v["laba_tinggi"] else "")


# ------------------------------------------------------------------ mudah keluar atau tidak
def dampak_jual(h, nilai):
    """Perkiraan harga tertekan (persen) kalau menjual senilai `nilai` rupiah: gerak harian x akar(nilai / volume harian)."""
    harian, gerak = h.nilai_harian(), h.gerak_harian()
    if harian <= 0 or not gerak:
        return None
    porsi = nilai / harian
    return {"harian": harian, "porsi": porsi, "tertekan": gerak * math.sqrt(porsi)}
