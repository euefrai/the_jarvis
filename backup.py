import glob
import logging
import os
import zipfile
from datetime import datetime


class BackupManager:
    """Gera backups semanais de configuração e histórico."""

    def __init__(self, config_path: str = "config.py", history_path: str = "history.json", backup_folder: str = ".") -> None:
        self.config_path = config_path
        self.history_path = history_path
        self.backup_folder = backup_folder
        os.makedirs(self.backup_folder, exist_ok=True)

    def perform_backup(self) -> None:
        try:
            if self._needs_backup():
                self._create_backup()
        except Exception as exc:
            logging.warning("Falha ao executar backup: %s", exc)

    def _needs_backup(self) -> bool:
        pattern = os.path.join(self.backup_folder, "backup_juh_*.zip")
        archives = glob.glob(pattern)
        if not archives:
            return True
        latest = max(archives, key=os.path.getmtime)
        modified = datetime.fromtimestamp(os.path.getmtime(latest))
        return (datetime.now() - modified).days >= 7

    def _create_backup(self) -> None:
        timestamp = datetime.now().strftime("%Y%m%d")
        backup_name = os.path.join(self.backup_folder, f"backup_juh_{timestamp}.zip")
        with zipfile.ZipFile(backup_name, "w", zipfile.ZIP_DEFLATED) as archive:
            if os.path.exists(self.config_path):
                archive.write(self.config_path, os.path.basename(self.config_path))
            if os.path.exists(self.history_path):
                archive.write(self.history_path, os.path.basename(self.history_path))
            env_path = ".env"
            if os.path.exists(env_path):
                archive.write(env_path, os.path.basename(env_path))
        logging.info("Backup automático criado: %s", backup_name)
