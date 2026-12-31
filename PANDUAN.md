# Bot Saham: panduan pasang

Caranya sama seperti Whale Tracker. Bedanya: ada dua kunci gratis tambahan (Gemini dan Index Alpha), dan jadwalnya tiap **10 menit**.
Kerjakan berurutan. Setiap langkah ada tanda **Berhasil kalau** supaya kamu tahu boleh lanjut.

Semua kunci di panduan ini rahasia. Jangan dikirim ke chat mana pun, dan jangan sampai terlihat di screenshot.

---

# TAHAP 1. Siapkan kunci

### 1.1 Bot Telegram baru
1. Di Telegram, buka **@BotFather**, kirim `/newbot`.
2. Nama: `Bot Saham`. Username bebas asal berakhiran `bot`, misalnya `botsaham_richdav_bot`.
3. Salin tokennya (bentuknya `8123456789:AAH...`). Angka di depan titik dua harus ikut.
4. Buka bot barumu, lalu tekan **Start**. Jangan dilewati, karena bot tidak bisa mengirim pesan ke orang yang belum menekan Start.

**Chat ID** sama dengan bot kamu yang lain, jadi tidak perlu dicari lagi.

### 1.2 Kunci Gemini, untuk membaca berita
1. Buka **aistudio.google.com/apikey**, masuk dengan akun Google, lalu setujui syaratnya.
2. Biasanya satu kunci langsung dibuat. Kalau belum ada, klik **Create API key**.
3. Salin kuncinya.

Gratis dan tidak perlu kartu. Jangan mengaktifkan billing, supaya tetap gratis.

### 1.3 Kunci Index Alpha, untuk data broker
1. Buka **indexalpha.id/dashboard**, klik **Sign In with Google**.
2. Pakai paket **Free** (Rp0, 5 permintaan per hari), lalu salin API key-nya.

Kunci ini boleh menyusul. Tanpa kunci ini, bot tetap jalan, hanya Bandar Zombie dan `/broker` yang belum aktif.

---

# TAHAP 2. GitHub

### 2.1 Buat repository
Di github.com klik **+** di kanan atas → **New repository**. Nama: `bot-saham`, pilih **Public**, lalu **Create repository**.

Public dipilih karena bot jalan 144 kali sehari, dan itu hanya gratis di repository public. Yang bisa dilihat orang lain hanya kode bot-nya:
- semua kunci disimpan di Secrets,
- daftar saham, jumlah lot, dan harga belimu dikunci dengan token Telegram,
- kode sahammu disamarkan di log (`B***`).

### 2.2 Unggah file
1. Ekstrak `bot-saham.zip`, lalu buka foldernya sampai terlihat `bot.py`.
2. Di halaman repository, klik **uploading an existing file**.
3. Di folder tadi tekan **Ctrl+A**, lalu **seret** semuanya ke halaman GitHub.
4. Tunggu sampai semua selesai, lalu klik **Commit changes**.

**Berhasil kalau:** di halaman repository terlihat folder `font`, folder `aset`, dan `bot.py`.

### 2.3 Buat file jadwal
1. Klik **Add file** → **Create new file**.
2. Di kotak nama, ketik persis: `.github/workflows/bot-saham.yml`
3. Buka `ISI-FILE-GITHUB.txt` dengan Notepad, tekan **Ctrl+A** lalu **Ctrl+C**.
4. Tempel di kotak besar GitHub, lalu klik **Commit changes**.

### 2.4 Masukkan kunci
**Settings** (milik repository, bukan akun) → **Secrets and variables** → **Actions** → **New repository secret**. Buat empat:

| Name | Secret |
|---|---|
| `TELEGRAM_BOT_TOKEN` | token bot baru dari @BotFather |
| `TELEGRAM_CHAT_ID` | angka Chat ID kamu |
| `GEMINI_API_KEY` | kunci Gemini |
| `INDEXALPHA_API_KEY` | kunci Index Alpha |

### 2.5 Tes tiga kali
Buka tab **Actions** → **Bot Saham** → **Run workflow**. Jalankan satu per satu, tunggu selesai sebelum lanjut.

| Pilihan | Berhasil kalau |
|---|---|
| `cek` | Klik hasilnya. Di halaman **Summary** ada tabel, dan semua barisnya ✅. Baris ⚠️ boleh |
| `telegram-test` | 10 pesan contoh masuk ke Telegram, 3 di antaranya berbunyi |
| `sekali` | Bot membalas **Start** kamu tadi dengan daftar 7 perintah |

**`cek` adalah tes paling penting**, karena di situ sumber datanya dites sungguhan untuk pertama kali. Kalau ada baris ❌, kirim screenshot tabelnya.

---

# TAHAP 3. cron-job.org

### 3.1 Buat kunci GitHub
Kunci bot lain tidak berlaku untuk repository ini, jadi buat yang baru.
1. Klik foto profil → **Settings** → **Developer settings** (paling bawah) → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. **Token name:** `bot-saham`. **Expiration:** pilih yang paling lama, dan catat tanggalnya.
3. **Repository access:** **Only select repositories** → pilih `bot-saham`.
4. **Permissions** → **Add permissions** → centang **Actions** → ubah **Read-only** menjadi **Read and write**.
5. Klik **Generate token**, lalu salin kuncinya (`github_pat_...`). Kunci ini hanya muncul sekali.

