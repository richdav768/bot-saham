"""Nama, sektor, dan jenis emiten.

jenis: "bank" (kesehatannya dinilai dari kredit macet dan CAR), "komoditas" (harganya dinilai dari PBV), atau "umum".
Kode yang tidak ada di tabel ini memakai sektor dari Yahoo.
"""

_TABEL = """
Bank|bank|BBCA Bank Central Asia;BBRI Bank Rakyat Indonesia;BMRI Bank Mandiri;BBNI Bank Negara Indonesia;BRIS Bank Syariah Indonesia;BBTN Bank Tabungan Negara;BDMN Bank Danamon;BNGA Bank CIMB Niaga;BNLI Bank Permata;NISP Bank OCBC NISP;PNBN Bank Panin;MEGA Bank Mega;BJBR Bank BJB;BJTM Bank Jatim;BTPN Bank SMBC Indonesia;BTPS Bank BTPN Syariah;ARTO Bank Jago;BBYB Bank Neo Commerce;AGRO Bank Raya;BBHI Allo Bank;BSIM Bank Sinarmas;MAYA Bank Mayapada;BINA Bank Ina Perdana;BACA Bank Capital
Konsumer|umum|ICBP Indofood CBP;INDF Indofood;UNVR Unilever Indonesia;MYOR Mayora Indah;ULTJ Ultrajaya;ROTI Nippon Indosari;CMRY Cimory;GOOD Garudafood;CLEO Sariguna Primatirta;ADES Akasha Wira;MLBI Multi Bintang;STTP Siantar Top
Rokok|umum|HMSP HM Sampoerna;GGRM Gudang Garam;WIIM Wismilak
Unggas|umum|CPIN Charoen Pokphand;JPFA Japfa Comfeed;MAIN Malindo Feedmill
Farmasi|umum|KLBF Kalbe Farma;SIDO Sido Muncul;KAEF Kimia Farma;TSPC Tempo Scan;INAF Indofarma;PEHA Phapros;DVLA Darya-Varia
Rumah sakit|umum|MIKA Mitra Keluarga;SILO Siloam;HEAL Medikaloka Hermina;SAME Sarana Meditama;PRDA Prodia
Ritel|umum|AMRT Alfamart;MIDI Alfamidi;ACES Aspirasi Hidup;MAPI Mitra Adiperkasa;MAPA MAP Aktif;ERAA Erajaya;LPPF Matahari;RALS Ramayana
Telekomunikasi|umum|TLKM Telkom Indonesia;ISAT Indosat;EXCL XLSmart
Menara|umum|TOWR Sarana Menara;TBIG Tower Bersama;MTEL Mitratel
Teknologi|umum|GOTO GoTo;BUKA Bukalapak;EMTK Emtek;DCII DCI Indonesia;MTDL Metrodata;MLPT Multipolar Technology;WIFI Solusi Sinergi Digital
Otomotif|umum|ASII Astra International;AUTO Astra Otoparts;SMSM Selamat Sempurna;DRMA Dharma Polimetal;GJTL Gajah Tunggal;IMAS Indomobil
Alat berat|umum|UNTR United Tractors;HEXA Hexindo
Batu bara|komoditas|ADRO Alamtri Resources;AADI Adaro Andalan;PTBA Bukit Asam;ITMG Indo Tambangraya;BYAN Bayan Resources;BUMI Bumi Resources;INDY Indika Energy;GEMS Golden Energy Mines;KKGI Resource Alam;MBAP Mitrabara;ADMR Alamtri Minerals;CUAN Petrindo Jaya Kreasi
Nikel|komoditas|INCO Vale Indonesia;HRUM Harum Energy;NCKL Trimegah Bangun Persada;MBMA Merdeka Battery
Emas|komoditas|ANTM Aneka Tambang;MDKA Merdeka Copper Gold;BRMS Bumi Resources Minerals;ARCI Archi Indonesia;PSAB J Resources
Tembaga|komoditas|AMMN Amman Mineral
Timah|komoditas|TINS Timah
Migas|komoditas|MEDC Medco Energi;ENRG Energi Mega Persada
Jasa tambang|umum|PTRO Petrosea;DEWA Darma Henwa;DOID BUMA Internasional
Jasa migas|umum|ELSA Elnusa
Gas|umum|PGAS Perusahaan Gas Negara
Energi|umum|AKRA AKR Corporindo;RAJA Rukun Raharja;PGEO Pertamina Geothermal;BREN Barito Renewables
Sawit|komoditas|AALI Astra Agro Lestari;LSIP London Sumatra;SIMP Salim Ivomas;SSMS Sawit Sumbermas;DSNG Dharma Satya Nusantara;TAPG Triputra Agro;SGRO Sampoerna Agro;TBLA Tunas Baru Lampung;SMAR Sinar Mas Agro
Semen|umum|SMGR Semen Indonesia;INTP Indocement;SMBR Semen Baturaja
Kimia|umum|TPIA Chandra Asri;BRPT Barito Pacific;ESSA Essa Industries;AVIA Avia Avian
Kertas|umum|INKP Indah Kiat;TKIM Tjiwi Kimia
Baja|umum|KRAS Krakatau Steel;ISSP Steel Pipe
Keramik|umum|ARNA Arwana Citramulia
Properti|umum|BSDE Bumi Serpong Damai;CTRA Ciputra Development;PWON Pakuwon Jati;SMRA Summarecon;ASRI Alam Sutera;PANI Pantai Indah Kapuk Dua;LPKR Lippo Karawaci;LPCK Lippo Cikarang;MKPI Metropolitan Kentjana;DILD Intiland
Kawasan industri|umum|DMAS Puradelta Lestari;KIJA Jababeka;SSIA Surya Semesta
Jalan tol|umum|JSMR Jasa Marga
Konstruksi|umum|WIKA Wijaya Karya;PTPP PP;ADHI Adhi Karya;WSKT Waskita Karya;TOTL Total Bangun Persada;NRCA Nusa Raya Cipta;WTON Wijaya Karya Beton
Transportasi|umum|BIRD Blue Bird;GIAA Garuda Indonesia;ASSA Adi Sarana;SMDR Samudera Indonesia;TMAS Temas
Media|umum|MNCN Media Nusantara Citra;SCMA Surya Citra Media;FILM MD Entertainment
Pembiayaan|umum|ADMF Adira Finance;BFIN BFI Finance
Investasi|umum|SRTG Saratoga
"""

