# Docker Installation Guide - Ubuntu/Debian

## 📋 คู่มือติดตั้ง Docker และ Docker Compose แบบละเอียด

---

## ขั้นตอนที่ 1: อัพเดทระบบ

```bash
# อัพเดท package list
sudo apt-get update

# อัพเดท packages ที่มีอยู่
sudo apt-get upgrade -y
```

---

## ขั้นตอนที่ 2: ติดตั้ง Prerequisites

```bash
# ติดตั้ง packages ที่จำเป็น
sudo apt-get install -y \
    ca-certificates \
    curl \
    gnupg \
    lsb-release
```

---

## ขั้นตอนที่ 3: เพิ่ม Docker GPG Key

```bash
# สร้างโฟลเดอร์สำหรับ keyrings
sudo mkdir -p /etc/apt/keyrings

# ดาวน์โหลดและเพิ่ม GPG key
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# ตั้งสิทธิ์ให้อ่านได้
sudo chmod a+r /etc/apt/keyrings/docker.gpg
```

---

## ขั้นตอนที่ 4: เพิ่ม Docker Repository

```bash
# เพิ่ม Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

### สำหรับ Debian:

ถ้าใช้ Debian ให้ใช้คำสั่งนี้แทน:

```bash
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

---

## ขั้นตอนที่ 5: ติดตั้ง Docker Engine

```bash
# อัพเดท package list อีกครั้ง
sudo apt-get update

# ติดตั้ง Docker
sudo apt-get install -y \
    docker-ce \
    docker-ce-cli \
    containerd.io \
    docker-buildx-plugin \
    docker-compose-plugin
```

---

## ขั้นตอนที่ 6: ตรวจสอบการติดตั้ง

```bash
# ตรวจสอบ version
docker --version
# ผลลัพธ์: Docker version 24.x.x, build xxxxx

docker compose version
# ผลลัพธ์: Docker Compose version v2.x.x
```

---

## ขั้นตอนที่ 7: เริ่ม Docker Service

```bash
# เริ่ม Docker service
sudo systemctl start docker

# ตั้งให้รันอัตโนมัติตอน boot
sudo systemctl enable docker

# ตรวจสอบสถานะ
sudo systemctl status docker
```

ผลที่ควรเห็น:
```
● docker.service - Docker Application Container Engine
     Loaded: loaded (/lib/systemd/system/docker.service; enabled)
     Active: active (running) since ...
```

---

## ขั้นตอนที่ 8: ตั้งค่าให้รัน Docker โดยไม่ต้อง sudo

```bash
# สร้าง docker group (ถ้ายังไม่มี)
sudo groupadd docker

# เพิ่ม user ปัจจุบันเข้า docker group
sudo usermod -aG docker $USER

# Apply group changes
newgrp docker
```

### ⚠️ สำคัญ:

หลังจากเพิ่ม user เข้า group แล้ว **ต้อง logout แล้ว login ใหม่** หรือรีสตาร์ทเครื่อง เพื่อให้การเปลี่ยนแปลงมีผล

### วิธี Logout และ Login ใหม่:

```bash
# วิธีที่ 1: Logout
exit

# วิธีที่ 2: Restart shell session
exec su -l $USER
```

---

## ขั้นตอนที่ 9: ทดสอบการทำงาน

### ทดสอบโดยไม่ต้องใช้ sudo:

```bash
# ทดสอบรัน container
docker run hello-world
```

ผลที่ควรเห็น:
```
Hello from Docker!
This message shows that your installation appears to be working correctly.
```

### ทดสอบคำสั่งพื้นฐาน:

```bash
# ดู Docker info
docker info

# ดู images ที่มี
docker images

# ดู containers ที่รันอยู่
docker ps

# ดู containers ทั้งหมด
docker ps -a
```

---

## ขั้นตอนที่ 10: รัน FlareSolverr

### รันทันที:

```bash
# รัน FlareSolverr
docker run -d \
  --name=flaresolverr \
  -p 8191:8191 \
  -e LOG_LEVEL=info \
  --restart unless-stopped \
  ghcr.io/flaresolverr/flaresolverr:latest
```

### ตรวจสอบ:

```bash
# ดู logs
docker logs flaresolverr

# ตรวจสอบว่ารันอยู่
docker ps | grep flaresolverr

# ทดสอบ API
curl http://localhost:8191/
```

ผลที่ควรเห็น:
```json
{"msg":"FlareSolverr is ready!","version":"3.x.x","userAgent":"..."}
```

---

## ตัวอย่างคำสั่งที่ใช้บ่อย

### จัดการ Containers:

```bash
# ดู containers ที่รันอยู่
docker ps

# ดู logs
docker logs <container_name>
docker logs -f <container_name>  # ติดตาม logs แบบ real-time

# Stop container
docker stop <container_name>

# Start container
docker start <container_name>

# Restart container
docker restart <container_name>

# ลบ container
docker rm <container_name>
docker rm -f <container_name>  # force ลบแม้จะรันอยู่
```

