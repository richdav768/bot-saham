#!/usr/bin/env bash
# Memasang Bot Saham di server Ubuntu, supaya jalan 24 jam dan langsung menjawab perintah.
# Jalankan di dalam folder bot-saham:  sudo bash pasang-server.sh
# Menjalankan ulang file ini aman: kode diperbarui, kunci dan catatannya tetap.
set -euo pipefail

SUMBER="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TUJUAN="${TUJUAN:-/opt/bot-saham}"
LAYANAN="${LAYANAN:-/etc/systemd/system/bot-saham.service}"

[ "$(id -u)" = 0 ] || { echo "Jalankan dengan sudo:  sudo bash pasang-server.sh"; exit 1; }
exec 3< "${INPUT:-/dev/tty}"

echo "1/5 Memasang program yang dibutuhkan"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3 python3-venv git > /dev/null
id botsaham > /dev/null 2>&1 || useradd --system --home-dir "$TUJUAN" --shell /usr/sbin/nologin botsaham

echo "2/5 Menyalin bot ke $TUJUAN"
mkdir -p "$TUJUAN/data"
if [ "$SUMBER" != "$TUJUAN" ]; then
  tar -C "$SUMBER" --exclude=./data --exclude=./.env --exclude=./venv --exclude=__pycache__ -cf - . | tar -C "$TUJUAN" -xf -
fi

echo "3/5 Memasang library Python, sekitar 1 menit"
[ -x "$TUJUAN/venv/bin/python" ] || python3 -m venv "$TUJUAN/venv"
"$TUJUAN/venv/bin/pip" install -q --disable-pip-version-check -r "$TUJUAN/requirements.txt"

echo "4/5 Kunci"
tanya() {   # yang kamu ketik atau tempel tidak akan terlihat di layar
  local isi=""
  read -rs -u 3 -p "  $2: " isi || true; echo
  printf '%s=%s\n' "$1" "$(printf '%s' "$isi" | tr -d '[:space:]')" >> "$TUJUAN/.env.baru"
}
if [ -f "$TUJUAN/.env" ]; then
  echo "  Memakai kunci yang sudah tersimpan. Untuk menggantinya, hapus $TUJUAN/.env lalu jalankan ulang."
else
  (umask 077; : > "$TUJUAN/.env.baru")
  tanya TELEGRAM_BOT_TOKEN "Token Telegram dari @BotFather"
  tanya TELEGRAM_CHAT_ID "Chat ID"
  tanya GEMINI_API_KEY "API key Gemini"
  tanya INDEXALPHA_API_KEY "API key Index Alpha"
  mv "$TUJUAN/.env.baru" "$TUJUAN/.env"
fi
if [ ! -f "$TUJUAN/data/catatan.json" ] && [ ! -f "$TUJUAN/data/catatan.bin" ]; then
  echo "  Pernah dipasang di GitHub? Tulis nama repository-nya, contoh: richdav768/bot-saham"
  read -r -u 3 -p "  Kosongkan lalu tekan Enter kalau belum pernah: " REPO || true
  if [ -n "${REPO:-}" ]; then
    SEMENTARA="$(mktemp -d)"
    if git clone -q --depth 1 --branch catatan "${ASAL:-https://github.com}/$REPO.git" "$SEMENTARA" && [ -s "$SEMENTARA/catatan.bin" ]; then
      cp "$SEMENTARA/catatan.bin" "$TUJUAN/data/"
      echo "  Catatan lama dibawa. Matikan cronjob Bot Saham di cron-job.org, supaya tidak ada dua bot yang jalan."
    else
      echo "  Catatan di $REPO tidak ketemu. Periksa namanya, lalu jalankan ulang."; rm -rf "$SEMENTARA"; exit 1
    fi
    rm -rf "$SEMENTARA"
  fi
fi
chown -R botsaham:botsaham "$TUJUAN/data"
chmod 700 "$TUJUAN/data"
chown botsaham:botsaham "$TUJUAN/.env"
chmod 600 "$TUJUAN/.env"

echo "5/5 Menyalakan bot"
cat > "$LAYANAN" <<UNIT
[Unit]
Description=Bot Saham
After=network-online.target
Wants=network-online.target

[Service]
User=botsaham
WorkingDirectory=$TUJUAN
ExecStart=$TUJUAN/venv/bin/python bot.py jalan
Environment=PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 XDG_CACHE_HOME=$TUJUAN/data/cache
Restart=always
RestartSec=20
MemoryMax=700M
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ReadWritePaths=$TUJUAN/data

[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable -q bot-saham
systemctl restart bot-saham

echo
echo "Selesai. Bot Saham jalan 24 jam dan menyala lagi sendiri kalau server-nya restart."
echo "Tes sumber data : sudo -u botsaham $TUJUAN/venv/bin/python $TUJUAN/bot.py cek"
echo "Lihat catatan   : journalctl -u bot-saham -n 50"
echo "Matikan         : sudo systemctl disable --now bot-saham"
