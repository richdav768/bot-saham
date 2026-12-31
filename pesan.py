"""Semua teks yang dikirim bot. Susunannya mengikuti contoh chat yang disetujui pada 31 Desember 2026."""
import pengaturan as P
from angka import besar_awal, kecil_awal, persen, uang
from telegram import aman

SARAN_ZOMBIE = "⚠️ <i>Untuk diselidiki, bukan sinyal beli</i>"


def kutip(*baris):
    return "<blockquote>" + "\n".join(b for b in baris if b) + "</blockquote>"


def tautan(alamat, teks):
    return f'🔗 <a href="{aman(alamat).replace(chr(34), "%22")}">{aman(teks)}</a>'


def gabung(*baris):
    return "\n".join(b for b in baris if b)


# ================================================================ NOTIF
def alasan_rusak(kode, isi, link):
    """isi: [{'alasan', 'lalu': (label, ringkas) atau None, 'kini': (label, ringkas), 'sebab', 'asli', 'meleset'}]
    link: (alamat, tulisan)"""
    bagian = []
    for a in isi:
        bagian.append(kutip(f'🎯 Alasanmu: "{aman(kecil_awal(a["alasan"]))}"',
                            f"📉 {a['lalu'][0]}: {aman(a['lalu'][1])}" if a.get("lalu") else "",
                            f"📉 {a['kini'][0]}: <b>{aman(a['kini'][1])}</b>"))
        bagian.append(a.get("meleset") or f"Meleset {P.MELESET_BERUNTUN} kuartal berturut-turut")
        bagian.append(f"Sebabnya: {aman(a['sebab'])}" if a.get("sebab") else "")
        bagian.append(f"Angka asli: {aman(a['asli'])}" if a.get("asli") else "")
    return gabung(f"🔴 <b>ALASAN BELI RUSAK: {kode}</b>", *bagian, tautan(*link))


def perlu_dicek(kode, isi, link, catatan="Baru meleset 1 kuartal, jadi belum dianggap rusak"):
    """isi: [{'alasan', 'kini': (label, ringkas)}], untuk alasan yang baru meleset sekali"""
    bagian = []
    for a in isi:
        bagian.append(kutip(f'🎯 Alasanmu: "{aman(kecil_awal(a["alasan"]))}"', f"📉 {a['kini'][0]}: <b>{aman(a['kini'][1])}</b>"))
    return gabung(f"🟡 <b>PERLU DICEK: {kode}</b>", *bagian, catatan, tautan(*link))


def tidak_yakin(kode, r, mata, link):
    """r: (angka 1, keterangan 1, angka 2, keterangan 2)"""
    return gabung(f"🟡 <b>PERLU DICEK: {kode}</b>", kutip("🤔 Bot tidak yakin dengan angka labanya"),
                  f"{r[1]} {uang(r[0], mata)}, {r[3]} {uang(r[2], mata)}", tautan(link, "Cek sendiri di laporannya"))


def kondisi_jual(kode, kondisi, label, ringkas, asli, link=None):
    return gabung(f"🚪 <b>KONDISI JUAL TERJADI: {kode}</b>",
                  kutip(f'🎯 Kondisimu: "{aman(kecil_awal(kondisi))}"', f"📄 {label}: <b>{aman(ringkas)}</b>"),
                  f"Angka asli: {aman(asli)}" if asli else "",
                  tautan(link[0], link[1]) if link else "", "<i>Keputusan jual tetap di kamu</i>")


ARTI_BAHAYA = {
    "rights issue": "kalau tidak ikut beli, porsimu mengecil",
    "suspensi": "sahamnya tidak bisa dijual sampai suspensinya dibuka",
    "opini auditor": "auditor ragu dengan laporan keuangannya",
    "kepemilikan terpusat": "sahamnya dikuasai segelintir pihak, jadi harganya mudah digerakkan",
}


