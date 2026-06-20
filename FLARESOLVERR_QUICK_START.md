# FlareSolverr Quick Start Guide

## 🚀 วิธีที่เร็วที่สุด (แนะนำ)

### ขั้นตอนที่ 1: รัน FlareSolverr

```bash
# รัน FlareSolverr ใน Docker
docker run -d \
  --name=flaresolverr \
  -p 8191:8191 \
  -e LOG_LEVEL=info \
  --restart unless-stopped \
  ghcr.io/flaresolverr/flaresolverr:latest

# ตรวจสอบว่ารันแล้ว
curl http://localhost:8191/
```

### ขั้นตอนที่ 2: รัน API

```bash
cd /home/ags-sds/api-web-content

# ติดตั้ง dependencies (ถ้ายังไม่ได้ทำ)
./venv/bin/pip install fastapi uvicorn requests python-dotenv

# รัน API
./venv/bin/python3 main_flaresolverr.py
```

### ขั้นตอนที่ 3: ทดสอบ

```bash
# ทดสอบ hyperevmscan.io
curl "http://localhost:8000/fetch?url=https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b"
```

---

## 📦 ใช้ Docker Compose (แนะนำสำหรับ Production)

### รัน

```bash
# รัน FlareSolverr + API พร้อมกัน
docker-compose -f docker-compose.flaresolverr.yml up -d

# ดู logs
docker-compose -f docker-compose.flaresolverr.yml logs -f

# หยุด
docker-compose -f docker-compose.flaresolverr.yml down
```

---

## 🧪 ทดสอบ

### 1. ทดสอบ FlareSolverr โดยตรง

```bash
curl -X POST http://localhost:8191/v1 \
  -H "Content-Type: application/json" \
  -d '{
    "cmd": "request.get",
    "url": "https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b",
    "maxTimeout": 60000
  }'
```

### 2. ทดสอบผ่าน API (GET)

```bash
curl "http://localhost:8000/fetch?url=https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b"
```

### 3. ทดสอบผ่าน API (POST)

```bash
curl -X POST http://localhost:8000/fetch \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b",
    "max_timeout": 60000,
    "return_format": "json"
  }'
```

### 4. ตรวจสอบ Health

```bash
curl http://localhost:8000/health
```

---

## 📝 การใช้งานจาก Python

```python
import requests

# วิธีที่ 1: ผ่าน API wrapper
response = requests.get("http://localhost:8000/fetch", params={
    "url": "https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b",
    "return_format": "json"
})

data = response.json()
html = data["html_content"]
print(f"Got {len(html)} bytes")
print(f"Cookies: {len(data['cookies'])} cookies")

# วิธีที่ 2: เรียก FlareSolverr โดยตรง
response = requests.post("http://localhost:8191/v1", json={
    "cmd": "request.get",
    "url": "https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b",
    "maxTimeout": 60000
})

data = response.json()
if data["status"] == "ok":
    html = data["solution"]["response"]
    print(f"Success! Got {len(html)} bytes")
```

---

## ⚙️ Configuration

### Environment Variables

```bash
# .env
FLARESOLVERR_URL=http://localhost:8191/v1
```

### FlareSolverr Options

```bash
docker run -d \
  --name=flaresolverr \
  -p 8191:8191 \
  -e LOG_LEVEL=info \           # info, debug, error
  -e LOG_HTML=false \            # true = log HTML content
  -e CAPTCHA_SOLVER=none \       # none, hcaptcha, turnstile
  -e TZ=Asia/Bangkok \           # Timezone
  -e HEADLESS=true \             # Run browser headless
  --restart unless-stopped \
  ghcr.io/flaresolverr/flaresolverr:latest
```

---

## 🔧 Troubleshooting

### FlareSolverr ไม่รัน

```bash
# ตรวจสอบ logs
docker logs flaresolverr

# Restart
docker restart flaresolverr

# ลบแล้วรันใหม่
docker rm -f flaresolverr
docker run -d -p 8191:8191 --name=flaresolverr \
  ghcr.io/flaresolverr/flaresolverr:latest
```

### ยังติด "Just a moment"

1. **เพิ่ม timeout**:
   ```bash
   curl "http://localhost:8000/fetch?url=...&max_timeout=120000"
   ```

2. **ตรวจสอบ logs**:
   ```bash
   docker logs -f flaresolverr
   ```

