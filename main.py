import logging
import os
import platform
import subprocess
import sys
import threading
import time
from datetime import datetime

import config
from backup import BackupManager
from gui import JuhGUI
from history import HistoryManager
from monitor import ResourceMonitor
from modules.self_analyzer import SelfAnalyzer
from modules.system_analyzer import SystemAnalyzer
from modules.system_controller import SystemController
from modules.web_search import WebSearch
from utils import (
    current_date,
    current_time,
    fetch_news,
    get_weather,
    open_spotify_search,
    safe_eval,
    set_volume_percent,
    take_screenshot,
)

try:
    import pyttsx3
except ImportError:  # pragma: no cover
    pyttsx3 = None

try:
    import speech_recognition as sr
except ImportError:  # pragma: no cover
    sr = None

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler(config.LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)


class JuhAI:
    """Classe principal do assistente Juh."""

    def __init__(self) -> None:
        self.name = "Juh"
        self.voice_enabled = False
        self.speech_engine = None
        self.recognizer = None
        self.running = True

        self.searcher = WebSearch(config.SERPAPI_API_KEY)
        self.analyzer = SelfAnalyzer(config.OPENAI_API_KEY, config.OPENAI_MODEL)
        self.controller = SystemController(config.APP_PATHS, config.WHITELIST_APPS)
        self.system_analyzer = SystemAnalyzer()
        self.history_manager = HistoryManager(config.HISTORY_PATH)
        self.backup_manager = BackupManager(
            config_path="config.py",
            history_path=self.history_manager.history_path,
            backup_folder=config.BACKUP_FOLDER,
        )
        self.monitor = ResourceMonitor(self, self.backup_manager, config.UPDATE_CHECK_URL)
        self.gui = JuhGUI(self)

        self._init_voice()
        self._start_services()
        logging.info("Juh inicializada em %s", platform.system())

    def _init_voice(self) -> None:
        if pyttsx3:
            self.speech_engine = self._safe_init_tts()
            if self.speech_engine:
                try:
                    self._set_natural_voice()
                    self.voice_enabled = True
                except Exception as exc:
                    logging.warning("Falha ao configurar voz: %s", exc)
                    self.voice_enabled = False
            else:
                self.voice_enabled = False
        if sr:
            try:
                self.recognizer = sr.Recognizer()
            except Exception as exc:
                logging.warning("Falha ao inicializar reconhecimento de voz: %s", exc)
                self.recognizer = None

    def _safe_init_tts(self):
        result = {}

        def _init_engine():
            try:
                engine = pyttsx3.init()
                result["engine"] = engine
            except Exception as exc:
                result["error"] = exc

        thread = threading.Thread(target=_init_engine, daemon=True)
        thread.start()
        thread.join(5)
        if thread.is_alive():
            logging.warning("Timeout ao inicializar pyttsx3. Voz será desativada.")
            return None
        if "engine" in result:
            return result["engine"]
        logging.warning("Erro ao inicializar pyttsx3: %s", result.get("error"))
        return None

    def _set_natural_voice(self) -> None:
        if not self.speech_engine:
            return
        try:
            voices = self.speech_engine.getProperty("voices")
            preferred_voice = None
            for voice in voices:
                name = getattr(voice, "name", "").lower()
                gender = getattr(voice, "gender", "").lower() if getattr(voice, "gender", None) else ""
                if "maria" in name or "zira" in name or "female" in gender:
                    preferred_voice = voice
                    break
            if not preferred_voice and voices:
                preferred_voice = voices[0]
            if preferred_voice:
                self.speech_engine.setProperty("voice", preferred_voice.id)
            self.speech_engine.setProperty("rate", 150)
            self.speech_engine.setProperty("volume", 1.0)
        except Exception as exc:
            logging.warning("Falha ao selecionar voz natural: %s", exc)

    def _start_services(self) -> None:
        try:
            gui_thread = threading.Thread(target=self.gui.run, daemon=True)
            gui_thread.start()
        except Exception as exc:
            logging.warning("Falha ao iniciar GUI: %s", exc)

        try:
            monitor_thread = threading.Thread(target=self.monitor.start, daemon=True)
            monitor_thread.start()
        except Exception as exc:
            logging.warning("Falha ao iniciar monitor de recursos: %s", exc)

    def speak(self, message: str) -> None:
        output = f"{self.name}: {message}"
        logging.info(output)
        if self.voice_enabled and self.speech_engine:
            try:
                self.speech_engine.say(message)
                self.speech_engine.runAndWait()
            except Exception as exc:
                logging.warning("Erro em speak(): %s", exc)

    def listen(self) -> str:
        if self.recognizer:
            try:
                with sr.Microphone() as source:
                    self.speak("Estou ouvindo. Fale agora.")
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
                    command = self.recognizer.recognize_google(audio, language="pt-BR")
                    logging.info("Comando por voz: %s", command)
                    return command
            except Exception as exc:
                logging.warning("Reconhecimento de voz falhou: %s", exc)
        return input(f"{self.name} (texto): ").strip()

    def run_loop(self) -> None:
        self.speak("Olá! Eu sou a Juh, sua assistente AI. Diga um comando ou digite algo.")
        while self.running:
            try:
                command = self.listen()
                if not command:
                    continue
                self.running = self.process_command(command)
            except KeyboardInterrupt:
                self.speak("Encerrando agora. Até mais!")
                self.running = False
            except Exception as exc:
                logging.exception("Erro no loop principal: %s", exc)
                self.speak("Desculpe, ocorreu um erro. Tente novamente.")
                time.sleep(1)

    def _respond(self, command: str, response: str) -> None:
        self.speak(response)
        self.history_manager.add_entry(command, response)

    def process_command(self, command: str) -> bool:
        text = command.lower()

        if "historico" in text or "histórico" in text:
            if "limpe" in text or "limpar" in text:
                self.history_manager.clear_history()
                self._respond(command, "Histórico limpo com sucesso.")
                return True
            items = self.history_manager.get_last(10)
            if not items:
                self._respond(command, "O histórico está vazio.")
                return True
            self.speak("Últimos comandos no histórico:")
            for item in items:
                self.speak(f"{item.get('timestamp')}: {item.get('command')} -> {item.get('response')}")
            self.history_manager.add_entry(command, "Visualizou o histórico.")
            return True

        if "hora atual" in text or "data hoje" in text:
            if "hora" in text and "data" in text:
                response = f"Hora atual: {current_time()}. Data de hoje: {current_date()}."
            elif "hora" in text:
                response = f"Hora atual: {current_time()}."
            else:
                response = f"Data de hoje: {current_date()}."
            self._respond(command, response)
            return True

        if "clima" in text:
            city = self._extract_term(text, ["clima"]).strip()
            if not city:
                self._respond(command, "Diga a cidade para consultar o clima.")
                return True
            response = get_weather(city)
            self._respond(command, response)
            return True

        if "notícias" in text or "noticias" in text:
            headlines = fetch_news()
            if not headlines:
                self._respond(command, "Não foi possível obter notícias no momento.")
                return True
            response = " | ".join(headlines)
            self._respond(command, response)
            return True

        if "calculadora" in text:
            expression = self._extract_term(text, ["calculadora"]).strip()
            if not expression:
                self._respond(command, "Diga a expressão matemática após calculadora.")
                return True
            try:
                result = safe_eval(expression)
                self._respond(command, f"Resultado: {result}")
            except Exception as exc:
                self._respond(command, f"Erro na calculadora: {exc}")
            return True

        if "screenshot" in text or "captura de tela" in text or "print screen" in text:
            file_name = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            path = take_screenshot(file_name)
            if path:
                self._respond(command, f"Screenshot salva em {path}")
            else:
                self._respond(command, "Não foi possível capturar a screenshot.")
            return True

        if "desligue" in text and "min" in text:
            minutes = self._extract_minutes(text)
            if minutes is None:
                self._respond(command, "Diga em quantos minutos deseja desligar, por exemplo: desligue em 5min.")
                return True
            self.speak(f"Agendando desligamento em {minutes} minutos.")
            timer = threading.Timer(minutes * 60, self._shutdown_system)
            timer.daemon = True
            timer.start()
            self.history_manager.add_entry(command, f"Desligamento agendado em {minutes} minutos.")
            return True

        if "volume" in text:
            level = self._extract_volume_level(text)
            if level is None:
                self._respond(command, "Diga o volume entre 0 e 100 por cento.")
                return True
            response = set_volume_percent(level)
            self._respond(command, response)
            return True

        if "playlist" in text:
            query = self._extract_term(text, ["playlist"]).strip()
            if not query:
                self._respond(command, "Diga o nome da playlist após playlist.")
                return True
            url = open_spotify_search(query)
            self._respond(command, f"Abrindo Spotify para playlist: {query}. URL: {url}")
            return True

        if "pesquise" in text or "pesquisar" in text:
            term = self._extract_term(text, ["pesquise", "pesquisar"])
            if not term:
                self._respond(command, "Diga o termo que devo pesquisar.")
                return True
            result = self.searcher.search(term)
            self._present_search(result)
            self.history_manager.add_entry(command, f"Pesquisa realizada: {term}")
            return True

        if "analise seu código" in text or "analise seu codigo" in text or "analise seu código" in text:
            analysis = self.analyzer.analyze_self()
            self._respond(command, analysis)
            return True

        if "refatore" in text:
            part = self._extract_term(text, ["refatore"]).strip() or None
            self.speak("Vou preparar a refatoração. Confirme digitando sim ou não.")
            confirmation = input("Confirmar refatoração? (sim/não): ").strip().lower()
            if confirmation.startswith("s"):
                result = self.analyzer.refactor_code(part)
                self._respond(command, result)
            else:
                self._respond(command, "Refatoração cancelada.")
            return True

        if "abra" in text or "abra o" in text or "abra a" in text:
            app_name = self._extract_term(text, ["abra", "abra o", "abra a"]).strip()
            if app_name:
                success = self.controller.open_app(app_name)
                self._respond(command, f"Abrindo {app_name}..." if success else f"Desculpe, não consegui abrir {app_name}.")
            else:
                self._respond(command, "Diga o nome do aplicativo que deseja abrir.")
            return True

        if "analise sistema" in text or "status hardware" in text or "status do sistema" in text:
            report, images = self.system_analyzer.analyze_system()
            self._respond(command, report)
            self.speak(f"Gráficos salvos em: {', '.join(images)}")
            return True

        if "lista" in text and "aplicativos" in text or "apps" in text:
            apps = self.controller.list_installed_apps()
            self._respond(command, f"Aqui estão alguns aplicativos detectados: {apps}")
            return True

        if any(word in text for word in ["sair", "parar", "adeus", "tchau", "encerrar"]):
            self._respond(command, "Encerrando a execução. Até logo!")
            return False

        self._respond(command, "Desculpe, não entendi. Tente: pesquise, analise seu código, abra, analise sistema ou sair.")
        return True

    def _extract_term(self, text: str, triggers: list[str]) -> str:
        for trigger in triggers:
            if trigger in text:
                return text.split(trigger, 1)[1].strip()
        return ""

    def _extract_minutes(self, text: str) -> int | None:
        import re

        match = re.search(r"(\d+)\s*min", text)
        if match:
            return int(match.group(1))
        return None

    def _extract_volume_level(self, text: str) -> int | None:
        import re

        match = re.search(r"(\d{1,3})\s*%?", text)
        if not match:
            return None
        level = int(match.group(1))
        return max(0, min(100, level))

    def _shutdown_system(self) -> None:
        try:
            if platform.system() == "Windows":
                subprocess.Popen(["shutdown", "/s", "/t", "0"])
            elif platform.system() == "Linux":
                subprocess.Popen(["shutdown", "-h", "now"])
            elif platform.system() == "Darwin":
                subprocess.Popen(["sudo", "shutdown", "-h", "now"])
            else:
                self.speak("Desligamento não suportado neste sistema.")
        except Exception as exc:
            logging.warning("Falha ao desligar o sistema: %s", exc)
            self.speak("Não foi possível executar o desligamento.")

    def _present_search(self, search_result: dict) -> None:
        summary = f"Pesquisa concluída com fonte {search_result.get('source')}."
        self.speak(summary)
        for idx, item in enumerate(search_result.get("results", []), start=1):
            title = item.get("title", "Sem título")
            snippet = item.get("snippet", "")
            link = item.get("link", "")
            msg = f"{idx}. {title}. {snippet} Fonte: {link}"
            self.speak(msg)


if __name__ == "__main__":
    juh = JuhAI()
    juh.run_loop()
    # Exemplo de execução:
    # python main.py
    # Comandos de teste:
    #   Juh, hora atual
    #   Juh, data hoje
    #   Juh, clima São Paulo
    #   Juh, notícias
    #   Juh, calculadora 8*7
    #   Juh, screenshot
    #   Juh, histórico
    #   Juh, limpe histórico
    #   Juh, desligue em 5min
    #   Juh, volume 50%
    #   Juh, playlist chill