def tanda_bahaya(kode, jenis, rincian, link):
    """rincian: {'saham_baru': persen, 'batas': '14 Januari', 'keterangan': teks}"""
    batas = ""
    if jenis == "rights issue":
        batas = f"⏳ Batas ikut: <b>{aman(rincian['batas'])}</b>" if rincian.get("batas") else "⏳ Batas ikut: belum disebut di berita"
    return gabung(f"⚠️ <b>TANDA BAHAYA: {kode}</b>",
                  kutip(f"📄 Jenis: <b>{aman(jenis)}</b>",
                        f"➗ Saham baru {persen(rincian['saham_baru'])} dari yang beredar sekarang" if rincian.get("saham_baru") else "",
                        f"📌 {aman(rincian['keterangan'])}" if rincian.get("keterangan") else "", batas),
                  f"Artinya: {ARTI_BAHAYA[jenis]}", tautan(link, "Sumber berita"))


def bahaya_ragu(kode, jenis, judul, link):
    return gabung(f"🟡 <b>PERLU DICEK: {kode}</b>", kutip(f"🤔 Mungkin ada tanda bahaya: {aman(jenis)}", f"📰 {aman(judul)}"),
                  "Bot tidak yakin karena beritanya tidak rinci", tautan(link, "Sumber berita"))


def porsi(x):
    """'18% dari volume', dan mulai 25% ditandai kuat"""
    return f"{persen(x * 100)} dari volume" + (" (kuat)" if x >= P.WHALE_KUAT else "")


def zombie(kode, broker, diam, terakhir, sejak):
    return gabung(f"🧟 <b>BANDAR ZOMBIE BANGUN: {kode}</b>", f"Broker {broker} aktif lagi setelah {diam} bulan",
                  f"Terakhir aktif: {terakhir}" if terakhir else "", f"🗂️ Riwayat data sejak {sejak}", SARAN_ZOMBIE)


def berita(judul, link):
    return gabung(f"📰 <b>{aman(judul.upper())}</b>", tautan(link, "Sumber berita"))


def rekap(jumlah, agenda, dari_beli=None, basi=None):
    """jumlah: {'aman', 'cek', 'rusak'}"""
    return gabung("📋 <b>REKAP MINGGU INI</b>",
                  f"{sum(jumlah.values())} saham dipantau: {jumlah['aman']} aman, {jumlah['cek']} perlu dicek, {jumlah['rusak']} alasan rusak",
                  f"🗓️ Agenda minggu depan: {aman(agenda)}", f"💼 Dari harga belimu: {dari_beli}" if dari_beli else "",
                  f"⚠️ <i>{aman(basi)}</i>" if basi else "")


def rapor_bot(hasil):
    """hasil: {6: (tepat, dari), 12: (tepat, dari)}"""
    baris = [f"Setelah {b} bulan: <b>{hasil[b][0]} dari {hasil[b][1]}</b> alarm tepat" if hasil[b][1]
             else f"Setelah {b} bulan: belum ada alarm yang cukup umur" for b in P.RAPOR_BOT_BULAN]
    return gabung("📊 <b>RAPOR BOT</b>, sebulan sekali", kutip(*baris), "<i>Tepat = sahamnya tertinggal dari IHSG</i>")


def minta_angka(kode, laporan, contoh, januari=False, khusus=""):
    """januari=True: angkanya sejak Januari, seperti yang tertulis di laporan kuartal 2 dan 3
    khusus: angka bank yang memang tidak pernah ada di Yahoo, misalnya 'Kredit macet'"""
    return gabung(f"✍️ <b>ANGKA BELUM ADA: {kode}</b>",
                  kutip(f"{khusus} tidak disediakan Yahoo" if khusus else f"{laporan} belum terbaca di Yahoo", f"Lihat di {kecil_awal(laporan)}" if khusus else ""),
                  "Balas pesan ini dengan angka dari laporannya, contoh:", f"<code>{aman(contoh)}</code>",
                  "Pakai angka sejak Januari, seperti yang tertulis di laporannya" if januari else "",
                  tautan("https://www.idx.co.id/id/perusahaan-tercatat/laporan-keuangan-dan-tahunan", "Laporan di situs BEI"))


# ================================================================ PERINTAH
MENU = [("tambah", "Pantau saham baru, contoh: /tambah BBCA"), ("daftar", "Semua sahammu dan statusnya"),
        ("saham", "Ringkasan satu saham, contoh: /saham BBCA"), ("keluar", "Kalau dijual, harga tertekan berapa? /keluar BBCA 50jt"),
        ("broker", "Rapor akumulasi broker, contoh: /broker BK BBCA"), ("zombie", "Bandar Zombie yang sedang aktif"),
        ("hapus", "Berhenti memantau, contoh: /hapus BBCA")]

