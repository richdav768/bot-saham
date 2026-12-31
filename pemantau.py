"""Tugas rutin bot: cek laporan dan harga, berita, Bandar Zombie, rekap mingguan, dan Rapor Bot."""
import datetime as dt
import re
import time
import traceback

import ai
import alasan as A
import analisis
import berita as B
import broker as Z
import data
import emiten
import gambar
import pengaturan as P
import pesan as T
import waktu
import yahoo
from angka import bertanda, persen, uang
from telegram import GagalKirim

DARI_LABA = ("laba_tumbuh", "laba", "roe", "margin", "rugi", "laba_turun", "per")


def jam(s):
    return dt.time(int(s[:2]), int(s[3:]))


def link_laporan(kode):
    return f"https://finance.yahoo.com/quote/{kode}.JK/financials/", "Laporan keuangan"


def link_dividen(kode):
    return f"https://finance.yahoo.com/quote/{kode}.JK/history/?filter=div", "Riwayat dividen"


class Bot:
    def __init__(self, tg, catat, kunci_ai="", kunci_broker=""):
        self.tg, self.c, self.kunci_ai, self.kunci_broker = tg, catat, kunci_ai.strip(), kunci_broker.strip()
        self.terakhir_pesan = 0.0
        self.sela = lambda: None                      # diisi perintah.py: menjawab pesanmu di sela tugas yang lama
        self.log = []

    def tulis(self, s):
        self.log = self.log[-500:] + [s]
        if self.c.kunci:                               # di GitHub: log repository public bisa dibaca siapa pun, jadi kode sahammu disamarkan
            s = re.sub(r"\b(?!IHSG|JKSE|HTTP|JSON)([A-Z])[A-Z]{3}\b", r"\1***", s)
        print(f"{waktu.kini():%d/%m %H:%M} {s}", flush=True)

    # ============================================================ mengirim
    def kuota(self):
        t = waktu.hari_ini().isoformat()
        if self.c["kuota"].get("tgl") != t:
            self.c["kuota"] = {"tgl": t, "senyap": 0, "ai": 0, "broker": 0}
        return self.c["kuota"]

    def boleh_senyap(self):
        return self.kuota()["senyap"] < P.SENYAP_MAKS

    def kirim(self, jenis, teks, png=None, kode=None):
        """Mengirim satu notif. False kalau batas harian notif tanpa suara sudah habis.

        Yang berbunyi (alasan rusak, kondisi jual, tanda bahaya) tidak kena batas. Rekap dan Rapor Bot selalu dikirim.
        """
        bunyi = jenis in P.BERBUNYI
        if not bunyi and jenis not in ("rekap", "rapor") and not self.boleh_senyap():
            return False
        try:
            mid = self.tg.foto(png, teks, bunyi) if png else self.tg.teks(teks, bunyi)
        except GagalKirim as e:
            if png:
                raise                                  # tugasnya diulang 15 menit lagi, jadi gambarnya dibuat ulang
            self.c["tertunda"] = (self.c["tertunda"] + [{"jenis": jenis, "teks": teks, "kode": kode}])[-40:]
            self.tulis(f"tertunda {jenis} {kode or ''}: {e}")
            return True
        if not bunyi:
            self.kuota()["senyap"] += 1
        self.ingat_pesan(mid, kode)
        self.tulis(f"kirim {jenis}{' ' + kode if kode else ''}")
        self.c.simpan()
        return True

    def kirim_atau_antre(self, jenis, teks, kode=None):
        """Kalau batas hari ini habis, dikirim besok pagi."""
        if not self.kirim(jenis, teks, kode=kode):
            self.c["antrean"].append({"jenis": jenis, "teks": teks, "kode": kode})
            self.tulis(f"antre {jenis} {kode or ''}")

    def kirim_tertunda(self):
        """Mengirim ulang alarm yang kemarin gagal karena Telegram sedang tidak bisa dihubungi."""
        daftar, self.c["tertunda"] = self.c["tertunda"], []
        for i, x in enumerate(daftar):
            if x["kode"] is not None and x["kode"] not in self.c["saham"]:
                continue
            if self.kirim(x["jenis"], x["teks"], kode=x["kode"]) is False:
                self.c["antrean"].append(x)            # batas harian habis, dikirim besok pagi
            elif self.c["tertunda"]:                   # masih gagal: sisanya disimpan untuk putaran berikutnya
                self.c["tertunda"] += daftar[i + 1:]
                return

    def ingat_pesan(self, mid, kode):
        """Supaya kamu bisa membalas pesan itu untuk mengisi angka atau target."""
        if kode:
            self.c["balasan"][str(mid)] = kode
            for k in list(self.c["balasan"])[:-60]:
                del self.c["balasan"][k]

    def tugas_antrean(self):
        while self.c["antrean"] and self.boleh_senyap():
            x = self.c["antrean"][0]
            if x["kode"] is None or x["kode"] in self.c["saham"]:
                self.kirim(x["jenis"], x["teks"], kode=x["kode"])
            self.c["antrean"].pop(0)
        tunda, self.c["zombie_tunda"] = self.c["zombie_tunda"], []
        for kode in tunda:
            if kode in self.c["saham"] and kode in self.c["broker"]:
                self.periksa_zombie(kode)

    # ============================================================ status saham
    def status(self, s):
        """'rusak', 'cek', atau 'aman'"""
        if s["jual"].get("terjadi") or any(a["status"] == "rusak" for a in s["alasan"]):
            return "rusak"
        if any(a["status"] in ("meleset", "ragu") for a in s["alasan"]) or self.bahaya_aktif(s):
            return "cek"
        return "aman"

    def bahaya_aktif(self, s):
        kini = waktu.hari_ini()
        return [b for b in s.get("bahaya", []) if (kini - waktu.dari_iso(b["tgl"])).days <= P.BAHAYA_AKTIF_HARI
                or (b.get("batas") and waktu.dari_iso(b["batas"]) and waktu.dari_iso(b["batas"]) >= kini)]

    def alarm(self, kode, jenis):
        self.c["alarm"].append({"kode": kode, "jenis": jenis, "tgl": waktu.hari_ini().isoformat()})

    # ============================================================ setelah bursa tutup: laporan dan harga
    def tugas_tutup(self):
        sisa = self.c["tugas"].get("tutup_sisa") or list(self.c["saham"])
        gagal = []
        for kode in sisa:
            if kode not in self.c["saham"]:
                continue
            try:
                self.periksa_saham(kode)
            except yahoo.GagalAmbil as e:
                gagal.append(kode)
                self.tulis(f"gagal {e}")
            self.sela()
        self.c["tugas"]["tutup_sisa"] = gagal
        return not gagal

    def periksa_saham(self, kode):
        s = self.c["saham"][kode]
        d = data.muat(kode, s, segar=self._perlu_laporan(s))
        if d is None:
            self.tulis(f"{kode}: tidak ada di Yahoo")
            return
        s["harga"] = {"tgl": d.h.tgl_akhir.isoformat(), "tutup": d.h.akhir}
        s["sektor"], s["nama"] = d.sektor, d.nama
        self.periksa_laporan(kode, s, d)
        self.periksa_dividen(kode, s, d)
        self.periksa_jual(kode, s, d)
        self.minta_angka(kode, s, d)
        self.nilai_janji(s, d)
        self.c.simpan()

    def _perlu_laporan(self, s):
        """Laporan dicek tiap hari kalau ada kuartal yang belum terbit, selain itu seminggu sekali."""
        kw, dicek = s.get("lap", {}).get("kuartal", {}), waktu.dari_iso(s.get("lap_dicek"))
        if not kw or not dicek or (waktu.hari_ini() - dicek).days >= 7:
            return True
        return max(kw) < waktu.kuartal_terakhir(waktu.hari_ini()).isoformat() and dicek < waktu.hari_ini()

    def periksa_laporan(self, kode, s, d):
        """Mengukur semua alasan beli pada setiap laporan yang belum pernah dinilai."""
        th, kw = d.periode("tahun"), d.periode("kuartal")
        if "awal" not in s and (th or kw):
            # Saat mulai dipantau, hanya kuartal terakhir yang dinilai. Laporan tahunan lama tidak membunyikan alarm.
            s["awal"] = {"tahun": th[-1] if th else "", "kuartal": kw[-2] if len(kw) > 1 else ""}
        awal = s.get("awal", {"tahun": "", "kuartal": ""})
        urut = sorted([(p, 0, "tahun") for p in th if p > awal["tahun"]] + [(p, 1, "kuartal") for p in kw if p > awal["kuartal"]])
        for p, _, jenis in urut:
            belum = [a for a in s["alasan"] if a["u"] in A.SEMUA_LAPORAN and a["riwayat"][jenis].get(p, {}).get("ok") is None]
            if not belum:
                continue
            r = A.ragu(d, jenis, p, P.RAGU_SELISIH) if any(a["u"] in DARI_LABA for a in belum) else None
            if r and p not in s.setdefault("ragu", []):
                s["ragu"].append(p)
                self.kirim_atau_antre("cek", T.tidak_yakin(kode, r, d.mata, link_laporan(kode)[0]), kode)
            rusak, meleset = [], []
            for a in belum:
                if r and a["u"] in DARI_LABA:
                    if p not in a["riwayat"][jenis]:              # sekali saja, supaya laporan berikutnya yang bagus tidak tertimpa
                        a["riwayat"][jenis][p] = {"ok": None, "r": "angkanya meragukan"}
                        if a["status"] in ("aman", "belum"):
                            a["status"], a["ket"] = "ragu", f"angka {A.label_laporan(jenis, p).lower()} meragukan"
                    continue
                h = A.ukur(a, d, jenis, p)
                if h.lolos is None:
                    continue
                a["riwayat"][jenis][p] = {"ok": int(h.lolos), "r": h.ringkas}
                isi = {"alasan": a["teks"], "kini": (h.label, h.ringkas), "asli": h.asli}
                if h.lolos:
                    if jenis == "kuartal" or a["status"] in ("belum", "rusak"):
                        a["status"], a["ket"] = "aman", ""
                    continue
                lama = a["status"]
                if jenis == "tahun":
                    a["status"], a["ket"] = "rusak", "meleset di laporan tahunan"
                    isi["meleset"] = "Meleset di laporan tahunan"
                else:
                    q = waktu.kuartal_lalu(waktu.dari_iso(p))
                    sebelum = a["riwayat"]["kuartal"].get(q.isoformat(), {})
                    if sebelum.get("ok") == 0:
                        a["status"], a["ket"] = "rusak", f"meleset {P.MELESET_BERUNTUN} kuartal"
                        isi["lalu"] = (waktu.nama_kuartal(q), sebelum["r"])
                    elif lama != "rusak":
                        a["status"], a["ket"] = "meleset", "meleset 1 kuartal"
                if a["status"] == "rusak" and lama != "rusak":
                    if a["u"] in DARI_LABA:
                        isi["sebab"] = A.sebab(d, jenis, p, a["b"] if a["u"] == "laba_tumbuh" else None)
                    rusak.append(isi)
                elif a["status"] == "meleset":
                    meleset.append(isi)
            if rusak:
                self.kirim("rusak", T.alasan_rusak(kode, rusak, link_laporan(kode)), kode=kode)
                self.alarm(kode, "rusak")
            if meleset:
                self.kirim_atau_antre("cek", T.perlu_dicek(kode, meleset, link_laporan(kode)), kode)

    def periksa_dividen(self, kode, s, d):
        """Alasan soal dividen dinilai sekali setahun, setelah tahunnya selesai."""
        tahun = waktu.hari_ini().year - 1
        rusak, meleset = [], []
        for a in s["alasan"]:
            if a["u"] not in A.TAHUNAN or str(tahun) in a["riwayat"]["tahun"]:
                continue
            baru = not a["riwayat"]["tahun"]
            h = A.ukur_tahunan(a, d.h, tahun)
            if h.lolos is None:
                continue
            a["riwayat"]["tahun"][str(tahun)] = {"ok": int(h.lolos), "r": h.ringkas}
            isi = {"alasan": a["teks"], "kini": (h.label, h.ringkas), "asli": h.asli, "meleset": "Dividen dinilai setahun sekali"}
            if h.lolos:
                a["status"], a["ket"] = "aman", ""
            elif baru:                                        # tahun yang sudah lewat sebelum kamu mulai memantau
                a["status"], a["ket"] = "meleset", f"tahun {tahun} {h.ringkas}"
                meleset.append(isi)
            else:
                if a["status"] != "rusak":
                    rusak.append(isi)
                a["status"], a["ket"] = "rusak", f"tahun {tahun} {h.ringkas}"
        if rusak:
            self.kirim("rusak", T.alasan_rusak(kode, rusak, link_dividen(kode)), kode=kode)
            self.alarm(kode, "rusak")
        if meleset:
            self.kirim_atau_antre("cek", T.perlu_dicek(kode, meleset, link_dividen(kode), "Itu tahun sebelum kamu mulai memantau"), kode)

    def harga_dasar(self, s, h):
        """Harga belimu (disesuaikan stock split), atau harga saat mulai dipantau kalau tidak diisi."""
        sejak = waktu.dari_iso(s["sejak"])
        return s["harga_beli"] / h.split_setelah(sejak) if s.get("harga_beli") else h.pada(sejak)

    def periksa_jual(self, kode, s, d):
        j = s["jual"]
        if j["u"] == "bahaya":
            return
        hasil, link = None, link_laporan(kode)
        if j["u"] in A.HARIAN:
            hasil, link = A.ukur_harian(j, d.h, self.harga_dasar(s, d.h)), None
        elif j["u"] in A.TAHUNAN:
            tahun = waktu.hari_ini().year - 1
            hasil, link = (A.ukur_tahunan(j, d.h, tahun) if tahun >= waktu.dari_iso(s["sejak"]).year else None), link_dividen(kode)
        else:
            calon = [(p, 1, "tahun") for p in d.periode("tahun")[-1:]] + [(p, 0, "kuartal") for p in d.periode("kuartal")[-1:]]
            if j.get("p"):
                calon = [x for x in calon if x[2] == j["p"]]
            for p, _, jenis in sorted(calon, reverse=True):
                if j["u"] in DARI_LABA and A.ragu(d, jenis, p, P.RAGU_SELISIH):
                    continue
                hasil = A.ukur(j, d, jenis, p)
                if hasil.lolos is not None:
                    break
        if hasil is None or hasil.lolos is None:
            return
        if not hasil.lolos:
            j["terjadi"] = None
        elif not j.get("terjadi"):
            self.kirim("jual", T.kondisi_jual(kode, j["teks"], hasil.label, hasil.ringkas, hasil.asli, link), kode=kode)
            j["terjadi"] = waktu.hari_ini().isoformat()
            self.alarm(kode, "jual")

    # ------------------------------------------------------------ angka yang tidak ada di Yahoo
    BUTUH = {"laba_tumbuh": ("laba", "laba_lalu"), "pendapatan_tumbuh": ("pendapatan", "pendapatan_lalu"), "roe": ("laba", "modal"),
             "margin": ("laba", "pendapatan"), "utang": ("utang", "modal"), "kas": ("kas",), "npl": ("npl",), "car": ("car",),
             "laba": ("laba",), "rugi": ("laba",), "laba_turun": ("laba", "laba_lalu")}
    CONTOH = {"laba": "laba 412 miliar", "laba_lalu": "laba lalu 400 miliar", "pendapatan": "pendapatan 5 triliun",
              "pendapatan_lalu": "pendapatan lalu 4,8 triliun", "modal": "modal 2 triliun", "utang": "utang 1,5 triliun", "kas": "arus kas 300 miliar",
              "npl": "npl 2,1%", "car": "car 24%"}

    def minta_angka(self, kode, s, d):
        """14 hari setelah batas laporan, kalau Yahoo belum punya angkanya, bot memintanya ke kamu. Sekali per laporan."""
        q = waktu.kuartal_terakhir(waktu.hari_ini())
        jenis, p = ("tahun" if q.month == 12 else "kuartal"), q.isoformat()
        if waktu.hari_ini() < waktu.batas_laporan(q) + dt.timedelta(days=P.DATA_TELAT_HARI) or p in s.setdefault("diminta", []):
            return
        if p <= s.get("awal", {}).get(jenis, "") or waktu.batas_laporan(q) < waktu.dari_iso(s["sejak"]):
            return
        belum = [a for a in s["alasan"] + [s["jual"]] if a["u"] in self.BUTUH and a.get("p", jenis) == jenis and A.ukur(a, d, jenis, p).lolos is None]
        kurang = [k for k in dict.fromkeys(k for a in belum for k in self.BUTUH[a["u"]]) if not A.tersedia(d, jenis, p, k)]
        if not kurang:
            return
        s["diminta"].append(p)
        nama = f"Laporan tahunan {q.year}" if jenis == "tahun" else f"Laporan kuartal {waktu.kuartal(q)} {q.year}"
        s["tunggu"] = [jenis, p]
        januari = jenis == "kuartal" and q.month > 3 and any(k.removesuffix("_lalu") in A.ALIRAN for k in kurang)
        khusus = " dan ".join({"npl": "Kredit macet (NPL)", "car": "Modal bank (CAR)"}[k] for k in kurang) if set(kurang) <= {"npl", "car"} else ""
        self.kirim_atau_antre("data", T.minta_angka(kode, nama, ", ".join(self.CONTOH[k] for k in kurang), januari, khusus), kode)

    def nilai_janji(self, s, d):
        """Mencocokkan target manajemen yang kamu isi dengan laporan tahunannya."""
        for j in s.get("janji", []):
            if j.get("hasil") is not None or j["apa"] not in ("laba", "pendapatan"):
                continue
            v = A.angka_periode(d, "tahun", f"{j['tahun']}-12-31")
            x, lalu = v.get(j["apa"]), v.get(j["apa"] + "_lalu")
            if x is None or (j.get("tumbuh") is not None and not lalu):
                continue
            j["hasil"] = (x / lalu - 1) * 100 >= j["tumbuh"] if j.get("tumbuh") is not None else x * d.ke_rupiah() >= j["target"]

    # ============================================================ berita
    def gerak(self):
        """Pergerakan bulan ini untuk semua seri grafik. Disimpan 6 jam supaya tidak terlalu sering bertanya ke Yahoo."""
        lama = self.c["gerak"]
        if lama.get("isi") and 0 <= waktu.kini().timestamp() - lama["waktu"] < 6 * 3600 and lama["tgl"] == waktu.hari_ini().isoformat():
            return lama["isi"]
        hasil = {}
        for seri, (simbol, *_) in P.SERI.items():
            try:
                g = B.gerak_bulan_ini(seri, yahoo.harga(simbol, 1))
            except yahoo.GagalAmbil:
                g = None
            if g:
                g["nilai"] = [round(x, 2) for x in g["nilai"]]
                hasil[seri] = g
        self.c["gerak"] = {"waktu": waktu.kini().timestamp(), "tgl": waktu.hari_ini().isoformat(), "isi": hasil}
        return hasil

    def tugas_berita(self):
        semua, gagal = B.ambil()
        for g in gagal:
            self.tulis("RSS gagal: " + g)
        lihat = self.c["berita"]["dilihat"]
        baru = B.yang_baru(semua, lihat)[:70]
        if not baru or not self.c["saham"]:
            return bool(semua)
        saham = [(k, *emiten.kenali(k, s.get("info"))[:2]) for k, s in self.c["saham"].items()]
        hasil, gerak = None, {}
        if self.kunci_ai and self.kuota()["ai"] < P.AI_JATAH:
            self.kuota()["ai"] += 1
            gerak = self.gerak()
            batas = (waktu.hari_ini() - dt.timedelta(days=7)).isoformat()
            terkirim = [x["judul"] for x in self.c["berita"]["terkirim"] if x["tgl"] >= batas]
            try:
                hasil = ai.baca_berita(self.kunci_ai, baru, saham, {k: g["ubah"] for k, g in gerak.items()}, terkirim, waktu.tgl(waktu.hari_ini()))
            except ai.GagalAi as e:
                self.tulis(f"AI gagal: {e}")
        self.bahaya_dari_berita(baru, hasil)
        if self.kunci_ai and hasil is None and self.kuota()["ai"] < P.AI_JATAH:
            return False                                       # beritanya belum terbaca, dicoba lagi 15 menit kemudian
        if hasil:
            for b in hasil["berita"]:
                if b["skala"] < P.BERITA_SKALA_MIN or (not b["saham"] and b["skala"] < 5):
                    continue                                   # tidak kena sahammu dan tidak seberat itu
                if not self.boleh_senyap() or self.kuota().get("berita", 0) >= P.BERITA_MAKS:
                    break
                self.kirim_berita(b, baru[b["id"]], gerak)
                break                                          # paling banyak satu per pengecekan, supaya jatah tidak habis pagi-pagi
        kini = waktu.hari_ini().isoformat()
        for b in baru:
            lihat[B.tanda(b)] = kini
        lama = (waktu.hari_ini() - dt.timedelta(days=5)).isoformat()
        self.c["berita"]["dilihat"] = {k: v for k, v in lihat.items() if v >= lama}
        return True

    def kirim_berita(self, b, asal, gerak):
        kini, seri, poin = waktu.hari_ini(), None, b["poin"] or [asal["ringkas"][:120] or asal["judul"]]
        judul = judul_teks = b["judul"]
        g = gerak.get(b["seri"]) if b["seri"] else None
        if g and abs(g["ubah"]) >= P.SERI_MIN:
            judul = B.kalimat_seri(b["seri"], g["ubah"], g["kapan"])
            judul_teks = B.kalimat_seri(b["seri"], g["ubah"], g["kapan"], persen(abs(g["ubah"])))
            seri = {"nilai": g["nilai"], "teks": bertanda(g["ubah"]), "acuan": g["acuan"]}
        daftar = [(k, ("turun " if n < 0 else "naik ") + persen(abs(n)), y) for k, n, y in b["saham"]]
        png = gambar.berita(judul, waktu.tgl(kini), b["dampak"], daftar, seri, None if seri else poin, kaki=f"Sumber: {asal['sumber']}")
        if self.kirim("berita", T.berita(judul_teks, asal["link"]), png):
            self.kuota()["berita"] = self.kuota().get("berita", 0) + 1
            self.c["berita"]["terkirim"] = (self.c["berita"]["terkirim"] + [{"tgl": kini.isoformat(), "judul": judul}])[-60:]

    def bahaya_dari_berita(self, baru, hasil):
        """Tanda bahaya dicari dari kata-katanya, lalu dipastikan AI kalau AI-nya tersedia."""
        temuan = {}
        for i, b in enumerate(baru):
            for kode, jenis, yakin in B.cari_bahaya(b, list(self.c["saham"])):
                if hasil is None:
                    temuan.setdefault((kode, jenis), {"id": i, "yakin": yakin})
                elif yakin:                                     # kata-katanya jelas tapi AI tidak menyebutnya: tidak dibunyikan, cukup PERLU DICEK
                    temuan.setdefault((kode, jenis), {"id": i, "yakin": False})
        for x in (hasil or {}).get("bahaya", []):
            temuan[(x["kode"], x["jenis"])] = x
        for (kode, jenis), x in temuan.items():
            s, b = self.c["saham"][kode], baru[x["id"]]
            kini = waktu.hari_ini()
            lama = [y for y in s.setdefault("bahaya", []) if y["jenis"] == jenis and (kini - waktu.dari_iso(y["tgl"])).days < P.BAHAYA_ULANG_HARI]
            if any(y["yakin"] or not x["yakin"] for y in lama):
                continue                                        # sudah pernah diberitahukan
            batas = waktu.dari_iso(x.get("batas"))
            if batas and batas < kini:
                batas = None
            s["bahaya"].append({"tgl": kini.isoformat(), "jenis": jenis, "yakin": bool(x["yakin"]), "batas": batas.isoformat() if batas else None})
            if x["yakin"]:
                rincian = {"saham_baru": x.get("saham_baru"), "batas": waktu.tgl_bulan(batas) if batas else None}
                self.kirim("bahaya", T.tanda_bahaya(kode, jenis, rincian, b["link"]), kode=kode)
                self.alarm(kode, "bahaya")
                j = s["jual"]
                if j["u"] == "bahaya" and j["b"] == jenis and not j.get("terjadi"):
                    self.kirim("jual", T.kondisi_jual(kode, j["teks"], "Berita", b["judul"], "", (b["link"], "Sumber berita")), kode=kode)
                    j["terjadi"] = kini.isoformat()
            else:
                self.kirim_atau_antre("cek", T.bahaya_ragu(kode, jenis, b["judul"], b["link"]), kode)

    # ============================================================ data broker dan Bandar Zombie
    def saham_broker(self):
        """Saham yang data brokernya diikuti: yang paling dulu kamu tambahkan, sebanyak jatah harian."""
        return list(self.c["saham"])[:P.BROKER_JATAH]

    def tugas_broker(self):
        kode_semua = self.saham_broker()
        if not self.kunci_broker or not kode_semua:
            return True
        kini = waktu.kini()
        batas = kini.date() if kini.time() >= dt.time(19, 5) else kini.date() - dt.timedelta(days=1)
        try:
            bursa = [t for t in yahoo.harga("^JKSE").tgl if t <= batas][-P.ZOMBIE_HARI * 3:]
        except (yahoo.GagalAmbil, AttributeError):
            bursa = []
        simpan = self.c["broker"]
        for k in list(simpan):
            if k not in self.c["saham"]:
                del simpan[k]
        for apa, kode, bulan in Z.rencana(simpan, kode_semua, kini.date(), bursa):
            if self.kuota()["broker"] >= P.BROKER_JATAH:
                break
            self.kuota()["broker"] += 1
            try:
                if apa == "bulan":
                    Z.simpan_bulan(simpan, kode, bulan, Z.ambil(self.kunci_broker, kode, *Z.rentang_bulan(bulan)))
                    continue
                dari, sampai = bursa[-P.ZOMBIE_HARI:][0], bursa[-1]
                simpan[kode]["jendela"] = {"dari": dari.isoformat(), "sampai": sampai.isoformat(), **Z.ambil(self.kunci_broker, kode, dari, sampai)}
                self.periksa_zombie(kode)
            except Z.JatahHabis:
                self.tulis("jatah Index Alpha hari ini habis")
                self.kuota()["broker"] = P.BROKER_JATAH
                break
            except Z.KunciSalah as e:
                self.tulis(f"kunci Index Alpha ditolak: {e}")
                break
            except Z.GagalBroker as e:
                self.tulis(f"Index Alpha: {e}")
            except yahoo.GagalAmbil as e:
                self.tulis(f"gagal {e}")
            self.c.simpan()
        return True

    def periksa_zombie(self, kode):
        h = yahoo.saham(kode)
        if h is None:
            return
        kini = waktu.hari_ini()
        for z in Z.cari_zombie(self.c["broker"][kode], h):
            kunci = f"{kode}|{z['broker']}"
            lama = self.c["zombie"].get(kunci)
            if lama and (kini - waktu.dari_iso(lama["tgl"])).days < P.ZOMBIE_ULANG_HARI:
                lama["porsi"] = z["porsi"]
                continue
            d = data.muat(kode, self.c["saham"][kode], segar=False)
            if d and analisis.kesehatan(d)["label"] == "BURUK":          # aturan 5: fundamental buruk disaring
                self.tulis(f"zombie {kode} {z['broker']} dilewati, fundamentalnya buruk")
                continue
            png = gambar.zombie(kode, z["broker"], waktu.tgl(kini), z["diam"], z["batang"], uang(z["beli"]),
                                f"dalam {P.ZOMBIE_HARI} hari, {T.porsi(z['porsi'])}", bertanda(z["naik"]), z["kartu"], kaki="Data: Index Alpha dan Yahoo")
            teks = T.zombie(kode, z["broker"], z["diam"], z["kalimat"], waktu.bulan_tahun(*P.BROKER_MULAI))
            if self.kirim("zombie", teks, png, kode):
                self.c["zombie"][kunci] = {"tgl": kini.isoformat(), "diam": z["diam"], "porsi": z["porsi"]}
            elif kode not in self.c["zombie_tunda"]:   # batas hari ini habis, dikirim besok pagi
                self.c["zombie_tunda"].append(kode)

    # ============================================================ rekap mingguan dan Rapor Bot
    def tugas_rekap(self):
        saham = self.c["saham"]
        if not saham:
            return True
        ihsg, isi, basi = None, [], []
        try:
            ihsg = yahoo.harga("^JKSE")
        except yahoo.GagalAmbil as e:
            self.tulis(f"gagal {e}")
        for kode, s in saham.items():
            h = None
            try:
                h = yahoo.saham(kode)
            except yahoo.GagalAmbil as e:
                self.tulis(f"gagal {e}")
            if h is None or (waktu.hari_ini() - h.tgl_akhir).days > 14:
                basi.append(kode)
            isi.append((kode, s, h))
            self.sela()
        jumlah = {"aman": 0, "cek": 0, "rusak": 0}
        for _, s, _ in isi:
            jumlah[self.status(s)] += 1
        sektor, hasil, dari_beli = self.hitung_hasil(isi, ihsg)
        kini = waktu.hari_ini()
        tgl_data = max((h.tgl_akhir for _, _, h in isi if h), default=kini)
        png = gambar.rekap(waktu.tgl(kini), [(k, self.status(s)) for k, s, _ in isi], sektor, hasil, kaki=f"Harga penutupan {waktu.tgl(tgl_data)}")
        teks = T.rekap(jumlah, self.agenda(), dari_beli, f"Harga {', '.join(basi)} tidak terbaca atau sudah lama tidak berubah" if basi else None)
        self.kirim("rekap", teks, png)
        if kini.day <= 7:
            self.kirim("rapor", T.rapor_bot(self.nilai_alarm(ihsg)))
        return True

    def hitung_hasil(self, isi, ihsg):
        """(porsi per sektor, hasil dibanding IHSG dan deposito, untung dari harga beli). Hanya saham yang lotnya kamu isi."""
        kini, nilai, awal, dasar_ihsg, bunga, modal, nilai_beli = waktu.hari_ini(), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
        per_sektor = {}
        for kode, s, h in isi:
            if not s.get("lot") or h is None:
                continue
            sejak = waktu.dari_iso(s["sejak"])
            lembar = s["lot"] * 100 * h.split_setelah(sejak)
            v, a = lembar * h.akhir, lembar * (h.pada(sejak) or h.akhir)
            nilai, awal = nilai + v, awal + a
            nama = s.get("sektor") or emiten.kenali(kode, s.get("info"))[1]
            per_sektor[nama] = per_sektor.get(nama, 0) + v
            i0 = ihsg.pada(sejak) if ihsg else None
            dasar_ihsg += a * (ihsg.akhir / i0 - 1) if i0 else 0
            bunga += a * P.BUNGA_DEPOSITO / 100 * max(0, (kini - sejak).days) / 365
            if s.get("harga_beli"):
                modal, nilai_beli = modal + self.harga_dasar(s, h) * lembar, nilai_beli + v
        if not nilai or not awal:
            return [], [], None
        sektor = [(n, v / nilai * 100) for n, v in per_sektor.items()]
        x = [("Sahammu", (nilai / awal - 1) * 100)] + ([("IHSG", dasar_ihsg / awal * 100)] if ihsg else []) + [("Deposito", bunga / awal * 100)]
        return sektor, [(n, p, bertanda(p)) for n, p in x], bertanda((nilai_beli / modal - 1) * 100) if modal else None

    def agenda(self):
        """Laporan keuangan dan batas rights issue dalam 7 hari ke depan."""
        kini, isi = waktu.hari_ini(), []
        akhir = kini + dt.timedelta(days=8)
        q = waktu.kuartal_terakhir(kini)
        batas = waktu.batas_laporan(q)
        lapor = []
        for kode, s in self.c["saham"].items():
            for b in s.get("bahaya", []):
                t = waktu.dari_iso(b.get("batas"))
                if t and kini <= t <= akhir:
                    isi.append(f"batas rights issue {kode} ({waktu.tgl_bulan(t)})")
            if q.isoformat() in s.get("lap", {}).get("kuartal", {}) or q.isoformat() in s.get("isian", {}).get("kuartal", {}):
                continue
            t = yahoo.jadwal_laporan(kode)
            if (t and kini <= t <= akhir) or kini <= batas <= akhir:
                lapor.append(kode)
        if lapor:
            isi.insert(0, "laporan keuangan " + ", ".join(lapor[:6]) + (f", dan {len(lapor) - 6} saham lain" if len(lapor) > 6 else ""))
        return "; ".join(isi) or "tidak ada"

    def nilai_alarm(self, ihsg):
        """{6: (tepat, dari), 12: (tepat, dari)}. Tepat = harga sahamnya tertinggal dari IHSG sejak alarm berbunyi."""
        kini = waktu.hari_ini()
        for a in self.c["alarm"]:
            mulai = waktu.dari_iso(a["tgl"])
            for b in P.RAPOR_BOT_BULAN:
                t = waktu.geser_bulan(mulai, b)
                if str(b) in a or t > kini or ihsg is None:
                    continue
                try:
                    h = yahoo.saham(a["kode"])
                except yahoo.GagalAmbil:
                    continue
                if h is None:
                    continue
                s0, i0, (_, s1), (_, i1) = h.pada(mulai), ihsg.pada(mulai), h.mulai(t), ihsg.mulai(t)
                if s0 and i0 and s1 and i1:
                    a[str(b)] = s1 / s0 < i1 / i0
        return {b: (sum(a[str(b)] for a in self.c["alarm"] if str(b) in a), sum(str(b) in a for a in self.c["alarm"])) for b in P.RAPOR_BOT_BULAN}

    # ============================================================ jadwal
    def slot(self, nama):
        """Jadwal terakhir yang seharusnya sudah jalan, atau None."""
        kini = waktu.kini()

        def pada(d, j):
            return dt.datetime.combine(d, jam(j), waktu.WIB)
        hari = [kini.date() - dt.timedelta(days=i) for i in range(8)]
        if nama == "berita":
            x = [pada(hari[0], j) for j in P.JAM_BERITA if pada(hari[0], j) <= kini < pada(hari[0], j) + dt.timedelta(hours=4)]
            return max(x) if x else None
        if nama == "antrean":
            return pada(hari[0], P.JAM_ANTREAN) if kini >= pada(hari[0], P.JAM_ANTREAN) else None
        if nama == "tutup":
            return max(pada(h, P.JAM_TUTUP) for h in hari if h.weekday() < 5 and pada(h, P.JAM_TUTUP) <= kini)
        if nama == "broker":
            return max(pada(h, P.JAM_BROKER) for h in hari if pada(h, P.JAM_BROKER) <= kini)
        x = [pada(h, P.JAM_REKAP) for h in hari if h.weekday() == 5 and pada(h, P.JAM_REKAP) <= kini < pada(h, P.JAM_REKAP) + dt.timedelta(hours=24)]
        return max(x) if x else None

    TUGAS = (("antrean", "tugas_antrean"), ("rekap", "tugas_rekap"), ("berita", "tugas_berita"), ("tutup", "tugas_tutup"), ("broker", "tugas_broker"))

    def jalankan_tugas(self):
        """Menjalankan semua tugas yang sudah waktunya. Yang gagal dicoba lagi 15 menit kemudian, paling lama 6 jam."""
        self.kirim_tertunda()
        for nama, fungsi in self.TUGAS:
            slot, t = self.slot(nama), self.c["tugas"]
            if slot is None or t.get(nama, "") >= slot.isoformat():
                continue
            if t.get(nama + "_coba", 0) > waktu.kini().timestamp():
                continue
            yahoo.bersihkan()
            beres = False
            mulai = time.time()
            try:
                beres = getattr(self, fungsi)() is not False
            except GagalKirim as e:
                self.tulis(f"{nama}: Telegram gagal, {e}")
            except yahoo.GagalAmbil as e:
                self.tulis(f"{nama}: gagal {e}")
            except Exception:
                self.tulis(f"{nama}: ada kesalahan\n{traceback.format_exc(limit=4)}")
            if beres or waktu.kini() > slot + dt.timedelta(hours=6):
                t[nama] = slot.isoformat()
                t.pop(nama + "_coba", None)
                t.pop(nama + "_sisa", None)
                self.tulis(f"tugas {nama} selesai ({time.time() - mulai:.0f} detik)")
            else:
                t[nama + "_coba"] = waktu.kini().timestamp() + 900
            self.c.simpan()
            self.sela()
