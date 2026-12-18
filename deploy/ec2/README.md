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

## Database (MySQL + phpMyAdmin)

Every prediction is saved in MySQL by the PHP gateway. The passwords are random and generated at first boot in `/opt/projectdevops/.env`. phpMyAdmin listens only on the instance's `127.0.0.1:8082`, so it is never public. Open it through a tunnel from your computer:

```bash
# with an SSH key pair (port 22 open to your IP only)
ssh -i key.pem -L 8082:127.0.0.1:8082 ubuntu@<public-ip>
# or without SSH, using AWS Session Manager
aws ssm start-session --target <instance-id> --document-name AWS-StartPortForwardingSession --parameters portNumber=8082,localPortNumber=8082
```

Then browse to http://localhost:8082 and log in as `gateway` with `DB_PASSWORD` from `sudo cat /opt/projectdevops/.env`. Without a tunnel, the same rows are available read-only at `http://<public-ip>/api/predictions/history` and `/api/predictions/stats`.

## Operate

```bash
sudo systemctl start projectdevops-update     # update now
sudo systemctl list-timers projectdevops-update.timer
sudo docker compose -f /opt/projectdevops/compose.yaml ps
journalctl -u projectdevops-update -n 50
```

To pin a release, set `TAG=sha-xxxxxxx` in `/opt/projectdevops/.env`.

Costs: stop or terminate the instance when it is not needed; usage beyond the free tier is billed.