BANTUAN = """<b>Yang bisa kamu ketik</b>

/tambah BBCA: pantau saham baru
/daftar: semua sahammu dan statusnya
/saham BBCA: ringkasan satu saham
/keluar BBCA 50jt: harga tertekan berapa % kalau dijual
/broker BK BBCA: rapor akumulasi broker
/zombie: Bandar Zombie yang sedang aktif
/hapus BBCA: berhenti memantau"""


def tanya_alasan(kode, sudah=False):
    return gabung(f"🎯 Kenapa kamu beli <b>{kode}</b>?", f"Tulis maksimal {P.ALASAN_MAKS} alasan yang bisa diukur.",
                  kutip("Contoh: laba tumbuh di atas 10%"), "Jawaban barumu akan menggantikan yang lama." if sudah else "")


TANYA_JUAL = "🚪 Kondisi apa yang akan membuat kamu menjual? Tulis satu saja."
TANYA_LOT = gabung("💼 Punya berapa lot, dan beli di harga berapa?", "Dipakai untuk porsi sektor dan hasilmu di rekap.",
                   kutip("Tidak wajib. Ketik <b>lewati</b> kalau tidak mau isi."))


def belum_terukur(apa):
    """apa: daftar kalimat yang belum bisa diukur"""
    return gabung("🤔 Ini belum bisa diukur:", kutip(*[aman(x) for x in apa]), "Tulis ulang semuanya dengan angka, contoh:",
                  "<code>laba tumbuh di atas 10%\nROE di atas 15%\nutang di bawah 1x modal</code>")


def jual_belum_terukur(apa):
    return gabung("🤔 Ini belum bisa diukur:", kutip(aman(apa)), "Contoh yang bisa:",
                  "<code>rugi 2 tahun berturut-turut\nutang di atas 2x modal\nharga turun 30%</code>")


def dibaca_sebagai(baris):
    """baris: [(tulisanmu, cara bot membacanya)]. Hanya dikirim kalau kalimatnya dibantu baca oleh AI."""
    return gabung("📝 Saya baca sebagai:", kutip(*[f"{aman(a)} → <b>{aman(b)}</b>" for a, b in baris]))


def mulai_dipantau(kode, alasan, lot):
    return gabung(f"✅ <b>{kode} mulai dipantau</b>", kutip(f"{alasan} alasan beli tersimpan", "1 kondisi jual tersimpan"),
                  "" if lot else "Tidak ikut dihitung di porsi sektor dan hasil")


def tanpa_laporan(kode):
    return gabung(f"📭 <b>Laporan keuangan {kode} belum ada di Yahoo</b>", "Alasanmu tetap tersimpan, tapi belum bisa dicek.",
                  "Setelah laporan berikutnya terbit, bot akan meminta angkanya ke kamu.")


def dihapus(kode):
    return f"🗑️ <b>{kode}</b> berhenti dipantau."


def daftar(kelompok):
    """kelompok: {'rusak': [...], 'cek': [...], 'aman': [...]}"""
    n = sum(len(v) for v in kelompok.values())
    bagian = [f"<b>{n} SAHAM DIPANTAU</b>"]
    for k, tanda, nama in (("rusak", "🔴", "Alasan rusak"), ("cek", "🟡", "Perlu dicek"), ("aman", "🟢", "Aman")):
        if kelompok[k]:
            bagian.append(f"{tanda} <b>{nama} ({len(kelompok[k])})</b>\n{', '.join(kelompok[k])}")
    return "\n\n".join(bagian)


TANDA_ALASAN = {"aman": "✅", "meleset": "🟡", "ragu": "🟡", "rusak": "❌", "belum": "➖"}


