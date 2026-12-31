"""Menjawab pesanmu: 7 perintah, percakapan /tambah, dan angka atau target yang kamu ketik sebagai balasan."""
import datetime as dt
import re
import time
import traceback

import ai
import alasan as A
import analisis
import broker as Z
import data
import gambar
import pengaturan as P
import pesan as T
import waktu
import yahoo
from angka import ANGKA, baca, baca_uang, bertanda, harga, kali, persen, rapi, uang
from telegram import GagalKirim

VERSI_MENU = 1


class Penjawab:
    def __init__(self, bot):
        self.b, self.c, self.tg = bot, bot.c, bot.tg
        self.sibuk = False
        bot.sela = self.sela

    # ============================================================ menerima pesan
    def sela(self):
        """Dipanggil di sela tugas yang lama, supaya perintahmu tidak menunggu tugasnya selesai."""
        if not self.sibuk:
            try:
                self.layani(0)
            except GagalKirim as e:
                self.b.tulis(f"sela: {e}")

    def layani(self, tunggu=0):
        """Mengambil pesan baru dan menjawabnya. Mengembalikan jumlah pesan yang dijawab."""
        n = 0
        for u in self.tg.pesan_baru(self.c["offset"], tunggu):
            self.c["offset"] = u["update_id"] + 1
            m = u.get("message") or {}
            if str((m.get("chat") or {}).get("id")) != self.tg.chat or not m.get("text"):
                continue                                         # orang lain yang menemukan bot ini tidak dijawab
            n += 1
            self.b.terakhir_pesan = time.time()
            self.c.simpan()                                      # dicatat dulu, supaya satu pesan tidak dijawab dua kali
            self.sibuk = True
            try:
                self.tangani(m["text"].strip(), (m.get("reply_to_message") or {}).get("message_id"))
            except yahoo.GagalAmbil as e:
                self.b.tulis(f"gagal {e}")
                self.jawab(T.sumber_macet("saham ini"))
            except GagalKirim:
                raise
            except Exception:
                self.b.tulis(f"perintah: ada kesalahan\n{traceback.format_exc(limit=5)}")
                self.jawab("⚠️ Ada kesalahan saat menjawab pesan ini. Coba lagi, atau kirim lognya ke Claude kalau terus terjadi.")
            finally:
                self.sibuk = False
                self.c.simpan()
        return n

    def jawab(self, teks, png=None, kode=None):
        """Balasan perintah tidak berbunyi, supaya suara tetap khusus untuk alarm. Tidak kena batas harian."""
        self.b.ingat_pesan(self.tg.foto(png, teks) if png else self.tg.teks(teks), kode)

    def tangani(self, teks, membalas=None):
        m = re.match(r"/(\w+)(?:@\w+)?\s*(.*)$", teks, re.S)
        if m:
            nama, isi = m.group(1).lower(), m.group(2).strip()
            fungsi = getattr(self, "p_" + nama, None)
            if nama in ("start", "help", "bantuan", "menu") or fungsi is None:
                self.jawab(T.BANTUAN)
                return
            self.c["obrolan"] = None                             # perintah baru membatalkan percakapan yang belum selesai
            fungsi(isi)
            return
        o = self.c["obrolan"]
        if o and dt.datetime.fromisoformat(o["waktu"]) + dt.timedelta(hours=P.OBROLAN_JAM) > waktu.kini():
            o["waktu"] = waktu.kini().isoformat()
            getattr(self, "o_" + o["tahap"])(o, teks)
            return
        self.c["obrolan"] = None
        kode = self.c["balasan"].get(str(membalas)) if membalas else None
        m = re.match(r"([A-Za-z]{4})\b[:\s]+(.+)$", teks, re.S)
        if m and m.group(1).upper() in self.c["saham"]:
            kode, teks = m.group(1).upper(), m.group(2)
        if kode and kode in self.c["saham"] and self.isian(kode, teks):
            return
        self.jawab(T.BANTUAN)

    def kode(self, isi, contoh):
        """Kode saham dari tulisanmu, atau None (dan bot sudah menjelaskan cara menulisnya)."""
        k = (isi.split() or [""])[0].upper().removesuffix(".JK")
        if re.fullmatch(r"[A-Z]{4}", k):
            return k
        self.jawab(T.cara(contoh) if not k else T.tidak_dikenal(k[:12]))
        return None

    # ============================================================ /tambah
    def p_tambah(self, isi):
        kode = self.kode(isi, "/tambah BBCA")
        if not kode:
            return
        self.tg.mengetik()
        try:
            h = yahoo.saham(kode)
        except yahoo.GagalAmbil as e:
            self.b.tulis(f"gagal {e}")
            self.jawab(T.sumber_macet(kode))
            return
        if h is None:
            self.jawab(T.tidak_dikenal(kode))
            return
        self.c["obrolan"] = {"tahap": "alasan", "kode": kode, "waktu": waktu.kini().isoformat()}
        self.jawab(T.tanya_alasan(kode, kode in self.c["saham"]))

    def _ukuran(self, kalimat, jual):
        """(ukuran, True kalau dibantu AI)"""
        u = A.baca_alasan(kalimat, jual)
        if u or not self.b.kunci_ai or self.b.kuota()["ai"] >= P.AI_JATAH:
            return u, False
        self.b.kuota()["ai"] += 1
        try:
            return ai.baca_alasan(self.b.kunci_ai, kalimat, jual), True
        except ai.GagalAi as e:
            self.b.tulis(f"AI gagal: {e}")
            return None, True

    @staticmethod
    def _bank(kode, s):
        from emiten import kenali
        return kenali(kode, (s or {}).get("info"))[2] == "bank"

    def o_alasan(self, o, teks):
        daftar = A.pecah(teks)
        if not daftar or len(daftar) > P.ALASAN_MAKS:
            self.jawab(f"Maksimal {P.ALASAN_MAKS} alasan ya. Tulis ulang yang paling penting saja." if daftar else T.tanya_alasan(o["kode"]))
            return
        hasil, gagal, dibaca = [], [], []
        for x in daftar:
            u, dari_ai = self._ukuran(x, False)
            if u is None or (u["u"] in ("utang", "kas", "margin") and self._bank(o["kode"], self.c["saham"].get(o["kode"]))):
                gagal.append(x)
                continue
            hasil.append({"teks": x, **u})
            if dari_ai:
                dibaca.append((x, artinya(u)))
        if gagal:
            bank = self._bank(o["kode"], self.c["saham"].get(o["kode"]))
            self.jawab(T.belum_terukur(gagal) + ("\nUntuk bank, pakai laba, ROE, dividen, kredit macet (NPL), atau CAR." if bank else ""))
            return
        o["alasan"], o["tahap"] = hasil, "jual"
        self.jawab((T.dibaca_sebagai(dibaca) + "\n\n" if dibaca else "") + T.TANYA_JUAL)

    def o_jual(self, o, teks):
        kalimat = re.sub(r"\s+", " ", teks).strip()
        u, dari_ai = self._ukuran(kalimat, True)
        if u is None or (u["u"] in ("utang", "kas", "margin") and self._bank(o["kode"], self.c["saham"].get(o["kode"]))):
            self.jawab(T.jual_belum_terukur(kalimat))
            return
        o["jual"], o["tahap"] = {"teks": kalimat, **u}, "lot"
        self.jawab((T.dibaca_sebagai([(kalimat, artinya(u))]) + "\n\n" if dari_ai else "") + T.TANYA_LOT)

    def o_lot(self, o, teks):
        t, lot, beli = teks.lower(), None, None
        if not re.fullmatch(r"\W*(lewati|lewat|skip|tidak|gak|ga|nggak|enggak|-|0)\W*", t):
            m = re.search(rf"({ANGKA})\s*lot", t)
            sisa = t[:m.start()] + " " + t[m.end():] if m else t
            angka = [baca(x) for x in re.findall(ANGKA, sisa)]
            lot = baca(m.group(1)) if m else (angka.pop(0) if len(angka) > 1 else None)
            beli = angka[0] if angka else None
            if not lot or lot <= 0 or (beli is not None and beli <= 0):
                self.jawab("Tulis seperti ini: <code>400 lot di 1.500</code>, atau ketik <b>lewati</b>.")
                return
        kode = o["kode"]
        lama = self.c["saham"].get(kode, {})
        s = {k: lama[k] for k in ("lap", "lap_dicek", "info", "info_dicek", "isian", "janji", "bahaya") if k in lama}
        s.update(sejak=waktu.hari_ini().isoformat(), lot=lot, harga_beli=beli,
                 alasan=[{**a, "status": "belum", "ket": "", "riwayat": {"tahun": {}, "kuartal": {}}} for a in o["alasan"]],
                 jual={**o["jual"], "terjadi": None})
        self.c["saham"][kode] = s
        self.c["obrolan"] = None
        self.jawab(T.mulai_dipantau(kode, len(s["alasan"]), lot), kode=kode)
        self.b.tulis(f"mulai memantau {kode}")
        self.c.simpan()
        try:
            self.b.periksa_saham(kode)                           # alasanmu langsung dicek dengan laporan terakhir
        except yahoo.GagalAmbil as e:
            self.b.tulis(f"gagal {e}")
            return
        if not any(s.get("lap", {}).values()) and any(a["u"] in A.SEMUA_LAPORAN for a in [*s["alasan"], s["jual"]]):
            self.jawab(T.tanpa_laporan(kode), kode=kode)

    # ============================================================ /hapus dan /daftar
    def p_hapus(self, isi):
        kode = self.kode(isi, "/hapus BBCA")
        if not kode:
            return
        if kode not in self.c["saham"]:
            self.jawab(f"<b>{kode}</b> memang tidak ada di daftarmu.")
            return
        del self.c["saham"][kode]
        self.c["broker"].pop(kode, None)
        self.c["antrean"] = [x for x in self.c["antrean"] if x["kode"] != kode]
        self.jawab(T.dihapus(kode))

    def p_daftar(self, isi):
        if not self.c["saham"]:
            self.jawab("Belum ada saham yang dipantau. " + T.cara("/tambah BBCA"))
            return
        k = {"rusak": [], "cek": [], "aman": []}
        for kode, s in self.c["saham"].items():
            k[self.b.status(s)].append(kode + (" (kondisi jual)" if s["jual"].get("terjadi") else ""))
        self.jawab(T.daftar(k))

    # ============================================================ /saham
    def p_saham(self, isi):
        kode = self.kode(isi, "/saham BBCA")
        if not kode:
            return
        self.tg.mengetik()
        s = self.c["saham"].get(kode)
        d = data.muat(kode, s, segar=False if s and s.get("lap", {}).get("tahun") else True)
        if d is None:
            self.jawab(T.tidak_dikenal(kode))
            return
        self.jawab(*kartu_saham(self.b, kode, s, d), kode=kode if s else None)

    # ============================================================ /keluar
    def p_keluar(self, isi):
        kode = self.kode(isi, "/keluar BBCA 50jt")
        if not kode:
            return
        nilai = baca_uang(isi.split(None, 1)[1]) if len(isi.split()) > 1 else None
        if not nilai or nilai <= 0:
            self.jawab(T.cara(f"/keluar {kode} 50jt"))
            return
        self.tg.mengetik()
        h = yahoo.saham(kode)
        x = analisis.dampak_jual(h, nilai) if h else None
        if x is None:
            self.jawab(T.tidak_dikenal(kode) if h is None else f"Volume {kode} terlalu sepi, jadi dampaknya tidak bisa diperkirakan.")
            return
        self.jawab(T.keluar(kode, nilai, x))

    # ============================================================ /broker dan /zombie
    def p_broker(self, isi):
        bagian = isi.upper().split()
        broker = next((x for x in bagian if re.fullmatch(r"[A-Z]{2}", x)), None)
        kode = next((x for x in bagian if re.fullmatch(r"[A-Z]{4}", x)), None)
        if not broker or not kode:
            self.jawab(T.cara("/broker BK BBCA"))
            return
        if not self.b.kunci_broker:
            self.jawab("Data broker belum aktif, karena kunci Index Alpha belum dipasang.")
            return
        simpan = self.c["broker"].get(kode)
        if not simpan or not simpan.get("bulan"):
            ikut = self.b.saham_broker()
            self.jawab(f"Data broker <b>{kode}</b> belum ada. " + (
                "Riwayatnya sedang dikumpulkan sedikit demi sedikit, coba lagi beberapa hari lagi." if kode in ikut else
                f"Yang diikuti hanya {P.BROKER_JATAH} saham pertama di daftarmu" + (f": {', '.join(ikut)}." if ikut else ".")))
            return
        self.tg.mengetik()
        h = yahoo.saham(kode)
        r = Z.rapor(simpan, h, broker, waktu.hari_ini())
        awal = min(simpan["bulan"])
        self.jawab(T.rapor_broker(broker, kode, r["kali"], r["selesai"], r["naik"], bertanda(r["rata"]), waktu.bulan_tahun(int(awal[:4]), int(awal[5:])),
                                  Z.kemajuan(self.c["broker"], kode, waktu.hari_ini())))

    def p_zombie(self, isi):
        if not self.b.kunci_broker:
            self.jawab("Bandar Zombie belum aktif, karena kunci Index Alpha belum dipasang.")
            return
        batas = waktu.hari_ini() - dt.timedelta(days=P.ZOMBIE_AKTIF_HARI)
        aktif = [(*k.split("|"), z["diam"], z["porsi"]) for k, z in self.c["zombie"].items()
                 if waktu.dari_iso(z["tgl"]) >= batas and k.split("|")[0] in self.c["saham"]]
        ikut, wajib = self.b.saham_broker(), len(Z.bulan_wajib(waktu.hari_ini()))
        kurang = sum(len(Z.kurang(self.c["broker"], k, waktu.hari_ini())) for k in ikut)
        total = wajib * len(ikut)
        ket = f"Data broker baru terkumpul {total - kurang} dari {total} bulan" if kurang else ""
        self.jawab(T.daftar_zombie(sorted(aktif, key=lambda x: -x[3]), ket))

    # ============================================================ angka dan target yang kamu ketik
    def isian(self, kode, teks):
        """Membaca balasan seperti 'laba 412 miliar, laba lalu 400 miliar' atau 'target laba 2027 5 triliun'."""
        s = self.c["saham"][kode]
        janji = baca_target(teks)
        if janji:
            lama = [j for j in s.get("janji", []) if (j["apa"], j["tahun"]) != (janji["apa"], janji["tahun"])]
            s["janji"] = sorted(lama + [janji], key=lambda j: j["tahun"])
            d = data.muat(kode, s, segar=False)
            if d:
                self.b.nilai_janji(s, d)
            self.jawab(T.angka_tersimpan(kode, [teks_target(janji)]), kode=kode)
            return True
        isi = baca_isian(teks)
        if not isi:
            return False
        if "tunggu" in s:
            jenis, p = s.pop("tunggu")
        else:
            q = waktu.kuartal_terakhir(waktu.hari_ini())
            while waktu.batas_laporan(q) > waktu.hari_ini() and (waktu.hari_ini() - q).days < 25:   # laporannya belum mungkin terbit
                q = waktu.kuartal_lalu(q)
            jenis, p = ("tahun" if q.month == 12 else "kuartal"), q.isoformat()
        q = waktu.dari_iso(p)
        simpan = s.setdefault("isian", {}).setdefault(jenis, {}).setdefault(p, {})
        simpan.update(isi)
        if "modal" in isi:
            simpan["ekuitas"] = isi["modal"]
        simpan["bulan"] = q.month
        nama = f"Laporan tahunan {q.year}" if jenis == "tahun" else f"{waktu.nama_kuartal(q)} {q.year}"
        if jenis == "kuartal" and q.month > 3 and any(k in isi for k in ("laba", "pendapatan", "kas")):
            nama += ", dihitung sejak Januari"
        baris = [nama] + [f"{NAMA_ISIAN[k]}: {persen(v) if k in ('npl', 'car') else uang(v)}" for k, v in isi.items()]
        self.jawab(T.angka_tersimpan(kode, baris), kode=kode)
        try:
            self.b.periksa_saham(kode)
        except yahoo.GagalAmbil as e:
            self.b.tulis(f"gagal {e}")
        return True


