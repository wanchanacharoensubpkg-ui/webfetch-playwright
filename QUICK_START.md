# ⚡ Quick Start Guide - Deploy ขึ้น Server ภายใน 10 นาที

## ขั้นตอนที่ 1: เตรียม Server

```bash
# 1. SSH เข้า server
ssh root@your-server-ip

# 2. อัพเดทระบบ
apt update && apt upgrade -y

# 3. ติดตั้ง Docker
curl -fsSL https://get.docker.com | sh

# 4. เพิ่ม user ให้อยู่ใน group docker
usermod -aG docker $USER

# 5. ติดตั้ง Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose
```

## ขั้นตอนที่ 2: Upload Code ขึ้น Server

```bash
# วิธีที่ 1: ใช้ Git (แนะนำ)
cd /opt
git clone https://github.com/your-username/your-repo.git web-content-fetcher
cd web-content-fetcher

# หรือวิธีที่ 2: ใช้ SCP
scp -r ./* root@your-server-ip:/opt/web-content-fetcher/
```

## ขั้นตอนที่ 3: ตั้งค่า Environment

```bash
cd /opt/web-content-fetcher
cp .env.example .env
nano .env
```

## ขั้นตอนที่ 4: Deploy

```bash
# สิทธิ์ execute script
chmod +x deploy.sh backup.sh

# รัน deployment script
./deploy.sh
```

## ขั้นตอนที่ 5: ตั้งค่าให้รันอัตโนมัติเมื่อ Server Restart

```bash
# Copy systemd service file
sudo cp web-fetcher.service /etc/systemd/system/
sudo chmod 644 /etc/systemd/system/web-fetcher.service

# Reload systemd
sudo systemctl daemon-reload

# เปิดใช้งาน service
sudo systemctl enable web-fetcher
sudo systemctl start web-fetcher

# ตรวจสอบสถานะ
sudo systemctl status web-fetcher
```

## ขั้นตอนที่ 6: ตั้งค่า Firewall (UFW)

```bash
# เปิด SSH และ Web port
ufw allow ssh
ufw allow 8000/tcp
ufw enable

# ตรวจสอบสถานะ
ufw status
```

## คำสั่งที่ใช้บ่อย

```bash
# ดู container status
docker compose ps

# ดู logs
docker logs -f web-fetcher

# Restart service
sudo systemctl restart web-fetcher

# Stop service
sudo systemctl stop web-fetcher

# ทดสอบ API
curl http://localhost:8000/health
```

## หลังจาก Deploy เสร็จ

1. ตั้งค่า Nginx reverse proxy (ดู DEPLOYMENT_GUIDE.md)
2. ขอ SSL certificate (Let's Encrypt)
3. ตั้งค่า backup automation
4. ตั้งค่า monitoring

## Troubleshooting

```bash
# Container ไม่ start
docker logs web-fetcher

# Port ถูกใช้แล้ว
sudo lsof -i :8000

# ดู Docker processes
docker ps -a

# ดู resource usage
docker stats
```
