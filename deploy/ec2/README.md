# AWS EC2 deployment

One EC2 instance runs the three containers from GHCR. Only port 80 is open to the internet:

```
browser ─► :80 nginx (Angular) ──/api──► PHP gateway ──► Python model backend
```

## How it stays up to date (no SSH keys, no secrets)

`user-data.sh` runs once at first boot. It installs Docker, adds 2 GiB swap, generates a random `SECRET_KEY`, and installs a systemd timer. Every 5 minutes the timer downloads `deploy/ec2/compose.yaml` from `main` and runs `docker compose pull && up -d`. Each push to `main` publishes new images through CI, and the instance picks them up within about 5 minutes.

## Requirements

- The three GHCR packages (`projectdevops-backend`, `projectdevops-gateway`, `projectdevops-frontend`) must be **public**: GitHub → your profile → Packages → package → Package settings → Change visibility → Public.
- Security group: inbound TCP 80 from anywhere. SSH (22) is not needed; use EC2 Instance Connect or Session Manager if you want a shell.

## Launch

EC2 → Launch instance → Ubuntu 24.04, `t3.micro` (or `t2.micro`), 20 GiB gp3, the security group above, and paste `user-data.sh` under **Advanced details → User data**. After 3–5 minutes the app is at `http://<public-ip>/`.

## Operate

```bash
sudo systemctl start projectdevops-update     # update now
sudo systemctl list-timers projectdevops-update.timer
sudo docker compose -f /opt/projectdevops/compose.yaml ps
journalctl -u projectdevops-update -n 50
```

To pin a release, set `TAG=sha-xxxxxxx` in `/opt/projectdevops/.env`.

Costs: stop or terminate the instance when it is not needed; usage beyond the free tier is billed.
