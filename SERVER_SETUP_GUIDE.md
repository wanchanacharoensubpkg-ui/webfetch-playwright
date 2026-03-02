# ☁️ การสร้าง Server บน Cloud - สำหรับ Deploy Python Application

## เปรียบเทียบ Cloud Providers

| Provider | ราคาเริ่มต้น | Free Tier | ข้อดี |
|----------|-------------|-----------|------|
| **DigitalOcean** | $4/เดือน | ✅ เครดิต $200 | ใช้ง่าย, documentation ดี |
| **AWS EC2** | ~$5/เดือน | ✅ 1 ปี ฟรี | มี services ครบ |
| **Google Cloud** | ~$6/เดือน | ✅ $300/90วัน | Performance ดี |
| **Linode** | $5/เดือน | ✅ $100 | ราคาถูก |
| **Hetzner** | €3/เดือน | ❌ | ราคาถูกมาก (EU) |

## แนะนำ: DigitalOcean (ง่าย + ราคาถูก)

### ขั้นตอนที่ 1: สร้าง Account

1. ไปที่ https://www.digitalocean.com
2. คลิก **Sign Up**
3. สร้าง account ด้วย email หรือ GitHub
4. ใส่ข้อมูลบัตรเครดิต (จ่ายเมื่อใช้งานจริง)

### ขั้นตอนที่ 2: สร้าง Droplet (Server)

1. คลิก **Create** → **Droplets**

2. เลือก Configuration:
   - **Region**: Singapore (ใกล้ไทย, latency ต่ำ)
   - **Image**: Ubuntu 22.04 LTS
   - **Size**: Basic - $4/mo (1 vCPU, 1GB RAM) - **พอสำหรับ test**
   - หรือ $6/mo (1 vCPU, 2GB RAM) - **แนะนำสำหรับ production**

3. **Authentication**:
   - เลือก **SSH keys** (ปลอดภัยกว่า password)
   - คลิก **New SSH Key**
   - เปิด terminal บนเครื่องคุณ แล้วรัน:
     ```bash
     cat ~/.ssh/id_rsa.pub
     ```
   - Copy เนื้อหาทั้งหมด แล้ว paste ลงใน DigitalOcean
   - ตั้งชื่อ key (เช่น "my-laptop")

4. คลิก **Create Droplet**

5. รอสักครู่ (ประมาณ 1 นาที) จนสถานะเป็น **Active**

### ขั้นตอนที่ 3: เชื่อมต่อ Server

```bash
# ดู IP address จาก DigitalOcean dashboard
# เชื่อมต่อด้วย SSH (ใช้ root user)
ssh root@YOUR_DROPLET_IP

# ตัวอย่าง
ssh root@143.244.156.89
```

### ขั้นตอนที่ 4: ตั้งค่า Server เบื้องต้น

```bash
# 1. อัพเดทระบบ
apt update && apt upgrade -y

# 2. สร้าง user ใหม่ (ไม่ใช้ root โดยตรง)
adduser deploy
usermod -aG sudo deploy

# 3. สร้าง SSH key สำหรับ user ใหม่
su - deploy
mkdir -p ~/.ssh
touch ~/.ssh/authorized_keys

# 4. หากต้องการใช้ SSH key จากเครื่องเดียวกัน
# บนเครื่องคุณ: cat ~/.ssh/id_rsa.pub
# แล้ว copy ไปใส่ใน ~/.ssh/authorized_keys บน server

# 5. ออกจาก root
exit

# 6. ทดสอบเชื่อมต่อด้วย user ใหม่
ssh deploy@YOUR_DROPLET_IP
```

### ขั้นตอนที่ 5: ติดตั้ง Docker

```bash
# SSH เข้า server ด้วย user deploy
ssh deploy@YOUR_DROPLET_IP

# ติดตั้ง Docker
curl -fsSL https://get.docker.com | sh

# เพิ่ม user ให้อยู่ใน group docker
sudo usermod -aG docker $USER

# ติดตั้ง Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# ออกจาก session แล้ว login ใหม่เพื่อใช้งาน group docker
exit

# SSH เข้ามาใหม่
ssh deploy@YOUR_DROPLET_IP

# ทดสอบ
docker --version
docker compose version
```

