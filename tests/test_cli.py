from __future__ import annotations

import json
import logging
from io import StringIO
from types import SimpleNamespace

import pytest
from rich.cells import cell_len
from rich.console import Console

import pantheon.cli as cli
from pantheon.core.base import TaskResult


def _capture_console(monkeypatch) -> StringIO:
    stream = StringIO()
    monkeypatch.setattr(
        cli,
        "console",
        Console(file=stream, width=80, color_system=None, force_terminal=False),
    )
    return stream


def test_council_header_uses_sanctum_on_wide_terminals(monkeypatch) -> None:
    stream = StringIO()
    monkeypatch.setattr(
        cli,
        "console",
        Console(file=stream, width=120, color_system=None, force_terminal=False),
    )

    cli.console.print(
        cli._brand_header(
            "COUNCIL",
            "Hermes routes the task; specialist agents execute",
            ["model test-model", "cwd workspace"],
            hero=True,
        )
    )

    output = stream.getvalue()
    assert "▀▀▄▄▄▄▄▄▀▀" in output
    assert all(line in output for line in cli._WORDMARK)
    assert "COUNCIL" in output
    assert "HEPHAESTUS • ATHENA • APOLLO • IRIS • CHRONOS" in output


def test_council_header_keeps_sanctum_at_standard_width(monkeypatch) -> None:
    stream = StringIO()
    monkeypatch.setattr(
        cli,
        "console",
        Console(file=stream, width=80, color_system=None, force_terminal=False),
    )

    cli.console.print(
        cli._brand_header(
            "COUNCIL",
            "Hermes routes the task; specialist agents execute",
            ["model test-model", "cwd workspace"],
            hero=True,
        )
    )

    output = stream.getvalue()
    assert "▀▀▄▄▄▄▄▄▀▀" in output
    assert "PANTHEON  COUNCIL" in output
    assert "ROUTE  →  EXECUTE  →  SYNTHESIZE" in output


@pytest.mark.parametrize("width", [21, 22, 32, 53, 54, 60, 73, 74, 80, 95, 96, 98, 102, 103, 108])
def test_roster_header_fits_terminal(monkeypatch, width) -> None:
    stream = StringIO()
    console = Console(file=stream, width=width, color_system=None, force_terminal=False)
    monkeypatch.setattr(cli, "console", console)
    console.print(cli._brand_header("ROSTER", "Specialist agents available to Hermes", hero=True))

    output = stream.getvalue()
    assert all(cell_len(line) == width for line in output.splitlines())
    assert "ROSTER" in output
    assert "…" not in output
    if width >= 22:
        mark = cli._sanctum_mark(compact=width < 74)
        assert all(line in output for line in mark.plain.splitlines())
    else:
        assert "█" not in output
    if width >= 96:
        assert all(line in output for line in cli._WORDMARK)
    else:
        assert "PANTHEON  ROSTER" in output


@pytest.mark.parametrize("color", [None, "truecolor"])
def test_sanctum_states_keep_their_shape(monkeypatch, color) -> None:
    monkeypatch.setattr(cli, "console", Console(file=StringIO(), color_system=color, no_color=False))
    for compact in (True, False):
        ready = cli._sanctum_mark(compact=compact)
        running = cli._sanctum_mark("running", compact=compact)
        for mark in (ready, running):
            rows = mark.plain.splitlines()
            assert len(rows) == (5 if compact else 12)
            assert all(cell_len(line) == (18 if compact else 34) for line in rows)
        if color is None:
            assert ready.plain != running.plain
            assert ("█  █" if compact else "██    ██") in ready.plain
        else:
            assert any("#ffcb56" in str(span.style) for span in ready.spans)
    assert all(cell_len(line) == 18 for line in cli._sanctum_mark("done").plain.splitlines())


def test_cli_hides_dependency_request_logs_unless_verbose() -> None:
    names = ("httpx", "httpcore", "openai", "anthropic")
    previous_levels = {name: logging.getLogger(name).level for name in names}
    try:
        for name in names:
            logging.getLogger(name).setLevel(logging.INFO)

        cli._configure_cli_logging(verbose=True)
        assert all(logging.getLogger(name).level == logging.INFO for name in names)

        cli._configure_cli_logging(verbose=False)
        assert all(logging.getLogger(name).level == logging.WARNING for name in names)
    finally:
        for name, level in previous_levels.items():
            logging.getLogger(name).setLevel(level)


