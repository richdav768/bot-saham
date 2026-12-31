"""Empat gambar bot: berita berdampak, Bandar Zombie, rekap mingguan, dan cek saham.

Digambar dengan Pillow, jadi tidak butuh browser. Digambar 2x lebih besar lalu dikecilkan supaya halus.
"""
import io
import os

from PIL import Image, ImageDraw, ImageFont

SINI = os.path.dirname(os.path.abspath(__file__))
HIJAU, MERAH, KUNING, KREM, GELAP, KOTAK = "#8fe3b0", "#ff9478", "#f3cf6b", "#f4efe2", "#0f241d", "#1c3d31"
ABU, HIJAU_TUA = "#b4c6bb", "#4d7a66"
S = 2                                        # skala gambar sebelum dikecilkan
L, KIRI, KANAN = 1080, 72, 1008              # lebar gambar dan batas isi
CONTOH = "Contoh tampilan, semua angka karangan"
BUKAN_SARAN = "Bukan saran beli/jual"

_BERKAS = {400: "Inter-Regular.otf", 600: "Inter-SemiBold.otf", 700: "Inter-Bold.otf", 800: "Inter-ExtraBold.otf"}
_font = {}


def font(ukuran, tebal=400):
    k = (round(ukuran * S), tebal)
    if k not in _font:
        _font[k] = ImageFont.truetype(os.path.join(SINI, "font", _BERKAS[tebal]), k[0])
    return _font[k]


def lebar(teks, ukuran, tebal=400, spasi=0):
    return font(ukuran, tebal).getlength(teks) / S + spasi * len(teks)


def muat(teks, ukuran, tebal, maks, spasi=0, terkecil=18):
    """Ukuran huruf terbesar (paling besar `ukuran`) yang masih muat di lebar `maks`."""
    while ukuran > terkecil and lebar(teks, ukuran, tebal, spasi * ukuran) > maks:
        ukuran -= 1
    return ukuran


def bungkus(teks, ukuran, tebal, maks, baris=2, spasi=0):
    """Memecah teks jadi beberapa baris. Baris terakhir dipotong dengan ... kalau tetap tidak muat."""
    hasil, kini = [], ""
    for kata in teks.split():
        coba = (kini + " " + kata).strip()
        if kini and lebar(coba, ukuran, tebal, spasi * ukuran) > maks:
            hasil.append(kini)
            kini = kata
        else:
            kini = coba
    hasil.append(kini)
    if len(hasil) > baris:
        hasil = hasil[:baris]
        while hasil[-1] and lebar(hasil[-1] + "…", ukuran, tebal, spasi * ukuran) > maks:
            hasil[-1] = hasil[-1][:-1].rstrip()
        hasil[-1] += "…"
    return hasil


