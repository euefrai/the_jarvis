import hashlib
import logging
import time

import psutil

try:
    import requests
except ImportError:  # pragma: no cover
    requests = None


class ResourceMonitor:
    """Monitora recursos do sistema e dispara alertas."""

    def __init__(self, juh, backup_manager, update_url: str = "") -> None:
        self.juh = juh
        self.backup_manager = backup_manager
        self.update_url = update_url
        self._cpu_alert_sent = False
        self._ram_alert_sent = False
        self._last_update_hash = ""

    def start(self) -> None:
        self.backup_manager.perform_backup()
        while True:
            try:
                self._check_resources()
                self._check_updates()
                self.backup_manager.perform_backup()
            except Exception as exc:
                logging.warning("Erro no monitor de recursos: %s", exc)
            time.sleep(60)

    def _check_resources(self) -> None:
        cpu_usage = psutil.cpu_percent(interval=1)
        ram_usage = psutil.virtual_memory().percent

        if cpu_usage > 80 and not self._cpu_alert_sent:
            self.juh.speak(f"Atenção: CPU acima de 80%, atualmente em {cpu_usage:.0f}%.")
            self._cpu_alert_sent = True
        elif cpu_usage <= 80:
            self._cpu_alert_sent = False

        if ram_usage > 90 and not self._ram_alert_sent:
            self.juh.speak(f"Atenção: memória RAM acima de 90%, atualmente em {ram_usage:.0f}%.")
            self._ram_alert_sent = True
        elif ram_usage <= 90:
            self._ram_alert_sent = False

    def _check_updates(self) -> None:
        if not self.update_url or requests is None:
            return
        try:
            response = requests.get(self.update_url, timeout=10)
            response.raise_for_status()
            digest = hashlib.sha256(response.content).hexdigest()
            if self._last_update_hash and digest != self._last_update_hash:
                self.juh.speak("Nova atualização disponível para Juh.")
            self._last_update_hash = digest
        except Exception as exc:
            logging.warning("Falha ao verificar atualizações: %s", exc)