### 3.2 Buat jadwal
Di cron-job.org klik **Create cronjob**.

**Tab Common**

| Kotak | Isi |
|---|---|
| Title | `Bot Saham` |
| URL | `https://api.github.com/repos/richdav768/bot-saham/actions/workflows/bot-saham.yml/dispatches` |
| Execution schedule | pilih **Custom**, lalu isi crontab `4,14,24,34,44,54 * * * *` |

**Tab Advanced**

| Kotak | Isi |
|---|---|
| Header 1 | Key `Authorization` · Value `Bearer github_pat_...` (ada satu spasi setelah Bearer) |
| Header 2 | Key `Accept` · Value `application/vnd.github+json` |
| Request method | `POST` |
| Request body | `{"ref":"main"}` |

### 3.3 Tes
Klik **Test run**.

| Hasil | Artinya |
|---|---|
| **204** atau **200** | Berhasil. Klik **Create** untuk menyimpan |
| 401 | Kuncinya salah salin, atau kata `Bearer ` belum ada |
| 403 | Izin Actions belum **Read and write** |
| 404 | URL salah, atau kuncinya belum diberi akses ke `bot-saham` |

**Berhasil kalau:** di tab **Actions** muncul putaran baru sendiri tiap 10 menit dan semuanya hijau.

---

# TAHAP 4. Masukkan sahammu

Ketik `/tambah BBCA` di bot. Bot akan menanyakan 3 hal: alasan beli, kondisi jual, lalu lot dan harga beli (boleh dijawab `lewati`).

**Balasan pertama bisa menunggu sampai 10 menit**, karena di GitHub bot hanya bangun tiap 10 menit. Setelah menjawab, bot menunggu balasanmu 3 menit, jadi langsung jawab saja supaya selesai dalam sekali jalan.

**Masukkan 5 saham terpentingmu paling dulu.** Paket gratis Index Alpha hanya cukup untuk 5 saham pertama di daftarmu.

Alasan dan kondisi jual harus bisa diukur. Contohnya:

| Tentang | Contoh kalimat |
|---|---|
| Laba dan pendapatan | laba tumbuh di atas 10%, pendapatan tumbuh di atas 8% |
| ROE dan margin | ROE di atas 15%, margin laba di atas 10% |
| Utang dan kas | utang di bawah 1x modal, arus kas positif |
| Dividen | dividen dibagi tiap tahun, dividen di atas 5% |
| Harga | PER di bawah 15, PBV di bawah 1,5 |
| Khusus bank | NPL di bawah 3%, CAR di atas 20% |
| Kondisi jual | rugi 2 tahun berturut-turut, harga turun 30%, kena suspensi |

---

# Setelah terpasang

| Waktu (WIB) | Yang dilakukan bot |
|---|---|
| 07.30, 11.30, 15.30, 19.00 | Membaca berita |
| 16.45, hari kerja | Mengecek harga dan laporan keuangan |
| 19.20 | Mengambil data broker |
| Sabtu 08.00 | Rekap mingguan. Rapor Bot ikut di Sabtu pertama tiap bulan |

**Telegram sepi itu normal.** Laporan keuangan hanya terbit 4 kali setahun. Kalau ragu bot masih hidup, buka tab **Actions**: putaran terakhir harus kurang dari 20 menit lalu dan hijau.

**Bandar Zombie siap setelah sekitar 24 hari** kalau kamu memantau 5 saham, karena riwayat brokernya dikumpulkan 5 permintaan per hari. Ketik `/zombie` untuk melihat kemajuannya.

**Yang perlu kamu isi sendiri**, dengan cara membalas (reply) pesan dari bot:

| Isi | Contoh balasan |
|---|---|
| Kredit macet dan CAR untuk bank | `npl 2,1%, car 24%` |
| Target dari manajemen | `target laba 2027 5 triliun` atau `target laba 2027 tumbuh 10%` |
| Laporan yang belum ada di Yahoo (bot yang akan meminta) | `laba 412 miliar, laba lalu 400 miliar` |

**Mematikan bot:** nonaktifkan cronjob `Bot Saham` di cron-job.org.

**Kalau tanggal kunci GitHub habis**, cronjob gagal dengan kode 401 dan bot berhenti. Buat kunci baru seperti langkah 3.1.

---

# Batas versi gratis

- **Tanda bahaya hanya dicari dari berita**, jadi bisa terlewat. Tetap cek pengumuman di Stockbit untuk saham yang penting.
- **Yahoo Finance bukan sumber resmi bursa.** Angkanya bisa telat atau salah. Kalau dua angka laba tidak cocok, bot mengirim 🟡, bukan 🔴. Pakai untuk diri sendiri saja, jangan dijual sebagai layanan.
- **Perkiraan dampak berita ke laba dibuat AI**, jadi itu perkiraan kasar.
- **Riwayat laba 4 tahun**, karena Yahoo hanya memberi itu. Bot menyimpan yang sudah terbaca, jadi tahun depan menjadi 5.
- **Google memakai data paket gratis Gemini** untuk memperbaiki produknya. Yang dikirim hanya judul berita, kode sahammu, dan alasan beli yang kalimatnya tidak dikenali bot. Lot dan harga beli tidak pernah dikirim.
- **Aturan GitHub** membatasi server gratisnya untuk urusan software di repository itu. Bot yang jalan terus tidak termasuk, jadi ada risiko akun dibekukan. Pilihan amannya server sendiri (lihat di bawah).