class Kanvas:
    def __init__(self, tinggi):
        self.im = Image.new("RGB", (L * S, tinggi * S), GELAP)
        self.d = ImageDraw.Draw(self.im)

    def kotak(self, x, y, w, h, warna, r=0, sudut=(True, True, True, True)):
        if w <= 0 or h <= 0:
            return
        k = [round(x * S), round(y * S), round((x + w) * S) - 1, round((y + h) * S) - 1]
        r = min(r, w / 2, h / 2)
        if r:
            self.d.rounded_rectangle(k, round(r * S), fill=warna, corners=sudut)
        else:
            self.d.rectangle(k, fill=warna)

    def teks(self, x, dasar, s, ukuran, warna=KREM, tebal=400, rata="l", spasi=0):
        """dasar = garis bawah huruf. rata: l kiri, r kanan, m tengah. spasi: jarak antarhuruf dalam piksel."""
        f = font(ukuran, tebal)
        w = lebar(s, ukuran, tebal, spasi)
        x0 = x - (w if rata == "r" else w / 2 if rata == "m" else 0)
        if not spasi:
            self.d.text((x0 * S, dasar * S), s, font=f, fill=warna, anchor="ls")
            return
        for i, c in enumerate(s):
            self.d.text((x0 * S + f.getlength(s[:i + 1]) - f.getlength(c) + i * spasi * S, dasar * S), c, font=f, fill=warna, anchor="ls")

    def garis(self, titik, warna, tebal):
        p = [(x * S, y * S) for x, y in titik]
        self.d.line(p, fill=warna, width=round(tebal * S), joint="curve")
        r = tebal * S / 2
        for x, y in (p[0], p[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=warna)

    def lingkaran(self, x, y, r, warna, tepi=None, tebal=0):
        if tepi:
            R = r + tebal / 2
            self.d.ellipse([(x - R) * S, (y - R) * S, (x + R) * S, (y + R) * S], fill=tepi)
            r -= tebal / 2
        self.d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=warna)

    def putus(self, x1, x2, y, warna):
        x = x1
        while x < x2:
            self.kotak(x, y - 1, min(4, x2 - x), 2, warna)
            x += 14

    def tempel(self, berkas, x, y, w, h):
        g = Image.open(os.path.join(SINI, "aset", berkas)).convert("RGBA").resize((round(w * S), round(h * S)), Image.LANCZOS)
        self.im.paste(g, (round(x * S), round(y * S)), g)

    def kepala(self, kiri, kanan):
        self.teks(KIRI, 89, kiri, 30, ABU)
        self.teks(KANAN, 89, kanan, 30, ABU, rata="r")

    def kaki(self, tinggi, kiri):
        self.teks(KIRI, tinggi - 40, kiri, 26, ABU)
        self.teks(KANAN, tinggi - 40, BUKAN_SARAN, 26, ABU, rata="r")

    def judul(self, baris, ukuran=84, dasar=196, warna=KREM):
        for i, b in enumerate(baris):
            self.teks(KIRI, dasar + i * ukuran * 1.04, b, ukuran, warna, 700, spasi=-0.03 * ukuran)

    def png(self):
        im = self.im.resize((self.im.width // S, self.im.height // S), Image.LANCZOS)
        b = io.BytesIO()
        im.save(b, "PNG", optimize=True)
        return b.getvalue()


def _judul_dua_baris(teks, maks, ukuran=84):
    """Judul paling banyak 2 baris yang panjangnya seimbang. Hurufnya mengecil kalau judulnya panjang."""
    kata = teks.split()
    while ukuran > 54:
        w = lambda s: lebar(s, ukuran, 700, -0.03 * ukuran)       # noqa: E731, B023
        if w(teks) <= 640 or len(kata) < 2:
            if w(teks) <= maks:
                return [teks], ukuran
        else:
            calon = [(" ".join(kata[:i]), " ".join(kata[i:])) for i in range(1, len(kata))]
            baik = min(calon, key=lambda c: max(w(c[0]), w(c[1])))
            if max(map(w, baik)) <= maks:
                return list(baik), ukuran
        ukuran -= 2
    return bungkus(teks, ukuran, 700, maks, 2, -0.03), ukuran


# ================================================================ BERITA BERDAMPAK
KUAT = {"kuat": 330, "sedang": 224.4, "ringan": 150}


def berita(judul, tgl, dampak, daftar, seri=None, poin=None, kaki=CONTOH):
    """dampak: [(sektor, 'kuat'/'sedang'/'ringan', terbantu?)], daftar: [(kode, 'turun 5%', 'sedang')]
    seri: {'nilai': [...], 'teks': '−3%', 'acuan': 'awal bulan'}. Kalau tidak ada, diganti `poin` (poin utama beritanya)."""
    dampak = [x for x in dampak if not x[2]][:3] + [x for x in dampak if x[2]][:3]
    H = 1350 + (len(dampak) - 4) * 74 if dampak else 1350 - 4 * 74 - 90
    k = Kanvas(H)
    k.kepala("Berita berdampak", tgl)
    b, u = _judul_dua_baris(judul, KANAN - KIRI)
    k.judul(b, u, 196 if u == 84 else 190)
    warna = MERAH
    if seri:
        v, tengah = seri["nilai"], 300 + 60
        warna = HIJAU if v[-1] > 0 else MERAH
        naik, turun = max(0, max(v)), max(0, -min(v))
        # garis putus-putus = awal bulan. Turun digambar ke bawah, naik ke atas.
        sk = 315 / max(naik, turun, 0.01)
        if naik > turun:
            tengah = 300 + 60 + 315
        dasar = 730
        xs = [KIRI + i * 860 / (len(v) - 1) for i in range(len(v))]
        titik = [(0, tengah)] + [(x, max(306, min(dasar - 12, tengah - a * sk))) for x, a in zip(xs, v)]
        k.d.polygon([(x * S, y * S) for x, y in [(0, dasar)] + titik + [(titik[-1][0], dasar)]], fill=KOTAK)
        k.putus(KIRI, KANAN, tengah, ABU)
        k.garis(titik, warna, 9)
        k.lingkaran(*titik[-1], 17, warna, GELAP, 6)
        if naik > turun:                                   # angka besar di pojok kiri atas grafik, supaya tidak menimpa garis
            k.teks(KIRI - 4, 300 + 160, seri["teks"], muat(seri["teks"], 150, 800, 460), warna, 800, "l", -6)
            k.teks(KIRI, tengah + 36, seri.get("acuan", "awal bulan"), 26, ABU)
        else:
            k.teks(KANAN, 510, seri["teks"], muat(seri["teks"], 150, 800, 460), warna, 800, "r", -6)
            k.teks(KANAN, 344, seri.get("acuan", "awal bulan"), 26, ABU, rata="r")
    else:
        isi = [bungkus(p, 36, 400, KANAN - KIRI - 150, 2) for p in (poin or [])[:3]]
        tinggi = sum(len(x) * 46 for x in isi) + max(0, len(isi) - 1) * 30 + 84
        y0 = 322 + max(0, (398 - tinggi) / 2)
        k.kotak(KIRI, y0, KANAN - KIRI, tinggi, KOTAK, 28)
        y = y0 + 42
        for i, baris in enumerate(isi):
            k.lingkaran(KIRI + 62, y + 23, 25, HIJAU)
            k.teks(KIRI + 62, y + 34, str(i + 1), 30, GELAP, 700, "m")
            for j, t in enumerate(baris):
                k.teks(KIRI + 112, y + 35 + j * 46, t, 36)
            y += len(baris) * 46 + 30
    y = 755
    if dampak:
        k.teks(KIRI, 786, "Tertekan", 32, MERAH, 600)
        k.teks(KANAN, 786, "Terbantu", 32, HIJAU, 600, "r")
        k.kotak(539, 805, 2, len(dampak) * 74, KREM)
        for i, (nama, kuat, bantu) in enumerate(dampak):
            t, w = 810 + i * 74, KUAT.get(kuat, 224.4)
            nama = bungkus(nama, 34, 400, 420, 1)[0]
            if bantu:
                k.kotak(540, t, w, 62, HIJAU, 14, (False, True, True, False))
                k.teks(516, t + 43, nama, 34, rata="r")
                k.teks(560, t + 42, kuat, 30, GELAP, 600)
            else:
                k.kotak(540 - w, t, w, 62, MERAH, 14, (True, False, False, True))
                k.teks(564, t + 43, nama, 34)
                k.teks(520, t + 42, kuat, 30, GELAP, 600, "r")
        y = 810 + len(dampak) * 74 + 14
    k.kotak(KIRI, y, KANAN - KIRI, 153.6, KREM, 28)
    if len(daftar) == 1:
        kode, teks, yakin = daftar[0]
        k.teks(108, y + 58, "Di daftarmu", 31, GELAP)
        k.teks(108, y + 116, kode, 52, GELAP, 700)
        k.teks(972, y + 58, f"Perkiraan laba, keyakinan {yakin}", 31, GELAP, rata="r")
        k.teks(972, y + 116, teks, 52, GELAP, 700, "r")
    elif daftar:
        k.teks(108, y + 58, "Perkiraan laba di daftarmu", 31, GELAP)
        n = min(3, len(daftar))
        for i, (kode, teks, yakin) in enumerate(daftar[:n]):
            s = f"{kode} {teks}"
            k.teks(108 + i * 864 / n, y + 114, s, muat(s, 44, 700, 864 / n - 24), GELAP, 700)
    else:
        k.teks(108, y + 58, "Di daftarmu", 31, GELAP)
        k.teks(108, y + 114, "tidak ada yang kena langsung", 44, GELAP, 700)
    k.kaki(H, kaki)
    return k.png()


# ================================================================ BANDAR ZOMBIE
def zombie(kode, broker, tgl, diam, bulan, beli, porsi, sejak, terakhir, kaki=CONTOH):
    """bulan: beli bersih per bulan (miliar): saat dulu aktif, selama diam, dan sekarang.
    terakhir: (keterangan, nilai) untuk kotak kanan, misalnya ('Terakhir aktif, naik lalu turun', '+22%, lalu −30%')."""
    H = 1270
    k = Kanvas(H)
    k.kepala("Bandar Zombie", tgl)
    k.judul([f"{kode} bangun", f"setelah {diam} bulan"])
    k.tempel("zombie.png", 837, 144, 155, 165)
    k.teks(KIRI, 361.7, f"Beli bersih broker {broker} per bulan", 32, ABU)
    n, atas, dasar = len(bulan), 383.7, 383.7 + 520
    aktif = n - 1 - diam
    langkah = (936 + 17.4 * 62 / 79.4) / n
    lb = langkah * 62 / 79.4
    puncak = max(max(bulan), 0.01)
    # batang terakhir tidak boleh menabrak tulisan "Rp6 miliar" di atasnya
    sk = min(390 / puncak, 312 / max(bulan[-1], 0.01))
    for i, x in enumerate(bulan):
        t = max(3, x * sk)
        k.kotak(KIRI + i * langkah, dasar - t, lb, t, HIJAU if i == n - 1 else HIJAU_TUA, 8 if t > 40 else 2)
    k.kotak(KIRI, dasar, 936, 2, ABU)
    a, z = KIRI + aktif * langkah, KIRI + (n - 1) * langkah - (langkah - lb)
    y = atas + 430
    k.kotak(a - 1.5, y, 3, 22, ABU)
    k.kotak(z - 1.5, y, 3, 22, ABU)
    k.kotak(a - 1.5, y - 1.5, z - a + 3, 3, ABU)
    k.teks((a + z) / 2, atas + 404, f"{diam} bulan diam", muat(f"{diam} bulan diam", 40, 600, z - a), KREM, 600, "m")
    k.teks(KANAN, atas + 140, beli, 66, HIJAU, 800, "r")
    k.teks(KANAN, atas + 184, porsi, 30, KREM, rata="r")
    if aktif:
        k.teks(max(KIRI + lebar("Dulu aktif", 28) / 2, KIRI + (aktif * langkah - (langkah - lb)) / 2), atas + 566, "Dulu aktif", 28, ABU, rata="m")
    k.teks(KANAN - 7, atas + 566, "Kini", 28, HIJAU, rata="r")
    k.kotak(KIRI, 983.7, 936, 149.3, KREM, 28)
    k.teks(108, 1042.7, "Harga sejak dia masuk", 30, GELAP)
    k.teks(108, 1093.8, sejak, 44, GELAP, 700)
    k.teks(972, 1042.7, terakhir[0], 30, GELAP, rata="r")
    k.teks(972, 1093.8, terakhir[1], 44, GELAP, 700, "r")
    k.kaki(H, kaki)
    return k.png()


# ================================================================ REKAP MINGGUAN
WARNA_STATUS = {"aman": HIJAU, "cek": KUNING, "rusak": MERAH}
WARNA_SEKTOR = (("#cfe9d8", GELAP), ("#8cc7a5", GELAP), ("#4f9272", "#ffffff"), ("#2f5e49", "#ffffff"), ("#23483a", "#ffffff"))


def rekap(tgl, saham, sektor, hasil, kaki=CONTOH):
    """saham: [(kode, 'aman'/'cek'/'rusak')], sektor: [(nama, persen)], hasil: [(nama, persen, '+8%')]"""
    urut = {"rusak": 0, "cek": 1, "aman": 2}
    saham = sorted(saham, key=lambda x: urut[x[1]])
    lebih = len(saham) - 24
    tampil = saham[:23] if lebih > 0 else saham
    baris = (len(tampil) + (lebih > 0) + 5) // 6
    y = 322.4 + baris * 106 - 14                              # bawah kotak-kotak saham
    H = round(y + 52 + (39 + 18 + 132 + 52 if sektor else 0) + (39 + 8 + len(hasil) * 68 if hasil else 0) + 125.6)
    k = Kanvas(H)
    k.kepala(f"{len(saham)} saham dipantau", tgl)
    k.judul(["Rekap minggu ini"])
    jumlah = {s: sum(x[1] == s for x in saham) for s in urut}
    bagian = [(str(jumlah["aman"]), "aman", HIJAU), (str(jumlah["cek"]), "perlu dicek", KUNING), (str(jumlah["rusak"]), "alasan rusak", MERAH)]
    w = [lebar(a, 52, 700, -1.04) + 8.9 + lebar(b, 32) for a, b, _ in bagian]
    jarak = (936 - sum(w)) / 2
    x = KIRI
    for (a, b, c), lw in zip(bagian, w):
        k.teks(x, 289.6, a, 52, c, 700, spasi=-1.04)
        k.teks(x + lw - lebar(b, 32), 289.6, b, 32, c)
        x += lw + jarak
    kotak = [(a, WARNA_STATUS[b]) for a, b in tampil] + ([(f"+{len(saham) - 23}", ABU)] if lebih > 0 else [])
    lb = (936 - 5 * 14) / 6
    for i, (a, c) in enumerate(kotak):
        px, py = KIRI + (i % 6) * (lb + 14), 322.4 + (i // 6) * 106
        k.kotak(px, py, lb, 92, c, 18)
        k.teks(px + lb / 2, py + 57.5, a, 32, GELAP, 700, "m")
    y += 52
    if sektor:
        k.teks(KIRI, y + 31, "Porsi per sektor", 32, KREM, 600)
        y += 57
        _pita_sektor(k, y, sektor)
        y += 132 + 52
    if hasil:
        k.teks(KIRI, y + 31, "Hasil sejak mulai dipantau", 32, KREM, 600)
        y += 47
        terbesar = max(max(abs(p) for _, p, _ in hasil), 0.5)
        sk = min(576 / terbesar, 72 * 3)
        for i, (nama, p, teks) in enumerate(hasil):
            y += 10
            c = MERAH if p < 0 else HIJAU if i == 0 else HIJAU_TUA
            panjang = max(4, abs(p) * sk)
            k.teks(KIRI, y + 40.5, nama, 32)
            k.kotak(262, y, panjang, 58, c, 14, (False, True, True, False))
            k.teks(262 + panjang + 18, y + 42, teks, 36, KREM, 700)
            y += 58
    k.kaki(H, kaki)
    return k.png()


def _pita_sektor(k, y, sektor):
    """Pita porsi sektor. Yang kecil digabung jadi 'Lainnya' supaya tulisannya terbaca."""
    sektor = sorted(sektor, key=lambda x: (x[0] == "Lainnya", -x[1]))
    besar = [s for s in sektor if s[1] >= 9 and s[0] != "Lainnya"][:4]
    sisa = 100 - sum(p for _, p in besar)
    if sisa >= 0.5:
        besar.append(("Lainnya", sisa))
    guna = 936 - 4 * (len(besar) - 1)
    ws = [max(guna * p / 100, 112) for _, p in besar]
    ws = [w * guna / sum(ws) for w in ws]
    pita = Image.new("RGB", (round(936 * S), round(132 * S)), GELAP)
    d = ImageDraw.Draw(pita)
    x, letak = 0, []
    for i, w in enumerate(ws):
        d.rectangle([round(x * S), 0, round((x + w) * S) - 1, pita.height], fill=WARNA_SEKTOR[i][0])
        letak.append((x, w))
        x += w + 4
    topeng = Image.new("L", pita.size, 0)
    ImageDraw.Draw(topeng).rounded_rectangle([0, 0, pita.width - 1, pita.height - 1], 22 * S, fill=255)
    k.im.paste(pita, (KIRI * S, round(y * S)), topeng)
    for i, ((nama, p), (x, w)) in enumerate(zip(besar, letak)):
        c = WARNA_SEKTOR[i][1]
        u = muat(nama, 27, 400, w - 26, terkecil=17)
        k.teks(KIRI + x + 18, y + 44.2, bungkus(nama, u, 400, w - 22, 1)[0], u, c)
        k.teks(KIRI + x + 18, y + 86.6, f"{round(p)}%", 36, c, 700)


# ================================================================ CEK SAHAM
WARNA_LABEL = {"BAIK": HIJAU, "CUKUP": KUNING, "BURUK": MERAH, "MURAH": HIJAU, "WAJAR": KUNING, "MAHAL": MERAH}


def saham(kode, sektor, tgl, laba, sehat, skor, label_sehat, harga=None, kaki=CONTOH):
    """laba: [(tahun, laba)], sehat: [(nama, teks, True/False/None)], skor: 'BAIK, 4 dari 5'
    harga: {'label', 'ukuran', 'kini', 'rata', 'teks_kini', 'teks_rata', 'catatan'} atau None"""
    H = 1210
    k = Kanvas(H)
    k.kepala("Cek saham", tgl)
    k.teks(KIRI, 227.3, kode, 120, KREM, 700, spasi=-3.6)
    k.teks(KANAN, 220.8, sektor, 32, ABU, rata="r")
    k.teks(KIRI, 336.6, "Kesehatan", 38, KREM, 600)
    k.teks(KANAN, 337.2, skor, 52, WARNA_LABEL.get(label_sehat, ABU), 800, "r")
    k.kotak(KIRI, 375.8, 936, 372, KOTAK, 28)
    k.teks(104, 432.9, "Laba per tahun", 28, ABU)
    if laba:
        n = len(laba)
        langkah = 440 / n
        lb = langkah - 16
        atas, bawah = max(0, max(v for _, v in laba)), max(0, -min(v for _, v in laba))
        sk = 190 / ((atas + bawah) or 1)
        nol = 671.8 - bawah * sk
        for i, (t, v) in enumerate(laba):
            tg = max(3, abs(v) * sk)
            k.kotak(104 + i * langkah, nol - tg if v >= 0 else nol, lb, tg, MERAH if v < 0 else HIJAU if i == n - 1 else HIJAU_TUA, 8 if tg > 16 else 2)
            k.teks(104 + i * langkah + lb / 2, 705.8, str(t), 24, ABU, rata="m")
    else:
        k.teks(104, 580, "Belum ada data", 28, ABU)
    for i, (nama, teks, ok) in enumerate(sehat[:5]):
        y = 443 + i * 55
        if ok is None:
            k.kotak(559, y - 11, 16, 4, ABU)
        else:
            _tanda(k, 558, y, ok)
        k.teks(600, y, nama, 27)
        k.teks(976, y, teks, muat(teks, 27, 700, 976 - 600 - lebar(nama, 27) - 18), ABU if ok is None else KREM, 700, "r")
    k.teks(KIRI, 853.6, "Harga", 38, KREM, 600)
    if harga:
        k.teks(KANAN, 854.2, harga["label"], 52, WARNA_LABEL[harga["label"]], 800, "r")
        letak = lambda q: KIRI + min(max((q / harga["rata"] - 0.5) / 1.125, 0.035), 0.965) * 936       # noqa: E731
        a, z, m = KIRI + 936 * 0.375 / 1.125, KIRI + 936 * 0.625 / 1.125, KIRI + 936 * 0.5 / 1.125
        k.kotak(KIRI, 972.8, a - KIRI - 3, 34, HIJAU, 10)
        k.kotak(a, 972.8, z - a - 3, 34, KUNING)
        k.kotak(z, 972.8, KANAN - z, 34, MERAH, 10)
        for x, t, c in (((KIRI + a) / 2, "Murah", HIJAU), (m, "Wajar", KUNING), ((z + KANAN) / 2, "Mahal", MERAH)):
            k.teks(x, 1044.8, t, 28, c, rata="m")
        x = letak(harga["kini"])
        k.lingkaran(x, 989.8, 25, KREM, GELAP, 7)
        k.kotak(m - 3, 962.8, 6, 54, GELAP)
        kini = f"{harga['ukuran']} {harga['teks_kini']}"
        rata = f"rata-rata {harga['teks_rata']}"
        wk, wr = lebar(kini, 40, 700), lebar(rata, 28)
        xk = min(max(x, KIRI + wk / 2), KANAN - wk / 2)
        k.teks(xk, 944.8, kini, 40, KREM, 700, "m")
        xr = m
        if abs(xk - m) < (wk + wr) / 2 + 20:                  # dua tulisan bertabrakan: yang rata-rata digeser ke sisi lain
            xr = xk + (wk + wr) / 2 + 20 if xk < m else xk - (wk + wr) / 2 - 20
            if xr - wr / 2 < KIRI:
                xr = xk + (wk + wr) / 2 + 20
        k.teks(xr, 944.8, rata, 28, ABU, rata="m")
        k.teks(KIRI, 1094.9, harga["catatan"], muat(harga["catatan"], 28, 400, 936), KREM)
    else:
        k.teks(KANAN, 854.2, "BELUM BISA DINILAI", 40, ABU, 800, "r")
        k.teks(KIRI, 944.8, "Data laporannya belum cukup untuk dibandingkan dengan rata-rata.", 28, ABU)
    k.kaki(H, kaki)
    return k.png()


def _tanda(k, x, dasar, ok):
    """Centang atau silang di depan butir kesehatan."""
    if ok:
        k.garis([(x + 4, dasar - 8.5), (x + 9, dasar - 3.5), (x + 18.5, dasar - 14.5)], HIJAU, 4.2)
    else:
        k.garis([(x + 4, dasar - 16.5), (x + 16, dasar - 4.5)], MERAH, 4.2)
        k.garis([(x + 16, dasar - 16.5), (x + 4, dasar - 4.5)], MERAH, 4.2)
