import os

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = lambda *args, **kwargs: None

load_dotenv()

# Chaves de API e configurações de caminho
SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
UPDATE_CHECK_URL = os.getenv("UPDATE_CHECK_URL", "")
HISTORY_PATH = os.getenv("HISTORY_PATH", "history.json")
BACKUP_FOLDER = os.getenv("BACKUP_FOLDER", ".")

APP_PATHS = {
    "calculadora": "calc.exe" if os.name == "nt" else "gnome-calculator",
    "chrome": "chrome" if os.name == "nt" else "google-chrome",
    "notepad": "notepad.exe" if os.name == "nt" else "gedit",
    "vscode": "code",
    "explorer": "explorer.exe" if os.name == "nt" else "nautilus",
}

WHITELIST_APPS = [
    "calc.exe",
    "chrome",
    "chrome.exe",
    "notepad.exe",
    "code",
    "explorer.exe",
    "gnome-calculator",
    "google-chrome",
    "gedit",
    "nautilus",
]

LOG_FILE = "juh_ai.log"
