# ทางเลือกในการแก้ปัญหา Cloudflare "Just a moment"

## ปัญหาที่พบ

hyperevmscan.io ใช้ Cloudflare protection ที่รุนแรงมาก (Turnstile + Browser Integrity Check) ทำให้:
- Selenium + undetected-chromedriver ไม่สามารถข้ามได้
- Headless mode ถูก detect ทันที
- แม้จะมี stealth scripts ก็ยังไม่พอ

## ทางเลือกที่แนะนำ

### 🥇 ทางเลือกที่ 1: FlareSolverr (แนะนำสูงสุด)

**FlareSolverr** คือ proxy service ที่ออกแบบมาเพื่อข้าม Cloudflare โดยเฉพาะ

#### ติดตั้ง FlareSolverr

```bash
# วิธีที่ 1: Docker (แนะนำ)
docker pull ghcr.io/flaresolverr/flaresolverr:latest
docker run -d \
  --name=flaresolverr \
  -p 8191:8191 \
  -e LOG_LEVEL=info \
  --restart unless-stopped \
  ghcr.io/flaresolverr/flaresolverr:latest

# วิธีที่ 2: Docker Compose
# เพิ่มใน docker-compose.yml
```

#### ใช้งาน FlareSolverr จาก Python

```python
import requests
import json

url = "https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b"

# ส่ง request ไปที่ FlareSolverr
response = requests.post("http://localhost:8191/v1", json={
    "cmd": "request.get",
    "url": url,
    "maxTimeout": 60000  # 60 วินาที
})

data = response.json()
if data["status"] == "ok":
    html = data["solution"]["response"]
    print(f"Success! Got {len(html)} bytes")
    print(html)
else:
    print(f"Failed: {data['message']}")
```

#### สร้าง API Wrapper

สร้างไฟล์ใหม่ `main_flaresolverr.py`:

```python
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
import requests
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="FlareSolverr Wrapper API")

FLARESOLVERR_URL = "http://localhost:8191/v1"

@app.get("/fetch")
async def fetch_url(
    url: str = Query(..., description="URL to fetch"),
    max_timeout: int = Query(60000, description="Max timeout in milliseconds"),
    return_format: str = Query("text", description="'text' or 'json'")
):
    try:
        logger.info(f"Fetching {url} via FlareSolverr...")
        
        response = requests.post(FLARESOLVERR_URL, json={
            "cmd": "request.get",
            "url": url,
            "maxTimeout": max_timeout
        }, timeout=max_timeout / 1000 + 10)
        
        data = response.json()
        
        if data.get("status") != "ok":
            raise HTTPException(
                status_code=500, 
                detail=f"FlareSolverr error: {data.get('message', 'Unknown error')}"
            )
        
        solution = data.get("solution", {})
        html = solution.get("response", "")
        
        logger.info(f"✓ Successfully fetched {len(html)} bytes")
        
        if return_format.lower() == "json":
            return JSONResponse(content={
                "url": url,
                "html_content": html,
                "content_length": len(html),
                "cookies": solution.get("cookies", []),
                "user_agent": solution.get("userAgent", "")
            })
        else:
            return PlainTextResponse(content=html)
            
    except requests.exceptions.Timeout:
        raise HTTPException(status_code=408, detail="Request timeout")
    except Exception as e:
        logger.error(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

#### ใช้งาน

```bash
# 1. รัน FlareSolverr
docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest

# 2. รัน API wrapper
./venv/bin/python3 main_flaresolverr.py

# 3. ทดสอบ
curl "http://localhost:8000/fetch?url=https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b"
```

**ข้อดี**:
- ออกแบบมาเพื่อข้าม Cloudflare โดยเฉพาะ
- รองรับ JavaScript rendering
- มีการจัดการ cookies และ session
- success rate สูงกว่า 90%

**ข้อเสีย**:
- ต้องรัน Docker container เพิ่ม
- ใช้ RAM มากกว่า (ประมาณ 500MB-1GB)

---

### 🥈 ทางเลือกที่ 2: Playwright + playwright-stealth

Playwright หลบ bot detection ได้ดีกว่า Selenium

#### ติดตั้ง

```bash
./venv/bin/pip install playwright playwright-stealth
./venv/bin/playwright install chromium
```

#### Code ตัวอย่าง

```python
from playwright.sync_api import sync_playwright
from playwright_stealth import stealth_sync

def fetch_with_playwright(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,  # ต้องเป็น False
            args=[
                '--disable-blink-features=AutomationControlled',
                '--no-sandbox',
                '--disable-dev-shm-usage',
            ]
        )
        
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        )
        
        page = context.new_page()
        stealth_sync(page)  # Apply stealth
        
        page.goto(url, wait_until='networkidle', timeout=60000)
        page.wait_for_timeout(10000)  # รอ 10 วินาที
        
        html = page.content()
        browser.close()
        
        return html
