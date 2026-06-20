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

    options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    )

    driver = uc.Chrome(
        options=options,
        version_main=148   # 👈 ตรงกับ Chrome ของเครื่อง
    )

    # stealth javascript
    driver.execute_script("""
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined})
    """)

    driver.execute_script("""
        window.navigator.chrome = {
            runtime: {}
        }
    """)

    driver.execute_script("""
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US','en']
        })
    """)

    driver.execute_script("""
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1,2,3,4,5]
        })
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

    if "solscan.io" not in url :
        return

    verify_keywords = [
        "verify you are human",
        "checking your browser",
        "cloudflare"
    ]

    for attempt in range(4):

        html = driver.page_source.lower()

        if not any(k in html for k in verify_keywords):
            logger.info("Verify passed")
            return

        logger.info(f"Cloudflare verify detected (try {attempt+1})")

        time.sleep(5)

        try:
            driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight)"
            )
            time.sleep(1)
            driver.execute_script("window.scrollTo(0,0)")
        except:
            pass

        driver.refresh()

        try:
            WebDriverWait(driver, 20).until(
                lambda d: d.execute_script(
                    "return document.readyState"
                ) == "complete"
            )
            # รอ Cloudflare verify
            WebDriverWait(driver, 30).until(
                lambda d: "just a moment" not in d.page_source.lower()
    )
        except:
            pass

        time.sleep(3)

    logger.warning("Verify still present")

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
    """
    driver = None
    try:
        driver = setup_chrome_driver()
        logger.info(f"Fetching URL: {url}")

        driver.set_page_load_timeout(30)
        driver.get(url)

        _handle_cloudflare_verify(driver, url)
        # --------------------------------------------------- #
        # 1️⃣ Wait for the basic page load (document ready)
        # --------------------------------------------------- #
        WebDriverWait(driver, wait_time).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )
         
        # --------------------------------------------------- #
        # 2️⃣ Detect if the page *uses* JavaScript
        # --------------------------------------------------- #
        has_js = False
        try:
            # any <script> tag with src or inline content?
            script_tags = driver.find_elements(By.TAG_NAME, "script")
            if script_tags:
                has_js = True

            # or a custom flag the page could set (handy for SPAs)
            custom_flag = driver.execute_script(
                "return window.__jsReady === true;"
            )
            if custom_flag:
                has_js = True
        except Exception as exc:
            logger.debug(f"Script detection failed (non‑critical): {exc}")

        # --------------------------------------------------- #
        # 3️⃣ If JavaScript is present and the caller asked for it,
        #    wait until the DOM stops changing.
        # --------------------------------------------------- #
        if run_js and has_js:
            logger.debug("JavaScript detected – waiting for DOM to stabilise.")
            # The guard uses *wait_time* (same value the user supplied) but you can tune it.
            _wait_for_dom_stable(driver, timeout=wait_time)
        else:
            logger.debug("No JavaScript detected or guard disabled – returning early.")

        # Small, final pause for any CSS‑animations that hide content until
        # the next tick.  0.5 s is practically invisible to the API client.
        time.sleep(0.5)

        html_content = driver.page_source
        logger.info(f"Successfully fetched HTML from {url} (len={len(html_content)})")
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

    uvicorn.run(app, host="0.0.0.0", port=8003)