NAMA_ISIAN = {"laba": "Laba", "laba_lalu": "Laba tahun lalu", "pendapatan": "Pendapatan", "pendapatan_lalu": "Pendapatan tahun lalu", "modal": "Modal",
              "utang": "Utang", "kas": "Arus kas", "npl": "Kredit macet", "car": "CAR"}
_KUNCI = ((r"npl|kredit macet", "npl"), (r"\bcar\b|kecukupan modal", "car"), (r"arus kas|kas operasi", "kas"), (r"pendapatan|penjualan|omzet", "pendapatan"),
          (r"laba|rugi|profit", "laba"), (r"modal|ekuitas", "modal"), (r"h?utang|liabilitas", "utang"))


def baca_isian(teks):
    """'laba 412 miliar, tahun lalu 400 miliar' -> {'laba': 4.12e11, 'laba_lalu': 4e11}"""
    hasil, lalu_kunci = {}, None
    for b in re.split(r";|\n|,\s+|\s+dan\s+|\.\s+", teks.lower()):
        kunci = next((k for pola, k in _KUNCI if re.search(pola, b)), None)
        lalu = bool(re.search(r"\blalu\b|sebelumnya", b))
        kunci = kunci or (lalu_kunci if lalu else None)
        m = re.search(rf"(-|−|minus\s*)?(?:rp\.?|us\$)?\s*({ANGKA}.*)$", b)
        if not kunci or not m:
            continue
        x = baca(re.match(ANGKA, m.group(2)).group()) if kunci in ("npl", "car") else baca_uang(m.group(2))
        if x is None:
            continue
        if m.group(1) or (kunci == "laba" and "rugi" in b):
            x = -x
        lalu_kunci = kunci
        hasil[kunci + "_lalu" if lalu and kunci in ("laba", "pendapatan") else kunci] = x
    return hasil


