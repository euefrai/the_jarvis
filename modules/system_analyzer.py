import datetime
import logging
import os

import matplotlib
import matplotlib.pyplot as plt
import psutil

matplotlib.use("Agg")


class SystemAnalyzer:
    """Análise de hardware e geração de relatórios."""

    def __init__(self) -> None:
        self.report_folder = os.path.abspath(os.getcwd())

    def analyze_system(self) -> tuple[str, list[str]]:
        cpu_percent = psutil.cpu_percent(interval=1)
        per_cpu = psutil.cpu_percent(interval=1, percpu=True)
        mem = psutil.virtual_memory()
        disk = psutil.disk_usage(os.path.abspath(os.sep))
        net = psutil.net_io_counters()

        temperatures = self._get_temperatures()
        report = [
            "Relatório de sistema:",
            f"CPU total: {cpu_percent:.1f}%",
            f"Memória usada: {self._format_bytes(mem.used)} de {self._format_bytes(mem.total)} ({mem.percent:.1f}%)",
            f"Disco usado: {self._format_bytes(disk.used)} de {self._format_bytes(disk.total)} ({disk.percent:.1f}%)",
            f"Rede: enviados {self._format_bytes(net.bytes_sent)}, recebidos {self._format_bytes(net.bytes_recv)}",
        ]
        if temperatures:
            report.append("Temperaturas detectadas:")
            report.extend(temperatures)
        else:
            report.append("Temperaturas não disponíveis neste sistema.")

        image_paths = self._save_charts(cpu_percent, per_cpu, mem, disk)
        return "\n".join(report), image_paths

    def _get_temperatures(self) -> list[str]:
        lines = []
        try:
            temps = psutil.sensors_temperatures()
            for sensor, entries in temps.items():
                for entry in entries:
                    lines.append(f"{sensor}: {entry.current}°C ({entry.label or 'sensor'})")
        except Exception as exc:
            logging.warning("Não foi possível ler temperaturas: %s", exc)
        return lines

    def _save_charts(self, cpu_percent: float, per_cpu: list[float], mem: object, disk: object) -> list[str]:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        cpu_path = os.path.join(self.report_folder, f"juh_cpu_{timestamp}.png")
        mem_path = os.path.join(self.report_folder, f"juh_memoria_{timestamp}.png")
        disk_path = os.path.join(self.report_folder, f"juh_disco_{timestamp}.png")

        try:
            plt.figure(figsize=(10, 5))
            plt.bar(range(len(per_cpu)), per_cpu, color="#2a9d8f")
            plt.title("Uso de CPU por núcleo")
            plt.xlabel("Núcleo")
            plt.ylabel("Percentual (%)")
            plt.savefig(cpu_path, bbox_inches="tight")
            plt.close()

            plt.figure(figsize=(6, 4))
            plt.bar(["Usado", "Livre"], [mem.used, mem.available], color=["#e76f51", "#264653"])
            plt.title("Uso de memória")
            plt.ylabel("Bytes")
            plt.savefig(mem_path, bbox_inches="tight")
            plt.close()

            plt.figure(figsize=(6, 4))
            plt.bar(["Usado", "Livre"], [disk.used, disk.free], color=["#f4a261", "#2a9d8f"])
            plt.title("Uso de disco")
            plt.ylabel("Bytes")
            plt.savefig(disk_path, bbox_inches="tight")
            plt.close()
        except Exception as exc:
            logging.exception("Falha ao gerar gráfico: %s", exc)
            return []

        return [cpu_path, mem_path, disk_path]

    def _format_bytes(self, value: int) -> str:
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if value < 1024.0:
                return f"{value:.1f} {unit}"
            value /= 1024.0
        return f"{value:.1f} PB"
