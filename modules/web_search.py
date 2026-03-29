import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus

try:
    from serpapi import GoogleSearch
except ImportError:  # pragma: no cover
    GoogleSearch = None


class WebSearch:
    """Pesquisa na internet usando SerpAPI ou scraping simples."""

    def __init__(self, serpapi_key: str = ""):
        self.serpapi_key = serpapi_key
        self.user_agent = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
        self.headers = {"User-Agent": self.user_agent}
        self.timeout = 15

    def search(self, query: str) -> dict:
        logging.info("WebSearch: pesquisa por '%s'", query)
        if self.serpapi_key and GoogleSearch:
            try:
                return self._search_serpapi(query)
            except Exception as exc:
                logging.warning("SerpAPI falhou: %s", exc)
        try:
            return self._search_duckduckgo(query)
        except Exception as exc:
            logging.exception("Erro na pesquisa web: %s", exc)
            return {"source": "Erro", "query": query, "results": []}

    def _search_serpapi(self, query: str) -> dict:
        search = GoogleSearch({
            "engine": "google",
            "q": query,
            "api_key": self.serpapi_key,
            "num": 5,
        })
        result = search.get_dict()
        answers = []
        if result.get("organic_results"):
            for item in result.get("organic_results", [])[:5]:
                title = item.get("title", "Sem título")
                snippet = item.get("snippet", "")
                link = item.get("link", "")
                answers.append({"title": title, "snippet": snippet, "link": link})
        return {
            "source": "SerpAPI",
            "query": query,
            "results": answers,
        }

    def _search_duckduckgo(self, query: str) -> dict:
        endpoint = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        try:
            response = requests.get(endpoint, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
        except requests.RequestException as exc:
            logging.warning("DuckDuckGo request falhou: %s", exc)
            return {"source": "DuckDuckGo Erro", "query": query, "results": []}
        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        for item in soup.select("a.result__a")[:5]:
            title = item.get_text(strip=True)
            href = item.get("href", "")
            snippet = ""
            parent = item.find_parent("div")
            if parent:
                snippet_tag = parent.select_one("a.result__snippet, div.result__snippet")
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
            results.append({"title": title, "snippet": snippet, "link": href})

        if not results:
            for item in soup.select("div.result")[:5]:
                title_tag = item.select_one("a.result__a")
                snippet_tag = item.select_one("a.result__snippet, div.result__snippet")
                if title_tag:
                    results.append(
                        {
                            "title": title_tag.get_text(strip=True),
                            "snippet": snippet_tag.get_text(strip=True) if snippet_tag else "",
                            "link": title_tag.get("href", ""),
                        }
                    )
        return {
            "source": "DuckDuckGo Scraping",
            "query": query,
            "results": results,
        }