---

## ทางเลือก: AWS EC2 (Free Tier)

### ขั้นตอนที่ 1: สร้าง AWS Account

1. ไปที่ https://aws.amazon.com
2. คลิก **Create an AWS Account**
3. กรอกข้อมูลและใส่บัตรเครดิต
4. ยืนยันตัวตนด้วยโทรศัพท์

### ขั้นตอนที่ 2: สร้าง EC2 Instance

1. เข้า AWS Console → **EC2**
2. คลิก **Launch Instance**
3. **Name**: web-fetcher
4. **AMI**: Ubuntu Server 22.04 LTS (Free Tier eligible)
5. **Instance Type**: t2.micro (Free Tier) หรือ t3.small ($)
6. **Key Pair**: สร้างใหม่ หรือเลือก existing
7. **Security Group**: 
   - SSH (22) - My IP
   - HTTP (80) - Anywhere
   - HTTPS (443) - Anywhere
   - Custom TCP (8000) - Anywhere (สำหรับ app)
8. คลิก **Launch Instance**

### ขั้นตอนที่ 3: เชื่อมต่อ

```bash
# Download key file (ถ้าสร้างใหม่)
chmod 400 your-key.pem

# SSH เข้า
ssh -i your-key.pem ubuntu@YOUR_EC2_IP
```

---

## ทางเลือก: Hetzner (ราคาถูกมาก)

### ขั้นตอนที่ 1: สร้าง Account

1. ไปที่ https://www.hetzner.com
2. คลิก **Sign Up**
3. ยืนยัน email และ phone number

### ขั้นตอนที่ 2: สร้าง Server

1. เข้า Hetzner Console → **Servers**
2. คลิก **Add Server**
3. **Location**: Nuremberg หรือ Falkenstein (EU)
4. **Image**: Ubuntu 22.04
5. **Type**: CX11 (€3.49/mo) หรือ CPX11 (€4.49/mo)
6. **SSH Key**: เพิ่ม SSH key ของคุณ
7. คลิก **Create & Buy Now**

### ขั้นตอนที่ 3: เชื่อมต่อ

```bash
ssh root@YOUR_SERVER_IP
```

---

## 🔒 ความปลอดภัยหลังสร้าง Server

ทำทันทีหลังสร้าง server เสร็จ:

```bash
# 1. อัพเดทระบบ
sudo apt update && sudo apt upgrade -y

# 2. ติดตั้ง fail2ban (ป้องกัน brute force)
sudo apt install -y fail2ban

# 3. ตั้งค่า firewall
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw enable

# 4. เปลี่ยน SSH port (ถ้าต้องการ)
sudo nano /etc/ssh/sshd_config
# แก้ไข: Port 2222 (ไม่ใช่ 22)
sudo ufw allow 2222/tcp
sudo systemctl restart sshd
```

---

## 💰 ประมาณการค่าใช้จ่าย

### DigitalOcean Basic ($4-6/เดือน)
| รายการ | ราคา |
|-------|------|
| Droplet (1 vCPU, 1-2GB RAM) | $4-6 |
| Backup (20%) | $0.80-1.20 |
| **รวม/เดือน** | **$4.80-7.20** |

### Free Tier ที่ใช้ได้
- **AWS EC2**: t2.micro ฟรี 1 ปี
- **Google Cloud**: $300 เครดิต 90 วัน
- **Oracle Cloud**: Always Free (2 vCPU, 200GB)

---

## 📋 Checklist หลังสร้าง Server

- [ ] เชื่อมต่อ SSH ได้แล้ว
- [ ] ติดตั้ง Docker และ Docker Compose แล้ว
- [ ] ตั้งค่า firewall (UFW) แล้ว
- [ ] สร้าง user ใหม่ (ถ้าต้องการ)
- [ ] เปลี่ยน SSH port (ถ้าต้องการ)
- [ ] ติดตั้ง fail2ban แล้ว

พร้อมแล้ว → ไปที่ [`QUICK_START.md`](QUICK_START.md) เพื่อ deploy application
