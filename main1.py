# ─────────────────────────────────────────────────────────────────────────────
#  Web Content Fetcher API – with JavaScript‑execution guard
# ─────────────────────────────────────────────────────────────────────────────
import os
import time
import logging
from typing import Optional

import json
from dotenv import load_dotenv
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel, HttpUrl
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException,
    WebDriverException,
)
import undetected_chromedriver as uc


# --------------------------------------------------------------------------- #
#  Load environment & logging
# --------------------------------------------------------------------------- #
load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------- #
#  FastAPI app definition
# --------------------------------------------------------------------------- #
app = FastAPI(
    title="Web Content Fetcher API",
    description=(
        "API that uses Selenium to fetch the *fully rendered* HTML content from any URL. "
        "If the page runs JavaScript the script will wait until the DOM stabilises "
        "before returning the source."
    ),
    version="1.0.1",
)

# --------------------------------------------------------------------------- #
#  Request model (POST)
# --------------------------------------------------------------------------- #
class FetchRequest(BaseModel):
    url: HttpUrl
    wait_time: Optional[int] = 10                # seconds, max for readyState & guard
    return_format: Optional[str] = "text"       # "text" or "json"
    run_js: Optional[bool] = True                # new flag – keep old behaviour when False


# --------------------------------------------------------------------------- #
#  Selenium driver setup
# --------------------------------------------------------------------------- #
def setup_chrome_driver():

    options = uc.ChromeOptions()

    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--window-size=1920,1080")
    
    # ปิด automation flags เพิ่มเติม
    options.add_argument("--disable-automation")
    options.add_argument("--disable-infobars")

    # User-Agent ที่เป็นธรรมชาติมากขึ้น  
    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )

    # undetected_chromedriver จะจัดการ anti-detection เอง
    driver = uc.Chrome(
        options=options,
        version_main=143,  # 👈 ตรงกับ Chrome ของเครื่อง
    )

    # Enhanced stealth scripts
    driver.execute_script("""
        // ซ่อน webdriver
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
    """)

    driver.execute_script("""
        // เพิ่ม chrome object
        window.navigator.chrome = {
            runtime: {},
            loadTimes: function() {},
            csi: function() {},
            app: {}
        };
    """)

    driver.execute_script("""
        // ปลอม permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
    """)

    driver.execute_script("""
        // ปลอม plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [
                {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer'},
                {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                {name: 'Native Client', filename: 'internal-nacl-plugin'}
            ]
        });
    """)

    driver.execute_script("""
        // ปลอม languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en', 'th']
        });
    """)
    
    driver.execute_script("""
        // ปลอม platform
        Object.defineProperty(navigator, 'platform', {
            get: () => 'Win32'
        });
    """)
    
    driver.execute_script("""
        // ซ่อน automation indicators
        Object.defineProperty(navigator, 'maxTouchPoints', {
            get: () => 0
        });
    """)
    
    driver.execute_script("""
        // ปลอม connection
        Object.defineProperty(navigator, 'connection', {
            get: () => ({
                effectiveType: '4g',
                rtt: 50,
                downlink: 10,
                saveData: false
            })
        });
    """)

    return driver

# --------------------------------------------------------------------------- #
#  Helper – wait for the DOM to stop changing (JS guard)
# --------------------------------------------------------------------------- #
def _wait_for_dom_stable(driver: webdriver.Chrome, timeout: int) -> None:
    """
    Poll `driver.page_source` until it stays the same for two consecutive
    checks (or the timeout expires).  Also, if jQuery is present, wait until
    `jQuery.active === 0` – i.e. no pending XHR/fetch.
    """
    poll_interval = 0.5
    max_checks = int(timeout / poll_interval)
    last_source = ""
    stable_counter = 0

    for _ in range(max_checks):
        # 1️⃣ Grab the current source
        current_source = driver.page_source

        # 2️⃣ Check for jQuery AJAX activity (if jQuery exists)
        try:
            jquery_active = driver.execute_script(
                "return (window.jQuery && jQuery.active) || 0;"
            )
        except Exception:
            jquery_active = 0  # ignore any script errors

        # 3️⃣ Determine stability
        if current_source == last_source and jquery_active == 0:
            stable_counter += 1
        else:
            stable_counter = 0  # reset – something changed

        # 4️⃣ If we have seen the same source twice in a row → consider stable
        if stable_counter >= 2:
            logger.debug("DOM stabilised after JavaScript execution.")
            return

        # 5️⃣ Prepare for next iteration
        last_source = current_source
        time.sleep(poll_interval)

    logger.debug("DOM did not fully stabilise within the timeout.")


