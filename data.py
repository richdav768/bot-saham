"""Mengumpulkan semua data satu emiten: harga, laporan keuangan, sektor, mata uang, dan angka yang kamu isi sendiri."""
import math

import emiten
import waktu
import yahoo


class Data:
    def __init__(self, kode, h, lap, info=None, isian=None, kurs=None):
        self.kode, self.h, self.lap, self.info = kode, h, lap, info or {}
        self.isian = isian or {}                 # {'kuartal': {periode: {...}}, 'tahun': {...}}
        self.nama, self.sektor, self.jenis = emiten.kenali(kode, self.info)
        self.saham = self._saham()
        self.dolar = self._dolar()
        self.kurs = kurs if self.dolar else None

    # -------------------------------------------------------------- jumlah saham
    def _saham(self):
        """Jumlah saham tiap periode, disamakan dengan jumlah sekarang kalau pernah stock split."""
        semua = {p: v["saham"] for j in ("tahun", "kuartal") for p, v in self.lap.get(j, {}).items() if v.get("saham")}
        if not semua:
            return {}
        akhir = max(semua)
        split = (lambda p: self.h.split_setelah(waktu.dari_iso(p))) if self.h else (lambda p: 1.0)
        kini = self.info.get("saham") or semua[akhir] * split(akhir)
        # Yahoo kadang sudah menyesuaikan sendiri, jadi dipilih yang paling dekat dengan jumlah saham sekarang
        return {p: min((n, n * split(p)), key=lambda x: abs(math.log(x / kini))) for p, n in semua.items()}

    @property
    def saham_kini(self):
        return self.saham[max(self.saham)] if self.saham else self.info.get("saham")

    # -------------------------------------------------------------- mata uang laporan
    def _dolar(self):
        """True kalau laporannya dalam dolar AS (harga sahamnya tetap rupiah)."""
        for j in ("kuartal", "tahun"):
            for p in sorted(self.lap.get(j, {}), reverse=True):
                e = self.lap[j][p].get("ekuitas")
                if e and e > 0 and p in self.saham and self.h:
                    return self.h.akhir * self.saham[p] / e > 500          # PBV ratusan kali = pasti beda mata uang
        mata = self.info.get("mata")
        return mata == "USD" if mata else self.kode in emiten.DOLAR

    @property
    def mata(self):
        return "US$" if self.dolar else "Rp"

    def ke_rupiah(self, d=None):
        """Pengali untuk mengubah angka laporan ke rupiah pada tanggal d."""
        if not self.dolar:
            return 1.0
        return ((self.kurs.pada(d) if d else None) or self.kurs.akhir) if self.kurs else 16000.0

    # -------------------------------------------------------------- angka satu periode
    def angka(self, jenis, periode):
        """Angka satu laporan. Angka yang kamu isi sendiri dipakai kalau Yahoo tidak punya."""
        return {**self.isian.get(jenis, {}).get(periode, {}), **self.lap.get(jenis, {}).get(periode, {})}

    def isian_akhir(self, kolom):
        """Angka terakhir yang kamu isi untuk kolom ini (misalnya npl), dari periode mana pun."""
        hasil = [(p, v[kolom]) for j in ("tahun", "kuartal") for p, v in self.isian.get(j, {}).items() if v.get(kolom) is not None]
        return max(hasil)[1] if hasil else None

    def periode(self, jenis):
        """Semua periode yang punya data, dari yang paling lama."""
        return sorted(set(self.lap.get(jenis, {})) | set(self.isian.get(jenis, {})))


def muat(kode, catat=None, segar=True):
    """Data satu emiten, atau None kalau kodenya tidak ada. `catat`: tempat menyimpan laporan antar putaran.

    segar=False memakai laporan yang sudah tersimpan (harga tetap diambil).
    """
    h = yahoo.saham(kode)
    if h is None:
        return None
    catat = {} if catat is None else catat
    lap = catat.setdefault("lap", {"tahun": {}, "kuartal": {}})
    kini = waktu.hari_ini().isoformat()
    if segar or not lap.get("tahun"):
        yahoo.gabung(lap, yahoo.laporan(kode))
        catat["lap_dicek"] = kini
    if not catat.get("info") or catat.get("info_dicek", "")[:7] != kini[:7]:       # sebulan sekali
        info = yahoo.info(kode)
        if info or not catat.get("info"):
            catat["info"], catat["info_dicek"] = info, kini
    d = Data(kode, h, lap, catat.get("info"), catat.get("isian"))
    if d.dolar:
        d.kurs = yahoo.harga("IDR=X")
    return d
