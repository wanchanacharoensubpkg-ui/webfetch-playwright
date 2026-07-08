# คู่มือ: รัน API หลัง VM ดับ / Restart

## สิ่งที่ต้องรันใหม่ทุกครั้งหลัง VM เปิด

---

## ขั้นตอนที่ 1 — เปิด FlareSolverr (Docker)

```bash
docker start flaresolverr
```

ตรวจสอบว่ารันอยู่:
```bash
docker ps | grep flaresolverr
```

ควรเห็น `Up X minutes` และ port `0.0.0.0:8191->8191/tcp`

---

## ขั้นตอนที่ 2 — รัน API (main_flaresolverr.py)

เปิด terminal แล้วรัน:
```bash
cd ~/api-web-content
source venv/bin/activate
uvicorn main_flaresolverr:app --host 0.0.0.0 --port 8005
```

ทิ้ง terminal นี้ไว้ **อย่าปิด** (หรือใช้ `tmux` / `screen`)

---

## ขั้นตอนที่ 3 — รัน Cloudflare Tunnel

เปิด terminal ใหม่อีกอัน แล้วรัน:
```bash
cloudflared tunnel --url http://localhost:8005 --protocol http2
```

รอจนเห็น URL แบบนี้:
```
https://xxxx-xxxx-xxxx.trycloudflare.com
```

> ⚠️ URL จะเปลี่ยนทุกครั้งที่รัน tunnel ใหม่ ต้องเอา URL ใหม่ไปอัปเดตใน n8n

---

## ขั้นตอนที่ 4 — ทดสอบ

เปิด browser ไปที่:
```
https://xxxx-xxxx-xxxx.trycloudflare.com/health
```

ควรได้:
```json
{"status": "ok", "flaresolverr": "running"}
```

---

## ใช้งานจาก n8n

```
https://xxxx-xxxx-xxxx.trycloudflare.com/fetch?url=https://etherscan.io/token/0x...
```

---

## สรุปสั้น (Copy-Paste)

```bash
# Terminal 1 — FlareSolverr
docker start flaresolverr

# Terminal 2 — API
cd ~/api-web-content && source venv/bin/activate && uvicorn main_flaresolverr:app --host 0.0.0.0 --port 8005

# Terminal 3 — Tunnel
cloudflared tunnel --url http://localhost:8005 --protocol http2
```

---

## แก้ปัญหาเบื้องต้น

| อาการ | สาเหตุ | วิธีแก้ |
|-------|--------|---------|
| `/health` ได้ `flaresolverr: not running` | FlareSolverr ยังไม่รัน | `docker start flaresolverr` |
| `/fetch` ได้ error 500 `ERR_NAME_NOT_RESOLVED` | Docker DNS ใช้ไม่ได้ | `docker stop flaresolverr && docker rm flaresolverr` แล้วรันใหม่ด้วย `--dns 8.8.8.8` |
| Tunnel error 1033 | cloudflared หลุด | รัน cloudflared ใหม่ แล้วเอา URL ใหม่ไปใส่ใน n8n |
| `uvicorn: command not found` | ยังไม่ได้ activate venv | `source ~/api-web-content/venv/bin/activate` |

---

## รัน FlareSolverr ใหม่ (กรณี DNS error)

```bash
docker stop flaresolverr
docker rm flaresolverr
docker run -d -p 8191:8191 --name flaresolverr \
  --dns 8.8.8.8 --dns 8.8.4.4 \
  ghcr.io/flaresolverr/flaresolverr:latest
```
