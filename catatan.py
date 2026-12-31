"""Catatan bot: saham yang dipantau, laporan yang pernah terbaca, alarm, dan data broker.

Di server, catatan disimpan apa adanya di data/catatan.json.
Di GitHub, catatan dikunci (dienkripsi) dengan token Telegram kamu, karena repository-nya bisa dilihat orang lain.
"""
import base64
import hashlib
import json
import os
import zlib

FOLDER = os.environ.get("FOLDER_CATATAN") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
KOSONG = {
    "versi": 1, "offset": 0, "obrolan": None, "balasan": {}, "saham": {}, "broker": {}, "zombie": {}, "alarm": [],
    "berita": {"dilihat": {}, "terkirim": []}, "kuota": {}, "antrean": [], "tertunda": [], "zombie_tunda": [], "tugas": {}, "gerak": {}, "menu": 0,
}


class TerkunciLain(Exception):
    """Catatan ada, tapi dikunci dengan token Telegram yang berbeda."""


def _kunci(rahasia):
    from cryptography.fernet import Fernet
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("bot-saham:" + rahasia).encode()).digest()))


class Catatan:
    def __init__(self, folder=None, rahasia="", kunci=False):
        self.folder, self.rahasia, self.kunci = folder or FOLDER, rahasia, kunci
        self.polos, self.terkunci = os.path.join(self.folder, "catatan.json"), os.path.join(self.folder, "catatan.bin")
        self.isi = self._baca()
        self.tersimpan = self._teks() if os.path.exists(self.terkunci if kunci else self.polos) else None

    def _baca(self):
        isi = None
        if os.path.exists(self.polos):
            with open(self.polos, encoding="utf-8") as f:
                isi = json.load(f)
        elif os.path.exists(self.terkunci):
            from cryptography.fernet import InvalidToken
            with open(self.terkunci, "rb") as f:
                try:
                    isi = json.loads(zlib.decompress(_kunci(self.rahasia).decrypt(f.read())))
                except InvalidToken:
                    raise TerkunciLain() from None
        hasil = json.loads(json.dumps(KOSONG))
        hasil.update(isi or {})
        return hasil

    def _teks(self):
        return json.dumps(self.isi, ensure_ascii=False, separators=(",", ":"))

    def simpan(self):
        teks = self._teks()
        if teks == self.tersimpan:                         # tidak ada yang berubah
            return
        os.makedirs(self.folder, exist_ok=True)
        jalur = self.terkunci if self.kunci else self.polos
        data = _kunci(self.rahasia).encrypt(zlib.compress(teks.encode(), 9)) if self.kunci else teks.encode()
        sementara = jalur + ".baru"
        with open(sementara, "wb") as f:                   # ditulis ke file lain dulu, supaya tidak rusak kalau mati di tengah jalan
            f.write(data)
        os.replace(sementara, jalur)
        self.tersimpan = teks
        lain = self.polos if self.kunci else self.terkunci
        if os.path.exists(lain):                           # pindah dari GitHub ke server, atau sebaliknya
            os.replace(lain, lain + ".lama")

    def __getitem__(self, k):
        return self.isi[k]

    def __setitem__(self, k, v):
        self.isi[k] = v
