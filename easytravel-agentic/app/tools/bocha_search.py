import logging
import time
from langchain_core.tools import tool
import httpx
from app.config import settings

logger = logging.getLogger("easytravel.bocha_search")

# Shared cache from web_search (same storage pattern)
_cache: dict[str, tuple[float, str]] = {}


def _cache_key(query: str) -> str:
    return f"bocha:{query}"


@tool
async def bocha_search(query: str) -> str:
    """Search the web for domestic Chinese travel info: 景点攻略, 门票价格, 开放时间, 交通指南, 美食推荐.
    Use this for China-specific queries where SerpAPI/Google may have limited coverage.
    Returns formatted results with titles, snippets, and URLs."""

    api_key = settings.BOCHA_API_KEY
    if not api_key:
        logger.warning("BOCHA_API_KEY not configured, returning stub")
        return (
            f"[博查搜索未配置] 请在 .env 中设置 BOCHA_API_KEY\n"
            f"免费注册: https://open.bochaai.com/ (个人/小团队免费)\n"
            f"搜索词: {query}"
        )

    # Check cache
    if settings.WEB_SEARCH_CACHE_ENABLED:
        entry = _cache.get(_cache_key(query))
        if entry:
            cached_at, cached_val = entry
            if time.time() - cached_at < settings.WEB_SEARCH_CACHE_EXPIRE_SECONDS:
                logger.info(f"Bocha 使用缓存: {query[:50]}")
                return cached_val

    try:
        async with httpx.AsyncClient(timeout=settings.WEB_SEARCH_TIMEOUT_MS / 1000) as client:
            resp = await client.post(
                settings.BOCHA_API_BASE,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "query": query,
                    "count": settings.WEB_SEARCH_TOP_K,
                    "freshness": "noLimit",
                    "summary": True,
                },
            )

            if resp.status_code != 200:
                logger.error(f"Bocha 返回 {resp.status_code}: {resp.text[:200]}")
                return f"博查搜索失败: HTTP {resp.status_code}"

            data = resp.json()
            web_pages = data.get("data", {}).get("webPages", {}).get("value", [])

            if not web_pages:
                # Try top-level answer if available
                if data.get("data", {}).get("answer"):
                    ans = data["data"]["answer"]
                    return f"[直接答案]\n{ans.get('title', '')}\n{ans.get('content', '')}"
                return f"博查未找到关于 '{query}' 的搜索结果"

            lines = []
            for i, r in enumerate(web_pages[:settings.WEB_SEARCH_TOP_K], 1):
                name = r.get("name", "无标题")
                snippet = r.get("summary") or r.get("snippet", "")
                url = r.get("url", "")
                site = r.get("siteName", "")
                site_str = f" [{site}]" if site else ""
                lines.append(f"{i}. {name}{site_str}\n   {snippet}\n   URL: {url}")

            result = "\n\n".join(lines)
            logger.info(f"Bocha 搜索完成: {query[:50]} → {len(web_pages)}条结果")

            if settings.WEB_SEARCH_CACHE_ENABLED:
                _cache[_cache_key(query)] = (time.time(), result)

            return result

    except httpx.TimeoutException:
        logger.error(f"Bocha 超时: {query[:50]}")
        return f"博查搜索超时: {query[:80]}..."
    except Exception as e:
        logger.error(f"博查搜索异常: {e}")
        return f"博查搜索出错: {str(e)}"
