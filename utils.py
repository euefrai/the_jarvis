import hashlib
import logging
import platform
import re
from datetime import datetime
from urllib.parse import quote_plus

try:
    import feedparser
except ImportError:  # pragma: no cover
    feedparser = None

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None

try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
except Exception:  # pragma: no cover
    AudioUtilities = None
    IAudioEndpointVolume = None
    CLSCTX_ALL = None
    cast = None

try:
    from PIL import ImageGrab
except ImportError:  # pragma: no cover
    ImageGrab = None

import ast


def current_time() -> str:
    return datetime.now().strftime("%H:%M:%S")


def current_date() -> str:
    return datetime.now().strftime("%d/%m/%Y")


def get_weather(city: str) -> str:
    if requests is None:
        logging.warning("Biblioteca requests não disponível para clima")
        return "Não é possível consultar o clima sem requests."
    try:
        city_clean = quote_plus(city.strip())
        endpoint = f"https://wttr.in/{city_clean}?format=j1"
        response = requests.get(endpoint, timeout=10)
        response.raise_for_status()
        data = response.json()
        current = data["current_condition"][0]
        condition = current.get("weatherDesc", [{}])[0].get("value", "Sem descrição")
        temp_c = current.get("temp_C", "?")
        feels_like = current.get("FeelsLikeC", "?")
        humidity = current.get("humidity", "?")
        return (
            f"Clima em {city.strip()}: {condition}, temperatura {temp_c}°C, sensação {feels_like}°C, "
            f"umidade {humidity}%"
        )
    except Exception as exc:
        logging.warning("Falha ao obter clima para %s: %s", city, exc)
        return "Não foi possível obter o clima agora."


def fetch_news(max_items: int = 5) -> list[str]:
    if feedparser is None:
        logging.warning("Biblioteca feedparser não disponível para notícias")
        return []
    feed_url = "https://feeds.bbci.co.uk/news/rss.xml"
    try:
        feed = feedparser.parse(feed_url)
        headlines = []
        for entry in feed.entries[:max_items]:
            title = entry.get("title")
            if title:
                headlines.append(title)
        return headlines
    except Exception as exc:
        logging.warning("Falha ao buscar notícias: %s", exc)
        return []


def safe_eval(expression: str) -> float:
    expression = expression.strip()
    if not expression:
        raise ValueError("Expressão vazia")
    node = ast.parse(expression, mode="eval")

    def _eval(node):
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Constante inválida")
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = _eval(node.operand)
            return +value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp):
            left = _eval(node.left)
            right = _eval(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.FloorDiv):
                return left // right
            if isinstance(node.op, ast.Mod):
                return left % right
            if isinstance(node.op, ast.Pow):
                return left ** right
        raise ValueError("Expressão não permitida")

    return _eval(node)


def take_screenshot(output_path: str) -> str | None:
    if ImageGrab is None:
        logging.warning("Pillow não disponível para captura de tela")
        return None
    try:
        screenshot = ImageGrab.grab()
        screenshot.save(output_path, "PNG")
        return output_path
    except Exception as exc:
        logging.warning("Falha ao capturar screenshot: %s", exc)
        return None


def set_volume_percent(percent: int) -> str:
    if platform.system() != "Windows":
        return "Controle de volume disponível apenas no Windows."
    if AudioUtilities is None or IAudioEndpointVolume is None or cast is None:
        return "Controle de volume não disponível: pycaw ou comtypes ausente."
    try:
        devices = AudioUtilities.GetSpeakers()
        interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        volume = cast(interface, POINTER(IAudioEndpointVolume))
        scalar = max(0.0, min(1.0, percent / 100.0))
        volume.SetMasterVolumeLevelScalar(scalar, None)
        return f"Volume ajustado para {int(scalar * 100)}%."
    except Exception as exc:
        logging.warning("Falha ao ajustar volume: %s", exc)
        return "Não foi possível ajustar o volume."


def open_spotify_search(query: str) -> str:
    search_url = f"https://open.spotify.com/search/{quote_plus(query)}"
    try:
        import webbrowser

        webbrowser.open_new_tab(search_url)
    except Exception as exc:
        logging.warning("Falha ao abrir Spotify: %s", exc)
    return search_url
