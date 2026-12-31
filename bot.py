"""Bot Saham.

    python bot.py cek             tes semua sumber data, tidak mengirim apa pun ke Telegram
    python bot.py telegram-test   kirim contoh pesan ke Telegram
    python bot.py sekali          satu putaran: jawab pesan, jalankan tugas yang sudah waktunya (untuk GitHub)
    python bot.py jalan           jalan terus-menerus (untuk server)
"""
import os
import signal
import sys
import time

import pengaturan as P
import waktu
from catatan import Catatan, TerkunciLain
from telegram import GagalKirim, Telegram

SINI = os.path.dirname(os.path.abspath(__file__))


def baca_env():
    """Di server, kunci-kunci disimpan di file .env. Di GitHub, dari Secrets."""
    jalur = os.path.join(SINI, ".env")
    if os.path.exists(jalur):
        with open(jalur, encoding="utf-8") as f:
            for b in f:
                k, tanda, v = b.strip().partition("=")
                if tanda and k and not k.startswith("#"):
                    os.environ.setdefault(k.strip(), v.strip().strip("'\""))


def rahasia(nama):
    return (os.environ.get(nama) or "").strip()


def telegram():
    kurang = [n for n in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID") if not rahasia(n)]
    if kurang:
        sys.exit(f"{' dan '.join(kurang)} belum diisi. Di GitHub: Settings > Secrets and variables > Actions.")
    return Telegram(rahasia("TELEGRAM_BOT_TOKEN"), rahasia("TELEGRAM_CHAT_ID"))


def arti_gagal(e):
    s = str(e)
    if s.startswith(("401", "404")):
        return "Token Telegram salah. Salin ulang dari @BotFather, termasuk angka di depan titik dua."
    if s.startswith("409"):
        return "Token ini sedang dipakai bot lain. Satu token hanya untuk satu bot, jadi buat bot baru di @BotFather, atau matikan yang satunya."
    if "chat not found" in s:
        return "Tokennya benar, tapi Chat ID-nya salah, atau kamu belum menekan Start di bot-nya."
    if s.startswith("403"):
        return "Kamu memblokir bot ini, atau belum menekan Start di bot-nya."
    return s


def buka(tg):
    import pemantau
    import perintah
    try:
        c = Catatan(rahasia=tg.token, kunci=bool(rahasia("KUNCI_CATATAN")))
    except TerkunciLain:
        pesan = ("🔒 Catatan lama tidak bisa dibuka, karena token Telegram-nya berubah.\n\nPasang lagi token yang lama. Kalau mau mulai dari awal, "
                 "hapus branch <b>catatan</b> di GitHub (atau folder data di server).")
        try:
            tg.teks(pesan, bunyi=True)
        except GagalKirim as e:
            print(arti_gagal(e))
        sys.exit("Catatan lama dikunci dengan token Telegram yang berbeda.")
    b = pemantau.Bot(tg, c, rahasia("GEMINI_API_KEY"), rahasia("INDEXALPHA_API_KEY"))
    j = perintah.Penjawab(b)
    return b, j


def sekali():
    tg = telegram()
    b, j = buka(tg)
    mulai = time.time()
    import perintah
    try:
        perintah.pasang_menu(b)
        n = j.layani(0)
        b.jalankan_tugas()
        n += j.layani(0)
        # Kalau kamu sedang mengobrol dengan bot, tunggu balasanmu dulu supaya tidak perlu menunggu putaran berikutnya
        while (n or b.c["obrolan"]) and b.terakhir_pesan and time.time() - b.terakhir_pesan < P.TUNGGU_BALASAN and time.time() - mulai < P.MAKS_JALAN:
            j.layani(20)
    except GagalKirim as e:
        print("TELEGRAM GAGAL:", arti_gagal(e))
        return 0 if "tidak bisa dihubungi" in str(e) or str(e).startswith("5") else 1       # gangguan sesaat dicoba lagi di putaran berikutnya
    finally:
        b.c.simpan()
    print(f"Selesai. {len(b.c['saham'])} saham dipantau, {b.kuota()['senyap']} notif tanpa suara hari ini.")
    return 0


def jalan():
    tg = telegram()
    b, j = buka(tg)
    import perintah
    signal.signal(signal.SIGTERM, signal.default_int_handler)      # server dimatikan: simpan catatan dulu
    b.tulis("Bot Saham mulai jalan")
    jeda = 5
    while True:
        try:
            perintah.pasang_menu(b)
            b.jalankan_tugas()
            j.layani(45)
            jeda = 5
        except GagalKirim as e:
            b.tulis(f"Telegram: {arti_gagal(e)}")
            time.sleep(jeda)
            jeda = min(jeda * 2, 300)
        except KeyboardInterrupt:
            b.c.simpan()
            b.tulis("Bot Saham berhenti")
            return 0


def uji_telegram():
    import contoh
    tg = telegram()
    try:
        tg.teks("👋 <b>Bot Saham tersambung.</b>\n\nBerikut contoh pesannya. Semua saham dan angkanya karangan.")
        for jenis, teks, png in contoh.semua():
            bunyi = jenis in P.BERBUNYI
            tg.foto(png, teks, bunyi) if png else tg.teks(teks, bunyi)
            time.sleep(1.2)
    except GagalKirim as e:
        print("GAGAL:", arti_gagal(e))
        return 1
    print("Berhasil. Cek Telegram kamu, seharusnya ada 10 pesan.")
    return 0


# ================================================================ cek
def cek():
    """Mengecek semua sumber satu per satu dan menulis hasilnya dalam tabel."""
    import ai
    import berita
    import broker
    import yahoo
    from angka import bertanda
    baris, wajib = [], True

    def catat(nama, ok, ket, penting=True):
        nonlocal wajib
        baris.append(("✅" if ok else "❌" if penting else "⚠️", nama, ket))
        wajib = wajib and (ok or not penting)
        print(f"{baris[-1][0]} {nama}: {ket}", flush=True)

    tg = telegram()
    try:
        tg.panggil("getMe")
        tg.panggil("getChat", {"chat_id": tg.chat})
        catat("Telegram", True, "tersambung")
    except GagalKirim as e:
        catat("Telegram", False, arti_gagal(e))

    import data
    for kode, kenapa in (("BBCA", "bank"), ("ICBP", "konsumer"), ("PTBA", "batu bara"), ("ADRO", "laporan dolar")):
        try:
            d = data.muat(kode, {})
            if d is None:
                catat(f"Yahoo {kode} ({kenapa})", False, "tidak ada harganya")
                continue
            t, k = d.periode("tahun"), d.periode("kuartal")
            catat(f"Yahoo {kode} ({kenapa})", True, f"harga {waktu.tgl(d.h.tgl_akhir)}, laporan {len(t)} tahun dan {len(k)} kuartal, terakhir {k[-1] if k else '-'}"
                  f"{', dalam dolar' if d.dolar else ''}")
            if not t or not k:
                catat(f"Laporan {kode}", False, "kosong, nanti kamu perlu mengisi angkanya sendiri", False)
        except yahoo.GagalAmbil as e:
            catat(f"Yahoo {kode} ({kenapa})", False, f"sedang diblokir atau tidak bisa dibaca. {e}")
    for seri, (simbol, nama, *_) in [("ihsg", P.SERI["ihsg"])] + [x for x in P.SERI.items() if x[0] != "ihsg"]:
        try:
            g = berita.gerak_bulan_ini(seri, yahoo.harga(simbol, 1))
            catat(f"Grafik {nama}", g is not None, f"{bertanda(g['ubah'])} {g['kapan']}" if g else "tidak ada data, beritanya nanti memakai poin", seri == "ihsg")
        except yahoo.GagalAmbil as e:
            catat(f"Grafik {nama}", False, str(e), seri == "ihsg")

    semua, gagal = berita.ambil()
    catat("Berita RSS", bool(semua), f"{len(semua)} berita, {len(P.RSS) - len(gagal)} dari {len(P.RSS)} sumber terbaca" + (f". Gagal: {'; '.join(gagal)}" if gagal else ""))

    if rahasia("GEMINI_API_KEY"):
        try:
            j = ai.tanya(rahasia("GEMINI_API_KEY"), 'Jawab hanya dengan JSON: {"halo": "ya"}')
            catat("Gemini (pembaca berita)", j.get("halo") == "ya", "menjawab")
        except ai.GagalAi as e:
            catat("Gemini (pembaca berita)", False, str(e))
    else:
        catat("Gemini (pembaca berita)", False, "GEMINI_API_KEY belum diisi, jadi berita berdampak belum jalan", False)

    if rahasia("INDEXALPHA_API_KEY"):
        try:
            a = waktu.geser_bulan(waktu.hari_ini().replace(day=1), -1)
            x = broker.ambil(rahasia("INDEXALPHA_API_KEY"), "BBCA", a, waktu.akhir_bulan(a.year, a.month))
            catat("Index Alpha (data broker)", bool(x["b"]), f"{len(x['b'])} broker di BBCA bulan {waktu.bulan_tahun(a.year, a.month)}. Memakai 1 dari 5 jatah hari ini")
        except broker.JatahHabis:
            catat("Index Alpha (data broker)", True, "kuncinya benar, jatah hari ini sudah habis")
        except broker.GagalBroker as e:
            catat("Index Alpha (data broker)", False, str(e))
    else:
        catat("Index Alpha (data broker)", False, "INDEXALPHA_API_KEY belum diisi, jadi Bandar Zombie dan /broker belum jalan", False)

    print("\n" + ("Semua yang penting terbaca." if wajib else "Ada yang belum terbaca. Kirim screenshot hasil ini ke Claude, tokennya tidak ikut tampil."))
    jalur = os.environ.get("GITHUB_STEP_SUMMARY")
    if jalur:
        with open(jalur, "a", encoding="utf-8") as f:
            f.write("## Hasil cek Bot Saham\n\n| | Sumber | Keterangan |\n|---|---|---|\n")
            f.writelines(f"| {a} | {n} | {k.replace('|', '/')} |\n" for a, n, k in baris)
    return 0 if wajib else 1


PERINTAH = {"cek": cek, "telegram-test": uji_telegram, "sekali": sekali, "jalan": jalan}

if __name__ == "__main__":
    baca_env()
    pilih = sys.argv[1] if len(sys.argv) > 1 else ""
    if pilih not in PERINTAH:
        sys.exit(__doc__)
    sys.exit(PERINTAH[pilih]())
