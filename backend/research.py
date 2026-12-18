from typing import Dict, List
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS


def web_search(query: str, max_results: int = 5) -> List[Dict[str, str]]:
    """Search the web using DuckDuckGo and return title, href, and snippet."""
    results: List[Dict[str, str]] = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            results.append(
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                }
            )
    return results


def fetch_webpage(url: str, max_chars: int = 5000) -> str:
    """Fetch and extract clean text from a webpage."""
    resp = requests.get(
        url,
        timeout=10,
        headers={"User-Agent": "Mozilla/5.0 (compatible; PersonalAIAssistant/1.0)"},
    )
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = " ".join(soup.get_text(separator=" ").split())
    return text[:max_chars]


def image_search(query: str, max_results: int = 4) -> List[Dict[str, str]]:
    """Search for relevant images using DuckDuckGo and return title and image URL."""
    results: List[Dict[str, str]] = []
    with DDGS() as ddgs:
        for r in ddgs.images(query, max_results=max_results * 2):
            url = r.get("image", "")
            if url:
                results.append({"title": r.get("title", "Image"), "image_url": url})
            if len(results) >= max_results:
                break
    return results
