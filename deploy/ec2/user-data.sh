#!/bin/bash
# EC2 user data (Ubuntu 22.04/24.04 or Amazon Linux 2023).
# Installs Docker, starts the stack from GHCR images and keeps it updated:
# a systemd timer re-reads the compose file from GitHub and pulls new images every 5 minutes,
# so every image CI publishes from main reaches the instance without SSH keys or secrets.
set -euo pipefail
REPO_RAW="https://raw.githubusercontent.com/ahmadzeeshan90/PROJECTDEVOPS/main"
APP=projectdevops
APP_DIR=/opt/$APP

. /etc/os-release
if ! command -v docker >/dev/null; then
  if [ "$ID" = amzn ]; then
    dnf install -y docker
    mkdir -p /usr/local/lib/docker/cli-plugins
    curl -fsSL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" -o /usr/local/lib/docker/cli-plugins/docker-compose
    chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
  else
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -y && apt-get install -y ca-certificates curl
    install -m 0755 -d /etc/apt/keyrings
    curl -fsSL "https://download.docker.com/linux/$ID/gpg" -o /etc/apt/keyrings/docker.asc
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$ID $VERSION_CODENAME stable" > /etc/apt/sources.list.d/docker.list
    apt-get update -y && apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin
  fi
  systemctl enable --now docker
fi

# 2 GiB swap so PyTorch fits comfortably on a 1 GiB micro instance
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

install -d -m 0750 "$APP_DIR"
touch "$APP_DIR/.env"
for key in SECRET_KEY DB_PASSWORD DB_ROOT_PASSWORD; do
  grep -q "^$key=" "$APP_DIR/.env" || echo "$key=$(openssl rand -hex 24)" >> "$APP_DIR/.env"
done
grep -q '^TAG=' "$APP_DIR/.env" || echo "TAG=latest" >> "$APP_DIR/.env"
chmod 600 "$APP_DIR/.env"

cat > /usr/local/bin/$APP-update <<SH
#!/bin/bash
set -euo pipefail
cd $APP_DIR
curl -fsSL "$REPO_RAW/deploy/ec2/compose.yaml" -o compose.yaml.new && mv compose.yaml.new compose.yaml
docker compose pull -q
docker compose up -d --remove-orphans --wait --wait-timeout 300
docker image prune -f >/dev/null
SH
chmod 755 /usr/local/bin/$APP-update

cat > /etc/systemd/system/$APP-update.service <<UNIT
[Unit]
Description=Pull and start the $APP stack
After=docker.service network-online.target
Wants=network-online.target
[Service]
Type=oneshot
ExecStart=/usr/local/bin/$APP-update
UNIT
cat > /etc/systemd/system/$APP-update.timer <<UNIT
[Unit]
Description=Update the $APP stack every 5 minutes
[Timer]
OnBootSec=30s
OnUnitActiveSec=5min
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now $APP-update.timer
systemctl start $APP-update.service || true
