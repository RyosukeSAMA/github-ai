"""Shared offline model catalog and new-chat defaults for the CLI and Web."""

from __future__ import annotations

import copy
from typing import Any

from pantheon.core.connections import PROVIDERS, connection_config
from pantheon.llm.gemini_client import GEMINI_DEFAULT_MODEL

SETUP_PROVIDER_PRESETS: dict[str, dict[str, Any]] = {
    "deepseek": {
        "label": "DeepSeek",
        "adapter": "openai",
        "env_var": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-flash",
        "models": [
            {"id": "deepseek-flash", "label": "DeepSeek V4.1 Flash"},
            {"id": "deepseek-v4-pro", "label": "DeepSeek V4 Pro"},
        ],
        "requires_key": True,
        "note": "OpenAI-compatible provider. Refresh to load models available to this API key.",
    },
    "openai": {
        "label": "OpenAI",
        "adapter": "openai",
        "env_var": "OPENAI_API_KEY",
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-6-astra",
        "models": [
            {"id": "gpt-6-astra", "label": "GPT-6 Astra"},
            {"id": "gpt-6.1-sol", "label": "GPT-6.1 Sol"},
            {"id": "gpt-6-sol", "label": "GPT-6 Sol"},
            {"id": "gpt-6-luna", "label": "GPT-6 Luna"},
            {"id": "gpt-5.6", "label": "GPT-5.6 Sol (alias)"},
            {"id": "gpt-5.6-sol", "label": "GPT-5.6 Sol"},
            {"id": "gpt-5.6-terra", "label": "GPT-5.6 Terra"},
            {"id": "gpt-5.6-luna", "label": "GPT-5.6 Luna"},
            {"id": "gpt-5.5", "label": "GPT-5.5"},
            {"id": "gpt-5.4", "label": "GPT-5.4"},
            {"id": "gpt-5.4-mini", "label": "GPT-5.4 mini"},
            {"id": "gpt-5.4-nano", "label": "GPT-5.4 nano"},
            {"id": "gpt-4o", "label": "GPT-4o (legacy compatible)"},
        ],
        "requires_key": True,
        "note": (
            "GPT-6 models use your OpenAI API key. Refresh models to check the "
            "account catalog, then use Test API to verify access before saving."
        ),
    },
    "anthropic": {
        "label": "Anthropic",
        "adapter": "anthropic",
        "env_var": "ANTHROPIC_API_KEY",
        "base_url": "https://api.anthropic.com",
        "model": "claude-sonnet-4-6",
        "models": [
            {"id": "claude-fable-5-1", "label": "Claude Fable 5.1"},
            {"id": "claude-opus-5-5", "label": "Claude Opus 5.5"},
            {"id": "claude-sonnet-5-5", "label": "Claude Sonnet 5.5"},
            {"id": "claude-haiku-5-5", "label": "Claude Haiku 5.5"},
            {"id": "claude-opus-5", "label": "Claude Opus 5 (most capable)"},
            {"id": "claude-sonnet-5", "label": "Claude Sonnet 5 (balanced)"},
            {"id": "claude-sonnet-4-6", "label": "Claude Sonnet 4.6 (balanced)"},
            {"id": "claude-opus-4-8", "label": "Claude Opus 4.8 (deep reasoning)"},
            {"id": "claude-haiku-4-5-20251001", "label": "Claude Haiku 4.5"},
            {"id": "claude-fable-5", "label": "Claude Fable 5"},
        ],
        "requires_key": True,
        "note": (
            "Official Anthropic and compatible Claude Messages gateways. "
            "Change the Base URL only when your provider supplies one."
        ),
    },
    "gemini": {
        **PROVIDERS["gemini"],
        "label": "Gemini",
        "model": GEMINI_DEFAULT_MODEL,
        "models": [
            {"id": GEMINI_DEFAULT_MODEL, "label": "Gemini 4 Hydrogen"},
            {"id": "gemini-4-neon", "label": "Gemini 4 Neon"},
            {"id": "gemini-4-carbon", "label": "Gemini 4 Carbon"},
        ],
        "requires_key": True,
        "note": "Use a Google AI Studio API key. Refresh to load models available to this key.",
    },
    "ollama": {
        "label": "Ollama",
        "adapter": "ollama",
        "env_var": "",
        "base_url": "http://localhost:11434",
        "model": "llama3.1:8b",
        "models": [
            {"id": "llama3.1:8b", "label": "Llama 3.1 8B"},
            {"id": "llama3.1:70b", "label": "Llama 3.1 70B"},
            {"id": "qwen2.5:72b", "label": "Qwen 2.5 72B"},
            {"id": "mistral-large", "label": "Mistral Large"},
        ],
        "requires_key": False,
        "note": "Local model server. Start Ollama locally before sending requests.",
    },
}
CONFIGURED_ROLE_NAMES = ("hephaestus", "athena", "apollo")


def model_label_from_preset(provider_id: str, model_id: str) -> str:
    preset = SETUP_PROVIDER_PRESETS.get(provider_id, {})
    for item in preset.get("models", []):
        if item.get("id") == model_id:
            return str(item.get("label") or model_id)
    return model_id


def role_config(config: dict[str, Any], role_name: str) -> dict[str, Any]:
    pantheon_cfg = config.get("pantheon", {}) or {}
    if role_name == "hermes":
        return pantheon_cfg.get("hermes", {}) or {}
    return (pantheon_cfg.get("roles", {}) or {}).get(role_name, {}) or {}


def pin_chat_models(conversation_store, previous: dict) -> bool:
    """Keep existing workspace chats on their previous defaults."""
    for _ in range(3):
        snapshot = conversation_store.get()
        sessions = copy.deepcopy(snapshot['sessions'])
        for session in sessions:
            session['overrides'] = {**previous, **session.get('overrides', {})}
        if sessions == snapshot['sessions']:
            break
        if conversation_store.replace(sessions, snapshot['revision']) is not None:
            break
    else:
        return False
    return True


def apply_chat_models(config: dict, choices: dict) -> None:
    pantheon = config.setdefault('pantheon', {})
    for name, choice in choices.items():
        cfg = pantheon.setdefault('hermes', {}) if name == 'hermes' else pantheon.setdefault('roles', {}).setdefault(name, {})
        cfg.update({'provider': choice['provider'], 'provider_id': choice['provider'], 'model': choice['model']})
        provider = choice['provider']
        if provider not in config.get('provider_connections', {}):
            preset = SETUP_PROVIDER_PRESETS[provider]
            existing = connection_config(config, provider)
            endpoint = str(existing.get('base_url') or preset['base_url']).strip()
            config.setdefault('provider_connections', {})[provider] = {
                'base_url': endpoint,
                'api_key': existing.get('api_key') or (f"${{{preset['env_var']}}}" if preset['env_var'] else ''),
                'test_model': choice['model'],
            }
