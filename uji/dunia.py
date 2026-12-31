"""Bursa, Telegram, RSS, Gemini, dan Index Alpha tiruan, supaya bot bisa diuji utuh tanpa internet.

Yahoo ditiru di lapisan paling bawah pustaka yfinance, jadi cara yfinance membaca jawabannya ikut teruji.
"""
import datetime as dt
import html
import json
import math
import os
import random
import re
import sys
import threading
import urllib.parse
from email.utils import format_datetime
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pengaturan as P  # noqa: E402
import waktu  # noqa: E402
import yahoo  # noqa: E402

WIB = waktu.WIB
D = dt.date
LIBUR = {D(2027, 1, 1), D(2026, 12, 25)}


def hari_bursa(a, b):
    d, hasil = a, []
    while d <= b:
        if d.weekday() < 5 and d not in LIBUR:
            hasil.append(d)
        d += dt.timedelta(days=1)
    return hasil


BURSA = hari_bursa(D(2020, 6, 1), D(2028, 6, 30))


def jalur(awal, titik, gerak=0.012, benih=1):
    """Harga harian yang melewati titik-titik tertentu: {tanggal: harga}, dengan sedikit naik turun acak."""
    r = random.Random(benih)
    t = sorted({BURSA[0]: awal, **titik}.items())
    if t[-1][0] < BURSA[-1]:
        t.append((BURSA[-1], t[-1][1]))
    hasil = {}
    for (d0, p0), (d1, p1) in zip(t, t[1:]):
        hari = [d for d in BURSA if d0 <= d <= d1]
        x, jembatan = 0.0, []
        for _ in hari:
            jembatan.append(x)
            x += r.gauss(0, gerak)
        for i, d in enumerate(hari):
            f = i / max(1, len(hari) - 1)
            hasil[d] = max(1, p0 * (p1 / p0) ** f * math.exp(jembatan[i] - f * jembatan[-1]))
    return hasil


class Emiten:
    """harga: harga penutupan yang sudah disesuaikan semua stock split. saham: jumlah saham sebelum stock split."""

    def __init__(self, harga, volume=2e6, saham=1e9, sektor="Consumer Defensive", industri="Packaged Foods", mata="IDR", dividen=None, split=None, nama=None):
        self.harga, self.volume, self.saham, self.sektor, self.industri, self.mata = harga, volume, saham, sektor, industri, mata
        self.dividen, self.split, self.nama = dividen or {}, split or {}, nama
        self.tahun, self.kuartal = {}, {}      # {akhir periode: (tanggal terbit, {baris Yahoo: angka})}

    def lapor(self, jenis, akhir, terbit, laba, pendapatan=None, ekuitas=None, utang=None, kas=None, **lain):
        v = {"NetIncome": laba, "NetIncomeCommonStockholders": laba, "BasicAverageShares": self.saham, "BasicEPS": laba / self.saham}
        if pendapatan:
            v.update(TotalRevenue=pendapatan, CostOfRevenue=lain.pop("pokok", pendapatan * 0.6), OperatingExpense=pendapatan * 0.15, TaxProvision=max(0, laba) * 0.28)
        if ekuitas is not None:
            v.update(StockholdersEquity=ekuitas, TotalEquityGrossMinorityInterest=ekuitas, OrdinarySharesNumber=self.saham)
        if utang is not None:
            v["TotalLiabilitiesNetMinorityInterest"] = utang
        if kas is not None:
            v["OperatingCashFlow"] = kas
        v.update(lain)
        getattr(self, jenis)[akhir] = (terbit, v)


class Pemeriksa(HTMLParser):
    """Memeriksa format pesan seperti Telegram: hanya tag tertentu, dan harus ditutup dengan urutan yang benar."""
    BOLEH = {"b", "i", "u", "s", "a", "code", "pre", "blockquote"}

    def __init__(self, isi):
        super().__init__(convert_charrefs=True)
        self.tumpuk, self.polos = [], ""
        self.feed(isi)
        self.close()
        assert not self.tumpuk, f"tag tidak ditutup {self.tumpuk}: {isi[:200]}"

    def handle_starttag(self, tag, attrs):
        assert tag in self.BOLEH, f"tag <{tag}> ditolak Telegram"
        assert not (tag == "blockquote" and "blockquote" in self.tumpuk), "blockquote bertumpuk"
        self.tumpuk.append(tag)

    def handle_endtag(self, tag):
        assert self.tumpuk and self.tumpuk[-1] == tag, f"urutan tag salah: {tag} {self.tumpuk}"
        self.tumpuk.pop()

    def handle_data(self, data):
        self.polos += data


