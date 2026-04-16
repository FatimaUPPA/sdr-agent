"""tools/scraper.py — Fetch and clean text from company websites and NewsAPI."""

import os
import httpx
from bs4 import BeautifulSoup
from typing import Optional


def fetch_website_text(url: str, max_chars: int = 4000) -> str:
    """Fetch the homepage of a company and return cleaned text."""
    if not url.startswith("http"):
        url = "https://" + url
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; SDRAgent/1.0)"}
        response = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        # Remove nav, footer, scripts, styles
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator=" ", strip=True)
        # Collapse whitespace
        text = " ".join(text.split())
        return text[:max_chars]

    except Exception as e:
        return f"[Website fetch failed: {e}]"


def fetch_news(company_name: str, max_articles: int = 3) -> str:
    """Fetch recent news about a company using NewsAPI."""
    api_key = os.getenv("NEWSAPI_KEY")
    if not api_key:
        return "[NewsAPI key not set — skipping news context]"

    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": f'"{company_name}"',
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": max_articles,
            "apiKey": api_key,
        }
        response = httpx.get(url, params=params, timeout=10)
        response.raise_for_status()
        articles = response.json().get("articles", [])

        if not articles:
            return f"[No recent news found for {company_name}]"

        snippets = []
        for a in articles:
            title = a.get("title", "")
            desc = a.get("description", "")
            date = a.get("publishedAt", "")[:10]
            snippets.append(f"[{date}] {title}. {desc}")

        return "\n".join(snippets)

    except Exception as e:
        return f"[News fetch failed: {e}]"


def build_raw_context(company_name: str, website_url: Optional[str] = None) -> str:
    """Combine website text and news into a single context string for the LLM."""
    parts = []

    if website_url:
        website_text = fetch_website_text(website_url)
        parts.append(f"=== WEBSITE CONTENT ===\n{website_text}")

    news_text = fetch_news(company_name)
    parts.append(f"=== RECENT NEWS ===\n{news_text}")

    return "\n\n".join(parts)
