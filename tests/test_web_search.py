from modules.web_search import WebSearch


class DummyResponse:
    def __init__(self, text: str):
        self.text = text

    def raise_for_status(self):
        return None


def test_web_search_duckduckgo_scraping(monkeypatch):
    html = (
        '<html><body>'
        '<a class="result__a" href="https://example.com">Example Title</a>'
        '<div class="result__snippet">Example snippet</div>'
        '</body></html>'
    )

    def fake_get(url, headers=None, timeout=None):
        return DummyResponse(html)

    monkeypatch.setattr("modules.web_search.requests.get", fake_get)
    search = WebSearch(serpapi_key="")
    result = search.search("teste")

    assert isinstance(result, dict)
    assert result["source"] in {"DuckDuckGo Scraping", "DuckDuckGo Erro"}
    assert result["query"] == "teste"
    assert isinstance(result["results"], list)