class Dunia:
    CHAT, TOKEN = "123456", "111:TOKEN-UJI"

    def __init__(self, mulai=dt.datetime(2026, 12, 31, 10, 0, tzinfo=WIB)):
        self.kini = mulai
        self.emiten, self.seri = {}, {}
        self.berita, self.jawaban_ai = [], {}
        self.broker = {}                       # kode -> fungsi(tanggal) -> {broker: (beli, jual)} dalam rupiah
        self.update, self.pesan, self.nomor, self.menu = [], [], 1000, None
        self.minta = {"yahoo": 0, "ai": 0, "broker": 0}
        self.broker_hari, self.matikan, self.perintah_ai = {}, set(), []
        self.kunci = threading.Lock()
        server = self

        class Tangan(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _jawab(self, kode, isi, jenis="application/json"):
                b = isi if isinstance(isi, bytes) else json.dumps(isi).encode()
                self.send_response(kode)
                self.send_header("Content-Type", jenis)
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def _isi(self):
                return self.rfile.read(int(self.headers.get("Content-Length") or 0))

            def do_GET(self):
                with server.kunci:
                    self._jawab(*server.ambil(self.path, self.headers))

            def do_POST(self):
                isi = self._isi()
                with server.kunci:
                    self._jawab(*server.kirim(self.path, self.headers, isi))
        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Tangan)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.alamat = f"http://127.0.0.1:{self.http.server_port}"
        self.pasang()

    # ------------------------------------------------------------ menyambungkan bot ke dunia tiruan
    def pasang(self):
        P.TELEGRAM_ALAMAT, P.AI_ALAMAT, P.BROKER_ALAMAT = self.alamat, self.alamat + "/ai/{model}", self.alamat + "/broker"
        P.RSS = [("CNBC Indonesia", self.alamat + "/rss1"), ("ANTARA", self.alamat + "/rss2")]
        waktu._jam_uji = lambda: self.kini
        yahoo.JEDA = ()
        import yfinance.data as yd
        dunia = self

        class Balasan:
            def __init__(self, isi, kode=200, url=""):
                self.isi, self.status_code, self.url = isi, kode, url
                self.text = json.dumps(isi)

            def json(self):
                return self.isi

            def raise_for_status(self):
                assert self.status_code < 400

        def ambil(obj, url, params=None, timeout=30):
            dunia.minta["yahoo"] += 1
            if "yahoo" in dunia.matikan:
                from yfinance.exceptions import YFRateLimitError
                raise YFRateLimitError()
            return Balasan(dunia.yahoo(url, params or {}), url=url)
        yd.YfData.get = ambil
        yd.YfData.cache_get = ambil

    # ------------------------------------------------------------ Yahoo
    def yahoo(self, url, params):
        jalur_, _, q = url.partition("?")
        params = {**{k: v[0] for k, v in urllib.parse.parse_qs(q).items()}, **params}
        simbol = urllib.parse.unquote(jalur_.rsplit("/", 1)[1])
        if "/v8/finance/chart/" in jalur_:
            return self.chart(simbol, params)
        if "fundamentals-timeseries" in jalur_:
            return self.laporan(simbol, params["type"].split(","))
        if "quoteSummary" in jalur_:
            return self.ringkasan(simbol)
        return {"quoteResponse": {"result": [], "error": None}}

    def chart(self, simbol, params):
        e = self.emiten.get(simbol[:-3]) if simbol.endswith(".JK") else None
        harga = e.harga if e else self.seri.get(simbol)
        if harga is None:
            return {"chart": {"result": None, "error": {"code": "Not Found", "description": "No data found, symbol may be delisted"}}}
        kini, awal = self.kini, D(1990, 1, 1)
        if params.get("period1"):
            awal = dt.datetime.fromtimestamp(int(params["period1"]), WIB).date()
        akhir = kini.date() if kini.time() >= dt.time(9, 0) else kini.date() - dt.timedelta(days=1)
        hari = [d for d in BURSA if d in harga and awal <= d <= akhir]
        pecah = {d: r for d, r in (e.split if e else {}).items() if d <= akhir}

        # Emiten.harga sudah disesuaikan semua stock split. Split yang belum terjadi membuat harga saat ini masih lebih tinggi.
        nanti = math.prod(r for d, r in (e.split if e else {}).items() if d > akhir)

        def ts(d):
            return int(dt.datetime.combine(d, dt.time(9, 0), WIB).timestamp())
        c = [round(harga[d] * nanti, 4) for d in hari]
        aksi = {}
        if e:
            dv = {str(ts(d)): {"amount": x * nanti, "date": ts(d)} for d, x in e.dividen.items() if d in hari}
            sp = {str(ts(d)): {"date": ts(d), "numerator": r, "denominator": 1, "splitRatio": f"{r}:1"} for d, r in pecah.items() if d in hari}
            aksi = {k: v for k, v in (("dividends", dv), ("splits", sp)) if v}
        sesi = {"timezone": "WIB", "start": ts(akhir), "end": ts(akhir) + 25200, "gmtoffset": 25200}
        meta = {"currency": "IDR", "symbol": simbol, "exchangeName": "JKT", "instrumentType": "EQUITY", "firstTradeDate": ts(BURSA[0]), "regularMarketTime": ts(akhir) + 25000,
                "gmtoffset": 25200, "timezone": "WIB", "exchangeTimezoneName": "Asia/Jakarta", "regularMarketPrice": c[-1] if c else 0, "chartPreviousClose": c[0] if c else 0,
                "priceHint": 2, "currentTradingPeriod": {"pre": sesi, "regular": sesi, "post": sesi}, "dataGranularity": "1d", "range": "", "validRanges": ["1d", "5d", "1mo", "max"]}
        v = [int((e.volume if e else 1e9) / nanti * (0.8 + 0.4 * ((i * 7919) % 100) / 100)) for i, d in enumerate(hari)]
        r = {"meta": meta, "timestamp": [ts(d) for d in hari], "indicators": {"quote": [{"open": c, "high": c, "low": c, "close": c, "volume": v}], "adjclose": [{"adjclose": c}]}}
        if aksi:
            r["events"] = aksi
        return {"chart": {"result": [r], "error": None}}

    def laporan(self, simbol, jenis):
        e, hasil = self.emiten.get(simbol[:-3]), []
        for t in jenis:
            for awalan, isi, maks, tipe in (("annual", "tahun", 4, "12M"), ("quarterly", "kuartal", 5, "3M")):
                if not t.startswith(awalan):
                    continue
                nama, baris = t[len(awalan):], []
                semua = getattr(e, isi) if e else {}
                for akhir in sorted(p for p, (terbit, _) in semua.items() if terbit <= self.kini.date())[-maks:]:
                    v = semua[akhir][1].get(nama)
                    pecah = math.prod(r for d, r in e.split.items() if d <= akhir)      # jumlah saham saat laporan itu ditulis
                    if v is not None and nama in ("OrdinarySharesNumber", "BasicAverageShares", "BasicEPS"):
                        v = v / pecah if nama == "BasicEPS" else v * pecah
                    if v is not None:
                        baris.append({"dataId": 1, "asOfDate": akhir.isoformat(), "periodType": tipe, "currencyCode": e.mata, "reportedValue": {"raw": v, "fmt": str(v)}})
                x = {"meta": {"symbol": [simbol], "type": [t]}}
                if baris:
                    x["timestamp"] = [int(dt.datetime.fromisoformat(b["asOfDate"]).replace(tzinfo=dt.timezone.utc).timestamp()) for b in baris]
                    x[t] = baris
                hasil.append(x)
        return {"timeseries": {"result": hasil, "error": None}}

    def ringkasan(self, simbol):
        e = self.emiten.get(simbol[:-3])
        return {"quoteSummary": {"result": [{
            "assetProfile": {"sector": e.sektor, "industry": e.industri}, "quoteType": {"symbol": simbol, "longName": e.nama or f"PT {simbol[:4]} Tbk", "quoteType": "EQUITY"},
            "financialData": {"financialCurrency": e.mata}, "defaultKeyStatistics": {"sharesOutstanding": e.saham * math.prod(r for d, r in e.split.items() if d <= self.kini.date())},
            "summaryDetail": {"currency": "IDR"}, "calendarEvents": {"earnings": {"earningsDate": []}}}], "error": None}}

    # ------------------------------------------------------------ RSS dan Index Alpha
    def ambil(self, path, kepala):
        u = urllib.parse.urlparse(path)
        q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path.startswith("/rss"):
            if "rss" in self.matikan:
                return 503, b"mati", "text/plain"
            n = 0 if u.path == "/rss1" else 1
            x = [b for i, b in enumerate(self.berita) if i % 2 == n and b["waktu"] <= self.kini][-40:]
            item = "".join(f"<item><guid>{html.escape(b['link'])}</guid><pubDate>{format_datetime(b['waktu'])}</pubDate><title><![CDATA[{b['judul']}]]></title>"
                           f"<description><![CDATA[<img src='a.jpg' /> {b['ringkas']}]]></description><link>{html.escape(b['link'])}</link></item>" for b in reversed(x))
            return 200, f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>x</title>{item}</channel></rss>'.encode(), "application/rss+xml"
        if u.path == "/broker":
            assert kepala.get("Authorization") == "Bearer KUNCI-BROKER"
            t = self.kini.date()
            self.broker_hari[t] = self.broker_hari.get(t, 0) + 1
            self.minta["broker"] += 1
            if self.broker_hari[t] > 5:
                return 403, {"detail": "Free plan daily quota exhausted"}
            a, b = D.fromisoformat(q["from"]), D.fromisoformat(q["to"])
            assert a >= D(2025, 1, 1) and a <= b and (b - a).days <= 366
            akhir = t if self.kini.time() >= dt.time(19, 0) else t - dt.timedelta(days=1)
            total = {}
            for d in BURSA:
                if a <= d <= min(b, akhir):
                    for k, (beli, jual) in self.broker[q["ticker"]](d).items():
                        x = total.setdefault(k, [0, 0])
                        x[0] += beli
                        x[1] += jual
            return 200, {"success": True, "error": None, "data": [
                {"code": k, "buy_freq": 1, "buy_volume": 1, "buy_value": v[0], "sell_freq": 1, "sell_volume": 1, "sell_value": v[1], "buy_avg": 1, "sell_avg": 1} for k, v in total.items()]}
        return 404, {}

    # ------------------------------------------------------------ Gemini dan Telegram
    def kirim(self, path, kepala, isi):
        if path.startswith("/ai/"):
            self.minta["ai"] += 1
            if "ai" in self.matikan:
                return 429, {"error": {"code": 429, "message": "Resource exhausted"}}
            assert kepala.get("x-goog-api-key") == "KUNCI-AI"
            perintah = json.loads(isi)["contents"][0]["parts"][0]["text"]
            self.perintah_ai.append(perintah)
            hasil = {"berita": [], "bahaya": []}
            if "KALIMAT:" in perintah:
                hasil = self.jawaban_ai.get(perintah.split("KALIMAT:")[1].strip(), {"u": None})
            elif '"halo"' in perintah:
                hasil = {"halo": "ya"}
            else:
                for i, judul in re.findall(r"^\[(\d+)\] \([^)]*\) (.*?) \| ", perintah, re.M):
                    for jenis, x in self.jawaban_ai.get(judul, {}).items():
                        hasil[jenis] += [{"id": int(i), **y} for y in x]
            return 200, {"candidates": [{"content": {"parts": [{"text": "```json\n" + json.dumps(hasil) + "\n```"}]}}]}
        m = re.match(r"/bot([^/]+)/(\w+)$", path)
        assert m, path
        if m.group(1) != self.TOKEN:
            return 401, {"ok": False, "error_code": 401, "description": "Unauthorized"}
        metode = m.group(2)
        d = json.loads(isi) if kepala.get("Content-Type", "").startswith("application/json") else self.multipart(kepala, isi)
        if metode == "getUpdates":
            u = [x for x in self.update if x["update_id"] >= d.get("offset", 0)]
            return 200, {"ok": True, "result": u}
        if "telegram" in self.matikan and metode.startswith("send"):
            return 502, {"ok": False, "error_code": 502, "description": "Bad Gateway"}
        if metode == "setMyCommands":
            self.menu = d["commands"]
        if metode == "getMe":
            return 200, {"ok": True, "result": {"username": "bot_uji"}}
        if metode in ("sendMessage", "sendPhoto"):
            if str(d["chat_id"]) != self.CHAT:
                return 400, {"ok": False, "error_code": 400, "description": "Bad Request: chat not found"}
            teks = d.get("text") or d.get("caption") or ""
            polos = Pemeriksa(teks).polos
            assert 0 < len(polos) <= (4096 if metode == "sendMessage" else 1024), len(polos)
            self.nomor += 1
            self.pesan.append({"id": self.nomor, "waktu": self.kini, "teks": teks, "polos": polos, "foto": d.get("photo"), "bunyi": str(d["disable_notification"]).lower() == "false"})
            return 200, {"ok": True, "result": {"message_id": self.nomor}}
        return 200, {"ok": True, "result": True}

    @staticmethod
    def multipart(kepala, isi):
        batas = kepala["Content-Type"].split("boundary=")[1].encode()
        hasil = {}
        for b in isi.split(b"--" + batas)[1:-1]:
            atas, _, badan = b.strip(b"\r\n").partition(b"\r\n\r\n")
            nama = re.search(rb'name="([^"]+)"', atas).group(1).decode()
            hasil[nama] = badan if b"filename=" in atas else badan.decode()
        return hasil

    # ------------------------------------------------------------ dipakai tes
    def ketik(self, teks, balas=None, chat=None):
        m = {"message_id": 1, "chat": {"id": int(chat or self.CHAT)}, "text": teks}
        if balas:
            m["reply_to_message"] = {"message_id": balas}
        self.update.append({"update_id": len(self.update) + 1, "message": m})

    def kabar(self, waktu_, judul, ringkas="", ai=None):
        self.berita.append({"waktu": waktu_, "judul": judul, "ringkas": ringkas or judul + ".", "link": f"https://contoh.id/{len(self.berita)}?a=1&b=2"})
        self.berita.sort(key=lambda x: x["waktu"])
        if ai:
            self.jawaban_ai[judul] = ai
