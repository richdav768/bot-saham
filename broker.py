"""Data broker dari Index Alpha: dikumpulkan sedikit demi sedikit, lalu dipakai untuk Bandar Zombie dan rapor broker.

Paket gratisnya hanya 5 permintaan per hari, jadi:
- yang diikuti hanya 5 saham pertama di daftarmu,
- riwayat sejak Januari 2025 dikumpulkan satu bulan per permintaan (24 bulan x 5 saham = sekitar 24 hari),
- sesudah lengkap, tiap saham dicek sekali sehari untuk 5 hari bursa terakhir.
"""
import datetime as dt
import time

import requests

import pengaturan as P
import waktu
from angka import bertanda, persen


class GagalBroker(Exception):
    pass


class JatahHabis(GagalBroker):
    pass


class KunciSalah(GagalBroker):
    pass


def ambil(kunci, kode, dari, sampai):
    """Beli dan jual tiap broker selama dari-sampai (dijumlahkan). {'t': total nilai, 'b': {'XX': [beli, jual]}} dalam juta rupiah."""
    for i in range(3):
        try:
            r = requests.get(P.BROKER_ALAMAT, params={"ticker": kode, "from": dari.isoformat(), "to": sampai.isoformat(), "investor": "all"},
                             headers={"accept": "application/json", "Authorization": f"Bearer {kunci}"}, timeout=45)
            isi = r.json()
        except (requests.RequestException, ValueError) as e:
            if i == 2:
                raise GagalBroker(f"Index Alpha tidak bisa dihubungi ({type(e).__name__})") from None
            time.sleep(4 * (i + 1))
            continue
        ket = str(isi.get("detail") or isi.get("error") or "")[:200] if isinstance(isi, dict) else ""
        if r.status_code == 200 and isi.get("success"):
            b = {}
            for x in isi.get("data") or []:
                beli, jual = float(x.get("buy_value") or 0), float(x.get("sell_value") or 0)
                if beli or jual:
                    b[str(x["code"])] = [round(beli / 1e6, 1), round(jual / 1e6, 1)]
            return {"t": round(sum(v[0] for v in b.values()), 1), "b": b}
        if r.status_code == 429:
            time.sleep(20)
            continue
        if r.status_code == 401 or (r.status_code == 403 and "quota" not in ket.lower()):
            raise KunciSalah(f"{r.status_code} {ket}")
        if r.status_code == 403:
            raise JatahHabis(ket)
        if r.status_code >= 500 and i < 2:
            time.sleep(4 * (i + 1))
            continue
        raise GagalBroker(f"{r.status_code} {ket}")
    raise GagalBroker("429 terlalu cepat")


# ------------------------------------------------------------------ mengumpulkan
def bulan_wajib(hari):
    """Semua bulan yang sudah selesai sejak Januari 2025."""
    lalu = waktu.geser_bulan(hari.replace(day=1), -1)
    return waktu.bulan_antara(P.BROKER_MULAI, (lalu.year, lalu.month))


def kurang(simpan, kode, hari):
    """Bulan yang belum terkumpul, yang terbaru lebih dulu."""
    ada = simpan.get(kode, {}).get("bulan", {})
    return [b for b in reversed(bulan_wajib(hari)) if b not in ada]


def kemajuan(simpan, kode, hari):
    """Kalimat kemajuan, atau '' kalau sudah lengkap."""
    n = len(kurang(simpan, kode, hari))
    total = len(bulan_wajib(hari))
    return f"Data broker baru terkumpul {total - n} dari {total} bulan" if n else ""


def rencana(simpan, kode_semua, hari, bursa):
    """Urutan permintaan hari ini. bursa: daftar tanggal bursa sampai hari terakhir yang data brokernya sudah ada."""
    belum = {k: kurang(simpan, k, hari) for k in kode_semua}
    akhir = bursa[-1].isoformat() if bursa else ""

    def lewat(k):
        cek = simpan.get(k, {}).get("jendela", {}).get("sampai", "")
        return sum(d.isoformat() > cek for d in bursa)
    siap = [k for k in kode_semua if not belum[k] and lewat(k) > 0 and akhir]
    mendesak = [k for k in siap if lewat(k) >= P.ZOMBIE_HARI]          # supaya tidak ada hari yang terlewat dari jendela 5 hari
    hasil = [("jendela", k, None) for k in mendesak]
    hasil += [("bulan", k, b) for k in kode_semua for b in belum[k]]
    hasil += [("jendela", k, None) for k in siap if k not in mendesak]
    return hasil


def simpan_bulan(simpan, kode, bulan, isi):
    simpan.setdefault(kode, {}).setdefault("bulan", {})[bulan] = isi


def rentang_bulan(b):
    t, m = int(b[:4]), int(b[5:7])
    return dt.date(t, m, 1), waktu.akhir_bulan(t, m)


# ------------------------------------------------------------------ Bandar Zombie
def _bersih(isi, broker):
    beli, jual = isi["b"].get(broker, (0, 0))
    return beli - jual


