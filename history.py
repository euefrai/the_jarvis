import json
import logging
import os
from datetime import datetime
from typing import Any


class HistoryManager:
    """Gerencia o histórico persistente de comandos e respostas."""

    def __init__(self, history_path: str = "history.json") -> None:
        self.history_path = history_path
        self.entries = self._load_history()

    def _load_history(self) -> list[dict[str, Any]]:
        if not os.path.exists(self.history_path):
            return []
        try:
            with open(self.history_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
                if isinstance(data, list):
                    return data
        except Exception as exc:
            logging.warning("Falha ao carregar histórico: %s", exc)
        return []

    def save(self) -> None:
        try:
            with open(self.history_path, "w", encoding="utf-8") as handle:
                json.dump(self.entries, handle, ensure_ascii=False, indent=2)
        except Exception as exc:
            logging.warning("Falha ao salvar histórico: %s", exc)

    def add_entry(self, command: str, response: str) -> None:
        entry = {
            "timestamp": datetime.now().isoformat(),
            "command": command,
            "response": response,
        }
        self.entries.append(entry)
        self.save()

    def get_last(self, limit: int = 10) -> list[dict[str, Any]]:
        return self.entries[-limit:]

    def clear_history(self) -> None:
        self.entries = []
        self.save()
