"""Berita dari RSS, dan pencarian tanda bahaya dari kata-katanya."""
import datetime as dt
import email.utils
import hashlib
import html
import re
import xml.etree.ElementTree as ET

import requests

import pengaturan as P
import waktu

KEPALA = {"User-Agent": "Mozilla/5.0 (compatible; BotSaham/1.0; pembaca RSS pribadi)", "Accept": "application/rss+xml, application/xml, text/xml, */*"}


def _bersih(s):
    s = re.sub(r"<[^>]+>", " ", html.unescape(s or ""))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _tag(blok, nama):
    m = re.search(rf"<{nama}\b[^>]*>(.*?)</{nama}>", blok, re.S | re.I)
    return re.sub(r"^\s*<!\[CDATA\[|\]\]>\s*$", "", m.group(1)) if m else ""


def urai(isi, sumber):
    """Mengubah isi RSS jadi daftar berita. Tetap bisa membaca RSS yang XML-nya sedikit rusak."""
    try:
        baris = [{t: (i.findtext(t) or "") for t in ("title", "link", "description", "pubDate")} for i in ET.fromstring(isi).iter("item")]
    except ET.ParseError:
        teks = isi.decode("utf-8", "replace") if isinstance(isi, bytes) else isi
        baris = [{t: _tag(b, t) for t in ("title", "link", "description", "pubDate")} for b in re.findall(r"<item\b.*?</item>", teks, re.S | re.I)]
    hasil = []
    for b in baris:
        judul, link = _bersih(b["title"]), _bersih(b["link"])
        if not judul or not link.startswith("http") or re.match(r"(video|foto|infografis|podcast|live)\b\s*[:!]", judul, re.I):
            continue
        try:
            t = email.utils.parsedate_to_datetime(b["pubDate"].strip())
            t = t if t.tzinfo else t.replace(tzinfo=waktu.WIB)
        except (TypeError, ValueError, IndexError):
            t = waktu.kini()
        hasil.append({"sumber": sumber, "judul": judul, "ringkas": _bersih(b["description"]), "link": link, "waktu": t})
    return hasil


def ambil():
    """(semua berita, daftar sumber yang gagal)"""
    semua, gagal = [], []
    for sumber, alamat in P.RSS:
        try:
            r = requests.get(alamat, headers=KEPALA, timeout=25)
            r.raise_for_status()
            isi = urai(r.content, sumber)
            if not isi:
                raise ValueError("kosong")
            semua += isi
        except (requests.RequestException, ValueError) as e:
            gagal.append(f"{sumber} ({alamat}): {type(e).__name__}")
    return semua, gagal


def tanda(b):
    """Tanda pengenal berita, supaya yang sama tidak dibaca dua kali."""
    return hashlib.sha1(re.sub(r"\W+", "", b["judul"].lower()).encode()).hexdigest()[:12]


def yang_baru(semua, dilihat):
    """Berita yang belum pernah dibaca dan belum basi, yang terbaru lebih dulu."""
    batas, hasil, sudah = waktu.kini() - dt.timedelta(hours=P.BERITA_UMUR_JAM), [], set()
    for b in sorted(semua, key=lambda x: x["waktu"], reverse=True):
        t = tanda(b)
        if t not in dilihat and t not in sudah and b["waktu"] >= batas:
            sudah.add(t)
            hasil.append(b)
    return hasil


# ------------------------------------------------------------------ tanda bahaya
_JARAK = r"(?:\W+\w+){0,4}?\W+"
_POLA = {
    "suspensi": (r"suspensi|disuspen|suspend|digembok|gembok saham|penghentian sementara perdagangan",
                 r"(?:buka|dibuka|membuka|cabut|dicabut|mencabut|lepas|bebas|akhiri|pembukaan|pencabutan|unsuspen\w*)" + _JARAK + r"(?:suspensi|gembok|suspend)"
                 r"|(?:suspensi|gembok|suspend\w*)" + _JARAK + r"(?:dibuka|dicabut|berakhir|selesai)|unsuspen|kembali diperdagangkan"),
    "rights issue": (r"rights?[ -]issue|hmetd|hak memesan efek", r"(?:batal|batalkan|tunda|menunda|urung|tanpa)" + _JARAK + r"(?:rights?[ -]issue|p?m?hmetd)"),
    "opini auditor": (r"disclaimer|tidak menyatakan pendapat|tidak memberikan (?:opini|pendapat)|opini tidak wajar|wajar dengan pengecualian"
                      r"|keraguan.{0,40}kelangsungan usaha|kelangsungan usaha.{0,30}(?:diragukan|ragu)|going concern", None),
    "kepemilikan terpusat": (r"\bhsc\b|high shareholding|shareholding concentration|kepemilikan.{0,30}(?:terpusat|terkonsentrasi)"
                             r"|pemegang saham.{0,20}(?:terpusat|terkonsentrasi)", None),
}


def cari_bahaya(b, kode):
    """[(kode, jenis, yakin)] untuk satu berita. Yakin = kode dan kata bahayanya sama-sama ada di judul."""
    hasil, judul, semua = [], b["judul"], b["judul"] + " . " + b["ringkas"]
    for jenis, (pola, kecuali) in _POLA.items():
        if not re.search(pola, semua, re.I) or (kecuali and re.search(kecuali, semua, re.I)):
            continue
        for k in kode:
            if re.search(rf"\b{k}\b", semua):
                hasil.append((k, jenis, bool(re.search(rf"\b{k}\b", judul) and re.search(pola, judul, re.I))))
    return hasil


# ------------------------------------------------------------------ grafik berita
def gerak_bulan_ini(seri, h):
    """Pergerakan bulan berjalan untuk grafik. None kalau datanya kurang.

    {'nilai': [persen tiap hari], 'ubah': persen, 'acuan': 'awal bulan', 'kapan': 'bulan ini'}
    """
    if h is None:
        return None
    kini = waktu.hari_ini()
    awal, acuan, kapan = kini.replace(day=1), "awal bulan", "bulan ini"
    c = h.potong(awal, kini)
    if len(c) < 5:                                                     # awal bulan: pakai 30 hari terakhir
        awal, acuan, kapan = kini - dt.timedelta(days=30), "sebulan lalu", "sebulan terakhir"
        c = h.potong(awal, kini)
    dasar = h.pada(awal - dt.timedelta(days=1))
    if len(c) < 5 or not dasar or (kini - c[-1][0]).days > 7:
        return None
    balik = P.SERI[seri][4]
    v = [0.0] + [((dasar / x if balik else x / dasar) - 1) * 100 for _, x in c]
    return {"nilai": v, "ubah": v[-1], "acuan": acuan, "kapan": kapan}


def kalimat_seri(seri, ubah, kapan, angka=""):
    """'Rupiah melemah 3% bulan ini'"""
    _, nama, turun, naik, _ = P.SERI[seri]
    return f"{nama} {turun if ubah < 0 else naik} {angka + ' ' if angka else ''}{kapan}"
