import logging
from langchain_core.tools import tool
import httpx

logger = logging.getLogger("easytravel.scraper")

# Jina Reader — free, no API key, returns clean markdown
JINA_READER_URL = "https://r.jina.ai"


@tool
async def scrape_webpage(url: str) -> str:
    """Scrape a webpage for detailed travel info (tickets, hours, tips, guides).
    Uses Jina Reader (free) to extract clean, LLM-friendly content."""

    # --- Strategy 1: Jina Reader (free, handles JS, returns markdown) ---
    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True) as client:
            resp = await client.get(
                f"{JINA_READER_URL}/{url}",
                headers={
                    "Accept": "text/markdown",
                    "X-Return-Format": "markdown",
                },
            )
            if resp.status_code == 200 and resp.text.strip():
                content = resp.text
                logger.info(f"Jina Reader 抓取成功: {url[:60]} → {len(content)}字符")
                # Truncate to manage LLM context
                if len(content) > 6000:
                    content = content[:6000] + "\n\n[... 内容过长已截断]"
                return content
            else:
                logger.warning(f"Jina Reader {resp.status_code}, 回退直接请求")
    except Exception as e:
        logger.warning(f"Jina Reader 失败: {e}, 回退直接请求")

    # --- Strategy 2: Direct httpx fetch ---
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            headers = {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                # Strip HTML tags with a simple approach
                text = _strip_html(resp.text)
                logger.info(f"直接抓取成功: {url[:60]} → {len(text)}字符")
                if len(text) > 6000:
                    text = text[:6000] + "\n\n[... 内容过长已截断]"
                return f"网页内容:\n{text}"
            return f"抓取失败: HTTP {resp.status_code}"
    except Exception as e:
        logger.error(f"抓取异常: {e}")
        return f"抓取出错: {str(e)}"


def _strip_html(html: str) -> str:
    """Remove HTML tags and extract readable text."""
    import re
    # Remove scripts, styles, head
    html = re.sub(r'<(script|style|head|nav|footer)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Replace common block elements with newlines
    html = re.sub(r'</?(div|p|br|h[1-6]|li|tr|article|section)[^>]*>', '\n', html, flags=re.IGNORECASE)
    # Remove remaining tags
    html = re.sub(r'<[^>]+>', '', html)
    # Decode HTML entities
    html = html.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    # Collapse whitespace
    html = re.sub(r'[ \t]+', ' ', html)
    html = re.sub(r'\n{3,}', '\n\n', html)
    return html.strip()