def baca_target(teks):
    """'target laba 2027 5 triliun', 'target laba 2027 tumbuh 10%', atau 'target produksi 2026 tercapai'"""
    m = re.match(r"\s*target\s+([a-z ]+?)\s+(?:tahun\s+)?(20\d\d)\b\s*(.*)$", teks.lower(), re.S)
    if not m:
        return None
    apa, tahun, sisa = m.group(1).strip(), int(m.group(2)), m.group(3).strip()
    apa = {"laba bersih": "laba", "penjualan": "pendapatan"}.get(apa, apa)[:20]
    if re.search(r"(tidak|gak|nggak|belum)\s+tercapai|meleset|gagal", sisa):
        return {"apa": apa, "tahun": tahun, "hasil": False}
    if "tercapai" in sisa:
        return {"apa": apa, "tahun": tahun, "hasil": True}
    m = re.search(rf"({ANGKA})\s*%", sisa)
    if m and apa in ("laba", "pendapatan"):
        return {"apa": apa, "tahun": tahun, "tumbuh": baca(m.group(1)) * (-1 if "turun" in sisa else 1), "hasil": None}
    x = baca_uang(sisa)
    return {"apa": apa, "tahun": tahun, "target": x, "hasil": None} if x and apa in ("laba", "pendapatan") else None