def _handle_cloudflare_verify(driver, url):
    """
    จัดการกับ Cloudflare verification และ anti-bot challenges
    รองรับ: solscan.io, snowtrace.io, Routescan และ blockchain explorers อื่นๆ
    """
    # ตรวจสอบว่าเป็นเว็บที่ต้องการ bypass หรือไม่
    target_sites = ["solscan.io", "snowtrace.io", "etherscan.io", "bscscan.com", "routescan.io"]
    if not any(site in url for site in target_sites):
        return

    verify_keywords = [
        "verify you are human",
        "checking your browser",
        "cloudflare",
        "just a moment",
        "ddos protection",
        "ray id"
    ]
    
    # Routescan blocking keywords
    block_keywords = [
        "access blocked",
        "automated activity detected",
        "temporarily restricted"
    ]

    logger.info(f"🛡️ Starting anti-bot bypass for: {url}")
    
    # รอให้หน้าโหลดเบื้องต้น - เพิ่มเวลารอเนื่องจาก Routescan ต้องการเวลาตรวจสอบ
    time.sleep(5)

    for attempt in range(7):  # เพิ่มจาก 5 เป็น 7 ครั้ง
        html = driver.page_source.lower()

        # ตรวจสอบว่าถูก block หรือไม่
        if any(k in html for k in block_keywords):
            logger.error(f"🚫 BLOCKED by anti-bot system (attempt {attempt+1}/7)")
            logger.error("💡 IP/fingerprint ถูก blacklist - ต้องใช้วิธีอื่น:")
            logger.error("   1. เปลี่ยน IP (ใช้ VPN/Proxy)")
            logger.error("   2. รอให้ blacklist หมดอายุ")
            logger.error("   3. ติดต่อ support@routescan.io")
            
            # ลอง refresh และรอนานขึ้น
            if attempt < 3:
                logger.info("🔄 Attempting to clear block with extended delay...")
                time.sleep(15)  # รอนานขึ้น
                driver.delete_all_cookies()
                driver.refresh()
                time.sleep(10)
                continue
            else:
                raise HTTPException(
                    status_code=403,
                    detail="Access blocked by anti-bot protection. IP may be blacklisted."
                )

        # ตรวจสอบว่าผ่าน Cloudflare แล้วหรือยัง
        if not any(k in html for k in verify_keywords):
            logger.info("✅ Anti-bot verification passed")
            
            # รอให้ content จริงๆ โหลด (สำหรับ React apps)
            time.sleep(3)
            
            # ตรวจสอบว่ามี content จริงๆ หรือยัง
            try:
                body_text = driver.find_element(By.TAG_NAME, "body").text
                if len(body_text) > 100:  # ถ้ามี content มากกว่า 100 ตัวอักษร
                    logger.info("✅ Page content loaded successfully")
                    return
                else:
                    logger.warning("⚠️ Page passed verification but content not loaded yet")
            except:
                pass

        logger.info(f"🔄 Anti-bot challenge detected (attempt {attempt+1}/7)")

        # Enhanced Human-like behavior simulation
        try:
            # Random delay ก่อนทำอะไร
            time.sleep(1.2 + (attempt * 0.3))
            
            # Slow scroll with random timing
            for i in range(5):
                scroll_pos = i * 150 + (attempt * 50)  # random scroll position
                driver.execute_script(f"window.scrollTo(0, {scroll_pos})")
                time.sleep(0.4 + (i * 0.1))
            
            # Scroll to bottom
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(1.5)
            
            # Scroll back to top slowly
            driver.execute_script("window.scrollTo(0, 0)")
            time.sleep(0.8)
            
            # Multiple mouse movements
            for _ in range(3):
                driver.execute_script("""
                    const event = new MouseEvent('mousemove', {
                        bubbles: true,
                        cancelable: true,
                        view: window,
                        clientX: Math.random() * window.innerWidth,
                        clientY: Math.random() * window.innerHeight
                    });
                    document.dispatchEvent(event);
                """)
                time.sleep(0.2)
            
            # Simulate click event
            driver.execute_script("""
                const clickEvent = new MouseEvent('click', {
                    bubbles: true,
                    cancelable: true,
                    view: window
                });
                document.body.dispatchEvent(clickEvent);
            """)
            
        except Exception as e:
            logger.debug(f"Human simulation error (non-critical): {e}")

        # รอให้ anti-bot ตรวจสอบ - เพิ่มเวลารอ
        time.sleep(7 + attempt)  # เพิ่มเวลารอตาม attempt

        # ถ้ายังมี challenge อยู่ ให้รอต่อ
        try:
            WebDriverWait(driver, 40).until(
                lambda d: all(k not in d.page_source.lower() for k in verify_keywords[:4])
            )
            logger.info("✅ Anti-bot challenge cleared")
        except TimeoutException:
            logger.warning(f"⏱️ Still waiting for verification (attempt {attempt+1})")
        
        # รอให้ document ready
        try:
            WebDriverWait(driver, 25).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
        except:
            pass

        time.sleep(3)

    # ถ้าครบ 7 ครั้งแล้วยังไม่ผ่าน
    logger.error("❌ Failed to bypass anti-bot protection after 7 attempts")
    raise HTTPException(
        status_code=403,
        detail="Unable to bypass anti-bot protection. The site may have blacklisted this IP or detected automation."
    )

