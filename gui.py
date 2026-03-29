import logging
import threading

try:
    import tkinter as tk
    from tkinter import scrolledtext
except ImportError:  # pragma: no cover
    tk = None
    scrolledtext = None


class JuhGUI:
    """Interface GUI simples para Juh."""

    def __init__(self, juh) -> None:
        self.juh = juh
        self.root = None
        self.command_var = None
        self.status_var = None
        self.history_box = None

    def run(self) -> None:
        if tk is None:
            logging.warning("Tkinter não está disponível. GUI será ignorada.")
            return

        self.root = tk.Tk()
        self.root.title("Juh AI")
        self.root.geometry("620x520")

        self.command_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Status: aguardando")

        label = tk.Label(self.root, text="Comando Juh:", font=("Arial", 12))
        label.pack(pady=6)

        entry = tk.Entry(self.root, textvariable=self.command_var, width=68, font=("Arial", 11))
        entry.pack(padx=10)

        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=8)

        speak_button = tk.Button(button_frame, text="Falar", command=self.send_command, width=12)
        speak_button.pack(side="left", padx=5)

        clear_button = tk.Button(button_frame, text="Limpar histórico", command=self.clear_history, width=16)
        clear_button.pack(side="left", padx=5)

        status_label = tk.Label(self.root, textvariable=self.status_var, font=("Arial", 10), fg="#333333")
        status_label.pack(pady=8)

        self.history_box = scrolledtext.ScrolledText(self.root, width=72, height=20, state="disabled", wrap="word")
        self.history_box.pack(padx=10, pady=8)

        self.update_history()
        self._schedule_status_update()
        self.root.mainloop()

    def send_command(self) -> None:
        command = self.command_var.get().strip()
        if not command:
            return
        self.juh.process_command(command)
        self.command_var.set("")
        self.update_history()

    def update_history(self) -> None:
        if self.history_box is None:
            return
        entries = self.juh.history_manager.get_last(10)
        self.history_box.config(state="normal")
        self.history_box.delete("1.0", tk.END)
        for entry in entries:
            timestamp = entry.get("timestamp", "-")
            command = entry.get("command", "-")
            response = entry.get("response", "-")
            self.history_box.insert(tk.END, f"[{timestamp}]\nComando: {command}\nResposta: {response}\n\n")
        self.history_box.config(state="disabled")

    def clear_history(self) -> None:
        self.juh.history_manager.clear_history()
        self.update_history()
        self.status_var.set("Histórico limpo.")

    def _schedule_status_update(self) -> None:
        try:
            report, _ = self.juh.system_analyzer.analyze_system()
            first_line = report.splitlines()[0] if report else "Status desconhecido"
            self.status_var.set(first_line)
        except Exception as exc:
            logging.warning("Falha ao atualizar status da GUI: %s", exc)
            self.status_var.set("Status: erro")
        if self.root:
            self.root.after(15000, self._schedule_status_update)