def teks_target(j):
    if j.get("tumbuh") is not None:
        isi = ("naik " if j["tumbuh"] >= 0 else "turun ") + persen(abs(j["tumbuh"]))
    else:
        isi = uang(j["target"]) if j.get("target") else ""
    hasil = {True: "tercapai", False: "tidak tercapai", None: "menunggu laporannya"}[j.get("hasil")]
    return f"Target {j['apa']} {j['tahun']}{' ' + isi if isi else ''}: {hasil}"


def ringkas_janji(janji):
    """'target laba tercapai 2 dari 5 tahun terakhir'"""
    selesai = [j for j in janji or [] if j.get("hasil") is not None]
    if not selesai:
        return "menunggu laporan " + ", ".join(str(j["tahun"]) for j in janji) if janji else "belum diisi"
    apa = max({j["apa"] for j in selesai}, key=lambda a: sum(j["apa"] == a for j in selesai))
    x = sorted((j for j in selesai if j["apa"] == apa), key=lambda j: j["tahun"])[-5:]
    return f"target {apa} tercapai {sum(j['hasil'] for j in x)} dari {len(x)} tahun terakhir"


def artinya(u):
    """Cara bot membaca satu alasan, misalnya 'ROE di atas 15%'"""
    b = u["b"]
    satuan = harga(b) if u["u"] == "harga" else kali(b) if u["u"] in ("utang", "per", "pbv") else uang(b) if u["u"] == "laba" else persen(b)
    return f"{A.NAMA_UKURAN[u['u']]} {'di atas' if u['a'].startswith('>') else 'di bawah'} {satuan}"