3. **ลอง proxy**:
   ```bash
   curl "http://localhost:8000/fetch?url=...&proxy=http://proxy:port"
   ```

### Port ถูกใช้แล้ว

```bash
# หา process ที่ใช้ port 8191
lsof -i :8191
sudo netstat -tlnp | grep 8191

# เปลี่ยน port
docker run -d -p 8192:8191 --name=flaresolverr \
  ghcr.io/flaresolverr/flaresolverr:latest
  
# แล้วแก้ในโค้ด
export FLARESOLVERR_URL=http://localhost:8192/v1
```

---

## 📊 Performance

### ข้อมูลการใช้งาน

- **RAM Usage**: ~300-500MB (FlareSolverr)
- **CPU**: ~10-30% during fetch
- **Time**: โดยเฉลี่ย 10-30 วินาที per request
- **Success Rate**: ~90-95% สำหรับ Cloudflare sites

### Scaling

สำหรับ high load ให้รันหลาย instance:

```bash
# FlareSolverr instance 1
docker run -d -p 8191:8191 --name=flaresolverr1 \
  ghcr.io/flaresolverr/flaresolverr:latest

# FlareSolverr instance 2  
docker run -d -p 8192:8191 --name=flaresolverr2 \
  ghcr.io/flaresolverr/flaresolverr:latest

# FlareSolverr instance 3
docker run -d -p 8193:8191 --name=flaresolverr3 \
  ghcr.io/flaresolverr/flaresolverr:latest
```

จากนั้นใช้ load balancer หรือ round-robin เลือก instance

---

## 🆚 เปรียบเทียบ

### FlareSolverr vs Selenium

| Feature | FlareSolverr | Selenium (main1.py) |
|---------|--------------|---------------------|
| Success Rate | 90-95% | 10-20% |
| Setup | ง่าย (Docker) | ยาก (dependencies) |
| Speed | 10-30s | 30-120s (ถ้าผ่าน) |
| Resources | 300-500MB | 500-800MB |
| Maintenance | ต่ำ | สูง |

### FlareSolverr vs Paid Services

| Feature | FlareSolverr | ScraperAPI |
|---------|--------------|------------|
| Cost | ฟรี | $29-99/เดือน |
| Success Rate | 90-95% | 99% |
| Speed | 10-30s | 5-10s |
| IP Rotation | ไม่มี | มี |
| Support | Community | Commercial |

---

## 💡 Best Practices

1. **ใช้ timeout ที่เหมาะสม**:
   - Cloudflare sites: 60000-120000 (60-120s)
   - ปกติ: 30000-60000 (30-60s)

2. **Caching**:
   - Cache HTML ที่ได้ไว้
   - ไม่ต้อง fetch ซ้ำถี่เกินไป

3. **Rate Limiting**:
   - จำกัด requests ไม่เกิน 1 request ต่อ 5 วินาที
   - หลีกเลี่ยง IP ban

4. **Monitoring**:
   - ตรวจสอบ logs เป็นประจำ
   - ติดตามการใช้ resources

5. **Backup**:
   - เตรียม fallback method
   - ถ้า FlareSolverr down ให้ใช้ cached data

---

## 🚀 Production Deployment

### systemd service

สร้างไฟล์ `/etc/systemd/system/flaresolverr-api.service`:

```ini
[Unit]
Description=Web Fetcher API with FlareSolverr
After=network.target docker.service
Requires=docker.service

[Service]
Type=simple
User=ags-sds
WorkingDirectory=/home/ags-sds/api-web-content
ExecStart=/home/ags-sds/api-web-content/venv/bin/python3 main_flaresolverr.py
Restart=always
RestartSec=10
Environment="FLARESOLVERR_URL=http://localhost:8191/v1"

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload

sudo systemctl enable flaresolverr-api
sudo systemctl start flaresolverr-api
sudo systemctl status flaresolverr-api
```

---

## 📚 Resources

- FlareSolverr GitHub: https://github.com/FlareSolverr/FlareSolverr
- API Documentation: http://localhost:8000/docs
- FlareSolverr API: http://localhost:8191/

---

## ✅ Summary

```bash
# Quick Start (3 commands)
docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
cd /home/ags-sds/api-web-content && ./venv/bin/python3 main_flaresolverr.py
curl "http://localhost:8000/fetch?url=https://hyperevmscan.io/..."
```

**Expected Result**: ได้ HTML ที่ข้าม Cloudflare แล้วภายใน 10-30 วินาที ✓