def _besar(isi, broker):
    """Pembeli besar di periode itu: beli bersihnya minimal 10% dari nilai transaksi."""
    return isi["t"] > 0 and _bersih(isi, broker) / isi["t"] >= P.ZOMBIE_BELI_MIN


def _diam(isi, broker):
    beli, jual = isi["b"].get(broker, (0, 0))
    return isi["t"] <= 0 or (beli + jual) / (2 * isi["t"]) < P.DIAM_PORSI


def terakhir_aktif(h, dari, sampai):
    """Apa yang terjadi dengan harga saat broker itu terakhir aktif. (kalimat, (keterangan kartu, nilai kartu))"""
    c = h.potong(dari, sampai)
    if len(c) < 10:
        return None, ("Terakhir aktif", "belum ada data harga")
    awal = c[0][1]
    i = max(range(len(c)), key=lambda n: c[n][1])
    naik = (c[i][1] / awal - 1) * 100
    if naik >= 3:
        n = max(1, round((c[i][0] - c[0][0]).days / 30.4))
        turun = (min(x[1] for x in c[i:]) / c[i][1] - 1) * 100
        if turun <= -3:
            return f"naik {persen(naik)} dalam {n} bulan, lalu turun {persen(-turun)}", \
                ("Terakhir aktif, naik lalu turun", f"{bertanda(naik)}, lalu {bertanda(turun)}")
        return f"naik {persen(naik)} dalam {n} bulan", ("Terakhir aktif, harga naik", bertanda(naik))
    j = min(range(len(c)), key=lambda n: c[n][1])
    turun = (c[j][1] / awal - 1) * 100
    if turun > -3:
        return "harganya hampir tidak bergerak", ("Terakhir aktif", "harga diam")
    n = max(1, round((c[j][0] - c[0][0]).days / 30.4))
    return f"turun {persen(-turun)} dalam {n} bulan", ("Terakhir aktif, harga turun", bertanda(turun))


def cari_zombie(isi, h):
    """Broker yang memenuhi aturan 1 sampai 4. Aturan 5 (fundamental) diperiksa oleh pemanggilnya."""
    j, bulan = isi.get("jendela"), isi.get("bulan", {})
    if not j or j["t"] <= 0:
        return []
    dari = waktu.dari_iso(j["dari"])
    sebelum = [b for b in sorted(bulan) if b < j["dari"][:7]]
    hasil = []
    for broker in j["b"]:
        if not _besar(j, broker):                                      # aturan 3: beli bersih minimal 10% volume
            continue
        diam = 0
        for b in reversed(sebelum):
            if not _diam(bulan[b], broker):
                break
            diam += 1
        if diam < P.ZOMBIE_DIAM_BULAN or diam == len(sebelum):         # aturan 1: diam minimal 6 bulan
            continue
        dulu = sebelum[:-diam]
        besar = [b for b in dulu if _besar(bulan[b], broker)]
        if not besar:                                                  # aturan 2: dulu pernah jadi pembeli besar
            continue
        awal = h.pada(dari - dt.timedelta(days=1))
        naik = (h.akhir / awal - 1) * 100 if awal else 0
        if naik > P.ZOMBIE_HARGA_MAKS:                                 # aturan 4: harga belum naik lebih dari 10%
            continue
        i = dulu.index(besar[-1])
        while i > 0 and _besar(bulan[dulu[i - 1]], broker):
            i -= 1
        kalimat, kartu = terakhir_aktif(h, rentang_bulan(dulu[i])[0], dari)
        aktif = dulu[-3:]
        batang = [max(0.0, _bersih(bulan[b], broker) / 1000) for b in aktif + sebelum[-diam:]] + [_bersih(j, broker) / 1000]
        hasil.append({"broker": broker, "diam": diam, "beli": _bersih(j, broker) * 1e6, "porsi": _bersih(j, broker) / j["t"], "naik": naik,
                      "batang": batang, "kalimat": kalimat, "kartu": list(kartu), "dari": j["dari"], "sampai": j["sampai"]})
    return sorted(hasil, key=lambda x: -x["porsi"])


# ------------------------------------------------------------------ rapor broker
def rapor(isi, h, broker, kini):
    """Berapa kali broker ini akumulasi (beli bersih minimal 10% volume sebulan), dan harga 3 bulan sesudahnya."""
    bulan = isi.get("bulan", {})
    urut = sorted(bulan)
    ada = [_besar(bulan[b], broker) for b in urut]
    akhir = [urut[i] for i in range(len(urut)) if ada[i] and (i + 1 == len(urut) or not ada[i + 1])]   # bulan beruntun dihitung satu kali
    hasil = []
    for b in akhir:
        e = rentang_bulan(b)[1]
        t = waktu.geser_bulan(e, P.RAPOR_BROKER_BULAN)
        awal, (_, nanti) = h.pada(e), h.mulai(t)
        if t <= kini and awal and nanti:
            hasil.append((nanti / awal - 1) * 100)
    return {"kali": len(akhir), "selesai": len(hasil), "naik": sum(x > 0 for x in hasil), "rata": sum(hasil) / len(hasil) if hasil else 0,
            "dikenal": any(broker in v["b"] for v in bulan.values())}