# def _handle_cloudflare_verify(driver, url):

#     if "solscan.io" not in url and "hyperevmscan.io" not in url:
#         return

#     verify_keywords = [
#         "verify you are human",
#         "checking your browser",
#         "cloudflare",
#         "just a moment"
#     ]

#     time.sleep(8)  # ให้ Cloudflare โหลดก่อน

#     for attempt in range(3):

#         html = driver.page_source.lower()

#         if not any(k in html for k in verify_keywords):
#             logger.info("Verify passed")
#             return

#         logger.info(f"Cloudflare verify detected (try {attempt+1})")

#         try:
#             WebDriverWait(driver, 60).until(
#                 lambda d: all(k not in d.page_source.lower() for k in verify_keywords)
#             )
#             logger.info("Cloudflare cleared")
#             return
#         except:
#             logger.warning("Still verifying...")

#         time.sleep(5)

#     logger.error("Cloudflare verify failed")

# --------------------------------------------------------------------------- #
#  Main fetch routine – now with optional JS guard
# --------------------------------------------------------------------------- #
def fetch_html_content(url: str, wait_time: int = 10, run_js: bool = True) -> str:
    """
    Load *url* with Selenium, optionally wait for any client‑side JavaScript
    to finish, and return the final HTML source.
    
    Enhanced for blockchain explorers like snowtrace.io, etherscan.io, etc.
    """
    driver = None
    try:
        driver = setup_chrome_driver()
        logger.info(f"🌐 Fetching URL: {url}")

        driver.set_page_load_timeout(45)  # เพิ่มจาก 30 เป็น 45 วินาที
        driver.get(url)

        # จัดการ Cloudflare protection
        _handle_cloudflare_verify(driver, url)
        
        # --------------------------------------------------- #
        # 1️⃣ Wait for the basic page load (document ready)
        # --------------------------------------------------- #
        WebDriverWait(driver, wait_time).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
        logger.debug("📄 Document readyState: complete")
         
        # --------------------------------------------------- #
        # 2️⃣ Detect if the page *uses* JavaScript
        # --------------------------------------------------- #
        has_js = False
        try:
            # any <script> tag with src or inline content?
            script_tags = driver.find_elements(By.TAG_NAME, "script")
            if script_tags:
                has_js = True
                logger.debug(f"🔍 Found {len(script_tags)} script tags")

            # or a custom flag the page could set (handy for SPAs)
            custom_flag = driver.execute_script(
                "return window.__jsReady === true;"
            )
            if custom_flag:
                has_js = True
                logger.debug("✅ Custom JS ready flag detected")
        except Exception as exc:
            logger.debug(f"Script detection failed (non‑critical): {exc}")

        # --------------------------------------------------- #
        # 3️⃣ If JavaScript is present and the caller asked for it,
        #    wait until the DOM stops changing.
        # --------------------------------------------------- #
        if run_js and has_js:
            logger.debug("⚙️ JavaScript detected – waiting for DOM to stabilise.")
            
            # สำหรับ blockchain explorers - รอให้ React/data โหลด
            if any(site in url for site in ["snowtrace.io", "etherscan.io", "bscscan.com", "solscan.io"]):
                logger.debug("🔗 Blockchain explorer detected - waiting for data...")
                
                # รอ React components render
                time.sleep(3)
                
                # ลอง scroll เพื่อ trigger lazy loading
                try:
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2)")
                    time.sleep(1)
                    driver.execute_script("window.scrollTo(0, 0)")
                    time.sleep(1)
                except:
                    pass
            
            # The guard uses *wait_time* (same value the user supplied) but you can tune it.
            _wait_for_dom_stable(driver, timeout=wait_time + 5)  # เพิ่ม buffer 5 วินาที
        else:
            logger.debug("No JavaScript detected or guard disabled – returning early.")

        # Small, final pause for any CSS‑animations that hide content until
        # the next tick. เพิ่มเป็น 1 วินาทีสำหรับ heavy SPAs
        time.sleep(1)

        html_content = driver.page_source
        content_length = len(html_content)
        logger.info(f"✅ Successfully fetched HTML from {url} (length: {content_length:,} chars)")
        
        # Validate that we got meaningful content
        if content_length < 1000:
            logger.warning(f"⚠️ Content seems too short ({content_length} chars) - may not have loaded properly")
        
        return html_content

        
    except TimeoutException:
        logger.error(f"Timeout while loading URL: {url}")
        raise HTTPException(
            status_code=408,
            detail="Timeout while loading the webpage."
        )
    except WebDriverException as exc:
        logger.error(f"WebDriver error while fetching {url}: {exc}")
        raise HTTPException(
            status_code=500,
            detail=f"WebDriver error: {str(exc)}"
        )
    except Exception as exc:
        logger.error(f"Unexpected error while fetching {url}: {exc}")
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(exc)}"
        )
    finally:
        if driver:
            driver.quit()
            

