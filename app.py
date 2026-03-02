# ─────────────────────────────────────────────────────────────
# FastAPI Web Content Fetcher (Cloudflare Friendly Version)
# ─────────────────────────────────────────────────────────────
import time
import logging
from typing import Optional

from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel, HttpUrl

from playwright.async_api import (
    async_playwright,
    TimeoutError as PlaywrightTimeout
)

# ─────────────────────────────────────────────────────────────
# logging
# ─────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────
# fastapi
# ─────────────────────────────────────────────────────────────
app = FastAPI(title="Web Content Fetcher API", version="3.0.0")


# ─────────────────────────────────────────────────────────────
# request model
# ─────────────────────────────────────────────────────────────
class FetchRequest(BaseModel):
    url: HttpUrl
    wait_time: Optional[int] = 30
    return_format: Optional[str] = "text"
    run_js: Optional[bool] = True


# ─────────────────────────────────────────────────────────────
# create persistent browser
# ─────────────────────────────────────────────────────────────
async def create_browser():

    p = await async_playwright().start()

    context = await p.chromium.launch_persistent_context(
        user_data_dir="./user_data",   # ⭐ cookie saved here
        headless=True,                # ⭐ สำคัญมาก
        viewport={"width": 1920, "height": 1080},
        locale="en-US",
        timezone_id="Asia/Bangkok",
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage"
        ]
    )

    # stealth patch
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
        Object.defineProperty(navigator, 'languages', {get: () => ['en-US','en']});
        Object.defineProperty(navigator, 'plugins', {get: () => [1,2,3]});
    """)

    return p, context


# ─────────────────────────────────────────────────────────────
# human simulation
# ─────────────────────────────────────────────────────────────
async def simulate_human(page):
    await page.mouse.move(200, 200)
    await page.wait_for_timeout(500)

    await page.mouse.move(400, 300)
    await page.wait_for_timeout(500)

    await page.mouse.wheel(0, 600)
    await page.wait_for_timeout(1000)


# ─────────────────────────────────────────────────────────────
# wait cloudflare
# ─────────────────────────────────────────────────────────────
async def wait_for_cloudflare(page, timeout=60):

    logger.info("Waiting for Cloudflare challenge...")
    start = time.time()

    while time.time() - start < timeout:
        try:
            title = (await page.title()).lower()
            html = (await page.content()).lower()

            if (
                "just a moment" in title
                or "checking your browser" in html
                or "cf-browser-verification" in html
                or "challenge-platform" in html
                or "security verification" in html
            ):
                await page.wait_for_timeout(2000)
                continue

            return True

        except:
            pass

        await page.wait_for_timeout(1000)

    return False


# ─────────────────────────────────────────────────────────────
# main fetch
# ─────────────────────────────────────────────────────────────
async def fetch_html_content(url: str, wait_time: int = 30, run_js: bool = True):

    logger.info(f"Fetching URL: {url}")

    p = None
    context = None

    try:
        p, context = await create_browser()

        page = context.pages[0] if context.pages else await context.new_page()

        await page.goto(
            url,
            timeout=90000,
            wait_until="domcontentloaded"
        )

        # simulate user
        await simulate_human(page)

        # wait cloudflare
        ok = await wait_for_cloudflare(page, timeout=60)
        if not ok:
            raise HTTPException(
                status_code=408,
                detail="Cloudflare challenge not completed"
            )

        # wait js network idle
        if run_js:
            try:
                await page.wait_for_load_state(
                    "networkidle",
                    timeout=wait_time * 1000
                )
            except:
                pass

        await page.wait_for_timeout(1000)

        html = await page.content()
        logger.info(f"Fetched length={len(html)}")

        return html

    except PlaywrightTimeout:
        raise HTTPException(408, "Timeout while loading page")

    except Exception as e:
        logger.error(str(e))
        raise HTTPException(500, f"Unexpected error: {str(e)}")

    finally:
        if context:
            await context.close()
        if p:
            await p.stop()


# ─────────────────────────────────────────────────────────────
# routes
# ─────────────────────────────────────────────────────────────
@app.get("/", response_class=PlainTextResponse)
async def root():
    return "Fetcher running"


@app.get("/fetch", response_class=PlainTextResponse)
async def fetch_url(
    url: str = Query(...),
    wait_time: int = Query(30),
    return_format: str = Query("text"),
    run_js: bool = Query(True)
):
    try:
        validated = HttpUrl(url)
    except:
        raise HTTPException(400, "Invalid URL")

    html = await fetch_html_content(str(validated), wait_time, run_js)

    if return_format.lower() == "json":
        return JSONResponse({
            "url": str(validated),
            "length": len(html),
            "html": html
        })

    return PlainTextResponse(html)


@app.post("/fetch", response_class=PlainTextResponse)
async def fetch_post(req: FetchRequest):

    html = await fetch_html_content(
        str(req.url),
        req.wait_time,
        req.run_js
    )

    if req.return_format.lower() == "json":
        return JSONResponse({
            "url": str(req.url),
            "length": len(html),
            "html": html
        })

    return PlainTextResponse(html)


# ─────────────────────────────────────────────────────────────
# run
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)