def kartu_saham(bot, kode, s, d):
    """(teks, gambar) untuk /saham"""
    sehat, v = analisis.kesehatan(d), analisis.valuasi(d)
    nilai = None
    if v and v["label"]:
        nilai = {"label": v["label"], "ukuran": v["ukuran"], "kini": v["kini"], "rata": v["rata"], "teks_kini": kali(v["kini"]),
                 "teks_rata": f"{v['tahun']} tahun {kali(v['rata'])}", "catatan": analisis.catatan_valuasi(v, d.jenis)}
    skor = f"{sehat['label']}, {sehat['lulus']} dari {sehat['dari']}" if sehat["label"] else "BELUM CUKUP DATA"
    png = gambar.saham(kode, d.sektor, waktu.tgl(waktu.hari_ini()), analisis.laba_tahunan(d.lap), sehat["butir"], skor, sehat["label"], nilai,
                       kaki=f"Data: Yahoo Finance, {waktu.tgl(d.h.tgl_akhir)}")
    if s is None:
        return T.saham(None, "", "belum diisi", "belum dicek, sahamnya tidak dipantau", d.jenis == "komoditas"), png
    j = s["jual"]
    jual = f"SUDAH TERJADI ({waktu.tgl_bulan(waktu.dari_iso(j['terjadi']))})" if j.get("terjadi") else "belum terjadi"
    bahaya = ", ".join(f"{x['jenis']}{'' if x['yakin'] else ' (belum pasti)'}, {waktu.tgl_bulan(waktu.dari_iso(x['tgl']))}" for x in bot.bahaya_aktif(s))
    petunjuk = ""
    if d.jenis == "bank" and d.isian_akhir("npl") is None:
        petunjuk = "✍️ <i>Balas pesan ini untuk melengkapi, contoh:</i> <code>npl 2,1%, car 24%</code>"
    elif not s.get("janji"):
        petunjuk = "✍️ <i>Balas pesan ini untuk mengisi, contoh:</i> <code>target laba 2027 5 triliun</code>"
    return T.saham([(a["teks"], a["status"], a.get("ket", "")) for a in s["alasan"]], jual, ringkas_janji(s.get("janji")),
                   bahaya or "belum ada di berita", d.jenis == "komoditas", petunjuk), png


def pasang_menu(bot):
    if bot.c["menu"] != VERSI_MENU:
        bot.tg.pasang_menu(T.MENU)
        bot.c["menu"] = VERSI_MENU


__all__ = ["Penjawab", "pasang_menu", "kartu_saham", "baca_isian", "baca_target", "rapi"]