# --------------------------------------------------------------------------- #
#  End‑points
# --------------------------------------------------------------------------- #
@app.get("/", response_class=PlainTextResponse)
async def root():
    """Root endpoint – tiny help string."""
    return "Web Content Fetcher API – use GET /fetch?url=… or POST /fetch"


@app.get(
    "/fetch",
    response_class=PlainTextResponse,
    responses={
        200: {"description": "HTML source (plain text)"},
        400: {"description": "Invalid request"},
        408: {"description": "Page load timeout"},
        500: {"description": "Server error"},
    },
)
async def fetch_url(
    url: str = Query(..., description="The URL to fetch HTML content from"),
    wait_time: int = Query(
        10, ge=1, le=30, description="Maximum wait time in seconds for page load"
    ),
    return_format: str = Query(
        "text", description="Response format – 'text' or 'json'"
    ),
    run_js: bool = Query(
        True,
        description=(
            "If True (default), the endpoint will wait for JavaScript‑driven "
            "content to finish rendering before returning the HTML."
        ),
    ),
):
    """
    GET‑based fetch.
    """
    # 1️⃣ Validate URL – FastAPI’s `HttpUrl` validator is handy but we need
    #    to call it manually because the query param is just a `str`.
    try:
        validated_url = HttpUrl(url)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid URL format")

    # 2️⃣ Grab the rendered source
    html_content = fetch_html_content(
        str(validated_url), wait_time=wait_time, run_js=run_js
    )

    # 3️⃣ Return in the requested format
    if return_format.lower() == "json":
        return JSONResponse(
            content={
                "url": str(validated_url),
                "html_content": html_content,
                "content_length": len(html_content),
                "js_executed": run_js,
            }
        )
    else:
        return PlainTextResponse(content=html_content)


@app.post(
    "/fetch",
    response_class=PlainTextResponse,
    responses={
        200: {"description": "HTML source (plain text)"},
        400: {"description": "Invalid request"},
        408: {"description": "Page load timeout"},
        500: {"description": "Server error"},
    },
)
async def fetch_url_post(request: FetchRequest):
    """
    POST‑based fetch – body contains the same fields as the GET query.
    """
    html_content = fetch_html_content(
        str(request.url),
        wait_time=request.wait_time,
        run_js=request.run_js,
    )

    if request.return_format.lower() == "json":
        return JSONResponse(
            content={
                "url": str(request.url),
                "html_content": html_content,
                "content_length": len(html_content),
                "js_executed": request.run_js,
            }
        )
    else:
        return PlainTextResponse(content=html_content)


# --------------------------------------------------------------------------- #
#  Run locally (uvicorn)
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8002)