def saham(alasan, jual, janji, bahaya, komoditas=False, petunjuk=""):
    """alasan: [(teks, status, tambahan)] atau None kalau tidak dipantau. jual: teks status kondisi jual."""
    if alasan is None:
        atas = ["🎯 <b>Alasan beli:</b> belum ada, saham ini tidak dipantau"]
    else:
        baik, belum = sum(a[1] not in ("rusak", "belum") for a in alasan), sum(a[1] == "belum" for a in alasan)
        atas = [f"🎯 <b>Alasan beli: {'belum bisa dicek' if belum == len(alasan) else f'{baik} dari {len(alasan)} masih aman'}</b>",
                kutip(*[f"{TANDA_ALASAN[st]} {aman(besar_awal(t))}{', ' + aman(x) if x else ', belum ada data' if st == 'belum' else ''}" for t, st, x in alasan])]
    return gabung(*atas, "⛏️ Saham komoditas: dinilai dari PBV, bukan PER" if komoditas else "", f"🚪 Kondisi jual: {aman(jual)}" if jual else "",
                  f"🤝 Janji manajemen: {aman(janji)}", f"🛡️ Tanda bahaya: {aman(bahaya)}", petunjuk)


def _kotak(isi, dari, warna):
    return warna * isi + "⬜" * (dari - isi)


def keluar(kode, nilai, d):
    """d: {'harian', 'porsi', 'tertekan'}"""
    lebih = d["porsi"] > 1
    return gabung(f"🚪 <b>JUAL {kode} {uang(nilai).replace('triliun', 'TRILIUN').replace('miliar', 'MILIAR').replace('juta', 'JUTA').replace('ribu', 'RIBU')}</b>",
                  kutip(f"Perkiraan harga tertekan: <b>{'lebih dari' if lebih else 'sekitar'} {persen(d['tertekan'])}</b>"),
                  f"Volume harian: {uang(d['harian'])}", f"Jualanmu: {persen(d['porsi'] * 100)} dari volume",
                  _kotak(min(8, max(1, round(d["porsi"] * 8))) if d["porsi"] > 0.01 else 0, 8, "🟧"),
                  "⚠️ <i>Lebih besar dari volume sehari, jadi butuh beberapa hari</i>" if lebih else "")


def rapor_broker(broker, kode, n, selesai, naik, rata, sejak, kurang):
    """n: berapa kali akumulasi, selesai: yang sudah lewat 3 bulan, naik: yang harganya naik"""
    isi = [f"🏦 <b>RAPOR BROKER {broker} DI {kode}</b>", f"Akumulasi {n} kali sejak {sejak}" if n else f"Belum pernah akumulasi besar sejak {sejak}"]
    if selesai:
        isi += [kutip(f"Setelah {P.RAPOR_BROKER_BULAN} bulan: <b>{naik} kali naik</b>, {selesai - naik} kali tidak", f"Rata-rata: <b>{rata}</b>"),
                _kotak(naik, selesai, "🟩")]
    elif n:
        isi.append(kutip(f"Belum ada yang lewat {P.RAPOR_BROKER_BULAN} bulan"))
    if kurang:
        isi.append(f"🗂️ {aman(kurang)}")
    if n and selesai < P.BROKER_SEDIKIT:
        isi.append("⚠️ <i>Data masih sedikit, jangan jadi patokan</i>")
    return gabung(*isi)


def daftar_zombie(aktif, kurang):
    """aktif: [(kode, broker, bulan diam, porsi)]"""
    if not aktif:
        return gabung("🧟 <b>BANDAR ZOMBIE</b>", "Belum ada yang bangun di sahammu", f"🗂️ {aman(kurang)}" if kurang else "")
    return gabung(f"🧟 <b>BANDAR ZOMBIE AKTIF ({len(aktif)})</b>",
                  *[kutip(f"<b>{k}</b>, broker {b}", f"Bangun setelah {n} bulan, {porsi(p)}") for k, b, n, p in aktif],
                  SARAN_ZOMBIE, f"🗂️ {aman(kurang)}" if kurang else "")


def angka_tersimpan(kode, baris):
    return gabung(f"✅ <b>Angka {kode} tersimpan</b>", kutip(*[aman(b) for b in baris]))


def tidak_dikenal(kode):
    return f"🤔 Kode <b>{aman(kode)}</b> tidak ditemukan di bursa. Kodenya 4 huruf, contoh: BBCA"


def cara(contoh):
    return f"Tulis seperti ini: <code>{aman(contoh)}</code>"


def sumber_macet(kode):
    return f"⏳ Data {aman(kode)} sedang tidak bisa dibaca dari Yahoo. Coba lagi sekitar 15 menit."

