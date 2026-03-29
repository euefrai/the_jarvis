import logging
import os
import platform
import shutil
import subprocess
from typing import Any

import psutil

try:
    import wmi
except ImportError:  # pragma: no cover
    wmi = None


class SystemController:
    """Controle de aplicativos e inventário de software."""

    def __init__(self, app_paths: dict[str, str] | None = None, whitelist: list[str] | None = None) -> None:
        self.app_paths = app_paths or {}
        self.whitelist = {item.lower() for item in (whitelist or [])}
        self.os_name = platform.system()

    def open_app(self, app_name: str) -> bool:
        app_key = app_name.strip().lower()
        if app_key in self.app_paths:
            path = self.app_paths[app_key]
        else:
            path = app_name.strip()

        resolved_path = path.strip().lower()
        if app_key not in self.whitelist and resolved_path not in self.whitelist:
            logging.warning("Aplicativo não autorizado na whitelist: %s", app_name)
            return False

        logging.info("Tentando abrir app '%s' via '%s'", app_name, path)

        if os.path.isabs(path) and os.path.isfile(path):
            try:
                if self.os_name == "Windows":
                    os.startfile(path)
                elif self.os_name == "Darwin":
                    subprocess.Popen(["open", path])
                else:
                    subprocess.Popen([path])
                return True
            except Exception as exc:
                logging.warning("Falha ao abrir caminho direto: %s", exc)
                return False

        if shutil.which(path):
            try:
                if self.os_name == "Darwin":
                    subprocess.Popen(["open", "-a", path])
                else:
                    subprocess.Popen([path])
                return True
            except Exception as exc:
                logging.warning("Falha ao abrir app '%s': %s", path, exc)
                return False

        logging.warning("App não encontrado ou path inválido: %s", path)
        return False

    def list_installed_apps(self) -> str:
        apps: set[str] = set()
        if self.os_name == "Windows" and wmi:
            try:
                c = wmi.WMI()
                for item in c.Win32_Product():
                    if item.Name:
                        apps.add(item.Name)
            except Exception as exc:
                logging.warning("WMI falhou ao listar apps: %s", exc)
        if not apps:
            for proc in psutil.process_iter(attrs=["name"]):
                name = proc.info.get("name")
                if name:
                    apps.add(name)
        if self.app_paths:
            apps.update(self.app_paths.keys())
        if not apps:
            return "Nenhum aplicativo detectado."
        sample = sorted(list(apps))[:20]
        return "Aplicativos detectados: " + ", ".join(sample)
