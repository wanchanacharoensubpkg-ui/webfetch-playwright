#!/usr/bin/env python3
"""
Web Content Fetcher API with FlareSolverr
Version 2.0.0 - ใช้ FlareSolverr เพื่อข้าม Cloudflare protection

Requirements:
- FlareSolverr running on port 8191
- Run: docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest
"""

import os
import logging
from typing import Optional
from dotenv import load_dotenv
from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel, HttpUrl
import requests

# Load environment
load_dotenv()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# FastAPI app
app = FastAPI(
    title="Web Content Fetcher API (FlareSolverr)",
    description="API ที่ใหม่ FlareSolverr ในการข้าม Cloudflare protection",
    version="2.0.0",
)

# FlareSolverr configuration
FLARESOLVERR_URL = os.getenv("FLARESOLVERR_URL", "http://localhost:8191/v1")


class FetchRequest(BaseModel):
    url: HttpUrl
    max_timeout: Optional[int] = 60000  # milliseconds
    return_format: Optional[str] = "text"
    proxy: Optional[str] = None


def fetch_with_flaresolverr(
    url: str,
    max_timeout: int = 60000,
    proxy: Optional[str] = None
) -> dict:
    """
    Fetch URL using FlareSolverr.
    
    Args:
        url: URL to fetch
        max_timeout: Maximum timeout in milliseconds (default: 60000 = 60s)
        proxy: Optional proxy configuration
    
    Returns:
        dict with keys: html_content, cookies, user_agent, status
    
    Raises:
        HTTPException: If fetch fails
    """
    logger.info(f"Fetching {url} via FlareSolverr...")
    logger.info(f"  - Timeout: {max_timeout}ms ({max_timeout/1000}s)")
    logger.info(f"  - FlareSolverr: {FLARESOLVERR_URL}")
    
    payload = {
        "cmd": "request.get",
        "url": url,
        "maxTimeout": max_timeout
    }
    
    if proxy:
        payload["proxy"] = {"url": proxy}
    
    try:
        # ส่ง request ไป FlareSolverr
        # timeout = max_timeout / 1000 + 30 วินาที buffer
        timeout = (max_timeout / 1000) + 30
        
        response = requests.post(
            FLARESOLVERR_URL,
            json=payload,
            timeout=timeout
        )
        response.raise_for_status()
        
        data = response.json()
        
        # ตรวจสอบ status
        if data.get("status") != "ok":
            error_msg = data.get("message", "Unknown error")
            logger.error(f"FlareSolverr error: {error_msg}")
            raise HTTPException(
                status_code=500,
                detail=f"FlareSolverr error: {error_msg}"
            )
        
        # ดึงข้อมูล solution
        solution = data.get("solution", {})
        html_content = solution.get("response", "")
        cookies = solution.get("cookies", [])
        user_agent = solution.get("userAgent", "")
        
        logger.info(f"✓ Successfully fetched {len(html_content)} bytes")
        logger.info(f"  - Cookies: {len(cookies)} cookies")
        logger.info(f"  - User-Agent: {user_agent[:50]}...")
        
        # ตรวจสอบว่ายังติด "just a moment" อยู่หรือไม่
        if "just a moment" in html_content.lower():
            logger.warning("⚠ Content still contains 'just a moment' - may not be fully loaded")
        
        return {
            "html_content": html_content,
            "cookies": cookies,
            "user_agent": user_agent,
            "status": "ok"
        }
        
    except requests.exceptions.Timeout:
        logger.error(f"Timeout fetching {url}")
        raise HTTPException(
            status_code=408,
            detail=f"Request timeout after {timeout}s"
        )
    except requests.exceptions.ConnectionError as e:
        logger.error(f"Connection error: {e}")
        raise HTTPException(
            status_code=503,
            detail=f"Cannot connect to FlareSolverr at {FLARESOLVERR_URL}. "
                   "Is it running? Run: docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest"
        )
    except requests.exceptions.HTTPError as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(
            status_code=response.status_code,
            detail=f"FlareSolverr returned error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(e)}"
        )


@app.get("/", response_class=PlainTextResponse)
async def root():
    return (
        "Web Content Fetcher API (FlareSolverr)\n"
        "Use GET /fetch?url=... or POST /fetch\n"
        "\n"
        "Requirements:\n"
        "- FlareSolverr running on port 8191\n"
        "- Run: docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest"
    )


@app.get("/health")
async def health():
    """Check if FlareSolverr is running."""
    try:
        response = requests.get(f"{FLARESOLVERR_URL.rsplit('/', 1)[0]}/", timeout=5)
        if response.status_code == 200:
            return {"status": "ok", "flaresolverr": "running"}
    except:
        pass
    
    return {
        "status": "error",
        "flaresolverr": "not running",
        "message": f"FlareSolverr not available at {FLARESOLVERR_URL}"
    }


@app.get(
    "/fetch",
    response_class=PlainTextResponse,
    responses={
        200: {"description": "HTML content"},
        408: {"description": "Timeout"},
        503: {"description": "FlareSolverr not available"},
        500: {"description": "Server error"},
    },
)
async def fetch_url(
    url: str = Query(..., description="URL to fetch"),
    max_timeout: int = Query(
        60000, ge=5000, le=180000,
        description="Max timeout in milliseconds (5000-180000)"
    ),
    return_format: str = Query(
        "text", description="Response format: 'text' or 'json'"
    ),
    proxy: Optional[str] = Query(
        None, description="Optional proxy URL"
    ),
):
    """GET-based fetch using FlareSolverr."""
    try:
        validated_url = HttpUrl(url)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid URL format")
    
    result = fetch_with_flaresolverr(
        str(validated_url),
        max_timeout=max_timeout,
        proxy=proxy
    )
    
    if return_format.lower() == "json":
        return JSONResponse(content={
            "url": str(validated_url),
            "html_content": result["html_content"],
            "content_length": len(result["html_content"]),
            "cookies": result["cookies"],
            "user_agent": result["user_agent"],
        })
    else:
        return PlainTextResponse(content=result["html_content"])


@app.post(
    "/fetch",
    response_class=PlainTextResponse,
    responses={
        200: {"description": "HTML content"},
        408: {"description": "Timeout"},
        503: {"description": "FlareSolverr not available"},
        500: {"description": "Server error"},
    },
)
async def fetch_url_post(request: FetchRequest):
    """POST-based fetch using FlareSolverr."""
    result = fetch_with_flaresolverr(
        str(request.url),
        max_timeout=request.max_timeout,
        proxy=request.proxy
    )
    
    if request.return_format.lower() == "json":
        return JSONResponse(content={
            "url": str(request.url),
            "html_content": result["html_content"],
            "content_length": len(result["html_content"]),
            "cookies": result["cookies"],
            "user_agent": result["user_agent"],
        })
    else:
        return PlainTextResponse(content=result["html_content"])


if __name__ == "__main__":
    import uvicorn
    
    # ตรวจสอบว่า FlareSolverr รันอยู่หรือไม่
    try:
        response = requests.get(f"{FLARESOLVERR_URL.rsplit('/', 1)[0]}/", timeout=3)
        logger.info("✓ FlareSolverr is running")
    except:
        logger.error("✗ FlareSolverr is NOT running!")
        logger.error("Please start FlareSolverr first:")
        logger.error("  docker run -d -p 8191:8191 ghcr.io/flaresolverr/flaresolverr:latest")
        logger.error("")
    
    uvicorn.run(app, host="0.0.0.0", port=8005)
