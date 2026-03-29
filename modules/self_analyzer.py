import ast
import inspect
import logging
import os
import subprocess
import sys
from typing import Any

try:
    import openai
except ImportError:  # pragma: no cover
    openai = None


class SelfAnalyzer:
    """Autoanálise do próprio código e refatoração assistida."""

    def __init__(self, api_key: str = "", model: str = "gpt-3.5-turbo") -> None:
        self.api_key = api_key
        self.model = model

    def _root_path(self) -> str:
        return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

    def _paths_for(self, part: str | None = None) -> list[str]:
        root = self._root_path()
        candidates = {
            "main": os.path.join(root, "main.py"),
            "self": os.path.join(root, "modules", "self_analyzer.py"),
            "web": os.path.join(root, "modules", "web_search.py"),
            "controller": os.path.join(root, "modules", "system_controller.py"),
            "analyzer": os.path.join(root, "modules", "system_analyzer.py"),
        }
        if part:
            key = part.strip().lower().replace(".py", "")
            if key in candidates:
                return [candidates[key]]
            maybe_path = os.path.join(root, part)
            if os.path.exists(maybe_path):
                return [maybe_path]
        return [candidates["main"], candidates["self"], candidates["web"], candidates["controller"], candidates["analyzer"]]

    def _read_file(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()

    def _describe_ast(self, source: str) -> dict[str, Any]:
        tree = ast.parse(source)
        summary = {"functions": 0, "classes": 0, "imports": 0, "lines": source.count("\n") + 1}
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                summary["functions"] += 1
            elif isinstance(node, ast.ClassDef):
                summary["classes"] += 1
            elif isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                summary["imports"] += 1
        return summary

    def analyze_self(self, part: str | None = None) -> str:
        paths = self._paths_for(part)
        report_lines: list[str] = ["Análise de código da Juh:"]
        suggestions: list[str] = []
        for path in paths:
            if not os.path.exists(path):
                report_lines.append(f"Arquivo não encontrado: {path}")
                continue
            source = self._read_file(path)
            summary = self._describe_ast(source)
            report_lines.append(
                f"{os.path.basename(path)}: {summary['lines']} linhas, {summary['functions']} funções, "
                f"{summary['classes']} classes, {summary['imports']} imports"
            )
            if summary["functions"] > 12:
                suggestions.append(
                    f"O arquivo {os.path.basename(path)} parece grande. Considere dividir em módulos menores."
                )
            if summary["imports"] > 20:
                suggestions.append(
                    f"O arquivo {os.path.basename(path)} tem muitos imports. Verifique se há dependências não utilizadas."
                )

        if self.api_key and openai:
            prompt = (
                "Você é uma assistente de análise de código Python. Leia o relatório a seguir e sugira melhorias. "
                + "Relatório:\n"
                + "\n".join(report_lines)
            )
            ai_text = self._ask_openai(prompt)
            if ai_text:
                report_lines.append("\nSugestões de IA:")
                report_lines.append(ai_text)
        else:
            report_lines.append("\nSugestões automáticas:")
            report_lines.extend(suggestions or ["Código parecendo limpo. Nenhuma alteração urgente detectada."])

        return "\n".join(report_lines)

    def refactor_code(self, part: str | None = None) -> str:
        paths = self._paths_for(part)
        outputs: list[str] = ["Refatorando arquivos detectados:"]
        for path in paths:
            if not os.path.exists(path):
                outputs.append(f"Arquivo não encontrado: {path}")
                continue
            outputs.append(f"Formatando {os.path.basename(path)}...")
            result = self._run_black(path)
            outputs.append(result)
        return "\n".join(outputs)

    def _run_black(self, path: str) -> str:
        try:
            command = [sys.executable, "-m", "black", path]
            completed = subprocess.run(command, capture_output=True, text=True, check=False)
            if completed.returncode == 0:
                return f"Arquivo formatado com black: {os.path.basename(path)}"
            return f"Black retornou código {completed.returncode}. Saída: {completed.stdout or completed.stderr}"
        except Exception as exc:
            logging.exception("Erro ao executar black: %s", exc)
            return f"Falha ao aplicar refatoração automática em {os.path.basename(path)}"

    def _ask_openai(self, prompt: str) -> str | None:
        if not self.api_key or not openai:
            return None
        try:
            openai.api_key = self.api_key
            completion = openai.ChatCompletion.create(
                model=self.model,
                messages=[{"role": "system", "content": "Você é um assistente de revisão de código Python."},
                          {"role": "user", "content": prompt}],
                max_tokens=450,
                temperature=0.4,
            )
            return completion.choices[0].message.content.strip()
        except Exception as exc:
            logging.warning("OpenAI falhou na análise: %s", exc)
            return None
