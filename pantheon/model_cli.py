"""Offline setup for the five chat roles. Iris has separate workspace settings."""

from __future__ import annotations

import re
from pathlib import Path

import typer
import yaml

from pantheon.core.connections import connection_config, normalized_config, resolve_connection
from pantheon.core.credentials import CredentialError, CredentialStore, atomic_text
from pantheon.core.models import (
    CONFIGURED_ROLE_NAMES,
    SETUP_PROVIDER_PRESETS,
    apply_chat_models,
    model_label_from_preset,
    pin_chat_models,
    role_config,
)
from pantheon.core.paths import DataPaths
from pantheon.core.runtime import file_mutex
from pantheon.core.services import WorkspaceServices
from pantheon.media_cli import _choose, choose_media_model

CHAT_ROLES = ("hermes", *CONFIGURED_ROLE_NAMES)


def _read(path: Path) -> dict:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    except yaml.YAMLError:
        raise typer.BadParameter(f"Invalid YAML in {path}. Check the file before setup.") from None
    if not isinstance(data, dict):
        raise typer.BadParameter(f"Expected a configuration mapping in {path}.")
    return data


def _pick_model(current: dict) -> tuple[str, str]:
    providers = {key: item["label"] for key, item in SETUP_PROVIDER_PRESETS.items()}
    active = current.get("provider")
    provider = _choose("Provider", providers, active if active in providers else "deepseek")
    preset = SETUP_PROVIDER_PRESETS[provider]
    models = {item["id"]: item["label"] for item in preset["models"]}
    default = current.get("model") if active == provider else None
    default = default or preset["model"]
    models.setdefault(default, default)
    model = _choose("Model", {**models, "custom": "Enter a custom model ID"}, default)
    if model == "custom":
        model = typer.prompt("Model ID").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,160}", model):
        raise typer.BadParameter("Enter a model ID, not a display name.")
    return provider, model


def _configure(paths: DataPaths, target: str | None) -> None:
    path = paths.saved_config() or paths.config
    config = _read(path)
    normalized = normalized_config(config)
    previous = {}
    typer.echo(f"Chat defaults · {path}")
    for name in CHAT_ROLES:
        cfg = role_config(normalized, name)
        provider, model = cfg.get("provider"), cfg.get("model")
        value = "not set"
        if provider and model:
            label = model_label_from_preset(provider, model)
            value = f"{provider} / {label}" + (f" ({model})" if label != model else "")
            previous[name] = {"provider": provider, "model": model}
        typer.echo(f"  {name.title():12} {value}")
    if target is None:
        target = _choose("Change", {
            "all": "One model for all five chat roles",
            **{name: name.title() for name in CHAT_ROLES},
            "iris": "Iris · image generation",
        }, "all")
    if target not in ("all", "iris", *CHAT_ROLES):
        raise typer.BadParameter("Choose all, hermes, hephaestus, athena, apollo, themis or iris. Chronos and Mnemosyne run locally.")
    names = CHAT_ROLES if target == "all" else (target,)
    if target == "iris":
        media = WorkspaceServices(paths).media
        media.connection_provider = lambda: config
        provider, model = choose_media_model(media.status(), "image")
        if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,160}", model):
            raise typer.BadParameter("Enter a valid image model ID.")
    else:
        provider, model = _pick_model(previous.get(names[0], {}))
    preset = SETUP_PROVIDER_PRESETS[provider]
    credentials = CredentialStore(paths.env)
    try:
        endpoint, key = resolve_connection(config, provider, credentials.get, require_enabled=True)
    except ValueError as exc:
        raise typer.BadParameter(str(exc)) from exc
    env_var = preset["env_var"]
    new_key = ""
    if preset["requires_key"] and not key:
        reference = connection_config(config, provider).get("api_key")
        if credentials.problem or (reference and reference != "${" + env_var + "}"):
            raise typer.BadParameter("Unlock or configure the existing key in Models & connections first.")
        if endpoint.rstrip("/") != preset["base_url"].rstrip("/"):
            raise typer.BadParameter("Use Models & connections to add a key for a custom endpoint.")
        typer.echo(f"No {env_var} found. A new key will be saved in {paths.env} after confirmation.")
        new_key = typer.prompt(env_var, hide_input=True).strip()
        if not new_key:
            raise typer.BadParameter("An API key is required.")
    typer.echo(f"{', '.join(n.title() for n in names)} → {provider} / {model}")
    if target == "iris":
        typer.echo(f"Image model for {paths.workspace} only. Chat models stay unchanged.")
    if not typer.confirm("Save these defaults without an API call?", default=False):
        typer.echo("Cancelled. No settings changed.")
        return

    with file_mutex(path.with_suffix(".lock")):
        if _read(path) != config or (new_key and credentials.get(env_var)):
            raise typer.BadParameter("Settings changed during setup. Run pantheon setup again.")
        if target == "iris":
            try:
                media.save_settings({"image_provider": provider, "image_model": model})
            except ValueError as exc:
                raise typer.BadParameter(str(exc)) from exc
            if new_key:
                credentials.save(env_var, new_key)
            typer.echo("Saved. Run pantheon media status to review. No API request sent.")
            return
        from pantheon.web.conversations import ConversationStore

        choices = {name: {"provider": provider, "model": model} for name in names}
        apply_chat_models(config, choices)
        store = ConversationStore(paths.state / "conversations.json")
        try:
            if not pin_chat_models(store, previous):
                raise typer.BadParameter("Chats changed during setup. Run pantheon setup again.")
        except ValueError as exc:
            raise typer.BadParameter("Cannot preserve saved chats. Check the workspace conversation file.") from exc
        if new_key:
            credentials.save(env_var, new_key)
        atomic_text(path, yaml.safe_dump(config, allow_unicode=True, sort_keys=False))
    typer.echo("Saved. Run pantheon roles to review. No API request sent.")


def setup(role: str | None = typer.Argument(None, help="all, hermes, hephaestus, athena, apollo, themis or iris")) -> None:
    """Choose a model for all chat roles, one role or Iris. No API call."""
    try:
        _configure(DataPaths.for_workspace(), role.lower() if role else None)
    except (CredentialError, OSError) as exc:
        raise typer.BadParameter(str(exc)) from exc
