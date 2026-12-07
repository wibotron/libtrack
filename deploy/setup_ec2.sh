set -euo pipefail
REPO_URL="https://github.com/rdzvoltgt3/tugas-11-komputasi-awan-libtrack.git"
APP_DIR=/opt/libtrack
SECRET_KEY="${SECRET_KEY:-7f7a187b1b6d6eee69fc572da2eedcde5c073bd4feeef1fc}"

apt-get update -y
apt-get install -y nginx python3-venv python3-pip git curl

rm -rf "$APP_DIR" && git clone "$REPO_URL" "$APP_DIR"
python3 -m venv "$APP_DIR/venv"
"$APP_DIR/venv/bin/pip" install -r "$APP_DIR/backend/requirements.txt"

echo 'window.API_BASE = "";' > "$APP_DIR/frontend/js/config.js"

cat > /etc/systemd/system/libtrack.service <<EOF
[Unit]
Description=LibTrack backend (Gunicorn)
After=network.target
[Service]
WorkingDirectory=$APP_DIR/backend
Environment=SECRET_KEY=$SECRET_KEY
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