TABEL = {}
for _b in _TABEL.strip().splitlines():
    _sektor, _jenis, _isi = _b.split("|")
    for _e in _isi.split(";"):
        TABEL[_e[:4]] = (_e[5:], _sektor, _jenis)

_INDUSTRI = {
    "thermal coal": ("Batu bara", "komoditas"), "coking coal": ("Batu bara", "komoditas"), "gold": ("Emas", "komoditas"),
    "copper": ("Tembaga", "komoditas"), "other industrial metals": ("Tambang", "komoditas"), "other precious metals": ("Tambang", "komoditas"),
    "aluminum": ("Aluminium", "komoditas"), "steel": ("Baja", "umum"), "oil & gas e&p": ("Migas", "komoditas"),
    "oil & gas integrated": ("Migas", "komoditas"), "oil & gas": ("Migas", "umum"), "drug manufacturers": ("Farmasi", "umum"),
    "insurance": ("Asuransi", "umum"), "credit services": ("Pembiayaan", "umum"), "telecom": ("Telekomunikasi", "umum"),
    "tobacco": ("Rokok", "umum"), "building materials": ("Semen", "umum"), "engineering & construction": ("Konstruksi", "umum"),
    "auto": ("Otomotif", "umum"), "farm products": ("Agribisnis", "umum"),
}
_SEKTOR = {
    "Financial Services": "Keuangan", "Consumer Defensive": "Konsumer", "Consumer Cyclical": "Konsumer lain", "Healthcare": "Kesehatan",
    "Basic Materials": "Bahan baku", "Energy": "Energi", "Industrials": "Industri", "Real Estate": "Properti", "Technology": "Teknologi",
    "Communication Services": "Telekomunikasi", "Utilities": "Utilitas",
}


def dikenal(kode):
    return kode in TABEL


def kenali(kode, info=None):
    """(nama, sektor, jenis)"""
    if kode in TABEL:
        return TABEL[kode]
    info = info or {}
    industri, nama = (info.get("industri") or "").lower(), info.get("nama") or kode
    if industri.startswith("banks"):
        return nama, "Bank", "bank"
    for kunci, (sektor, jenis) in _INDUSTRI.items():
        if industri.startswith(kunci):
            return nama, sektor, jenis
    return nama, _SEKTOR.get(info.get("sektor"), "Lainnya"), "umum"


# Sebagian emiten menulis laporan dalam dolar AS. Dipakai kalau Yahoo tidak menyebut mata uangnya.
DOLAR = set("ADRO AADI ADMR ITMG BYAN BUMI INDY HRUM GEMS MBAP INCO MDKA MBMA AMMN BRMS MEDC ENRG PGAS ESSA TPIA BRPT INKP TKIM PGEO BREN "
            "GIAA SMDR KRAS DOID ARCI PSAB CUAN KKGI PTRO RAJA".split())
