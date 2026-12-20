"""Workspace media configuration and explicit, single-request capability checks."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.text import Text

from pantheon.core.budgets import BudgetExceededError
from pantheon.core.media import MAX_INPUT_BYTES, MAX_VISION_BYTES, media_type
from pantheon.core.pantheon import Pantheon

media_app = typer.Typer(invoke_without_command=True, no_args_is_help=False)
console = Console()
KINDS = {'image': 'Iris · Image generation', 'vision': 'Images & PDF', 'audio': 'Audio transcription'}
BLOCKED = {
    'missing': 'Save the provider key in Setup or Models & connections first.',
    'disabled': 'Enable the provider connection first.',
    'unsupported': 'Use the Google AI Studio endpoint for Gemini file analysis.',
}


@media_app.callback()
def media(ctx: typer.Context, settings: Path | None = typer.Option(None, '--settings', help='JSON file with media model IDs.')):
    """Manage workspace media models. With no command, print JSON for scripts."""
    if ctx.invoked_subcommand:
        if settings is not None:
            raise typer.BadParameter('Use --settings by itself to import JSON.')
        return
    service = Pantheon().services.media
    try:
        if settings is not None:
            values = json.loads(settings.read_text(encoding='utf-8'))
            if not isinstance(values, dict):
                raise ValueError('Media settings must be a JSON object.')
            result = service.save_settings(values)
        else:
            result = service.status()
        console.print_json(data=result)
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc


def _selection(data, kind):
    settings = data['settings']
    return settings.get(kind + '_provider', 'openai'), settings[kind + '_model']


@media_app.command('status')
def status(as_json: bool = typer.Option(False, '--json', help='Print the full status as JSON.')):
    """Show saved models and recent checks without making a provider request."""
    data = Pantheon().services.media.status()
    if as_json:
        console.print_json(data=data)
        return
    compact = console.width < 96
    table = Table(title='Pantheon · Media', show_lines=compact)
    table.add_column('Capability', overflow='fold')
    table.add_column('Model' if compact else 'Provider', overflow='fold')
    if not compact:
        table.add_column('Model', overflow='fold')
    table.add_column('Status', overflow='fold')
    if not compact:
        table.add_column('Last check')
    for kind, title in KINDS.items():
        provider, model = _selection(data, kind)
        health = data['health'][kind]
        checked = health.get('checked_at')
        label = data['image_choices'].get(provider, {}).get(model) if kind == 'image' else None
        state = health['state']
        selection = Text(f'{label}\n{model}' if label else model)
        result = Text('missing key' if state == 'missing' else state,
                      style={'verified': 'green', 'failed': 'red'}.get(state, 'yellow'))
        when = datetime.fromtimestamp(checked).strftime('%Y-%m-%d %H:%M') if checked else '—'
        if compact:
            if checked:
                result.append('\n' + when, style='default')
            table.add_row(Text(title + '\n' + provider), selection, result)
        else:
            table.add_row(title, provider, selection, result, when)
    console.print(table)
    typer.echo('Change one model with pantheon media setup. Chat checks are separate.')
    typer.echo('Paid checks require confirmation. Run pantheon media test image, vision or audio.')


def _choose(label, options, default):
    ids = list(options)
    for number, (key, name) in enumerate(options.items(), 1):
        typer.echo(f'  {number}. {name}' + (f' ({key})' if key != name else ''))
    while True:
        choice = typer.prompt(label, default=str(ids.index(default) + 1)).strip()
        if choice in ids:
            return choice
        if choice in {str(i) for i in range(1, len(ids) + 1)}:
            return ids[int(choice) - 1]
        typer.echo('Choose a listed number or ID.')


def choose_media_model(data, kind):
    active, current = _selection(data, kind)
    typer.echo(f'{KINDS[kind]} · currently {active} / {current}')
    provider = active
    if kind != 'audio':
        providers = data[kind + '_defaults']
        provider = _choose('Provider', {key: key for key in providers}, active)
    if kind == 'image':
        default = data['image_models'][provider]
        presets = data['image_choices'][provider]
        options = {**presets, 'custom': 'Enter a custom model ID'}
        model = _choose('Image model', options, default if default in presets else 'custom')
        if model == 'custom':
            model = typer.prompt('Image model ID', default=default).strip()
    else:
        default = current if provider == active else data['vision_defaults'][provider]
        model = typer.prompt('Model ID', default=default).strip()
    return provider, model


@media_app.command('setup')
def setup(kind: str | None = typer.Argument(None, help='image, vision or audio')):
    """Choose one workspace media model interactively. No provider request is made."""
    if kind is None:
        kind = _choose('Capability', KINDS, 'image')
    if kind not in KINDS:
        raise typer.BadParameter('Choose image, vision or audio.')
    service = Pantheon().services.media
    data = service.status()
    provider, model = choose_media_model(data, kind)
    if not typer.confirm(f'Save {provider} / {model} for {KINDS[kind]} only?', default=False):
        typer.echo('Cancelled. No settings changed.')
        return
    patch = {kind + '_model': model}
    if kind != 'audio':
        patch[kind + '_provider'] = provider
    try:
        saved = service.save_settings(patch)
    except (ValueError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    state = saved['health'][kind]['state']
    typer.echo(f'Saved {provider} / {model} · {state}. Chat models are unchanged.')
    typer.echo(BLOCKED.get(state, f'To run a paid check, use pantheon media test {kind}.'))


def _read_input(path, kind):
    limit = MAX_INPUT_BYTES if kind == 'audio' else MAX_VISION_BYTES
    if not path.is_file():
        raise ValueError('Choose an existing file.')
    with path.open('rb') as stream:
        content = stream.read(limit + 1)
    if len(content) > limit:
        raise ValueError(f'Choose a file no larger than {limit // 1024**2} MiB.')
    audio = media_type(path.name, content).startswith('audio/')
    if audio != (kind == 'audio'):
        raise ValueError('Choose an audio file.' if kind == 'audio' else 'Choose an image or PDF.')
    return content


@media_app.command('test')
def test_media(
    kind: str = typer.Argument(..., help='image, vision or audio'),
    file: Path | None = typer.Option(None, '--file', help='Image, PDF or audio to send.'),
    prompt: str | None = typer.Option(None, '--prompt', help='Image brief or question about your file.'),
    size: str | None = typer.Option(None, '--size', help='Image only. 1024x1024, 1536x1024 or 1024x1536.'),
    live: bool = typer.Option(False, '--live', help='Consent to one paid request without interactive confirmation.'),
):
    """Run a real media check using the saved model. This may incur charges."""
    if kind not in KINDS:
        raise typer.BadParameter('Choose image, vision or audio.')
    if (file is not None and kind == 'image') or (prompt is not None and kind == 'audio'):
        raise typer.BadParameter('Use --prompt for image, --file for audio, or both for vision.')
    if size is not None and (kind != 'image' or size not in {'1024x1024', '1536x1024', '1024x1536'}):
        raise typer.BadParameter('Use --size for images only. Choose 1024x1024, 1536x1024 or 1024x1536.')
    service = Pantheon().services.media
    data = service.status()
    provider, model = expected = _selection(data, kind)
    state = data['health'][kind]['state']
    typer.echo(f'{KINDS[kind]} · {provider} / {model}')
    if state in BLOCKED:
        typer.echo(f'No request sent. {BLOCKED[state]}', err=True)
        raise typer.Exit(1)
    if kind == 'image':
        if prompt is None:
            prompt = typer.prompt('Image prompt')
        if not prompt.strip() or len(prompt) > 12000:
            raise typer.BadParameter('Provide an image prompt of 1 to 12,000 characters.')
        target = f'one image prompt ({size or "1024x1024"})'
    else:
        path = (file or Path(typer.prompt('File path'))).expanduser()
        try:
            content = _read_input(path, kind)
        except (OSError, ValueError) as exc:
            raise typer.BadParameter(str(exc)) from exc
        target = f'{path} ({len(content)} bytes)'
    typer.echo(f'Send {target} to {provider} / {model}. This uses the shared budget and may incur charges.')
    if not live and not typer.confirm('Confirm paid request?', default=False):
        typer.echo('Cancelled. No request sent.')
        return
    try:
        if kind == 'image':
            artifact = service.generate_image(prompt, size=size or '1024x1024', expected=expected)
            output = f"Image saved to {service.get(artifact['id'])[1]}"
        else:
            identity = service.upload(path.name, content)['id']
            if kind == 'vision':
                result = service.inspect_files([identity], prompt or 'Briefly summarize this file in two sentences.', expected=expected)
            else:
                result = service.transcribe(identity, expected=expected)
            output = result['text']
    except (ValueError, BudgetExceededError) as exc:
        typer.echo(f'Media check failed. {exc}', err=True)
        raise typer.Exit(1) from exc
    except Exception as exc:
        # Provider exceptions can contain keys, file contents and request bodies.
        code = getattr(exc, 'status_code', None) or getattr(getattr(exc, 'response', None), 'status_code', None)
        hint = {401: 'Check your API key.', 403: 'Check model permissions and billing.',
                404: 'Check the endpoint and model ID.', 429: 'Check quotas and rate limits.'}
        typer.echo('Media check failed. ' + hint.get(code, 'Check connectivity, access and workspace storage.'), err=True)
        raise typer.Exit(1) from exc
    typer.echo(f'Check passed · {provider} / {model}')
    console.print(Text(output), overflow='fold')
