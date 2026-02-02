"""
Research tools for agent information gathering.

These tools allow the agent to:
- Search the web for current information
- Fetch and analyze news articles
- Get market-related data from external sources

Research is crucial for making informed trading decisions
on prediction markets where current events drive prices.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import quote_plus

import httpx

from src.agent.tools.base import BaseTool, ToolResult
from src.config import settings

logger = logging.getLogger(__name__)


class WebSearchTool(BaseTool):
    """
    Search the web for current information.

    Uses DuckDuckGo HTML search for general queries.
    Useful for researching market topics, current events,
    and gathering context for trading decisions.
    """

    name = "web_search"
    description = (
        "Search the web for current information using DuckDuckGo. "
        "Use this to research market topics, verify claims, "
        "or gather context about prediction market questions. "
        "Returns titles, snippets, and URLs of top results."
    )
    category = "research"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query - be specific for better results"
                },
                "num_results": {
                    "type": "integer",
                    "description": "Number of results to return (max 10)",
                    "default": 5
                }
            },
            "required": ["query"]
        }

    async def execute(self, query: str, num_results: int = 5) -> ToolResult:
        num_results = min(num_results, 10)

        try:
            # Use DuckDuckGo HTML search
            url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (compatible; PolyBot/1.0)"
                    },
                    follow_redirects=True
                )

                if response.status_code != 200:
                    return ToolResult(
                        success=False,
                        error=f"Search failed with status {response.status_code}"
                    )

                # Parse results from HTML (simple extraction)
                html = response.text
                results = self._parse_ddg_results(html, num_results)

                if not results:
                    return ToolResult(
                        success=True,
                        data=f"No results found for '{query}'"
                    )

                formatted = []
                for i, r in enumerate(results, 1):
                    formatted.append(
                        f"{i}. **{r['title']}**\n"
                        f"   {r['snippet']}\n"
                        f"   URL: {r['url']}"
                    )

                return ToolResult(
                    success=True,
                    data=f"Search results for '{query}':\n\n" + "\n\n".join(formatted)
                )

        except httpx.TimeoutException:
            return ToolResult(success=False, error="Search request timed out")
        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return ToolResult(success=False, error=str(e))

    def _parse_ddg_results(self, html: str, limit: int) -> list[dict]:
        """Parse DuckDuckGo HTML results."""
        results = []

        # Simple regex-free parsing
        # Look for result divs
        parts = html.split('class="result__body"')

        for part in parts[1:limit+1]:
            try:
                # Extract title
                title_start = part.find('class="result__a"')
                if title_start == -1:
                    continue
                title_start = part.find('>', title_start) + 1
                title_end = part.find('</a>', title_start)
                title = part[title_start:title_end].strip()
                # Clean HTML entities
                title = title.replace('&amp;', '&').replace('&quot;', '"')
                title = title.replace('&lt;', '<').replace('&gt;', '>')

                # Extract URL
                url_start = part.find('href="', part.find('result__url')) + 6
                url_end = part.find('"', url_start)
                url = part[url_start:url_end]
                if url.startswith('//'):
                    url = 'https:' + url

                # Extract snippet
                snippet_start = part.find('class="result__snippet"')
                if snippet_start != -1:
                    snippet_start = part.find('>', snippet_start) + 1
                    snippet_end = part.find('</a>', snippet_start)
                    snippet = part[snippet_start:snippet_end].strip()
                    snippet = snippet.replace('&amp;', '&').replace('&quot;', '"')
                    snippet = snippet.replace('<b>', '').replace('</b>', '')
                else:
                    snippet = ""

                if title and url:
                    results.append({
                        "title": title[:200],
                        "url": url,
                        "snippet": snippet[:300]
                    })

            except Exception:
                continue

        return results


class FetchWebPageTool(BaseTool):
    """
    Fetch and extract text content from a web page.

    Use this to read articles, press releases, or other
    web content that might inform trading decisions.
    """

    name = "fetch_webpage"
    description = (
        "Fetch and extract the main text content from a web page URL. "
        "Use this to read articles, press releases, or documentation. "
        "Returns cleaned text content without HTML tags."
    )
    category = "research"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "Full URL to fetch (must start with http:// or https://)"
                },
                "max_length": {
                    "type": "integer",
                    "description": "Maximum characters to return",
                    "default": 5000
                }
            },
            "required": ["url"]
        }

    async def execute(self, url: str, max_length: int = 5000) -> ToolResult:
        if not url.startswith(('http://', 'https://')):
            return ToolResult(
                success=False,
                error="URL must start with http:// or https://"
            )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (compatible; PolyBot/1.0)"
                    },
                    follow_redirects=True
                )

                if response.status_code != 200:
                    return ToolResult(
                        success=False,
                        error=f"Request failed with status {response.status_code}"
                    )

                content_type = response.headers.get('content-type', '')
                if 'text/html' not in content_type and 'application/json' not in content_type:
                    return ToolResult(
                        success=False,
                        error=f"Unsupported content type: {content_type}"
                    )

                if 'application/json' in content_type:
                    # Return JSON directly
                    text = response.text[:max_length]
                    return ToolResult(
                        success=True,
                        data=f"JSON content from {url}:\n\n```json\n{text}\n```"
                    )

                # Extract text from HTML
                html = response.text
                text = self._extract_text(html)
                text = text[:max_length]

                if not text.strip():
                    return ToolResult(
                        success=True,
                        data=f"Page at {url} appears to be empty or heavily scripted"
                    )

                return ToolResult(
                    success=True,
                    data=f"Content from {url}:\n\n{text}"
                )

        except httpx.TimeoutException:
            return ToolResult(success=False, error="Request timed out")
        except Exception as e:
            logger.error(f"Failed to fetch webpage: {e}")
            return ToolResult(success=False, error=str(e))

    def _extract_text(self, html: str) -> str:
        """Extract readable text from HTML."""
        # Remove script and style tags
        import re
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<head[^>]*>.*?</head>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<nav[^>]*>.*?</nav>', '', html, flags=re.DOTALL | re.IGNORECASE)
        html = re.sub(r'<footer[^>]*>.*?</footer>', '', html, flags=re.DOTALL | re.IGNORECASE)

        # Convert some tags to text
        html = re.sub(r'<br\s*/?>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'<p[^>]*>', '\n\n', html, flags=re.IGNORECASE)
        html = re.sub(r'<h[1-6][^>]*>', '\n\n## ', html, flags=re.IGNORECASE)
        html = re.sub(r'</h[1-6]>', '\n', html, flags=re.IGNORECASE)
        html = re.sub(r'<li[^>]*>', '\n- ', html, flags=re.IGNORECASE)

        # Remove all other tags
        html = re.sub(r'<[^>]+>', '', html)

        # Decode entities
        html = html.replace('&nbsp;', ' ')
        html = html.replace('&amp;', '&')
        html = html.replace('&lt;', '<')
        html = html.replace('&gt;', '>')
        html = html.replace('&quot;', '"')
        html = html.replace('&#39;', "'")

        # Clean up whitespace
        lines = []
        for line in html.split('\n'):
            line = ' '.join(line.split())
            if line:
                lines.append(line)

        return '\n'.join(lines)


class GetNewsTool(BaseTool):
    """
    Get recent news articles on a topic.

    Uses NewsAPI if configured, otherwise falls back to
    web search for news sites.
    """

    name = "get_news"
    description = (
        "Get recent news articles about a topic. "
        "Use this to stay informed about events that might "
        "affect prediction market outcomes. Returns headlines, "
        "sources, and publication dates."
    )
    category = "research"

    def __init__(self, news_api_key: Optional[str] = None):
        super().__init__()
        self._api_key = news_api_key or getattr(settings, 'news_api_key', None)

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "topic": {
                    "type": "string",
                    "description": "Topic to search for news about"
                },
                "days_back": {
                    "type": "integer",
                    "description": "How many days back to search",
                    "default": 7
                },
                "num_articles": {
                    "type": "integer",
                    "description": "Number of articles to return",
                    "default": 5
                }
            },
            "required": ["topic"]
        }

    async def execute(
        self, topic: str, days_back: int = 7, num_articles: int = 5
    ) -> ToolResult:
        num_articles = min(num_articles, 20)
        days_back = min(days_back, 30)

        # Try NewsAPI if configured
        if self._api_key:
            return await self._fetch_from_newsapi(topic, days_back, num_articles)

        # Fallback to web search for news
        return await self._fetch_via_search(topic, num_articles)

    async def _fetch_from_newsapi(
        self, topic: str, days_back: int, num_articles: int
    ) -> ToolResult:
        """Fetch news from NewsAPI.org."""
        try:
            from_date = (datetime.utcnow() - timedelta(days=days_back)).strftime('%Y-%m-%d')

            url = (
                f"https://newsapi.org/v2/everything?"
                f"q={quote_plus(topic)}&"
                f"from={from_date}&"
                f"sortBy=relevancy&"
                f"pageSize={num_articles}&"
                f"apiKey={self._api_key}"
            )

            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url)

                if response.status_code != 200:
                    logger.warning(f"NewsAPI returned {response.status_code}")
                    return await self._fetch_via_search(topic, num_articles)

                data = response.json()
                articles = data.get('articles', [])

                if not articles:
                    return ToolResult(
                        success=True,
                        data=f"No recent news found about '{topic}'"
                    )

                formatted = []
                for i, article in enumerate(articles[:num_articles], 1):
                    pub_date = article.get('publishedAt', '')[:10]
                    formatted.append(
                        f"{i}. **{article.get('title', 'No title')}**\n"
                        f"   Source: {article.get('source', {}).get('name', 'Unknown')}\n"
                        f"   Date: {pub_date}\n"
                        f"   {article.get('description', '')[:200]}\n"
                        f"   URL: {article.get('url', '')}"
                    )

                return ToolResult(
                    success=True,
                    data=f"Recent news about '{topic}':\n\n" + "\n\n".join(formatted)
                )

        except Exception as e:
            logger.error(f"NewsAPI fetch failed: {e}")
            return await self._fetch_via_search(topic, num_articles)

    async def _fetch_via_search(self, topic: str, num_articles: int) -> ToolResult:
        """Fallback: search for news using web search."""
        search_tool = WebSearchTool()
        query = f"{topic} news {datetime.utcnow().year}"

        result = await search_tool.execute(query, num_results=num_articles)

        if result.success:
            return ToolResult(
                success=True,
                data=f"News search results (via web search):\n\n{result.data}"
            )
        return result


class GetCurrentDateTimeTool(BaseTool):
    """
    Get the current date and time.

    Useful for the agent to understand temporal context
    when evaluating prediction markets with deadlines.
    """

    name = "get_datetime"
    description = (
        "Get the current date and time in UTC. "
        "Useful for understanding how much time remains "
        "before a market's resolution date."
    )
    category = "research"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {},
        }

    async def execute(self) -> ToolResult:
        now = datetime.utcnow()

        return ToolResult(
            success=True,
            data=(
                f"**Current Date/Time (UTC)**\n"
                f"  Date: {now.strftime('%Y-%m-%d')}\n"
                f"  Time: {now.strftime('%H:%M:%S')}\n"
                f"  Day of Week: {now.strftime('%A')}\n"
                f"  ISO: {now.isoformat()}Z"
            )
        )


class CalculateTool(BaseTool):
    """
    Perform mathematical calculations.

    Use for position sizing, P&L calculations, probability
    estimates, and other numerical analysis.
    """

    name = "calculate"
    description = (
        "Perform mathematical calculations. Supports basic arithmetic, "
        "percentages, and common functions like sqrt, abs, round. "
        "Use for position sizing, P&L, or probability calculations."
    )
    category = "research"

    @property
    def parameters(self) -> dict:
        return {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": (
                        "Mathematical expression to evaluate. "
                        "Supports: +, -, *, /, **, %, sqrt(), abs(), round(), min(), max()"
                    )
                }
            },
            "required": ["expression"]
        }

    async def execute(self, expression: str) -> ToolResult:
        import math

        # Allowed functions and constants
        safe_dict = {
            "sqrt": math.sqrt,
            "abs": abs,
            "round": round,
            "min": min,
            "max": max,
            "pow": pow,
            "sum": sum,
            "pi": math.pi,
            "e": math.e,
            "log": math.log,
            "log10": math.log10,
            "exp": math.exp,
            "floor": math.floor,
            "ceil": math.ceil,
        }

        # Sanitize expression
        allowed_chars = set("0123456789.+-*/()%, ")
        allowed_words = set(safe_dict.keys())

        # Check for disallowed content
        clean_expr = expression
        for word in allowed_words:
            clean_expr = clean_expr.replace(word, "")

        for char in clean_expr:
            if char not in allowed_chars and not char.isalpha():
                return ToolResult(
                    success=False,
                    error=f"Invalid character in expression: '{char}'"
                )

        try:
            # Evaluate safely
            result = eval(expression, {"__builtins__": {}}, safe_dict)

            # Format result
            if isinstance(result, float):
                if result == int(result):
                    result_str = str(int(result))
                else:
                    result_str = f"{result:.6f}".rstrip('0').rstrip('.')
            else:
                result_str = str(result)

            return ToolResult(
                success=True,
                data=f"{expression} = **{result_str}**"
            )

        except ZeroDivisionError:
            return ToolResult(success=False, error="Division by zero")
        except Exception as e:
            return ToolResult(success=False, error=f"Calculation error: {e}")


def create_research_tools(news_api_key: Optional[str] = None) -> list[BaseTool]:
    """Create all research tools."""
    return [
        WebSearchTool(),
        FetchWebPageTool(),
        GetNewsTool(news_api_key),
        GetCurrentDateTimeTool(),
        CalculateTool(),
    ]