```

**ข้อดี**:
- หลบ detection ได้ดีกว่า Selenium
- API ใช้งานง่ายกว่า
- มี stealth plugin

**ข้อเสีย**:
- ต้องรัน non-headless (ต้องมี Display)
- ใช้ทรัพยากรมากกว่า
- ยังไม่แน่ใจ 100% ว่าจะข้ามได้

---

### 🥉 ทางเลือกที่ 3: Browser Extension + Manual Solve

ใช้ Browser Extension ที่ช่วยแก้ Cloudflare challenge

#### Browser Extensions ที่แนะนำ

1. **Buster: Captcha Solver for Humans**
   - https://github.com/dessant/buster
   - แก้ Cloudflare Turnstile อัตโนมัติ

2. **hCaptcha Solver**
   - ใช้ AI แก้ challenge

#### วิธีใช้

```python
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

options = Options()
# เพิ่ม extension
options.add_extension('path/to/buster.crx')
options.add_argument('--load-extension=path/to/extension')

driver = webdriver.Chrome(options=options)
driver.get(url)
# รอให้ extension แก้ challenge
time.sleep(30)
html = driver.page_source
```

---

### 🔧 ทางเลือกที่ 4: Xvfb (Virtual Display)

รัน Chrome แบบ non-headless แต่ใช้ virtual display

#### ติดตั้ง

```bash
sudo apt-get install xvfb
./venv/bin/pip install xvfbwrapper
```

#### Code

```python
from xvfbwrapper import Xvfb

# เริ่ม virtual display
vdisplay = Xvfb(width=1920, height=1080)
vdisplay.start()

try:
    # ใช้ selenium/playwright แบบปกติ
    driver = setup_chrome_driver(headless=False)
    # ...
finally:
    vdisplay.stop()
```

**ข้อดี**:
- รัน non-headless ได้บน server
- หลบ headless detection

**ข้อเสีย**:
- ยังไม่แน่ใจว่าจะผ่าน
- ใช้ทรัพยากรมาก

---

### 💡 ทางเลือกที่ 5: API Alternative

ถ้า hyperevmscan.io มี API ให้ใช้ API แทน

#### ตรวจสอบ API

```bash
# ลองหา API endpoint
curl -H "Accept: application/json" \
     "https://hyperevmscan.io/api/token/0x744e4f26ee30213989216e1632d9be3547c4885b"

# หรือดูใน Network tab ของ DevTools
```

บางเว็บมี public API ที่ไม่ต้องผ่าน Cloudflare

---

### 🏆 ทางเลือกที่ 6: Paid Services

ใช้บริการที่จ่ายเงิน

1. **ScraperAPI** (https://www.scraperapi.com/)
   ```python
   import requests
   response = requests.get(
       'http://api.scraperapi.com',
       params={
           'api_key': 'YOUR_API_KEY',
           'url': 'https://hyperevmscan.io/...'
       }
   )
   ```

2. **ScrapingBee** (https://www.scrapingbee.com/)

3. **Bright Data** (https://brightdata.com/)

**ข้อดี**:
- Success rate สูงมาก (95-99%)
- จัดการ Cloudflare ทุกประเภท
- มี IP rotation

**ข้อเสีย**:
- ต้องจ่ายเงิน ($29-99/เดือน)

---

## สรุป Recommendation

### สำหรับ Production:
1. 🥇 **FlareSolverr** - แนะนำสูงสุด (ฟรี, ประสิทธิภาพดี)
2. 🥈 **Paid Services** - ถ้ามีงบ
3. 🥉 **Playwright + Xvfb** - ถ้าไม่ต้องการ Docker

### สำหรับ Testing:
1. FlareSolverr ใน Docker
2. Playwright แบบ non-headless

### อย่าใช้:
- ❌ Selenium + headless (จะถูก detect 100%)
- ❌ requests/curl โดยตรง
- ❌ cloudscraper (ไม่รองรับ Turnstile)

---

## การติดตั้ง FlareSolverr (แนะนำ)

### Docker Compose

เพิ่มใน `docker-compose.yml`:

```yaml
services:
  flaresolverr:
    image: ghcr.io/flaresolverr/flaresolverr:latest
    container_name: flaresolverr
    environment:
      - LOG_LEVEL=info
      - LOG_HTML=false
      - CAPTCHA_SOLVER=none
    ports:
      - "8191:8191"
    restart: unless-stopped

  api:
    build: .
    depends_on:
      - flaresolverr
    environment:
      - FLARESOLVERR_URL=http://flaresolverr:8191/v1
    ports:
      - "8000:8000"
```

### รันเลย

```bash
docker-compose up -d
```

### ทดสอบ

```bash
curl -X POST "http://localhost:8191/v1" \
  -H "Content-Type: application/json" \
  -d '{
    "cmd": "request.get",
    "url": "https://hyperevmscan.io/token/0x744e4f26ee30213989216e1632d9be3547c4885b",
    "maxTimeout": 60000
  }'
```

ถ้า FlareSolverr ยังผ่านไม่ได้ แสดงว่า hyperevmscan.io ใช้ protection ที่รุนแรงมากๆ จำเป็นต้องใช้ Paid Services หรือหา API Alternative แทน
