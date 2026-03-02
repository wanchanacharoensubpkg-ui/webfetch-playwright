# 🚀 คู่มือการ Deploy Python Application ไปยัง Production Server

เอกสารนี้ครอบคลุมขั้นตอนการ deploy Python web application (FastAPI + Selenium) ไปยัง production server อย่างละเอียด

---

## 📋 สารบัญ

1. [ข้อกำหนดเบื้องต้น](#1-ข้อกำหนดเบื้องต้น)
2. [การเตรียมความพร้อมของเซิร์ฟเวอร์](#2-การเตรียมความพร้อมของเซิร์ฟเวอร์)
3. [การ Upload ไฟล์ไปยัง Server](#3-การ-upload-ไฟล์ไปยัง-server)
4. [การติดตั้ง Dependencies และ Packages](#4-การติดตั้ง-dependencies-และ-packages)
5. [การใช้ Process Manager](#5-การใช้-process-manager)
6. [การตั้งค่า Firewall และ Security](#6-การตั้งค่า-firewall-และ-security)
7. [การตรวจสอบสถานะและ Log](#7-การตรวจสอบสถานะและ-log)
8. [CI/CD Pipeline](#8-cicd-pipeline)
9. [ข้อควรระวังสำคัญ](#9-ข้อควรระวังสำคัญ)

---

## 1. ข้อกำหนดเบื้องต้น

### 🔧 ขั้นต่ำสำหรับ Server

| คอมโพเนนต์ | ขั้นต่ำ | แนะนำ |
|-----------|--------|-------|
| CPU | 1 vCPU | 2+ vCPU |
| RAM | 2 GB | 4+ GB |
| Disk | 10 GB | 20+ GB SSD |
| OS | Ubuntu 20.04 LTS | Ubuntu 22.04 LTS |

### 📦 สิ่งที่ต้องเตรียม

1. **Server** - เช่น DigitalOcean, AWS EC2, Linode, VPS ที่ถูกสร้างขึ้นมาแล้ว
2. **SSH Access** - สิทธิ์เข้าถึง server ด้วย SSH
3. **Domain Name** (ถ้ามี) - สำหรับตั้งค่า DNS
4. **GitHub/GitLab Account** - สำหรับ version control

---

## 2. การเตรียมความพร้อมของเซิร์ฟเวอร์

### 2.1 เชื่อมต่อ Server ด้วย SSH

```bash
# เชื่อมต่อไปยัง server
ssh username@your-server-ip

# ตัวอย่าง
ssh root@192.168.1.100

# หรือใช้ SSH key
ssh -i /path/to/your/key.pem username@your-server-ip
```

### 2.2 อัพเดทระบบและติดตั้ง Package พื้นฐาน

```bash
# อัพเดทระบบ
sudo apt update && sudo apt upgrade -y

# ติดตั้ง package พื้นฐาน
sudo apt install -y curl wget git unzip software-properties-common \
    apt-transport-https ca-certificates gnupg lsb-release

# ติดตั้ง Docker (แนะนำสำหรับ application นี้)
# ลบ Docker version เก่าถ้ามี
sudo apt remove -y docker docker-engine docker.io containerd runc

# ติดตั้ง Docker repository
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# ติดตั้ง Docker
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# เพิ่ม user ให้อยู่ใน group docker
sudo usermod -aG docker $USER

# ตรวจสอบการติดตั้ง Docker
docker --version
docker compose version
```

### 2.3 ติดตั้ง Python (ถ้าไม่ใช้ Docker)

```bash
# ติดตั้ง Python และ pip
sudo apt install -y python3 python3-pip python3-venv python3-dev

# ตรวจสอบ version
python3 --version
pip3 --version
```

### 2.4 ติดตั้ง Chrome และ ChromeDriver (ถ้าไม่ใช้ Docker)

```bash
# ติดตั้ง Chrome
wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | sudo apt-key add -
echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" | sudo tee /etc/apt/sources.list.d/google-chrome.list
sudo apt update
sudo apt install -y google-chrome-stable

# ติดตั้ง ChromeDriver
CHROMEDRIVER_VERSION=$(curl -sS chromedriver.storage.googleapis.com/LATEST_RELEASE)
wget -N http://chromedriver.storage.googleapis.com/$CHROMEDRIVER_VERSION/chromedriver_linux64.zip
unzip chromedriver_linux64.zip
sudo mv chromedriver /usr/local/bin/
rm chromedriver_linux64.zip

# ตรวจสอบ
chromedriver --version
```

---

## 3. การ Upload ไฟล์ไปยัง Server

### 3.1 วิธีที่ 1: ใช้ Git (แนะนำ)

```bash
# 1. สร้าง repository บน GitHub/GitLab
# 2. Push code ขึ้น GitHub

# บน Server: Clone repository
cd /opt
sudo mkdir -p web-content-fetcher
sudo chown $USER:$USER web-content-fetcher
cd web-content-fetcher

git clone https://github.com/your-username/your-repo.git .

# ถ้าใช้ SSH key
git clone git@github.com:your-username/your-repo.git .

# หลังจากแก้ไข code แล้ว
git add .
git commit -m "Update: description of changes"
git push origin main
```

### 3.2 วิธีที่ 2: ใช้ SCP

```bash
# Upload ไฟล์เดียว
scp main.py username@your-server-ip:/opt/web-content-fetcher/

# Upload ทั้งโฟลเดอร์
scp -r /local/path/* username@your-server-ip:/opt/web-content-fetcher/

# ด้วย SSH key
scp -i /path/to/key.pem -r /local/path/* username@your-server-ip:/opt/web-content-fetcher/
```

### 3.3 วิธีที่ 3: ใช้ SFTP

```bash
# เชื่อมต่อ SFTP
sftp username@your-server-ip

# คำสั่งใน SFTP
sftp> cd /opt/web-content-fetcher
sftp> put main.py        # upload ไฟล์เดียว
sftp> put -r local_folder/*   # upload ทั้งโฟลเดอร์
sftp> quit
```

### 3.4 วิธีที่ 4: ใช้ FTP

```bash
# ติดตั้ง vsftpd
sudo apt install -y vsftpd

# แก้ไข config
sudo nano /etc/vsftpd.conf

# Restart service
sudo systemctl restart vsftpd

# เปิด firewall port 21
sudo ufw allow 21/tcp
sudo ufw allow 990/tcp
```

---

## 4. การติดตั้ง Dependencies และ Packages

### 4.1 วิธีที่ 1: ใช้ Docker (แนะนำ)

```bash
# Build Docker image
cd /opt/web-content-fetcher
docker build -t web-content-fetcher .

# รัน container
docker run -d \
  --name web-fetcher \
  -p 8000:8000 \
  -e TZ=Asia/Bangkok \
  web-content-fetcher

# ตรวจสอบ container ที่รันอยู่
docker ps

# ดู logs
docker logs -f web-fetcher

# หยุด container
docker stop web-fetcher

# ลบ container
docker rm web-fetcher
```

### 4.2 วิธีที่ 2: ใช้ Virtual Environment

```bash
# สร้าง virtual environment
cd /opt/web-content-fetcher
python3 -m venv venv

# เปิดใช้งาน virtual environment
source venv/bin/activate

# อัพเดท pip
pip install --upgrade pip

# ติดตั้ง dependencies
pip install -r requirements.txt

# ตรวจสอบการติดตั้ง
pip list

# รัน application
python main.py
```

### 4.3 ตั้งค่า Environment Variables

```bash
# สร้างไฟล์ .env
nano .env

# เพิ่ม environment variables
CHROME_BINARY_PATH=/usr/bin/google-chrome
CHROME_DRIVER_PATH=/usr/local/bin/chromedriver
TZ=Asia/Bangkok

# โหลด environment variables
export $(cat .env | xargs)
```

---

## 5. การใช้ Process Manager

### 5.1 วิธีที่ 1: ใช้ systemd (แนะนำสำหรับ Linux)

#### สำหรับ Docker Container

```bash
# สร้าง systemd service file
sudo nano /etc/systemd/system/web-fetcher.service
```

```ini
[Unit]
Description=Web Content Fetcher API
After=docker.service
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes

# หรือใช้ docker compose
ExecStart=/usr/bin/docker compose -f /opt/web-content-fetcher/docker-compose.yml up -d
ExecStop=/usr/bin/docker compose -f /opt/web-content-fetcher/docker-compose.yml down

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Reload systemd
sudo systemctl daemon-reload

# เปิดใช้งาน service
sudo systemctl enable web-fetcher

# เริ่ม service
sudo systemctl start web-fetcher

# ตรวจสอบสถานะ
sudo systemctl status web-fetcher

# ดู logs
sudo journalctl -u web-fetcher -f

# Restart
sudo systemctl restart web-fetcher

# Stop
sudo systemctl stop web-fetcher
```

#### สำหรับ Python Process โดยตรง

```bash
sudo nano /etc/systemd/system/web-fetcher-python.service
```

```ini
[Unit]
Description=Web Content Fetcher API
After=network.target

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=/opt/web-content-fetcher
Environment="PATH=/opt/web-content-fetcher/venv/bin"
EnvironmentFile=/opt/web-content-fetcher/.env

ExecStart=/opt/web-content-fetcher/venv/bin/python main.py
ExecReload=/bin/kill -HUP $MAINPID
Restart=always
RestartSec=10

# Logging
StandardOutput=syslog
StandardError=syslog
SyslogIdentifier=web-fetcher

[Install]
WantedBy=multi-user.target
```

### 5.2 วิธีที่ 2: ใช้ Supervisor

```bash
# ติดตั้ง Supervisor
sudo apt install -y supervisor

# สร้าง config file
sudo nano /etc/supervisor/conf.d/web-fetcher.conf
```

```ini
[program:web-fetcher]
command=/opt/web-content-fetcher/venv/bin/python main.py
directory=/opt/web-content-fetcher
user=www-data
autostart=true
autorestart=true
stopasgroup=true
killasgroup=true
stderr_logfile=/var/log/web-fetcher.err.log
stdout_logfile=/var/log/web-fetcher.out.log
stdout_logfile_maxbytes=50MB
stdout_logfile_backups=10
environment=PYTHONPATH="/opt/web-content-fetcher"
```

```bash
# อ่าน config ใหม่
sudo supervisorctl reread

# อัพเดท supervisor
sudo supervisorctl update

# ควบคุม process
sudo supervisorctl start web-fetcher
sudo supervisorctl stop web-fetcher
sudo supervisorctl restart web-fetcher
sudo supervisorctl status web-fetcher
```

### 5.3 วิธีที่ 3: ใช้ PM2 (สำหรับ Node.js แต่รองรับ Python ผ่าน pm2-runtime)

```bash
# ติดตั้ง PM2
sudo npm install -g pm2

# สร้าง ecosystem config
nano ecosystem.config.js
```

```javascript
module.exports = {
  apps: [{
    name: 'web-fetcher',
    script: 'main.py',
    interpreter: '/opt/web-content-fetcher/venv/bin/python',
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '500M',
    env: {
      PYTHONPATH: '/opt/web-content-fetcher',
      PORT: 8000
    }
  }]
};
```

```bash
# เริ่มต้น application
pm2 start ecosystem.config.js

# ตั้งค่าให้รันอัตโนมัติเมื่อ restart
pm2 startup
pm2 save

# คำสั่งอื่นๆ
pm2 status
pm2 logs web-fetcher
pm2 restart web-fetcher
pm2 stop web-fetcher
pm2 delete web-fetcher
```

---

## 6. การตั้งค่า Firewall และ Security

### 6.1 ตั้งค่า UFW Firewall

```bash
# ติดตั้ง UFW
sudo apt install -y ufw

# ตั้งค่า default policy
sudo ufw default deny incoming
sudo ufw default allow outgoing

# เปิด SSH (สำคัญ!)
sudo ufw allow ssh
sudo ufw allow 22/tcp

# เปิด port สำหรับ Web Application
sudo ufw allow 8000/tcp

# เปิด port สำหรับ HTTP/HTTPS (ถ้าใช้ nginx reverse proxy)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# เปิดใช้งาน firewall
sudo ufw enable

# ตรวจสอบสถานะ
sudo ufw status verbose
```

### 6.2 ตั้งค่า Nginx เป็น Reverse Proxy

```bash
# ติดตั้ง Nginx
sudo apt install -y nginx

# สร้าง config
sudo nano /etc/nginx/sites-available/web-fetcher
```

```nginx
server {
    listen 80;
    server_name your-domain.com www.your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # Timeout settings
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
}
```

```bash
# เปิดใช้งาน site
sudo ln -s /etc/nginx/sites-available/web-fetcher /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default

# ทดสอบ config
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

### 6.3 ตั้งค่า SSL/HTTPS ด้วย Let's Encrypt

```bash
# ติดตั้ง Certbot
sudo apt install -y certbot python3-certbot-nginx

# ขอ SSL certificate
sudo certbot --nginx -d your-domain.com -d www.your-domain.com

# ทดสอบ auto-renewal
sudo certbot renew --dry-run

# ตรวจสอบ renewal timer
sudo systemctl status certbot.timer
```

### 6.4 ตั้งค่า Security อื่นๆ

```bash
# ปิด SSH password authentication และใช้ SSH key เท่านั้น
sudo nano /etc/ssh/sshd_config
```

```bash
# แก้ไข sshd_config
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2

# Restart SSH
sudo systemctl restart sshd
```

```bash
# ติดตั้ง fail2ban เพื่อป้องกัน brute force attack
sudo apt install -y fail2ban

# สร้าง config สำหรับ SSH
sudo nano /etc/fail2ban/jail.local
```

```ini
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 3
bantime = 3600
findtime = 600

[nginx-http-auth]
enabled = true
port = http,https
filter = nginx-http-auth
logpath = /var/log/nginx/error.log
maxretry = 3
bantime = 3600
```

```bash
sudo systemctl restart fail2ban
sudo fail2ban-client status
```

### 6.5 ตั้งค่า Docker Security

```bash
# แก้ไข daemon.json
sudo nano /etc/docker/daemon.json
```

```json
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  },
  "live-restore": true
}
```

```bash
sudo systemctl restart docker
```

---

## 7. การตรวจสอบสถานะและ Log

### 7.1 ตรวจสอบ Docker Containers

```bash
# ดู container ที่รันอยู่
docker ps

# ดูทุก container (รวมที่หยุด)
docker ps -a

# ดู logs แบบ realtime
docker logs -f web-fetcher

# ดู logs แบบมี timestamp
docker logs -t web-fetcher

# ดู logs 50 บรรทัดล่าสุด
docker logs --tail 50 web-fetcher

# ตรวจสอบ resource usage
docker stats

# ตรวจสอบ container events
docker events
```

### 7.2 ตรวจสอบ systemd Service

```bash
# สถานะ service
sudo systemctl status web-fetcher

# ดู logs ทั้งหมด
sudo journalctl -u web-fetcher

# ดู logs แบบ realtime
sudo journalctl -u web-fetcher -f

# ดู logs ของวันนี้
sudo journalctl -u web-fetcher --since today

# ดู logs ย้อนหลัง 1 ชั่วโมง
sudo journalctl -u web-fetcher --since "1 hour ago"
```

### 7.3 ตรวจสอบ Nginx

```bash
# สถานะ Nginx
sudo systemctl status nginx

# ตรวจสอบ error log
sudo tail -f /var/log/nginx/error.log

# ตรวจสอบ access log
sudo tail -f /var/log/nginx/access.log

# ทดสอบ config
sudo nginx -t
```

### 7.4 ตรวจสอบ System Resources

```bash
# ดู CPU, RAM, Disk usage
htop

# หรือ
top

# ดู disk usage
df -h

# ดู memory usage
free -h

# ดู network connections
ss -tulnp

# ดู process ที่ใช้ port 8000
sudo lsof -i :8000
sudo netstat -tulpn | grep :8000
```

### 7.5 ตรวจสอบ Application Health

```bash
# ทดสอบ API endpoint
curl http://localhost:8000/

# ทดสอบ fetch endpoint
curl "http://localhost:8000/fetch?url=https://example.com"

# ทดสอบ HTTPS (ถ้ามี)
curl https://your-domain.com/

# Health check endpoint (ถ้าสร้างเพิ่ม)
curl http://localhost:8000/health
```

### 7.6 สร้าง Health Check Endpoint (แนะนำ)

เพิ่ม endpoint นี้ใน `main.py`:

```python
@app.get("/health")
async def health_check():
    """Health check endpoint for load balancers and monitoring."""
    return {
        "status": "healthy",
        "service": "web-content-fetcher",
        "version": "1.0.1"
    }
```

### 7.7 Monitoring ด้วย Prometheus/Grafana (ขั้นสูง)

```bash
# สร้าง docker-compose.yml สำหรับ monitoring
```

```yaml
version: '3.8'

services:
  web-fetcher:
    build: .
    ports:
      - "8000:8000"
    environment:
      - TZ=Asia/Bangkok
    restart: unless-stopped

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=your_secure_password

volumes:
  prometheus_data:
  grafana_data:
```

---

## 8. CI/CD Pipeline

### 8.1 GitHub Actions Workflow

สร้างไฟล์ `.github/workflows/deploy.yml`:

```yaml
name: Deploy to Production

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
      
      - name: Run tests
        run: |
          pip install pytest
          pytest

  build-and-deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'
    
    steps:
      - uses: actions/checkout@v3
      
      - name: Build Docker image
        run: |
          docker build -t web-content-fetcher:${{ github.sha }} .
          docker tag web-content-fetcher:${{ github.sha }} web-content-fetcher:latest
      
      - name: Log in to Docker Hub
        uses: docker/login-action@v2
        with:
          username: ${{ secrets.DOCKER_USERNAME }}
          password: ${{ secrets.DOCKER_PASSWORD }}
      
      - name: Push Docker image
        run: |
          docker push web-content-fetcher:${{ github.sha }}
          docker push web-content-fetcher:latest
      
      - name: Deploy to Server
        uses: appleboy/ssh-action@v0.1.3
        with:
          host: ${{ secrets.SERVER_HOST }}
          username: ${{ secrets.SERVER_USER }}
          key: ${{ secrets.SERVER_SSH_KEY }}
          script: |
            cd /opt/web-content-fetcher
            docker pull web-content-fetcher:latest
            docker compose down
            docker compose up -d
            docker image prune -f

      - name: Health Check
        run: |
          sleep 10
          curl -f https://your-domain.com/health
```

### 8.2 GitLab CI/CD

สร้างไฟล์ `.gitlab-ci.yml`:

```yaml
stages:
  - test
  - build
  - deploy

test:
  stage: test
  image: python:3.9
  script:
    - pip install -r requirements.txt
    - pip install pytest
    - pytest
  only:
    - main

build:
  stage: build
  image: docker:20.10
  services:
    - docker:20.10-dind
  script:
    - docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA .
    - docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY
    - docker push $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA
  only:
    - main

deploy:
  stage: deploy
  image: alpine:latest
  script:
    - apk add openssh-client
    - ssh -o StrictHostKeyChecking=no $SERVER_USER@$SERVER_HOST "
        cd /opt/web-content-fetcher
        docker pull $CI_REGISTRY_IMAGE:latest
        docker compose down
        docker compose up -d
      "
  only:
    - main
```

### 8.3 Docker Compose สำหรับ Production

สร้างไฟล์ `docker-compose.yml`:

```yaml
version: '3.8'

services:
  web-fetcher:
    build: .
    container_name: web-fetcher
    ports:
      - "8000:8000"
    environment:
      - TZ=Asia/Bangkok
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

networks:
  default:
    name: web-fetcher-network
```

### 8.4 การ Deploy แบบ Zero Downtime

```bash
#!/bin/bash
# deploy.sh - Zero Downtime Deployment

set -e

echo "🚀 Starting deployment..."

# Pull latest code
git pull origin main

# Pull latest Docker image
docker pull web-content-fetcher:latest

# Create new container (ไม่หยุด container เก่า)
docker compose up -d --no-deps

# Wait for new container to be healthy
echo "⏳ Waiting for new container to be healthy..."
sleep 10

# Check health
HEALTH=$(curl -sf http://localhost:8000/health || echo "unhealthy")
if [ "$HEALTH" = "healthy" ]; then
    echo "✅ Deployment successful!"
    
    # Cleanup old images
    docker image prune -f
    
    # Show status
    docker compose ps
else
    echo "❌ Deployment failed! Rolling back..."
    docker compose down
    docker compose up -d
    exit 1
fi
```

---

## 9. ข้อควรระวังสำคัญ

### ⚠️ Security Best Practices

1. **ไม่ commit secrets**
   ```bash
   # สร้าง .gitignore
   echo ".env" >> .gitignore
   echo "__pycache__/" >> .gitignore
   echo "*.log" >> .gitignore
   ```

2. **ใช้ environment variables สำหรับ secrets**
   ```python
   from dotenv import load_dotenv
   load_dotenv()
   
   api_key = os.getenv("API_KEY")
   ```

3. **ไม่ run container ด้วย root**
   ```yaml
   # Dockerfile
   RUN groupadd -r appgroup && useradd -r -g appgroup appuser
   USER appuser
   ```

4. **Limit resources**
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '2'
         memory: 2G
   ```

5. **Regular updates**
   ```bash
   # Update Docker images regularly
   docker compose pull
   docker compose up -d
   
   # Update system
   sudo apt update && sudo apt upgrade -y
   ```

### 🔄 Backup Strategy

```bash
#!/bin/bash
# backup.sh

BACKUP_DIR="/opt/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup application data
tar -czf $BACKUP_DIR/app_$DATE.tar.gz /opt/web-content-fetcher

# Backup Docker volumes (ถ้ามี)
docker run --rm -v app_data:/data -v $BACKUP_DIR:/backup alpine tar czf /backup/volume_$DATE.tar.gz -C /data .

# Keep only last 7 backups
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

# Upload to cloud storage (optional)
# aws s3 cp $BACKUP_DIR/app_$DATE.tar.gz s3://your-bucket/backups/
```

### 📊 Performance Tuning

```python
# main.py - เพิ่ม settings สำหรับ production

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        app, 
        host="0.0.0.0", 
        port=8000,
        workers=4,                    # จำนวน workers (CPU cores * 2 + 1)
        loop="uvloop",               # faster event loop
        timeout_keep_alive=5,        # keep-alive timeout
        access_log=True,            # log requests
        log_level="info"
    )
```

### 🐛 Troubleshooting Common Issues

| ปัญหา | วิธีแก้ |
|-------|---------|
| Container ไม่ start | `docker logs web-fetcher` ดู error |
| Port ถูกใช้แล้ว | `sudo lsof -i :8000` ดู process |
| Memory หมด | `docker stats` ดู usage |
| Chrome ไม่ทำงาน | ตรวจสอบ `--no-sandbox` flag |
| DNS ไม่ทำงาน | `docker exec web-fetcher cat /etc/resolv.conf` |

### 📞 Emergency Commands

```bash
# หยุดทุก container
docker stop $(docker ps -q)

# ลบทุก container
docker rm $(docker ps -aq)

# ลบทุก image
docker rmi $(docker images -q)

# ดู disk usage
docker system df

# Cleanup
docker system prune -af
docker volume prune -f
```

---

## ✅ Checklist ก่อน Go Live

- [ ] ทดสอบ application ใน local สำเร็จ
- [ ] สร้าง Docker image และทดสอบแล้ว
- [ ] ตั้งค่า firewall และ security แล้ว
- [ ] ตั้งค่า SSL/HTTPS แล้ว
- [ ] สร้าง systemd service และ enable แล้ว
- [ ] ทดสอบ health check endpoint แล้ว
- [ ] ตั้งค่า monitoring แล้ว
- [ ] สร้าง backup script แล้ว
- [ ] ทดสอบ deployment script แล้ว
- [ ] ตรวจสอบ logs หลัง deploy แล้ว
- [ ] แจ้งทีมเมื่อ deploy เสร็จ

---

## 📚 แหล่งข้อมูลเพิ่มเติม

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Docker Documentation](https://docs.docker.com/)
- [systemd Documentation](https://www.freedesktop.org/wiki/Software/systemd/)
- [Nginx Documentation](https://nginx.org/en/docs/)
- [Let's Encrypt](https://letsencrypt.org/)
- [GitHub Actions](https://docs.github.com/en/actions)

---

**หมายเหตุ:** คู่มือนี้เหมาะสำหรับ Ubuntu/Debian-based Linux distributions หากใช้ OS อื่น คำสั่งบางอย่างอาจต้องปรับเปลี่ยน