Bot ini membantu mengawasi. Keputusan beli dan jual tetap di kamu.

---

# Kalau ada masalah

| Yang terlihat | Yang dilakukan |
|---|---|
| `Token Telegram salah` | Salin ulang token dari @BotFather (`/mybots` → API Token), lalu timpa secret `TELEGRAM_BOT_TOKEN` |
| `Tokennya benar, tapi Chat ID-nya salah` | Periksa `TELEGRAM_CHAT_ID`, dan pastikan sudah menekan **Start** |
| Yahoo ❌ `sedang diblokir` | Jalankan `cek` lagi satu jam kemudian. Kalau tetap merah seharian, Yahoo memblokir GitHub, dan bot perlu pindah ke server |
| Gemini ❌ `verifikasi HP` | Buka aistudio.google.com/apikey, lalu ikuti permintaan verifikasinya |
| Index Alpha ❌ | Salin ulang kuncinya dari dashboard Index Alpha |
| Berita ✅ tapi ada yang gagal | Biarkan. Selama satu sumber masih terbaca, bot tetap jalan |
| `Catatan lama tidak bisa dibuka` | Token Telegram berubah. Pasang token yang lama, atau hapus branch `catatan` untuk mulai dari awal |
| Tab Actions tidak menampilkan **Bot Saham** | File jadwalnya belum ada. Ulangi langkah 2.3 |

---

# Pilihan: pasang di server

Di server, perintah langsung dijawab dan tidak ada risiko aturan GitHub. Bisa di Oracle Cloud Always Free (gratis, pendaftarannya butuh kartu) atau server sewaan sekitar $5 per bulan. Pilih **Ubuntu 24.04**.

1. Unggah `bot-saham.zip` ke server, lalu jalankan:
   ```
   sudo apt install -y unzip && unzip bot-saham.zip && cd bot-saham && sudo bash pasang-server.sh
   ```
2. Tempel keempat kunci saat diminta. Yang kamu tempel memang tidak terlihat di layar.
3. Kalau sebelumnya sudah jalan di GitHub, **matikan dulu cronjob-nya**, lalu tulis `richdav768/bot-saham` saat ditanya. Semua sahammu ikut pindah.

---

# Aturan kecil yang diisi supaya bot bisa jalan

Semua aturan yang sudah disepakati ada di bagian atas `pengaturan.py`. Yang di bawah ini belum pernah dibahas, jadi diisi seperti ini:

**Notif**
- **Berita paling banyak 2 per hari** dari jatah 3 notif tanpa suara, supaya Bandar Zombie dan 🟡 tetap kebagian.
- **Notif 🟡 yang kena batas harian** dikirim besok pukul 07.00.
- **Tanda bahaya yang sama** tidak diulang dalam 30 hari.
- **Kalau hanya kata-katanya yang mirip tanda bahaya** dan AI tidak setuju, yang dikirim 🟡, bukan ⚠️.

**Alasan beli**
- **Saat mulai dipantau**, yang dinilai hanya laporan kuartal terakhir. Laporan lama tidak membunyikan alarm.
- **Alasan soal dividen** dinilai setahun sekali, setelah tahunnya selesai.
- **Kalau laporan belum ada di Yahoo** 14 hari setelah batas waktu bursa, bot meminta angkanya ke kamu.

**Kesehatan perusahaan** (centang kalau memenuhi)
- Laba tumbuh rata-rata minimal 5% per tahun, ROE minimal 10%, utang maksimal 1x modal.
- Arus kas positif dan dividen dibagi, masing-masing di minimal 80% tahun.
- Bank: kredit macet maksimal 3%, CAR minimal 14%.
- Lulus minimal 80% = BAIK, 60% = CUKUP, di bawah itu BURUK.

**Murah atau mahal**
- Di bawah 87,5% dari rata-ratanya sendiri = MURAH, di atas 112,5% = MAHAL, di antaranya = WAJAR.

**Bandar Zombie**
- "Hampir tidak bertransaksi" berarti di bawah 0,5% dari nilai transaksi bulan itu.
- Beli bersih 25% volume atau lebih ditandai **(kuat)**.
- Broker dan saham yang sama paling cepat dikirim lagi setelah 90 hari.

**Rekap**
- **Deposito** memakai bunga penjaminan LPS 4,25% per tahun, yang berlaku sampai 31 Januari 2027. Kalau LPS mengubahnya, ganti `BUNGA_DEPOSITO` di `pengaturan.py`.
- **Kalau harga beli kamu isi**, ada satu baris tambahan: untung atau rugi dari harga belimu.
