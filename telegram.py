"""Mengirim dan menerima pesan Telegram."""
import html
import re
import time

import requests

import pengaturan as P


class GagalKirim(Exception):
    pass


def aman(s):
    """Supaya tanda < > & dari berita atau tulisanmu tidak merusak format pesan."""
    return html.escape(str(s), quote=False)


def panjang(s):
    """Panjang teks menurut Telegram: tanpa format, dan emoji dihitung dua."""
    return len(polos(s).encode("utf-16-le")) // 2


def polos(s):
    """Teks tanpa format, untuk menghitung panjang dan untuk tes."""
    return html.unescape(re.sub(r"<[^>]+>", "", s))


class Telegram:
    def __init__(self, token, chat):
        self.token, self.chat = token.strip(), str(chat).strip()
        self.sesi = requests.Session()

    def panggil(self, metode, isi=None, berkas=None, tunggu=30):
        alamat = f"{P.TELEGRAM_ALAMAT}/bot{self.token}/{metode}"
        for i in range(4):
            try:
                if berkas:
                    r = self.sesi.post(alamat, data=isi, files=berkas, timeout=tunggu + 30)
                else:
                    r = self.sesi.post(alamat, json=isi or {}, timeout=tunggu + 15)
                j = r.json()
            except (requests.RequestException, ValueError) as e:
                # Pesan error dari requests memuat alamat lengkap beserta tokennya, jadi hanya jenisnya yang ditulis
                if i == 3:
                    raise GagalKirim(f"Telegram tidak bisa dihubungi ({type(e).__name__})") from None
                time.sleep(2 * (i + 1))
                continue
            if j.get("ok"):
                return j["result"]
            if r.status_code == 429:
                time.sleep(min(60, (j.get("parameters") or {}).get("retry_after", 3) + 1))
                continue
            if r.status_code >= 500 and i < 3:
                time.sleep(2 * (i + 1))
                continue
            raise GagalKirim(f"{r.status_code} {j.get('description', '')}".strip())
        raise GagalKirim("429 terlalu banyak pesan")

    def teks(self, isi, bunyi=False):
        d = {"chat_id": self.chat, "text": isi, "parse_mode": "HTML", "disable_notification": not bunyi,
             "link_preview_options": {"is_disabled": True}}
        try:
            return self.panggil("sendMessage", d)["message_id"]
        except GagalKirim as e:
            if not str(e).startswith("400") or "chat not found" in str(e):
                raise
        d["text"] = polos(isi)[:4000]                      # formatnya ditolak: isinya tetap harus sampai, jadi dikirim tanpa format
        del d["parse_mode"]
        return self.panggil("sendMessage", d)["message_id"]

    def foto(self, png, isi, bunyi=False):
        d = {"chat_id": self.chat, "disable_notification": "false" if bunyi else "true"}
        muat = panjang(isi) <= 1024                        # batas teks di bawah foto
        if muat:
            d.update(caption=isi, parse_mode="HTML")
        mid = self.panggil("sendPhoto", d, {"photo": ("saham.png", png, "image/png")})["message_id"]
        return mid if muat else self.teks(isi)

    def mengetik(self):
        try:
            self.panggil("sendChatAction", {"chat_id": self.chat, "action": "typing"}, tunggu=5)
        except GagalKirim:
            pass

    def pesan_baru(self, offset, tunggu=0):
        return self.panggil("getUpdates", {"offset": offset, "timeout": tunggu, "allowed_updates": ["message"]}, tunggu=tunggu)

    def pasang_menu(self, menu):
        self.panggil("setMyCommands", {"commands": [{"command": k, "description": t} for k, t in menu]})