### จัดการ Images:

```bash
# ดู images
docker images

# Pull image ใหม่
docker pull <image_name>

# ลบ image
docker rmi <image_name>

# ลบ images ที่ไม่ใช้งาน
docker image prune
```

### ทำความสะอาด:

```bash
# ลบ containers ที่หยุดแล้ว
docker container prune

# ลบ volumes ที่ไม่ใช้
docker volume prune

# ลบทุกอย่างที่ไม่ใช้
docker system prune -a
```

---

## การใช้ Docker Compose

### ตัวอย่าง docker-compose.yml:

```yaml
version: '3.8'

services:
  flaresolverr:
    image: ghcr.io/flaresolverr/flaresolverr:latest
    container_name: flaresolverr
    environment:
      - LOG_LEVEL=info
      - TZ=Asia/Bangkok
    ports:
      - "8191:8191"
    restart: unless-stopped
```

### คำสั่ง Docker Compose:

```bash
# เริ่มรัน services
docker compose up -d

# ดู logs
docker compose logs -f

# หยุด services
docker compose down

# หยุดและลบ volumes
docker compose down -v

# รี build และรันใหม่
docker compose up -d --build
```

---

## Troubleshooting

### 1. Cannot connect to Docker daemon

**ปัญหา:**
```
Cannot connect to the Docker daemon at unix:///var/run/docker.sock
```

**แก้ไข:**
```bash
# ตรวจสอบว่า Docker รันอยู่
sudo systemctl status docker

# ถ้าไม่รัน ให้เริ่ม
sudo systemctl start docker

# ตรวจสอบ permissions
ls -l /var/run/docker.sock
sudo chmod 666 /var/run/docker.sock
```

### 2. Permission Denied

**ปัญหา:**
```
Got permission denied while trying to connect to the Docker daemon socket
```

**แก้ไข:**
```bash
# เพิ่ม user เข้า docker group
sudo usermod -aG docker $USER

# Logout และ login ใหม่
exit
```

### 3. Port Already in Use

**ปัญหา:**
```
Error starting userland proxy: listen tcp 0.0.0.0:8191: bind: address already in use
```

**แก้ไข:**
```bash
# หา process ที่ใช้ port
sudo lsof -i :8191
sudo netstat -tlnp | grep 8191

# Kill process
sudo kill -9 <PID>

# หรือเปลี่ยน port
docker run -d -p 8192:8191 ...
```

### 4. Docker Daemon ไม่รัน

**แก้ไข:**
```bash
# Restart Docker daemon
sudo systemctl restart docker

# ดู logs
sudo journalctl -u docker.service -n 50 --no-pager

# ตั้งให้รันอัตโนมัติ
sudo systemctl enable docker
```

---

## การถอนการติดตั้ง Docker

### ถ้าต้องการถอนการติดตั้ง:

```bash
# หยุด Docker
sudo systemctl stop docker

# ถอนการติดตั้ง packages
sudo apt-get purge -y \
    docker-ce \
    docker-ce-cli \
    containerd.io \
    docker-buildx-plugin \
    docker-compose-plugin

# ลบ files ที่เหลือ
sudo rm -rf /var/lib/docker
sudo rm -rf /var/lib/containerd
sudo rm -rf /etc/docker
sudo rm /etc/apt/sources.list.d/docker.list
sudo rm /etc/apt/keyrings/docker.gpg

# ลบ group
sudo groupdel docker
```

---

## คำสั่งสำหรับ Project นี้

### รัน FlareSolverr + API:

```bash
cd /home/ags-sds/api-web-content

# วิธีที่ 1: รันแยกกัน
docker run -d -p 8191:8191 --name=flaresolverr \
  --restart unless-stopped \
  ghcr.io/flaresolverr/flaresolverr:latest

./venv/bin/python3 main_flaresolverr.py

# วิธีที่ 2: ใช้ Docker Compose
docker compose -f docker-compose.flaresolverr.yml up -d
```

---

## Resources

- **Docker Official Docs**: https://docs.docker.com/
- **Docker Hub**: https://hub.docker.com/
- **FlareSolverr**: https://github.com/FlareSolverr/FlareSolverr
- **Docker Compose**: https://docs.docker.com/compose/

---

## Quick Reference Card

```bash
# ติดตั้ง Docker (Ubuntu/Debian)
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# ตั้งค่าให้รันโดยไม่ต้อง sudo
sudo usermod -aG docker $USER
newgrp docker

# ทดสอบ
docker run hello-world

# รัน FlareSolverr
docker run -d -p 8191:8191 --name=flaresolverr \
  --restart unless-stopped \
  ghcr.io/flaresolverr/flaresolverr:latest

# ตรวจสอบ
curl http://localhost:8191/
docker logs flaresolverr
```

---

✅ เสร็จสิ้นการติดตั้ง! ตอนนี้คุณสามารถรัน FlareSolverr และใช้งาน API ได้แล้ว
