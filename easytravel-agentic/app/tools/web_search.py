import logging
import time
from functools import lru_cache
from langchain_core.tools import tool
import httpx
from app.config import settings

logger = logging.getLogger("easytravel.web_search")


def _cache_key(query: str) -> str:
    return f"serpapi:{settings.SERPAPI_ENGINE}:{query}"


# Simple in-memory cache with TTL
_cache: dict[str, tuple[float, str]] = {}


@tool
async def web_search(query: str) -> str:
    """Search the web for travel information: destinations, attractions, food, weather, etc.
    Returns top results with titles, snippets, and links."""
    api_key = settings.SERPAPI_API_KEY
    if not api_key:
        logger.warning("SERPAPI_API_KEY not configured, returning stub")
        return (
            f"[搜索未配置] 请在 .env 中设置 SERPAPI_API_KEY\n"
            f"免费注册: https://serpapi.com/ (100次/月)\n"
            f"搜索词: {query}"
        )

    # Check cache
    if settings.WEB_SEARCH_CACHE_ENABLED:
        entry = _cache.get(_cache_key(query))
        if entry:
            cached_at, cached_val = entry
            if time.time() - cached_at < settings.WEB_SEARCH_CACHE_EXPIRE_SECONDS:
                logger.info(f"使用缓存结果: {query[:50]}")
                return cached_val

    try:
        async with httpx.AsyncClient(timeout=settings.WEB_SEARCH_TIMEOUT_MS / 1000) as client:
            resp = await client.get(
                "https://serpapi.com/search",
                params={
                    "q": query,
                    "engine": settings.SERPAPI_ENGINE,
                    "api_key": api_key,
                    "num": settings.WEB_SEARCH_TOP_K,
                    "hl": "zh-CN",
                },
            )

            if resp.status_code != 200:
                logger.error(f"SerpAPI 返回 {resp.status_code}: {resp.text[:200]}")
                return f"搜索失败: HTTP {resp.status_code}"

            data = resp.json()
            results = data.get("organic_results", [])
            if not results:
                # Try alternate key: answer_box, knowledge_graph
                if data.get("answer_box"):
                    ab = data["answer_box"]
                    return f"[直接答案]\n{ab.get('title', '')}\n{ab.get('answer', ab.get('snippet', ''))}"
                return f"未找到关于 '{query}' 的搜索结果"

            lines = []
            for i, r in enumerate(results[:settings.WEB_SEARCH_TOP_K], 1):
                title = r.get("title", "无标题")
                snippet = r.get("snippet", "")
                link = r.get("link", "")
                lines.append(f"{i}. {title}\n   {snippet}\n   URL: {link}")

            result = "\n\n".join(lines)
            logger.info(f"搜索完成: {query[:50]} → {len(results)}条结果")

            # Cache result
            if settings.WEB_SEARCH_CACHE_ENABLED:
                _cache[_cache_key(query)] = (time.time(), result)

            return result

    except httpx.TimeoutException:
        logger.error(f"SerpAPI 超时: {query[:50]}")
        return f"搜索超时: {query[:80]}..."
    except Exception as e:
        logger.error(f"搜索异常: {e}")
        return f"搜索出错: {str(e)}"