def test_roles_render_sanctum_and_roster(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("PANTHEON_WORKSPACE", str(tmp_path))
    config = tmp_path / "pantheon.yaml"
    config.write_text("""
provider_connections:
  deepseek: {api_key: test-key}
pantheon:
  hermes: {provider: deepseek, model: deepseek-flash}
  roles:
    hephaestus: {provider: deepseek, model: test-model, description: Builds software}
""")
    stream = _capture_console(monkeypatch)
    cli.list_roles(config=str(config))

    output = stream.getvalue()
    assert "▀▀▄▄▄▄▄▄▀▀" in output
    assert "PANTHEON  ROSTER" in output
    assert "Hephaestus" in output
    assert "test-model" in output
    assert "Builds software" in output
    assert "DeepSeek V4.1 Flash" in output and "deepseek-flash" in output
    assert "test-key" not in output


def test_ask_raw_output_remains_machine_readable(monkeypatch) -> None:
    pantheon = SimpleNamespace(
        router=SimpleNamespace(hermes_model="router-model"),
        ask=lambda task, mode, skill, on_event=None: {
            "mode": mode,
            "plan": "",
            "content": "done",
            "steps": [],
        },
    )
    monkeypatch.setattr(
        cli,
        "Pantheon",
        lambda config_path=None, verbose=False: pantheon,
    )
    stream = _capture_console(monkeypatch)
    echoed: list[str] = []
    monkeypatch.setattr(cli.typer, "echo", echoed.append)

    cli.ask(
        task="test task",
        role=None,
        multi=False,
        skill=None,
        config=None,
        raw=True,
        verbose=False,
    )

    assert stream.getvalue() == ""
    assert json.loads(echoed[0]) == {
        "mode": "auto",
        "plan": "",
        "content": "done",
        "steps": [],
        "task_id": None,
        "status": "completed",
        "success": True,
        "error": None,
    }


def test_ask_renders_session_steps_and_answer(monkeypatch) -> None:
    def fake_ask(task, mode, skill, on_event=None):
        if on_event:
            on_event(
                "plan_ready",
                {
                    "mode": "multi",
                    "steps": [{"role": "hephaestus"}, {"role": "athena"}],
                },
            )
            on_event(
                "step_start",
                {
                    "index": 0,
                    "total": 2,
                    "role": "hephaestus",
                    "description": "Implement the change",
                },
            )
            on_event(
                "step_done",
                {
                    "role": "hephaestus",
                    "success": True,
                    "duration_ms": 1250,
                },
            )
            on_event(
                "agent_message",
                {
                    "from_role": "hephaestus",
                    "to_role": "athena",
                    "summary": "Implementation ready for verification",
                },
            )
            on_event("summary_start", {"role": "hermes"})
        return {
            "mode": mode,
            "plan": "Use Hephaestus, then Athena.",
            "content": "## Recommendation\n\nShip the verified change.",
            "steps": [
                TaskResult(
                    role="hephaestus",
                    content="Implemented the change.",
                    duration_ms=1250,
                ),
                TaskResult(
                    role="athena",
                    content="Verified the behavior.",
                    duration_ms=640,
                ),
            ],
        }

    pantheon = SimpleNamespace(
        router=SimpleNamespace(hermes_model="router-model"),
        ask=fake_ask,
    )
    monkeypatch.setattr(
        cli,
        "Pantheon",
        lambda config_path=None, verbose=False: pantheon,
    )
    stream = _capture_console(monkeypatch)

    cli.ask(
        task="Build and verify the feature",
        role=None,
        multi=True,
        skill=None,
        config=None,
        raw=False,
        verbose=False,
    )

    output = stream.getvalue()
    assert "PANTHEON  COUNCIL" in output
    assert "council formed with 2 steps" in output
    assert "Implementation ready for verification" in output
    assert "Hermes plan" in output
    assert "Hephaestus" in output
    assert "Athena" in output
    assert "Recommendation" in output
    assert "2/2 steps" in output
    assert all(row in output for row in cli._sanctum_mark("running").plain.splitlines())
    assert all(row in output for row in cli._sanctum_mark("done").plain.splitlines())


def test_failed_ask_never_shows_success_mark(monkeypatch):
    app = SimpleNamespace(
        router=SimpleNamespace(hermes_model="router-model"),
        ask=lambda *args, **kwargs: {"success": False, "error": "offline", "steps": []},
    )
    monkeypatch.setattr(cli, "Pantheon", lambda **kwargs: app)
    stream = _capture_console(monkeypatch)
    with pytest.raises(cli.typer.Exit) as exc:
        cli.ask(task="test", role=None, multi=False, skill=None, config=None, raw=False, verbose=False)
    assert exc.value.exit_code == 1
    assert "Needs attention" in stream.getvalue()
    assert cli._sanctum_mark("done").plain.splitlines()[0] not in stream.getvalue()


def test_cli_uses_saved_mixed_models_without_provider_fallback(tmp_path, monkeypatch):
    import yaml
    from typer.testing import CliRunner

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('PANTHEON_WORKSPACE', str(tmp_path))
    choices = {'hephaestus': ('anthropic', 'claude-cli-test'),
               'athena': ('openai', 'gpt-cli-test'),
               'apollo': ('deepseek', 'deepseek-cli-test')}
    config = tmp_path / 'pantheon.yaml'
    config.write_text(yaml.safe_dump({
        'pantheon': {'hermes': {'provider': 'deepseek', 'model': 'router-cli-test'},
                     'roles': {name: {'provider': provider, 'model': model}
                               for name, (provider, model) in choices.items()}},
        'provider_connections': {provider: {'api_key': 'fake-' + provider,
                                           'base_url': f'https://{provider}.example/v1'}
                                 for provider in ('deepseek', 'openai', 'anthropic')},
    }))
    calls = []

    class Client:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

        def complete(self, messages, model, **kwargs):
            calls.append((self.provider_name, model))
            return 'CLI task complete'

    monkeypatch.setattr('pantheon.core.pantheon.get_llm_client', lambda **kwargs: Client(**kwargs))
    runner = CliRunner()
    for name, expected in choices.items():
        result = runner.invoke(cli.app, ['ask', '--role', name, '--config', str(config), '--raw', 'Independent task'])
        assert result.exit_code == 0, result.output
        assert json.loads(result.output)['content'] == 'CLI task complete'
        assert calls[-1] == expected
    assert len(calls) == 3
