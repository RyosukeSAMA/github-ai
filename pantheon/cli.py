"""CLI entry point. Uses Typer + Rich for a nice terminal experience."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

import typer
from rich import box
from rich.align import Align
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.status import Status
from rich.table import Table
from rich.text import Text

from pantheon.core.hermes import ExecutionStoppedError
from pantheon.core.models import model_label_from_preset
from pantheon.core.pantheon import Pantheon
from pantheon.core.paths import DataPaths
from pantheon.core.results import result_exit_code, result_payload
from pantheon.media_cli import media_app
from pantheon.model_cli import setup
from pantheon.roles import register_default_roles

app = typer.Typer(
    name="pantheon",
    help="Pantheon — multi-AI-role collaboration framework.",
    invoke_without_command=True,
    no_args_is_help=False,
    add_completion=False,
)
console = Console()
service_app = typer.Typer(
    name="service",
    help="Install and manage Pantheon Web as a per-user background service.",
    no_args_is_help=True,
)
app.add_typer(service_app, name="service")
app.command("setup")(setup)

BRAND_COLOR = "#1677c8"
ACCENT_COLOR = "#7047c8"
MUTED_COLOR = "grey62"
ROLE_COLORS = {
    "hephaestus": "#c93c37",
    "athena": "#376ac3",
    "apollo": "#a13bb2",
    "iris": "#8961d6",
    "chronos": "#238636",
    "mnemosyne": "#229b98",
    "themis": "#cd5163",
    "hermes": BRAND_COLOR,
}


# Sanctum, the winged temple. Each pair of rows becomes one terminal line.
# The README renderer uses the same grid so the wings and halo stay in sync.
_SANCTUM = (
    "..............gggggg..............",
    "............gg......gg............",
    "............gg......gg............",
    "..............gggggg..............",
    "..................................",
    "................gg................",
    "w.............ggyygg.............w",
    "ww..........ggypddpygg..........ww",
    "wwww......ggypdvggvdpygg......wwww",
    ".swww....gypddvggggvddpyg....wwws.",
    "..swww..gyppppppppppppppyg..wwws..",
    "w..ssw.wwwwwwwwwwwwwwwwwwww.wss..w",
    "www..s..vvvppppppppppppvvv..s..www",
    ".wwwww..swwsddddddddddswws..wwwww.",
    "..sswws..wvddggddddggddvw..swwss..",
    "....sss..wvddggddddggddvw..sss....",
    "...wwws..wvddggddddggddvw..swww...",
    "....ss...wvddggddddggddvw...ss....",
    ".........wvddddddddddddvw.........",
    "........swwsddddddddddswws........",
    ".......wwwwwwwwwwwwwwwwwwww.......",
    "......vvvvvvvvvvvvvvvvvvvvvv......",
    ".....pppppppppppppppppppppppp.....",
    "..................................",
)
_SANCTUM_SMALL = (
    ".......gggg.......",
    "......g....g......",
    ".......gggg.......",
    "w.......gg.......w",
    "www...ggppgg...www",
    ".sww.wwwwwwww.wws.",
    "wwss.wdgddgdw.ssww",
    "..ww.wdgddgdw.ww..",
    ".....wddddddw.....",
    "....vvvvvvvvvv....",
)
_INK = {
    "w": "#f5f4ff",
    "s": "#c5d4ff",
    "v": "#8f78ff",
    "p": "#5246b7",
    "d": "#1c1b42",
    "g": "#ffcb56",
    "y": "#fff5b0",
}
_WORDMARK = (
    "█▀▀▀▄  ▄▀▀▀▄  █▄  █  ▀▀█▀▀  █   █  █▀▀▀▀  ▄▀▀▀▄  █▄  █",
    "█▄▄▄▀  █▄▄▄█  █▀█▄█    █    █▀▀▀█  █▀▀    █   █  █▀█▄█",
    "█      █   █  █  ▀█    █    █   █  █▄▄▄▄  ▀▄▄▄▀  █  ▀█",
)


def _sanctum_mark(
    state: Literal["ready", "running", "done"] = "ready", *, compact: bool = False
) -> Text:
    """Render the temple in half blocks, preserving its face without ANSI colors."""
    rows = list(_SANCTUM_SMALL if compact or state == "done" else _SANCTUM)
    if state == "done":
        # The footer uses the small mark with a check and two sparks.
        rows[0:3] = [
            "...g...gggg...g...",
            "..gyg.g....g.gyg..",
            "...g...gggg...g...",
        ]
        rows[6:9] = [
            "wwss.wddddgdw.ssww",
            "..ww.wdgdggdw.ww..",
            ".....wddggddw.....",
        ]
    elif state == "running":
        if compact:
            rows[6:9] = [
                "wwss.wdwddddw.ssww",
                "..ww.wddwdddw.ww..",
                ".....wdwdggdw.....",
            ]
        else:
            prompt = ("dwwddddddd", "ddwwdddddd", "dddwwddddd", "ddwwdddddd", "dwwddggggd")
            for y, face in enumerate(prompt, start=14):
                rows[y] = rows[y][:12] + face + rows[y][22:]

    monochrome = console.no_color or console.color_system is None
    mark = Text(no_wrap=True)
    for index in range(0, len(rows), 2):
        if index:
            mark.append("\n")
        top, bottom = rows[index : index + 2]
        if monochrome:
            top, bottom = top.replace("d", "."), bottom.replace("d", ".")
        for upper, lower in zip(top, bottom, strict=True):
            if upper == lower:
                mark.append(" " if upper == "." else "█", style=_INK.get(upper))
            elif upper == ".":
                mark.append("▄", style=_INK[lower])
            elif lower == "." or monochrome:
                mark.append("▀" if lower == "." else "█", style=_INK[upper])
            else:
                mark.append("▀", style=f"{_INK[upper]} on {_INK[lower]}")
    return mark


def _brand_header(
    section: str,
    subtitle: str,
    metadata: list[str] | None = None,
    *,
    hero: bool = False,
) -> Panel:
    """Build the shared adaptive header used by human-facing CLI commands."""
    from pantheon import __version__

    wide = hero and console.width >= 96
    heading = Text()
    if not wide:
        heading.append("PANTHEON  " if hero else "✦  PANTHEON  ", style=f"bold {BRAND_COLOR}")
    heading.append(section.upper(), style="bold")
    version = Text(f"v{__version__}", style=MUTED_COLOR)

    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    if not hero:
        grid.add_column(justify="right", no_wrap=True)
        grid.add_row(heading, version)
        grid.add_row(Text(subtitle), Text("HERMES · MULTI-AGENT", style=f"bold {ACCENT_COLOR}"))
        if metadata:
            grid.add_row(Text("  •  ".join(metadata), style=MUTED_COLOR), "")
    else:
        if wide:
            grid.add_row(Text("\n".join(_WORDMARK), no_wrap=True))
            grid.add_row("")
        grid.add_row(heading + "  " + version)
        grid.add_row(Text(subtitle))
        if metadata:
            grid.add_row(Text("  •  ".join(metadata), style=MUTED_COLOR))
        if section == "COUNCIL":
            grid.add_row(Text("ROUTE  →  EXECUTE  →  SYNTHESIZE", style=f"bold {ACCENT_COLOR}"))
            if wide:
                names = " • ".join(name.upper() for name in register_default_roles())
                grid.add_row(Text(names, style="bright_black"))

    content = grid
    # The panel consumes four cells. Allow the wordmark to fit at exactly 96 columns.
    left_inset = 1
    if hero and console.width >= len(_SANCTUM_SMALL[0]) + 4:
        compact = console.width < 74
        icon = _sanctum_mark("running" if section == "COUNCIL" else "ready", compact=compact)
        icon_width = len(_SANCTUM_SMALL[0] if compact else _SANCTUM[0])
        gap = 3
        if wide:
            spare = console.width - 4 - icon_width - len(_WORDMARK[0])
            gap = min(6, spare)
            left_inset += min(5, spare - gap)
        content = Table.grid(expand=True, padding=(0, gap))
        if console.width >= 54:
            content.add_column(width=icon_width, vertical="middle")
            content.add_column(ratio=1, vertical="middle")
            content.add_row(icon, grid)
        else:
            content.add_column(ratio=1)
            content.add_row(Align.center(icon))
            content.add_row(grid)

    return Panel(
        content,
        border_style=BRAND_COLOR,
        box=box.SIMPLE if hero else box.ROUNDED,
        padding=(0, 1, 0, left_inset),
    )


def _workspace_name() -> str:
    workspace = Path(os.environ.get("PANTHEON_WORKSPACE", Path.cwd())).resolve()
    return workspace.name or str(workspace)


def _hermes_model(pantheon: Pantheon) -> str:
    client = getattr(pantheon.router, "llm_client", None)
    model = pantheon.router.hermes_model or getattr(client, "default_model", None)
    if not model:
        return "not configured"
    label = model_label_from_preset(getattr(client, "provider_name", ""), model)
    return f"{label} ({model})" if label != model else model


def _duration_label(milliseconds: int | float) -> str:
    if milliseconds < 1000:
        return f"{int(milliseconds)} ms"
    return f"{milliseconds / 1000:.1f} s"


def _compact_summary(value: object, limit: int = 86) -> str:
    text = " ".join(str(value or "").split())
    first_sentence = text.split(". ", 1)[0]
    if first_sentence and first_sentence != text:
        first_sentence += "."
    text = first_sentence or text
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _configure_cli_logging(verbose: bool) -> None:
    """Keep dependency request logs out of the live CLI unless debugging."""
    if verbose:
        return
    for logger_name in ("httpx", "httpcore", "openai", "anthropic"):
        logging.getLogger(logger_name).setLevel(logging.WARNING)


def _task_panel(task: str, mode: str, skill: str | None) -> Panel:
    details = Table.grid(padding=(0, 1))
    details.add_column(style=MUTED_COLOR, width=8, no_wrap=True)
    details.add_column(ratio=1)
    details.add_row("MODE", Text(mode, style=f"bold {BRAND_COLOR}"))
    if skill:
        details.add_row("SKILL", Text(f"${skill.lstrip('$')}", style=f"bold {ACCENT_COLOR}"))
    details.add_row("TASK", Text(task, overflow="fold"))
    return Panel(details, title="[bold]Session[/bold]", border_style="grey37", box=box.ROUNDED)


def _steps_table(steps: list[object]) -> Table:
    table = Table(
        box=box.ROUNDED,
        border_style="grey37",
        header_style="bold",
        expand=True,
        title="Execution",
        title_style="bold",
    )
    table.add_column("#", justify="right", width=3, style=MUTED_COLOR)
    table.add_column("", width=2, justify="center")
    table.add_column("AGENT", width=13, no_wrap=True)
    table.add_column("RESULT", ratio=1, overflow="fold")
    table.add_column("TIME", justify="right", width=9, no_wrap=True)

    for index, step in enumerate(steps, 1):
        role_name = str(getattr(step, "role", "?"))
        success = bool(getattr(step, "success", True))
        content = str(getattr(step, "content", "") or "").replace("\n", " ").strip()
        preview = content[:180] + ("…" if len(content) > 180 else "")
        duration = int(getattr(step, "duration_ms", 0) or 0)
        color = "green" if success else "red"
        table.add_row(
            str(index),
            Text("✓" if success else "✕", style=f"bold {color}"),
            Text(role_name.title(), style=f"bold {ROLE_COLORS.get(role_name, BRAND_COLOR)}"),
            Text(preview or "No output", style=None if success else "red"),
            Text(_duration_label(duration), style=MUTED_COLOR),
        )
    return table


def _timeline_line(
    marker: str,
    role: str,
    message: str,
    detail: str = "",
    *,
    marker_style: str = BRAND_COLOR,
) -> Text:
    role_key = role.lower()
    line = Text("  ")
    line.append(marker, style=f"bold {marker_style}")
    line.append(f"  {role.upper():<12}", style=f"bold {ROLE_COLORS.get(role_key, BRAND_COLOR)}")
    line.append(message)
    if detail:
        line.append(f"  ·  {detail}", style=MUTED_COLOR)
    return line


def _run_event_handler(status: Status) -> Callable[[str, dict[str, Any]], None]:
    """Translate Hermes runtime events into a compact multi-agent activity feed."""

    def handle(event: str, payload: dict[str, Any]) -> None:
        role = str(payload.get("role") or "hermes")
        if event == "plan_start":
            status.update(f"[{BRAND_COLOR}]Hermes is choosing the council…[/]")
            return

        if event == "plan_ready":
            steps = list(payload.get("steps") or [])
            message = "route selected" if len(steps) == 1 else f"council formed with {len(steps)} steps"
            console.print(_timeline_line("◇", "hermes", message))
            return

        if event == "step_start":
            index = int(payload.get("index", 0)) + 1
            total = int(payload.get("total", 1))
            message = str(payload.get("description") or payload.get("task") or "working")
            status.update(
                f"[{ROLE_COLORS.get(role.lower(), BRAND_COLOR)}]"
                f"{role.title()} is working…[/]"
            )
            console.print(_timeline_line("○", role, message, f"{index}/{total}"))
            return

        if event in {"step_done", "step_error"}:
            duration = _duration_label(int(payload.get("duration_ms", 0) or 0))
            success = event == "step_done" and bool(payload.get("success", True))
            console.print(
                _timeline_line(
                    "✓" if success else "✕",
                    role,
                    "completed" if success else "failed",
                    duration,
                    marker_style="green" if success else "red",
                )
            )
            return

        if event == "agent_message":
            sender = str(payload.get("from_role") or role)
            recipient = str(payload.get("to_role") or "hermes")
            summary = str(payload.get("summary") or "handoff")
            if len(summary) > 100:
                summary = summary[:99] + "…"
            console.print(_timeline_line("↳", sender, summary, f"to {recipient}"))
            return

        if event == "summary_start":
            status.update(f"[{BRAND_COLOR}]Hermes is synthesizing the council…[/]")
            console.print(_timeline_line("◇", "hermes", "synthesizing the final answer"))

    return handle


def _version_callback(value: bool) -> None:
    if value:
        from pantheon import __version__

        console.print(f"[bold cyan]pantheon[/bold cyan] {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    ctx: typer.Context,
    workspace: Path | None = typer.Option(None, "--workspace", help="Project folder shared by CLI and Web."),
    version: bool | None = typer.Option(
        None,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    """Pantheon — choose models with pantheon setup or view them with pantheon roles."""
    if workspace is not None:
        os.environ["PANTHEON_WORKSPACE"] = str(workspace.expanduser().resolve())
    if ctx.invoked_subcommand is None:
        if sys.stdin.isatty() and sys.stdout.isatty() and not DataPaths.for_workspace().saved_config():
            setup(None)
        else:
            typer.echo(ctx.get_help())


def _workspace_services():
    from pantheon.core.services import WorkspaceServices
    return WorkspaceServices(DataPaths.for_workspace())


@app.command("update")
def update(version: str = typer.Option('latest', '--version'),
           rollback: bool = typer.Option(False, '--rollback'),
           target: Path | None = typer.Option(None, '--target', help='Installer checkout; defaults to this installation.'),
           repo: str | None = typer.Option(None, '--repo')) -> None:
    """Install a stable version transactionally, or restore the previous installation."""
    from pantheon import installer
    metadata = Path(sys.prefix) / 'pantheon-install.json'
    saved = json.loads(metadata.read_text(encoding='utf-8')) if metadata.exists() else {}
    root = (target or Path(saved.get('target', Path(__file__).resolve().parents[1]))).expanduser().absolute()
    args = [sys.executable, '-m', 'pantheon.installer', '--target', str(root), '--repo', repo or saved.get('repo', installer.REPOSITORY)]
    args += ['--rollback'] if rollback else ['--update', '--version', version]
    # A separate installer process avoids keeping the replaced package/environment open on Windows.
    result = subprocess.run(args)
    raise typer.Exit(result.returncode)


@app.command('workflow')
def workflow(parallel: int | None = typer.Option(None, '--parallel'),
             recovery: int | None = typer.Option(None, '--recovery')) -> None:
    """View or set simultaneous independent steps and bounded failure recovery."""
    services = _workspace_services()
    policy = services.workflow_policy()
    if parallel is not None or recovery is not None:
        try:
            policy = services.save_workflow_policy(parallel if parallel is not None else policy['parallel_workers'],
                                                   recovery if recovery is not None else policy['replan_attempts'])
        except ValueError as error:
            raise typer.BadParameter(str(error)) from error
    console.print_json(data=policy)


@app.command('channels')
def channels(platform: str | None = typer.Option(None, '--platform'),
             config: Path | None = typer.Option(None, '--config', help='JSON with config, secrets and storage fields.')):
    """Configure Telegram, Slack or Discord; callbacks are served by pantheon web/service."""
    from pantheon.core.channels import CHANNELS
    services = _workspace_services()
    try:
        if config:
            if not platform:
                raise ValueError('Choose --platform telegram, slack or discord')
            value = json.loads(config.read_text(encoding='utf-8'))
            services.channels.save(platform, value.get('config') or {}, value.get('secrets') or {}, storage=value.get('storage') or 'env')
        console.print_json(data={'items': [services.channels.status(name) for name in CHANNELS], 'events': services.channels.history()})
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc


app.add_typer(media_app, name='media')


def _show_image_files(p, payload, *, raw=False):
    for step in payload.get('steps', []):
        for item in step.get('metadata', {}).get('media', []):
            _, path = p.services.media.get(item['id'])
            item['path'] = str(path)
            if not raw:
                console.print(f"Image saved to {path}", markup=False)


@app.command('image')
def image(prompt: str = typer.Argument(...), size: str = typer.Option('1024x1024', '--size')):
    """Generate one image with Iris using the configured OpenAI or Gemini image model (paid request)."""
    p = Pantheon()
    try:
        artifact = p.services.media.generate_image(prompt, size=size)
        meta, path = p.services.media.get(artifact['id'])
        console.print_json(data={**meta, **artifact, 'path': str(path)})
    except Exception as exc:
        console.print(str(exc), markup=False, style='red')
        raise typer.Exit(1) from exc


@app.command('transcribe')
def transcribe(file: Path = typer.Argument(..., exists=True, dir_okay=False)):
    """Transcribe an audio file using OpenAI (paid request), without sending it as a chat."""
    p = Pantheon()
    try:
        artifact = p.services.media.upload_path(file)
        console.print_json(data=p.services.media.transcribe(artifact['id']))
    except Exception as exc:
        console.print(str(exc), markup=False, style='red')
        raise typer.Exit(1) from exc


@app.command("budgets")
def budgets(policy: Path | None = typer.Option(None, '--policy', help='JSON file with workspace limits and optional price estimates.')) -> None:
    """View usage limits, or save a workspace budget policy."""
    import json
    store = _workspace_services().budget
    try:
        if policy:
            store.save_policy(json.loads(policy.read_text(encoding='utf-8')))
        console.print_json(data=store.summary())
    except (ValueError, OSError) as error:
        console.print(str(error), style='red', markup=False)
        raise typer.Exit(1) from error


@app.command("credentials")
def credentials(migrate: bool = typer.Option(False, "--migrate", help="Move saved API keys and channel tokens to verified OS credential storage.")) -> None:
    """Check system credential availability, or explicitly migrate dotenv credentials."""
    from pantheon.core.credentials import CredentialError
    store = _workspace_services().credentials
    try:
        migrated = store.migrate() if migrate else []
        console.print_json(data={**store.status(), 'migrated': migrated})
    except CredentialError as error:
        console.print(str(error), style='red', markup=False)
        raise typer.Exit(1) from error


@app.command("jobs")
def jobs(pause: str | None = typer.Option(None, "--pause"),
         resume: str | None = typer.Option(None, "--resume"),
         delete: str | None = typer.Option(None, "--delete")) -> None:
    """View or manage Chronos jobs shared with Web. The background service runs them."""
    if sum(bool(value) for value in (pause, resume, delete)) > 1:
        raise typer.BadParameter("Choose only one of --pause, --resume and --delete")
    scheduler = _workspace_services().scheduler
    if pause or resume:
        if not scheduler.set_enabled(pause or resume, bool(resume)):
            raise typer.BadParameter("Job not found")
    if delete and not scheduler.delete_job(delete):
        raise typer.BadParameter("Job not found")
    console.print_json(data={'jobs': scheduler.list_jobs(), 'runs': scheduler.list_runs()})


@app.command("memory")
def memory(
    add: str | None = typer.Option(None, "--add"),
    query: str = typer.Option("", "--query"),
    role: str = typer.Option("", "--role", help="Filter or assign a role. Use global for all roles."),
    source: str = typer.Option("", "--source", help="Filter by auto, manual, detected or suggested."),
    offset: int = typer.Option(0, "--offset", min=0, max=2**63 - 1),
    reassign: str | None = typer.Option(None, "--reassign", help="Change one reviewed memory ID."),
    from_role: str | None = typer.Option(None, "--from-role", help="Expected current role or global."),
) -> None:
    """Save, review or correct the scope of a local memory."""
    store = _workspace_services().memory
    if reassign is not None and add is not None:
        raise typer.BadParameter("Choose either --add or --reassign.")
    if from_role is not None and not reassign:
        raise typer.BadParameter("Use --from-role with --reassign.")
    try:
        if reassign is not None:
            if not from_role or not role:
                raise typer.BadParameter("Specify --from-role and --role. Use global for all roles.")
            console.print_json(data=store.reassign(reassign, role, expected_role=from_role))
        elif add is not None:
            console.print_json(data=store.add(add, role=role))
        else:
            items, more = store.list_page(query=query, role=role, source=source, offset=offset)
            console.print_json(data={"items": items, "has_more": more, "stats": store.stats()})
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    except KeyError as exc:
        raise typer.BadParameter("Memory ID not found.") from exc


@app.command("plugins")
def plugins() -> None:
    """List shared prompt plugins. Configure them in Web Settings or the SDK."""
    console.print_json(data={'plugins': _workspace_services().plugins.list()})


@app.command("mcp")
def mcp(inspect: str | None = typer.Option(None, "--inspect")) -> None:
    """List shared MCP connections or explicitly test a connection (no tool execution)."""
    manager = _workspace_services().mcp
    console.print_json(data=manager.inspect(inspect) if inspect else {'servers': manager.list()})


@app.command('usage')
def usage(task_id: str = typer.Option('', '--task'), limit: int = typer.Option(100, '--limit', min=1, max=500)):
    """Inspect model attempts by task, role and phase, with unknown prices labelled."""
    from pantheon.core.usage import UsageStore
    console.print_json(data=UsageStore(_workspace_services().paths.state / 'usage.sqlite').details(task_id, limit))


@app.command("tasks")
def tasks(stop: str | None = typer.Option(None, "--stop", help="Request cancellation of a running task ID."),
          show: str | None = typer.Option(None, "--show", help="View a stored task result by ID."),
          resume: str | None = typer.Option(None, '--resume', help='Resume failed steps from a checkpoint, using current model config.'),
          acknowledge_effects: bool = typer.Option(False, '--acknowledge-effects', help='Retry after reviewing unfinished external tool/scheduling actions.'),
          archive: str | None = typer.Option(None, '--archive', help='Print the full result archive for a task ID.')) -> None:
    """List shared task history or stop an executing task."""
    from pantheon.core.tasks import TaskStore
    store = TaskStore(DataPaths.for_workspace().state / "tasks.sqlite")
    if sum(bool(value) for value in (stop, show, resume, archive)) > 1:
        raise typer.BadParameter('Choose only one task action')
    if archive:
        path = store.archive_path(archive)
        if not store.get(archive) or not path.is_file():
            raise typer.BadParameter('No full archive is available for this older task')
        console.print_json(path.read_text(encoding='utf-8'))
        return
    if resume:
        p = Pantheon()
        if sys.stdin.isatty():
            def approve_tool(payload):
                console.print(Panel(Text(json.dumps(payload, ensure_ascii=False, indent=2)), title='Tool approval'))
                return typer.confirm('Allow this tool call once?', default=False)
            p.services.approval_handler = approve_tool
        try:
            result = p.resume(resume, acknowledge_effects=acknowledge_effects)
        except ValueError as error:
            raise typer.BadParameter(str(error)) from error
        console.print(result.get('content', ''), markup=False)
        console.print(f"Task: {result['task_id']} · {result_payload(result)['status']}")
        if code := result_exit_code(result):
            raise typer.Exit(code)
        return
    if show:
        task = store.get(show)
        if task is None:
            console.print("Task not found")
            raise typer.Exit(1)
        console.print_json(data=task)
        return
    console.print_json(data={"stop_requested": store.cancel(stop)} if stop else {"tasks": store.list()})


@app.command("paths")
def paths() -> None:
    """Show effective data locations without displaying credentials."""
    selected = DataPaths.for_workspace()
    console.print_json(data={"workspace": str(selected.workspace), "data": str(selected.state),
                             "config": str(selected.saved_config() or selected.config), "legacy": selected.legacy})


@app.command("backup")
def backup(destination: Path, include_secrets: bool = typer.Option(False, "--include-secrets")) -> None:
    """Back up local data. Stop the Web service first; keep the archive private."""
    from pantheon.core.backup import export_backup
    try:
        export_backup(DataPaths.for_workspace(), destination, include_secrets=include_secrets)
    except (ValueError, RuntimeError) as exc:
        console.print(str(exc))
        raise typer.Exit(1) from exc
    console.print(f"Backup saved: {destination}")


@app.command("restore")
def restore(source: Path) -> None:
    """Restore a trusted backup with a saved copy of overwritten files."""
    from pantheon.core.backup import restore_backup
    try:
        previous = restore_backup(DataPaths.for_workspace(), source)
    except (ValueError, RuntimeError) as exc:
        console.print(str(exc))
        raise typer.Exit(1) from exc
    console.print(f"Restored. Previous files saved at: {previous}")


def _text_stream_event(event, data):
    if event in {'step_start','summary_start'}:
        console.print(f"\n[bold]{str(data.get('role') or 'hermes').title()}[/bold]", markup=True)
    elif event in {'step_chunk','summary_chunk'}:
        typer.echo(data.get('text',''), nl=False)
    elif event in {'step_done','step_error','summary_done'}:
        typer.echo('')


@app.command('chat')
def chat(session: str | None = typer.Option(None, '--session', help='Explicit saved CLI session ID.'),
         list_sessions: bool = typer.Option(False, '--list'),
         role: str | None = typer.Option(None, '--role'),
         multi: bool = typer.Option(False, '--multi'),
         config: str | None = typer.Option(None, '--config'),
         effort: str = typer.Option('auto', '--effort', help='auto, off, low, medium or high'),
         stream: bool = typer.Option(True, '--stream/--no-stream')):
    """Continue an explicit terminal conversation. /exit, /clear, /mode, /help."""
    from pantheon.core.cli_sessions import CliSessions
    from pantheon.core.context import bounded_history
    store = CliSessions(DataPaths.for_workspace().state)
    if list_sessions:
        console.print_json(data={'sessions':store.list()})
        return
    identity = session or store.new_id()
    try:
        store.path(identity)
        p = Pantheon(config_path=config)
        with store.lock(identity):
            value = store.load(identity)
            if role or multi:
                value['mode'] = 'role:' + role if role else 'multi'
            store.save(value)
        console.print(f"Pantheon chat · session {identity} · /help for commands", markup=False)
        if sys.stdin.isatty():
            def approve(payload):
                console.print(Panel(Text(json.dumps(payload, ensure_ascii=False, indent=2)), title='Tool approval'))
                return typer.confirm('Allow this tool call once?', default=False)
            p.services.approval_handler = approve
        while True:
            try:
                prompt = typer.prompt('You')
            except (EOFError, typer.Abort):
                break
            if not prompt.strip():
                continue
            if prompt.strip() in {'/exit','/quit'}:
                break
            if prompt.strip() == '/help':
                console.print('/exit · /clear (clear this CLI history) · /mode auto|multi|role:NAME · /mnemosyne · /themis', markup=False)
                continue
            with store.lock(identity):
                value = store.load(identity)  # Another process may have completed a turn.
                if prompt.strip() == '/clear':
                    if typer.confirm('Clear this CLI session history?', default=False):
                        value['messages'] = []
                        store.save(value)
                    continue
                turn_mode = value['mode']
                command, _, rest = prompt.partition(' ')
                if command in {'/themis', '/mnemosyne'}:
                    turn_mode = 'role:' + command[1:]
                    if rest.strip():
                        prompt = rest.strip()
                    else:
                        prompt = '/mode ' + turn_mode
                if prompt.startswith('/mode '):
                    mode = prompt[6:].strip()
                    if mode not in {'auto','multi'} and mode not in {'role:'+name for name in p.list_roles()}:
                        console.print('Unknown mode', markup=False)
                        continue
                    value['mode'] = mode
                    store.save(value)
                    continue
                if len(value['messages']) >= 1998:
                    raise ValueError('This session is full. Start another --session.')
                history = bounded_history([item for item in value['messages'] if item.get('success', True)])
                try:
                    result = p.ask(prompt, mode=turn_mode, history=history,
                                   **({'effort': effort} if effort != 'auto' else {}),
                                   on_event=_text_stream_event if stream else None)
                except KeyboardInterrupt:
                    console.print('Turn interrupted. Earlier history is retained; inspect Task history before retrying.')
                    continue
                except Exception as error:
                    console.print(str(error), markup=False, style='red')
                    continue
                payload = result_payload(result)
                _show_image_files(p, payload)
                console.print(Markdown(payload.get('content') or payload.get('error') or '(no content)'))
                value['messages'].extend([{'role':'user','content':prompt},
                    {'role':'assistant','content':payload.get('content',''), 'success':payload['success'],
                     'task_id':payload['task_id']}])
                store.save(value)
                if not payload['success']:
                    console.print(f"Needs attention: {payload['status']}", markup=False)
    except (ValueError, OSError) as error:
        console.print(str(error), markup=False, style='red')
        raise typer.Exit(1) from error


@app.command("ask")
def ask(
    task: str = typer.Argument(..., help="The task to send to the Pantheon."),
    role: str | None = typer.Option(
        None,
        "--role",
        "-r",
        help="Force a specific role (hephaestus, athena, apollo, iris, chronos, mnemosyne, themis).",
    ),
    multi: bool = typer.Option(
        False,
        "--multi",
        "-m",
        help="Force multi-role collaboration mode.",
    ),
    skill: str | None = typer.Option(
        None,
        "--skill",
        "-s",
        help="Invoke an installed skill by id.",
    ),
    config: str | None = typer.Option(
        None, "--config", "-c", help="Path to pantheon.yaml."
    ),
    delivery: str | None = typer.Option(None, '--delivery', help='Reviewed website acceptance contract ID.'),
    raw: bool = typer.Option(False, "--raw", help="Output raw JSON instead of formatted text."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Verbose logging."),
    stream: bool = typer.Option(False, "--stream", help="Print incremental text as it arrives."),
    effort: str = typer.Option("auto", "--effort", help="auto, off, low, medium or high"),
    file: list[Path] | None = typer.Option(None, '--file', help='Attach an image or PDF; repeat for multiple files.', exists=True, dir_okay=False),
) -> None:
    """Ask the Pantheon to do something."""
    file = file if isinstance(file, (list, tuple)) else None
    stream = stream is True
    if raw and stream:
        raise typer.BadParameter("Use --raw or --stream, not both.")
    _configure_cli_logging(verbose)
    mode = f"role:{role}" if role else "multi" if multi else "auto"

    def fail(error: BaseException) -> None:
        stopped = isinstance(error, (KeyboardInterrupt, ExecutionStoppedError))
        message = str(error) or 'Task stopped by user'
        if raw:
            typer.echo(json.dumps(result_payload({'mode': mode, 'content': '', 'steps': [],
                'success': False, 'status': 'stopped' if stopped else 'failed', 'error': message}), indent=2))
        else:
            console.print(Panel(Text(message, style="red"), title="Run stopped" if stopped else "Run failed",
                                border_style="red", box=box.ROUNDED))
            if verbose and not stopped:
                console.print_exception()
        raise typer.Exit(code=130 if stopped else 1)

    try:
        p = Pantheon(config_path=config, verbose=verbose)
    except (Exception, KeyboardInterrupt) as error:
        fail(error)

    if not raw:
        console.print()
        console.print(
            _brand_header(
                "COUNCIL",
                "Hermes routes the task; specialist agents execute",
                [f"Hermes {_hermes_model(p)}", f"cwd {_workspace_name()}"],
                hero=True,
            )
        )
        console.print(_task_panel(task, mode, skill))

    if not raw and sys.stdin.isatty():
        def approve_tool(payload):
            console.print(Panel(Text(json.dumps(payload, ensure_ascii=False, indent=2)), title="Tool approval"))
            return typer.confirm("Allow this tool call once?", default=False)
        p.services.approval_handler = approve_tool

    acceptance = ''
    if isinstance(delivery, str) and delivery:
        saved = p.services.delivery.contract(delivery)
        if not saved:
            fail(ValueError('Acceptance contract not found in this workspace.'))
        acceptance = p.services.delivery.acceptance_context({'id': saved['id'], 'version': saved['version']})
    delivery_options = {'acceptance': acceptance} if acceptance else {}
    if isinstance(effort, str) and effort != 'auto':
        delivery_options['effort'] = effort
    started_at = time.perf_counter()
    try:
        if raw:
            result = p.ask(task, mode=mode, skill=skill, **delivery_options, **({'attachments': file} if file else {}))
        elif stream:
            result = p.ask(task, mode=mode, skill=skill, **delivery_options, on_event=_text_stream_event, **({"attachments":file} if file else {}))
        else:
            with console.status(
                f"[{BRAND_COLOR}]Hermes is opening the council…[/]",
                spinner="dots",
            ) as run_status:
                result = p.ask(
                    task,
                    mode=mode,
                    skill=skill,
                    **delivery_options,
                    on_event=_run_event_handler(run_status),
                    **({'attachments': file} if file else {}),
                )
    except (Exception, KeyboardInterrupt) as error:
        fail(error)

    payload = result_payload(result)
    exit_code = result_exit_code(payload)
    _show_image_files(p, payload, raw=raw)
    if raw:
        typer.echo(json.dumps(payload, indent=2, ensure_ascii=False))
        if exit_code:
            raise typer.Exit(exit_code)
        return

    if result.get("plan"):
        console.print(
            Panel(
                Text(str(result["plan"])),
                title=f"[bold {ACCENT_COLOR}]Hermes plan[/]",
                border_style=ACCENT_COLOR,
                box=box.ROUNDED,
            )
        )

    steps = list(result.get("steps") or [])
    if steps:
        console.print(_steps_table(steps))

    console.print(
        Panel(
            Markdown(result.get("content", "(no content)")),
            title="[bold green]Answer[/bold green]" if payload["success"] else "[bold red]Needs attention[/bold red]",
            border_style="green" if payload["success"] else "red",
            box=box.ROUNDED,
            padding=(1, 2),
        )
    )
    elapsed_ms = (time.perf_counter() - started_at) * 1000
    succeeded = sum(bool(step.get("success", True)) and not step.get("error") for step in payload.get("steps", []))
    completion = Text()
    completion.append("✓ Complete" if payload["success"] else f"✗ {payload['status'].replace('_', ' ').title()}",
                      style="bold green" if payload["success"] else "bold red")
    completion.append(f"  •  {succeeded}/{len(steps)} steps", style=MUTED_COLOR)
    completion.append(f"  •  {_duration_label(elapsed_ms)}", style=MUTED_COLOR)
    if payload["success"] and console.width >= 54:
        footer = Table.grid(padding=(0, 3))
        footer.add_column(width=len(_SANCTUM_SMALL[0]))
        footer.add_column(vertical="middle")
        footer.add_row(_sanctum_mark("done"), completion)
        console.print(footer)
    else:
        console.print(Panel(completion, border_style="grey37", box=box.MINIMAL, padding=(0, 1)))
    if exit_code:
        raise typer.Exit(exit_code)


def _print_delivery(value, store, raw):
    if raw or 'verification' not in value:
        console.print_json(data=value)
        return
    console.print(_brand_header('DELIVERY', 'Recorded checks and reviewed outcomes',
                               [value['id'], value['verification']], hero=False))
    console.print(Panel(Text('Execution: '+value['status']+'  •  Automated checks: '+value['verification']+
                            '  •  User acceptance: '+('accepted' if value['accepted'] else 'pending')),
                        title=value['data']['contract']['data']['title'], border_style='green' if value['verification']=='passed' else 'yellow'))
    table = Table('Check', 'Viewport', 'Observed result', box=box.SIMPLE, expand=True)
    for check in value['data']['checks']:
        table.add_row(Text(check['label']), Text(check.get('viewport','—')),
                      Text(check['status']+': '+check['detail'], style='green' if check['status']=='passed' else 'yellow'))
    console.print(table)
    if value['data'].get('error'):
        console.print(Text(value['data']['error'], style='yellow'))
    console.print(Text('Evidence: '+str(store.root/value['id'])))
    console.print(Text(value['note'], style=MUTED_COLOR))


@app.command('delivery')
def delivery_checks(
    contract_file: Path | None = typer.Option(None, '--contract', help='Save a website acceptance JSON file.'),
    context: str = typer.Option('cli-website', '--context'),
    contract_id: str = typer.Option('', '--id', help='Acceptance contract ID.'),
    run: bool = typer.Option(False, '--run', help='Run actual checks on saved files.'),
    repair: bool = typer.Option(False, '--repair', help='Authorize up to two text-only model repair requests; may incur usage.'),
    report: str = typer.Option('', '--report'),
    apply: str = typer.Option('', '--apply', help='Review and apply a candidate run.'),
    accept: str = typer.Option('', '--accept', help='Accept a current delivery after passing checks.'),
    handoff: str = typer.Option('', '--handoff', help='Delivery run whose project updates will be reviewed.'),
    updates: Path | None = typer.Option(None, '--updates', help='JSON array of explicitly reviewed project entries.'),
    remove: str = typer.Option('', '--remove'),
    stop: str = typer.Option('', '--stop'),
    config: str | None = typer.Option(None, '--config'),
    raw: bool = typer.Option(False, '--raw', help='Print the complete machine-readable report.'),
):
    """Website criteria, real evidence, bounded repairs and reviewed project handoff."""
    from pantheon.core.delivery import model_repairer
    services = _workspace_services()
    store = services.delivery
    store.recover()
    if repair and not run:
        raise typer.BadParameter('--repair requires --run.')
    if updates and not handoff:
        raise typer.BadParameter('--updates requires --handoff.')
    try:
        if contract_file:
            current = store.contract(context=context)
            value = json.loads(contract_file.read_text())
            value['context'] = context
            if current and not typer.confirm('Replace the saved acceptance criteria?', default=False):
                raise typer.Exit(0)
            console.print_json(data=store.save_contract(value, current['version'] if current else 0))
            return
        identity = apply or accept or handoff or remove or stop or report
        if identity:
            value = store.report(identity)
            if stop:
                value = store.stop(identity)
            elif apply:
                for item in store.diffs(identity):
                    console.print(Panel(Text(item['diff']), title=item['path']))
                if not typer.confirm('Apply these candidate changes to the unchanged source files?', default=False):
                    raise typer.Exit(0)
                value = store.apply(identity, value['proof'])
            elif accept:
                console.print_json(data={'verification': value['verification'], 'human_requirements': value['human_requirements']})
                if not typer.confirm('I reviewed this delivery and its human requirements. Accept it?', default=False):
                    raise typer.Exit(0)
                value = store.accept(identity, value['proof'], acknowledge_requirements=True)
            elif handoff:
                if not updates:
                    console.print_json(data={'suggestion': value['data'].get('handoff_suggestion', {}),
                                             'files': list(value['data']['target_hashes']), 'checks': value['data']['checks'],
                                             'next': 'Review a JSON array of goal/decision/output/todo/check entries and pass --updates.'})
                    return
                entries = json.loads(updates.read_text())
                console.print_json(data=entries)
                if not typer.confirm('Add these reviewed facts to current project state?', default=False):
                    raise typer.Exit(0)
                state = services.project.snapshot()
                value = store.handoff(identity, value['proof'], state['project_id'], state['revision'], entries)
            elif remove:
                if not typer.confirm('Remove this delivery evidence?', default=False):
                    raise typer.Exit(0)
                store.remove(identity)
                value = {'removed': True}
            _print_delivery(value, store, raw)
            return
        contract = store.contract(contract_id) if contract_id else store.contract(context=context)
        if not contract:
            console.print_json(data={'contract': None, 'next': 'Save website criteria with --contract FILE. See desktop/delivery-checks.md.'})
            return
        if run:
            if repair and not typer.confirm('Authorize up to '+str(contract['data']['repair_rounds'])+' model repair requests? Usage may incur cost; changes remain candidates until reviewed.', default=False):
                raise typer.Exit(0)
            repairer = model_repairer(Pantheon(config_path=config)) if repair else None
            prepared = store.prepare({'id': contract['id'], 'version': contract['version']}, repair=repair)
            result = store.execute(prepared, repairer)
            _print_delivery(result, store, raw)
            if result['verification'] != 'passed':
                raise typer.Exit(2)
            return
        console.print_json(data={'contract': contract, 'runs': store.list_runs(contract['id'])})
    except typer.Exit:
        raise
    except (ValueError, OSError, RuntimeError) as error:
        console.print(Text(str(error), style='red'))
        raise typer.Exit(1) from error


def _chat_status(p: Pantheon, provider: str, model: str, client: Any) -> str:
    if not p.config.get("llm_providers", {}).get(provider, {}).get("enabled", True):
        return "disabled"
    if client is None or not model:
        return "not set"
    if getattr(client, "provider_name", provider) != provider:
        return "fallback"
    key = getattr(client, "api_key", "") or ""
    if not key and provider != "ollama":
        return "missing key"
    endpoint = getattr(client, "base_url", "") or ""
    return p.services.readiness.health(provider, model, endpoint, key)["state"]


@app.command("roles")
def list_roles(
    config: str | None = typer.Option(None, "--config", "-c"),
) -> None:
    """View saved models and local check results. Use pantheon setup to edit."""
    paths = DataPaths.for_workspace()
    source = Path(config) if config else paths.saved_config()
    if source is None:
        typer.echo("No saved models. Run pantheon setup to choose your chat models.")
        typer.echo("For Iris, run pantheon setup iris.")
        return
    try:
        p = Pantheon(config_path=str(source))
    except FileNotFoundError as e:
        console.print(Text(str(e), style="red"))
        raise typer.Exit(code=1) from e

    role_names = p.list_roles()
    scope = "shared" if source == paths.root / "config/pantheon.yaml" else "workspace"
    if config or os.environ.get("PANTHEON_CONFIG"):
        scope = "custom"
    console.print(
        _brand_header(
            "ROSTER",
            f"Hermes and {len(role_names)} specialists",
            [f"{scope} config", f"cwd {_workspace_name()}"],
            hero=True,
        )
    )
    compact = console.width < 80
    stacked = console.width < 58
    table = Table(
        box=box.SIMPLE_HEAVY,
        border_style="grey50",
        header_style="bold",
        expand=True,
        padding=(0, 1),
    )
    table.add_column("ROLE", width=12, no_wrap=True)
    if compact:
        table.add_column("MODEL / API ID", ratio=1, overflow="fold")
    else:
        table.add_column("MODEL / API ID", width=max(22, min(40, console.width // 4)), overflow="fold")
    if not compact:
        table.add_column("SPECIALTY", ratio=3)
    if not stacked:
        table.add_column("STATUS", width=11, justify="right")

    def add_role(name: str, provider: str, model: str, label: str, desc: str, state: str) -> None:
        accent = ROLE_COLORS.get(name, BRAND_COLOR)
        role_label = Text("● ", style=accent)
        role_label.append(name.title(), style=f"bold {accent}")
        if provider:
            role_label.append(f"\n  {provider}", style=MUTED_COLOR)
        runtime = Text(label.split(" (", 1)[0] if label != model else label, style="bold" if model else MUTED_COLOR)
        if model and label != model:
            runtime.append(f"\n{model}", style=MUTED_COLOR)
        status = Text(state, style={"verified": "green", "local": "cyan", "failed": "red",
                                    "untested": MUTED_COLOR}.get(state, "yellow"))
        cells = [role_label, runtime]
        if not compact:
            cells.append(Text(desc))
        if stacked:
            runtime.append("\n").append(status)
        else:
            cells.append(status)
        table.add_row(*cells)

    hermes = p.config.get("pantheon", {}).get("hermes", {})
    provider = hermes.get("provider", "anthropic")
    client = p.router.llm_client
    model = p.router.hermes_model or getattr(client, "default_model", "")
    add_role("hermes", provider, model, model_label_from_preset(provider, model) or "Not set",
             "Plans tasks, routes work and combines results",
             _chat_status(p, provider, model, client))
    for name in role_names:
        role = p.get_role(name)
        desc = role.config.get("description") or role.description
        if name in {"chronos", "mnemosyne"}:
            add_role(name, "", "", "No model required", desc, "local")
        elif name == "iris":
            media = p.services.media.status()
            provider = media["settings"]["image_provider"]
            model = media["settings"]["image_model"]
            label = media["image_choices"][provider].get(model, model)
            state = media["health"]["image"]["state"]
            add_role(name, provider, model, label, desc, "missing key" if state == "missing" else state)
        else:
            provider = role.config.get("provider", role.default_provider) or "openai"
            model = role.model
            add_role(name, provider, model, model_label_from_preset(provider, model), desc,
                     _chat_status(p, provider, model, role.llm_client))
    console.print(table)
    if config:
        console.print(Text(f"Viewing {source} · setup uses the active configuration", style=MUTED_COLOR))
    console.print(Text.assemble(("pantheon setup", "bold cyan"), "  Chat models    ",
                               ("pantheon setup iris", "bold cyan"), "  Image model"))
    console.print(Text.assemble(("pantheon ask --role <name>", "bold cyan"), "  Ask a specialist"))


@app.command("skills")
def list_skills(
    config: str | None = typer.Option(None, "--config", "-c"),
) -> None:
    """List installed built-in and local skills."""
    try:
        p = Pantheon(config_path=config)
    except FileNotFoundError as e:
        console.print(f"[red]✗[/red] {e}")
        raise typer.Exit(code=1)

    skills = p.skill_store.list()
    active_count = sum(bool(skill.get("enabled", True)) for skill in skills)
    console.print()
    console.print(
        _brand_header(
            "SKILLS",
            "Prompt extensions available to your agents",
            [f"{len(skills)} skills", f"{active_count} active", f"cwd {_workspace_name()}"],
        )
    )

    table = Table(
        box=box.SIMPLE_HEAVY,
        border_style="grey37",
        header_style="bold",
        expand=True,
        padding=(0, 1),
    )
    table.add_column("SKILL", ratio=2, min_width=16)
    table.add_column("COUNCIL", ratio=2, min_width=12)
    table.add_column("PURPOSE", ratio=4)
    table.add_column("STATUS", width=8, justify="right")

    for skill in skills:
        state = "active" if skill.get("enabled", True) else "off"
        roles = ", ".join(skill.get("roles") or ["global"])
        skill_label = Text(f"${skill['id']}", style=f"bold {ACCENT_COLOR}")
        skill_label.append(f"\n{skill.get('source', 'local')}", style=MUTED_COLOR)
        table.add_row(
            skill_label,
            Text(roles, style=BRAND_COLOR),
            Text(_compact_summary(skill.get("description", ""))),
            Text(state, style="green" if state == "active" else "yellow"),
        )
    console.print(table)
    hint = Text("Invoke with ", style=MUTED_COLOR)
    hint.append('pantheon ask --skill <id> "…"', style=f"bold {ACCENT_COLOR}")
    hint.append(".", style=MUTED_COLOR)
    console.print(hint)
    console.print()


@app.command("web")
def web(
    host: str = typer.Option("127.0.0.1", "--host", "-h"),
    port: int = typer.Option(8000, "--port", "-p"),
    reload: bool = typer.Option(False, "--reload"),
    config: str | None = typer.Option(None, "--config", "-c"),
) -> None:
    """Launch the Web UI."""
    try:
        import uvicorn
    except ImportError:
        console.print("[red]✗ uvicorn not installed. pip install uvicorn[/red]")
        raise typer.Exit(code=1)

    # Lazy import to avoid pulling fastapi/uvicorn when only using CLI
    from pantheon.web import create_app

    app_instance = create_app(config_path=config, bind_host=host, bind_port=port)
    console.print()
    console.print(
        _brand_header(
            "WEB",
            "Browser workspace is ready",
            [f"http://{host}:{port}", f"cwd {_workspace_name()}"],
        )
    )
    if host not in {"127.0.0.1", "localhost", "::1"} and not app_instance.state.auth_enabled():
        console.print("[red]Remote access requires authentication. Enable Settings → Security locally first.[/red]")
        raise typer.Exit(code=1)

    uvicorn.run(app_instance, host=host, port=port, reload=reload, log_level="info")


def _service_failure(error: Exception) -> None:
    console.print(f"[red]Service error:[/red] {error}")
    raise typer.Exit(code=1)


@service_app.command("install")
def service_install(
    workspace: Path = typer.Option(
        Path.cwd(),
        "--workspace",
        "-w",
        help="Workspace Pantheon should use. Defaults to the current directory.",
    ),
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port", "-p"),
    config: Path | None = typer.Option(None, "--config", "-c"),
    allow_network: bool = typer.Option(
        False,
        "--allow-network",
        help="Allow a non-loopback host after securing the Web UI.",
    ),
    no_start: bool = typer.Option(False, "--no-start", help="Install without starting."),
) -> None:
    """Install Pantheon Web so it starts automatically after login."""
    from pantheon.service import ServiceError, install_service

    try:
        paths = install_service(
            workspace,
            host=host,
            port=port,
            config=config,
            allow_network=allow_network,
            start=not no_start,
        )
    except ServiceError as error:
        _service_failure(error)
    console.print("[green]Pantheon service installed.[/green]")
    console.print(f"Definition: [dim]{paths.definition}[/dim]")
    console.print(f"Logs: [dim]{paths.stdout_log.parent}[/dim]")
    if not no_start:
        console.print(f"Open [cyan]http://{host}:{port}/[/cyan]")


@service_app.command("status")
def service_show_status(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port", "-p"),
) -> None:
    """Show installation, process, and HTTP health status."""
    from pantheon.service import ServiceError, service_status

    try:
        status = service_status(host=host, port=port)
    except ServiceError as error:
        _service_failure(error)
    state = "healthy" if status.healthy else "running" if status.running else "stopped"
    color = "green" if status.healthy else "yellow" if status.running else "red"
    console.print(f"[{color}]{state}[/{color}]  {status.url}")
    console.print(
        f"Backend: {status.platform} · Installed: {'yes' if status.installed else 'no'} · "
        f"Running: {'yes' if status.running else 'no'}"
    )
    console.print(f"Definition: [dim]{status.definition}[/dim]")
    if status.detail:
        console.print(f"Detail: [dim]{status.detail}[/dim]")


@service_app.command("start")
def service_start() -> None:
    """Start an installed Pantheon service."""
    from pantheon.service import ServiceError, start_service

    try:
        start_service()
    except ServiceError as error:
        _service_failure(error)
    console.print("[green]Pantheon service started.[/green]")


@service_app.command("stop")
def service_stop() -> None:
    """Stop the installed Pantheon service."""
    from pantheon.service import ServiceError, stop_service

    try:
        stop_service()
    except ServiceError as error:
        _service_failure(error)
    console.print("[yellow]Pantheon service stopped.[/yellow]")


@service_app.command("restart")
def service_restart() -> None:
    """Restart the installed Pantheon service."""
    from pantheon.service import ServiceError, restart_service

    try:
        restart_service()
    except ServiceError as error:
        _service_failure(error)
    console.print("[green]Pantheon service restarted.[/green]")


@service_app.command("logs")
def service_logs(
    lines: int = typer.Option(80, "--lines", "-n", min=1),
    follow: bool = typer.Option(False, "--follow", "-f"),
) -> None:
    """Print recent service logs, optionally following new output."""
    from pantheon.service import ServiceError, read_service_logs

    try:
        code = read_service_logs(lines=lines, follow=follow)
    except ServiceError as error:
        _service_failure(error)
    if code:
        raise typer.Exit(code=code)


@service_app.command("uninstall")
def service_uninstall() -> None:
    """Stop and remove the per-user Pantheon service."""
    from pantheon.service import ServiceError, uninstall_service

    try:
        removed = uninstall_service()
    except ServiceError as error:
        _service_failure(error)
    if removed:
        console.print("[green]Pantheon service uninstalled.[/green]")
    else:
        console.print("[dim]Pantheon service was not installed.[/dim]")


@app.command("provider-test")
def provider_test(
    role: str = typer.Option(
        "hermes",
        "--role",
        "-r",
        help="Saved role configuration to test.",
    ),
    config: str | None = typer.Option(None, "--config", "-c"),
    live: bool = typer.Option(
        False,
        "--live",
        help="Acknowledge that this makes a real provider request and may incur a small charge.",
    ),
) -> None:
    """Run an opt-in, minimal live request against one saved provider."""
    if role.lower() == "iris":
        typer.echo("For Iris, run pantheon media test image. No request sent.")
        raise typer.Exit(2)
    if not live and os.environ.get("PANTHEON_LIVE_TEST") != "1":
        console.print(
            "[yellow]Live request not sent.[/yellow] Add [bold]--live[/bold] or set "
            "PANTHEON_LIVE_TEST=1. The test may incur a small provider charge."
        )
        raise typer.Exit(code=2)

    from pantheon.diagnostics import ProviderProbeError, probe_role_provider

    try:
        result = probe_role_provider(role, config_path=config)
    except (FileNotFoundError, ProviderProbeError) as error:
        console.print(f"[red]Provider test failed:[/red] {error}")
        raise typer.Exit(code=1)
    console.print(
        f"[green]Provider connection works.[/green] "
        f"{result['role']} · {result['provider']} · {result['model']} · "
        f"{result['duration_ms']} ms"
    )


def cli_entry() -> None:
    """Entry point for the console script."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[dim]Interrupted.[/dim]")
        sys.exit(130)


if __name__ == "__main__":
    cli_entry()
