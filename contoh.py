"""Contoh pesan untuk telegram-test. Semua saham dan angkanya karangan."""
import gambar
import pesan as T

TGL = "31 Des 2026"
LINK = "https://www.idx.co.id/id/perusahaan-tercatat/laporan-keuangan-dan-tahunan"
LAPORAN = (LINK, "Laporan keuangan")
SAHAM_12 = [("ABCD", "rusak"), ("IJKL", "cek"), ("MNOP", "cek")] + [(k, "aman") for k in "EFGH QRST UVWX BCDE FGHI JKLM NOPQ RSTU VWXY".split()]


def semua():
    """[(jenis, teks, png)] dengan isi yang sama seperti contoh yang disetujui."""
    turun = [0, .12, .05, -.1, .08, -.15, -.35, -.28, -.55, -.7, -.6, -.95, -1.2, -1.1, -1.5, -1.75, -1.6, -2.0, -2.3, -2.2, -2.6, -3.0]
    return [
        ("rusak", T.alasan_rusak("ABCD", [{"alasan": "Laba tumbuh di atas 10%", "lalu": ("Kuartal 2", "tumbuh 4%"), "kini": ("Kuartal 3", "tumbuh 3%"),
                                           "sebab": "biaya bahan baku naik", "asli": "Rp412 miliar, tahun lalu Rp400 miliar"}], LAPORAN), None),
        ("bahaya", T.tanda_bahaya("MNOP", "rights issue", {"saham_baru": 25, "batas": "14 Januari"}, LINK), None),
        ("jual", T.kondisi_jual("NOPQ", "Utang di atas 2x modal", "Laporan tahunan", "2,3x modal", "utang Rp4,6 triliun, modal Rp2 triliun", LAPORAN), None),
        ("cek", T.perlu_dicek("ABCD", [{"alasan": "Laba tumbuh di atas 10%", "kini": ("Kuartal 2", "tumbuh 4%"), "asli": ""}], LAPORAN), None),
        ("zombie", T.zombie("EFGH", "XX", 8, "naik 22% dalam 2 bulan, lalu turun 30%", "Januari 2025"),
         gambar.zombie("EFGH", "XX", TGL, 8, [5.2, 7.5, 4.1, .12, .08, .1, .05, .14, .08, .1, .06, 6.0], "Rp6 miliar", "dalam 5 hari, 18% dari volume", "+4%",
                       ("Terakhir aktif, naik lalu turun", "+22%, lalu −30%"))),
        ("berita", T.berita("Rupiah melemah 3% bulan ini", LINK),
         gambar.berita("Rupiah melemah bulan ini", TGL, [("Farmasi", "kuat", False), ("Importir", "sedang", False), ("Batu bara", "kuat", True), ("Sawit", "sedang", True)],
                       [("IJKL", "turun 5%", "sedang")], {"nilai": turun, "teks": "−3%"})),
        ("rekap", T.rekap({"aman": 9, "cek": 2, "rusak": 1}, "laporan keuangan ABCD"),
         gambar.rekap("2 Jan 2027", SAHAM_12, [("Bank", 40), ("Konsumer", 25), ("Batu bara", 20), ("Lainnya", 15)],
                      [("Sahammu", 8, "+8%"), ("IHSG", 5, "+5%"), ("Deposito", 4, "+4%")])),
        ("rapor", T.rapor_bot({6: (5, 8), 12: (2, 3)}), None),
        ("saham", T.saham([("Laba tumbuh di atas 10%", "rusak", "meleset 2 kuartal"), ("ROE di atas 15%", "aman", ""), ("Dividen dibagi tiap tahun", "aman", "")],
                          "belum terjadi", "target laba tercapai 2 dari 5 tahun terakhir", "tidak ada"),
         gambar.saham("ABCD", "Konsumer", TGL, [(2021 + i, x) for i, x in enumerate((100, 111, 123, 136, 152))],
                      [("Laba", "+11% per tahun", True), ("ROE", "17%", True), ("Arus kas", "positif 5/5 tahun", True), ("Dividen", "dibagi 5/5 tahun", True),
                       ("Utang", "naik, 1,4x modal", False)], "BAIK, 4 dari 5", "BAIK",
                      {"label": "MAHAL", "ukuran": "PER", "kini": 22, "rata": 16, "teks_kini": "22x", "teks_rata": "5 tahun 16x", "catatan": "PBV 3,7x, rata-rata 5 tahun 2,7x"})),
    ]
