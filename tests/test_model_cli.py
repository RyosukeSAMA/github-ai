"""Exercise the terminal model picker without making any provider calls."""

from __future__ import annotations

import json
from io import StringIO

import pytest
import yaml
from rich.console import Console
from typer.testing import CliRunner

from pantheon import cli
from pantheon.core.paths import DataPaths
from pantheon.core.readiness import ReadinessStore


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("PANTHEON_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("PANTHEON_WORKSPACE", str(tmp_path / "garden"))
    monkeypatch.delenv("PANTHEON_STATE_MODE")
    monkeypatch.delenv("PANTHEON_CONFIG", raising=False)
    return DataPaths.for_workspace()


def invoke(args, answer="", code=0):
    result = CliRunner().invoke(cli.app, args, input=answer, terminal_width=120)
    assert result.exit_code == code, (result.output, result.exception)
    return result.output


def test_empty_roster_does_not_silently_show_examples(workspace):
    assert "pantheon setup" in invoke(["roles"])
    assert "pantheon setup" in invoke([])
    assert not workspace.config.exists()


def test_model_setup_cancel_and_hidden_key(workspace):
    reply = "all\ndeepseek\ndeepseek-flash\ntest-private\n"
    assert "Cancelled" in invoke(["setup"], reply + "n\n")
    assert not workspace.config.exists() and not workspace.env.exists()
    output = invoke(["setup"], reply + "y\n")
    assert "test-private" not in output + workspace.config.read_text()
    assert "DEEPSEEK_API_KEY=test-private" in workspace.env.read_text()
    assert workspace.config.read_text().count("model: deepseek-flash") == 5
    assert "iris" not in workspace.config.read_text()


def test_change_one_model_preserves_other_settings_and_chats(workspace):
    invoke(["setup", "all"], "ollama\n1\ny\n")
    config = yaml.safe_load(workspace.config.read_text())
    config["pantheon"]["roles"]["athena"]["temperature"] = 0.1
    config["logging"] = {"level": "ERROR"}
    workspace.config.write_text(yaml.safe_dump(config))
    workspace.state.mkdir(parents=True, exist_ok=True)
    chats = workspace.state / "conversations.json"
    chats.write_text(json.dumps({"revision": "original", "schema_version": 1, "sessions": [{
        "id": "old", "title": "Old chat", "mode": "auto", "createdAt": 1, "updatedAt": 1, "overrides": {"apollo": {"model": "pinned"}},
    }]}))
    invoke(["setup", "Athena"], "ollama\ncustom\ncustom:8b\ny\n")
    updated = yaml.safe_load(workspace.config.read_text())
    config["pantheon"]["roles"]["athena"]["model"] = "custom:8b"
    assert updated == config
    overrides = json.loads(chats.read_text())["sessions"][0]["overrides"]
    assert overrides["athena"]["model"] == "llama3.1:8b"
    assert overrides["apollo"]["model"] == "pinned"
    assert not workspace.env.exists()


@pytest.mark.parametrize("width", [38, 58, 80, 108, 189])
def test_roles_show_display_names_ids_and_independent_health(workspace, monkeypatch, width):
    invoke(["setup", "all"], "deepseek\n1\ntest-private\ny\n")
    store = ReadinessStore(workspace.state / "readiness.sqlite")
    store.record("deepseek", "deepseek-flash", "https://api.deepseek.com", "test-private", True)
    stream = StringIO()
    monkeypatch.setattr(cli, "console", Console(width=width, file=stream, color_system=None))
    cli.list_roles(config=None)
    text = stream.getvalue()
    assert "shared config" in text
    assert text.count("deepseek-flash") == 4
    if width >= 58:
        assert text.count("DeepSeek V4.1 Flash") == 4
        assert "gpt-image-2.6-flare" in text
    assert text.count("verified") == 4
    assert "missing key" in text and "local" in text
    assert "enabled" not in text and "test-private" not in text
    assert "pantheon setup" in text and "pantheon setup iris" in text


def test_setup_rejects_disabled_connections(workspace):
    workspace.config.parent.mkdir(parents=True)
    original = "provider_connections: {deepseek: {enabled: false}}"
    workspace.config.write_text(original)
    assert "disabled" in invoke(["setup", "all"], "deepseek\n1\n", code=2)
    assert workspace.config.read_text() == original and not workspace.env.exists()


def test_custom_workspace_path_never_overwrites_shared_file(workspace, monkeypatch):
    monkeypatch.setenv("PANTHEON_CONFIG", "local.yaml")
    invoke(["setup", "all"], "ollama\n1\ny\n")
    assert (workspace.workspace / "local.yaml").is_file()
    assert not workspace.config.exists()
    assert "custom config" in invoke(["roles"])


def test_setup_iris_separate_from_chat(workspace):
    invoke(["setup", "all"], "ollama\n1\ny\n")
    before = workspace.config.read_bytes()
    output = invoke(["setup", "iris"], "gemini\n1\nimage-private\ny\n")
    assert "image-private" not in output
    assert workspace.config.read_bytes() == before
    assert "GEMINI_API_KEY=image-private" in workspace.env.read_text()
    assert "Nano Banana 3" in invoke(["roles"])
    assert "gemini-nano-banana-3" in invoke(["media", "status"])
