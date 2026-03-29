import importlib

import pytest

import main


@pytest.fixture(autouse=True)
def patch_init_voice(monkeypatch):
    monkeypatch.setattr(main.JuhAI, "_init_voice", lambda self: None)
    yield


def test_process_command_exit_returns_false():
    juh = main.JuhAI()
    juh.voice_enabled = False
    assert juh.process_command("sair") is False


def test_process_command_unknown_returns_true(monkeypatch):
    juh = main.JuhAI()
    juh.voice_enabled = False

    def fake_speak(message):
        assert isinstance(message, str)

    monkeypatch.setattr(juh, "speak", fake_speak)
    assert juh.process_command("comando desconhecido") is True


def test_process_command_list_apps(monkeypatch):
    juh = main.JuhAI()
    juh.voice_enabled = False

    def fake_speak(message):
        assert isinstance(message, str)

    monkeypatch.setattr(juh, "speak", fake_speak)
    assert juh.process_command("lista aplicativos") is True
