#!/bin/bash
# setup_ec2.sh - menyiapkan LibTrack pada Ubuntu (satu codebase, banyak deploy).
# Nilai konfigurasi diberikan lewat environment variable, bukan ditulis di kode:
#   REPO_URL        (wajib)  alamat repositori Git
#   ADMIN_EMAIL     (wajib)  email akun Petugas awal
#   ADMIN_PASSWORD  (wajib)  kata sandi akun Petugas awal
#   SECRET_KEY      (opsional) bila kosong, dibangkitkan acak dan disimpan di /etc/libtrack.env
#   API_BASE        (opsional) alamat API untuk front-end, bawaan "" (same-origin)
#   CORS_ORIGINS    (opsional) bawaan kosong (same-origin sehingga CORS tidak diperlukan)
set -euo pipefail
: "${REPO_URL:?REPO_URL wajib diisi}"
: "${ADMIN_EMAIL:?ADMIN_EMAIL wajib diisi}"
: "${ADMIN_PASSWORD:?ADMIN_PASSWORD wajib diisi}"
APP_DIR=/opt/libtrack
ENV_FILE=/etc/libtrack.env
SECRET_KEY="${SECRET_KEY:-$(python3 -c 'import secrets; print(secrets.token_hex(32))')}"

apt-get update -y
apt-get install -y nginx python3-venv python3-pip git curl

rm -rf "$APP_DIR" && git clone "$REPO_URL" "$APP_DIR"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt"

# Konfigurasi front-end khusus deploy ini (berkas ini diabaikan Git)
echo "window.API_BASE = \"${API_BASE:-}\";" > "$APP_DIR/frontend/js/config.js"

# Konfigurasi back-end disimpan di luar kode, hanya dapat dibaca root
umask 077
cat > "$ENV_FILE" <<EOF
APP_ENV=production
PORT=5000
SECRET_KEY=$SECRET_KEY
ADMIN_EMAIL=$ADMIN_EMAIL
ADMIN_PASSWORD=$ADMIN_PASSWORD
CORS_ORIGINS=${CORS_ORIGINS:-}
EOF
umask 022

cat > /etc/systemd/system/libtrack.service <<EOF
[Unit]
Description=LibTrack backend (Gunicorn)
After=network.target
[Service]
WorkingDirectory=$APP_DIR/backend
EnvironmentFile=$ENV_FILE
ExecStart=$APP_DIR/venv/bin/gunicorn -w 2 -b 127.0.0.1:5000 app:app
Restart=always
[Install]
WantedBy=multi-user.target
EOF

cat > /etc/nginx/sites-available/libtrack <<EOF
server {
    listen 80 default_server;
    root $APP_DIR/frontend;
    index index.html;
    location / { try_files \$uri /index.html; }
    location /api/ { proxy_pass http://127.0.0.1:5000; proxy_set_header Host \$host; }
    location = /health { proxy_pass http://127.0.0.1:5000; }
}
EOF
ln -sf /etc/nginx/sites-available/libtrack /etc/nginx/sites-enabled/libtrack
rm -f /etc/nginx/sites-enabled/default

cp "$APP_DIR/deploy/libtrack-info.sh" /usr/local/bin/libtrack-info && chmod +x /usr/local/bin/libtrack-info
systemctl daemon-reload
systemctl enable --now libtrack
nginx -t && systemctl restart nginx
echo "Selesai. Buka http://<IP-publik-EC2>/ lalu jalankan: libtrack-info"
