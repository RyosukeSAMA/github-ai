from __future__ import annotations

import asyncio
import json
import sys

import pytest
import yaml
from fastapi.testclient import TestClient

from pantheon import __version__
from pantheon.core.pantheon import Pantheon
from pantheon.llm.gemini_client import GEMINI_BASE_URL, GeminiClient
from pantheon.web import create_app


def _write_minimal_config(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        """
pantheon:
  hermes:
    model: old-model
    provider: openai
  roles:
    hephaestus:
      model: old-model
      provider: openai
    athena:
      model: old-model
      provider: openai
    apollo:
      model: old-model
      provider: openai
    chronos:
      model: none
      provider: none
llm_providers:
  openai:
    api_key: ${OPENAI_API_KEY}
    base_url: https://api.openai.com/v1
""".strip()
        + "\n",
        encoding="utf-8",
    )


def _write_mixed_config(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        """
pantheon:
  hermes:
    model: gpt-4o
    provider: openai
  roles:
    hephaestus:
      model: claude-sonnet-4-20250514
      provider: anthropic
    athena:
      model: gpt-4o
      provider: openai
    apollo:
      model: gpt-4o
      provider: openai
    chronos:
      model: none
      provider: none
llm_providers:
  openai:
    api_key: ${OPENAI_API_KEY}
    base_url: https://api.openai.com/v1
  anthropic:
    api_key: ${ANTHROPIC_API_KEY}
    base_url: https://api.anthropic.com
""".strip()
        + "\n",
        encoding="utf-8",
    )


def test_setup_save_writes_env_and_config_without_leaking_key(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    config_path = tmp_path / "config" / "pantheon.yaml"
    _write_minimal_config(config_path)

    client = TestClient(create_app())

    resp = client.post(
        "/api/setup/save",
        json={
            "provider": "deepseek",
            "model": "deepseek-flash",
            "base_url": "https://api.deepseek.com",
            "api_key": "sk-test-secret-1234",
            "apply_to_roles": True,
        },
    )

    assert resp.status_code == 200
    assert "sk-test-secret-1234" not in resp.text
    data = resp.json()
    assert data["provider"] == "deepseek"
    assert data["adapter"] == "openai"
    assert data["key_configured"] is True
    assert data["masked_key"] == "sk-t••••1234"
    assert data["setup_ready"] is True
    assert data["summary_title"] == "DeepSeek · 5/5 configured · 0 verified"
    providers = {item["id"]: item for item in data["providers"]}
    assert providers["deepseek"]["model"] == "deepseek-flash"
    assert any(model["id"] == "deepseek-v4-pro" for model in providers["deepseek"]["models"])
    assert {model["id"] for model in providers["deepseek"]["models"]} == {
        "deepseek-flash",
        "deepseek-v4-pro",
    }
    assert providers["openai"]["model"] == "gpt-6.3-astra"
    assert {item["role"] for item in data["role_statuses"]} == {
        "hermes",
        "hephaestus",
        "athena",
        "apollo",
        "themis",
        "mnemosyne",
        "chronos",
    }
    assert all(
        item["status"] == "untested"
        for item in data["role_statuses"]
        if item["counts_toward_ready"]
    )

    env_text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "DEEPSEEK_API_KEY=sk-test-secret-1234" in env_text

    saved = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert saved["pantheon"]["hermes"]["provider"] == "openai"
    assert saved["pantheon"]["hermes"]["model"] == "deepseek-flash"
    assert saved["llm_providers"]["openai"]["api_key"] == "${DEEPSEEK_API_KEY}"
    assert saved["llm_providers"]["openai"]["base_url"] == "https://api.deepseek.com"
    for role_name in ("hephaestus", "athena", "apollo", "themis"):
        role = saved["pantheon"]["roles"][role_name]
        assert role["provider"] == "openai"
        assert role["model"] == "deepseek-flash"


def test_setup_save_requires_key_when_no_existing_secret(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")

    client = TestClient(create_app())
    resp = client.post(
        "/api/setup/save",
        json={
            "provider": "openai",
            "model": "gpt-4o",
            "base_url": "https://api.openai.com/v1",
            "api_key": "",
        },
    )

    assert resp.status_code == 400
    assert "OPENAI_API_KEY" in resp.json()["detail"]


def test_setup_save_configures_anthropic_compatible_gateway(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    config_path = tmp_path / "config" / "pantheon.yaml"
    _write_minimal_config(config_path)

    client = TestClient(create_app())
    resp = client.post(
        "/api/setup/save",
        json={
            "provider": "anthropic",
            "model": "claude-opus-5",
            "base_url": "https://api.kie.ai/claude",
            "api_key": "Bearer sk-kie-secret-1234",
            "apply_to_roles": True,
        },
    )

    assert resp.status_code == 200
    assert "sk-kie-secret-1234" not in resp.text
    data = resp.json()
    assert data["provider"] == "anthropic"
    assert data["provider_label"] == "Anthropic"
    assert data["model"] == "claude-opus-5"
    assert data["masked_key"] == "sk-k••••1234"

    assert "ANTHROPIC_API_KEY=sk-kie-secret-1234" in (
        tmp_path / ".env"
    ).read_text(encoding="utf-8")
    saved = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    assert saved["pantheon"]["hermes"]["provider"] == "anthropic"
    assert saved["pantheon"]["hermes"]["model"] == "claude-opus-5"
    assert saved["llm_providers"]["anthropic"]["api_key"] == "${ANTHROPIC_API_KEY}"
    assert saved["llm_providers"]["anthropic"]["base_url"] == "https://api.kie.ai/claude"


def test_setup_status_reports_existing_env_secret_as_masked(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-existing-9999\n", encoding="utf-8")

    client = TestClient(create_app())
    resp = client.get("/api/setup/status")

    assert resp.status_code == 200
    assert "sk-existing-9999" not in resp.text
    data = resp.json()
    assert data["provider"] == "openai"
    assert data["key_configured"] is True
    assert data["masked_key"] == "sk-e••••9999"
    assert data["setup_ready"] is True
    assert data["summary_title"] == "OpenAI · 5/5 configured · 0 verified"


def test_setup_catalog_keeps_latest_official_models(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")

    client = TestClient(create_app())
    response = client.get("/api/setup/status")

    assert response.status_code == 200
    providers = response.json()["providers"]
    assert [provider["id"] for provider in providers] == [
        "deepseek",
        "openai",
        "anthropic",
        "gemini",
        "ollama",
    ]
    anthropic = next(provider for provider in providers if provider["id"] == "anthropic")
    assert any(model["id"] == "claude-opus-5-5" for model in anthropic["models"])
    assert any(model["id"] == "claude-opus-5" for model in anthropic["models"])
    openai = next(provider for provider in providers if provider["id"] == "openai")
    assert openai["model"] == "gpt-6.3-astra"
    openai_models = {model["id"]: model for model in openai["models"]}
    assert openai_models["gpt-6.3-astra"] == {
        "id": "gpt-6.3-astra",
        "label": "GPT-6.3 Astra",
        "source": "recommended",
        "available": None,
    }
    assert openai_models["gpt-6.2-sol"]["label"] == "GPT-6.2 Sol"
    assert openai_models["gpt-6-luna"]["label"] == "GPT-6 Luna"
    assert openai["models"][0]["id"] == "old-model"
    assert openai["models"][0]["source"] == "current"
    assert openai["key_configured"] is False
    assert response.json()["model"] == "old-model"
    assert list(openai_models) == ["old-model", "gpt-6.3-astra", "gpt-6.2-astra", "gpt-6.2-sol", "gpt-6-luna"]


def test_setup_test_api_uses_form_values_without_network(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")

    calls = {}

    class FakeClient:
        def complete(self, messages, model, system="", temperature=0.3, **kwargs):
            calls["messages"] = messages
            calls["model"] = model
            calls["system"] = system
            calls["temperature"] = temperature
            calls["kwargs"] = kwargs
            return "ok"

    def fake_get_llm_client(provider, api_key="", base_url=None):
        calls["provider"] = provider
        calls["api_key"] = api_key
        calls["base_url"] = base_url
        return FakeClient()

    monkeypatch.setattr("pantheon.web.app.get_llm_client", fake_get_llm_client)

    client = TestClient(create_app())
    resp = client.post(
        "/api/setup/test",
        json={
            "provider": "openai",
            "model": "gpt-6.3-astra",
            "base_url": "https://api.openai.com/v1",
            "api_key": "sk-test-secret-1234",
        },
    )

    assert resp.status_code == 200
    assert "sk-test-secret-1234" not in resp.text
    data = resp.json()
    assert data["ok"] is True
    assert data["tested"] is True
    assert data["tested_provider"] == "openai"
    assert data["tested_model"] == "gpt-6.3-astra"
    assert calls["provider"] == "openai"
    assert calls["api_key"] == "sk-test-secret-1234"
    assert calls["base_url"] == "https://api.openai.com/v1"
    assert calls["model"] == "gpt-6.3-astra"
    assert calls["kwargs"] == {"max_output_tokens": 8}


def test_gemini_saved_connection_can_be_assigned_and_used_by_cli(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    config_path = tmp_path / "config" / "pantheon.yaml"
    _write_minimal_config(config_path)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-fixture")
    client = TestClient(create_app())

    saved = client.post("/api/connections/save", json={
        "provider": "gemini", "api_key": "gemini-fixture", "model": "gemini-4-neon",
    })
    assert saved.status_code == 200
    assert "gemini-fixture" not in saved.text
    assert saved.json()["role_statuses"][0]["provider"] == "openai"

    models = {role: {"provider": "openai", "model": "gpt-4o"}
              for role in ("hermes", "hephaestus", "athena", "apollo")}
    models["athena"] = {"provider": "gemini", "model": "gemini-4-neon"}
    assigned = client.post("/api/models/defaults", json={"models": models})

    assert assigned.status_code == 200
    cli_runtime = Pantheon(config_path=str(config_path))
    athena = cli_runtime.get_role("athena")
    assert athena.model == "gemini-4-neon"
    assert isinstance(athena.llm_client, GeminiClient)
    assert athena.llm_client.base_url == GEMINI_BASE_URL
    assert athena.llm_client.api_key == "gemini-fixture"
    assert cli_runtime.router.llm_client.provider_name == "openai"


@pytest.mark.parametrize("reply", ["ok", ""])
def test_gemini_setup_probe_checks_text(tmp_path, monkeypatch, reply) -> None:
    monkeypatch.chdir(tmp_path)
    calls = []

    def complete(self, messages, model, system="", temperature=0.3, **kwargs):
        calls.append((self.api_key, self.base_url, model, kwargs))
        return reply

    monkeypatch.setattr(GeminiClient, "complete", complete)
    client = TestClient(create_app())
    resp = client.post("/api/setup/test", json={"provider": "gemini", "api_key": "gemini-fixture", "model": ""})
    assert resp.status_code == 200
    assert resp.json()["tested_provider"] == "gemini"
    assert resp.json()["tested"] is True
    assert resp.json()["ok"] is bool(reply)
    if not reply:
        assert "returned no text" in resp.json()["problem"]
    assert calls == [("gemini-fixture", GEMINI_BASE_URL, "gemini-4-hydrogen",
                      {"max_tokens": 2048, "reasoning_effort": "low"})]


def test_setup_test_api_masks_provider_errors(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")

    class FakeClient:
        def complete(self, messages, model, system="", temperature=0.3, **kwargs):
            raise RuntimeError("provider rejected sk-test-secret-1234")

    monkeypatch.setattr(
        "pantheon.web.app.get_llm_client",
        lambda provider, api_key="", base_url=None: FakeClient(),
    )

    client = TestClient(create_app())
    resp = client.post(
        "/api/setup/test",
        json={
            "provider": "openai",
            "model": "gpt-4o",
            "base_url": "https://api.openai.com/v1",
            "api_key": "sk-test-secret-1234",
        },
    )

    assert resp.status_code == 200
    assert "sk-test-secret-1234" not in resp.text
    data = resp.json()
    assert data["ok"] is False
    assert data["tested"] is True
    assert data["problem"] == "provider rejected sk-t••••1234"


def test_setup_test_anthropic_gateway_uses_anthropic_adapter_and_raw_token(
    tmp_path,
    monkeypatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")
    calls = {}

    class FakeClient:
        def complete(self, messages, model, system="", temperature=0.3, **kwargs):
            calls["model"] = model
            calls["kwargs"] = kwargs
            return "ok"

    def fake_get_llm_client(provider, api_key="", base_url=None):
        calls["provider"] = provider
        calls["api_key"] = api_key
        calls["base_url"] = base_url
        return FakeClient()

    monkeypatch.setattr("pantheon.web.app.get_llm_client", fake_get_llm_client)
    client = TestClient(create_app())
    resp = client.post(
        "/api/setup/test",
        json={
            "provider": "anthropic",
            "model": "claude-opus-5",
            "base_url": "https://api.kie.ai/claude",
            "api_key": "Bearer sk-kie-test",
        },
    )

    assert resp.status_code == 200
    assert resp.json()["ok"] is True
    assert calls == {
        "provider": "anthropic",
        "api_key": "sk-kie-test",
        "base_url": "https://api.kie.ai/claude",
        "model": "claude-opus-5",
        "kwargs": {"max_tokens": 8},
    }


def test_setup_model_refresh_discovers_new_models_without_changing_saved_model(
    tmp_path,
    monkeypatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    config_path = tmp_path / "config" / "pantheon.yaml"
    _write_minimal_config(config_path)

    async def fake_discover(provider, base_url, api_key):
        assert provider == "openai"
        assert base_url == "https://api.openai.com/v1"
        assert api_key == "sk-refresh-secret"
        return [
            {"id": "gpt-6.3-astra", "label": "gpt-6.3-astra"},
            {"id": "gpt-5.6", "label": "gpt-5.6"},
        ]

    monkeypatch.setattr("pantheon.web.app.discover_provider_models", fake_discover)
    client = TestClient(create_app())
    response = client.post(
        "/api/setup/models",
        json={
            "provider": "openai",
            "base_url": "https://api.openai.com/v1",
            "api_key": "sk-refresh-secret",
            "current_model": "gpt-5.6",
        },
    )

    assert response.status_code == 200
    assert "sk-refresh-secret" not in response.text
    data = response.json()
    assert data["ok"] is True
    assert data["preserved_model"] == "gpt-5.6"
    assert data["provider"]["catalog_source"] == "live"
    models = {item["id"]: item for item in data["provider"]["models"]}
    assert models["gpt-5.6"]["source"] == "current"
    assert models["gpt-5.6"]["available"] is True
    assert "gpt-5.6-sol" not in models
    assert models["gpt-6.3-astra"]["source"] == "recommended"
    assert models["gpt-6.3-astra"]["available"] is True
    assert yaml.safe_load(config_path.read_text(encoding="utf-8"))["pantheon"]["hermes"][
        "model"
    ] == "old-model"


def test_setup_model_refresh_keeps_unlisted_current_model(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")

    async def fake_discover(provider, base_url, api_key):
        return [{"id": "gpt-6.3-astra", "label": "gpt-6.3-astra"}]

    monkeypatch.setattr("pantheon.web.app.discover_provider_models", fake_discover)
    client = TestClient(create_app())
    response = client.post(
        "/api/setup/models",
        json={
            "provider": "openai",
            "api_key": "sk-refresh-secret",
            "current_model": "gpt-private-preview",
        },
    )

    assert response.status_code == 200
    models = response.json()["provider"]["models"]
    assert models[0] == {
        "id": "gpt-private-preview",
        "label": "gpt-private-preview",
        "source": "current",
        "available": False,
    }
    model_map = {item["id"]: item for item in models}
    assert "gpt-5.6" not in model_map
    assert model_map["gpt-6.3-astra"]["source"] == "recommended"
    assert model_map["gpt-6.3-astra"]["available"] is True


def test_setup_model_refresh_distinguishes_recommendations_from_account_access(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")

    async def fake_discover(provider, base_url, api_key):
        return [{"id": "gpt-6.2-sol", "label": "gpt-6.2-sol"}]

    monkeypatch.setattr("pantheon.web.app.discover_provider_models", fake_discover)
    response = TestClient(create_app()).post(
        "/api/setup/models",
        json={
            "provider": "openai",
            "api_key": "sk-refresh-secret",
            "current_model": "gpt-6.3-astra",
        },
    )

    assert response.status_code == 200
    models = {item["id"]: item for item in response.json()["provider"]["models"]}
    assert set(models) == {"gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.2-astra", "gpt-6-luna"}
    assert models["gpt-6.2-astra"]["available"] is False
    assert models["gpt-6.3-astra"]["source"] == "current"
    assert models["gpt-6.3-astra"]["available"] is False
    assert models["gpt-6.2-sol"]["available"] is True


def test_setup_model_refresh_uses_cache_after_provider_failure(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")
    outcomes = iter([
        [{"id": "gpt-6.3-astra", "label": "gpt-6.3-astra"}],
        RuntimeError("provider unavailable sk-refresh-secret"),
    ])

    async def fake_discover(provider, base_url, api_key):
        outcome = next(outcomes)
        if isinstance(outcome, Exception):
            from pantheon.web.model_catalog import ModelDiscoveryError

            raise ModelDiscoveryError(str(outcome))
        return outcome

    monkeypatch.setattr("pantheon.web.app.discover_provider_models", fake_discover)
    client = TestClient(create_app())
    payload = {
        "provider": "openai",
        "api_key": "sk-refresh-secret",
        "current_model": "gpt-5.6",
    }
    first = client.post("/api/setup/models", json=payload)
    second = client.post("/api/setup/models", json=payload)

    assert first.json()["ok"] is True
    assert second.status_code == 200
    assert second.json()["ok"] is False
    assert second.json()["provider"]["catalog_source"] == "cache"
    assert "sk-refresh-secret" not in second.text
    cached_models = {item["id"]: item for item in second.json()["provider"]["models"]}
    assert cached_models["gpt-5.6"]["source"] == "current"
    assert cached_models["gpt-6.3-astra"]["source"] == "recommended"
    assert cached_models["gpt-6.3-astra"]["available"] is True


@pytest.mark.parametrize(("provider", "endpoint", "model"), [
    ("openai", "https://api.openai.com/v1", "gpt-6.3-astra"),
    ("gemini", GEMINI_BASE_URL, "gemini-4-neon"),
])
def test_background_model_refresh_checks_configured_official_catalog_once_per_ttl(
    tmp_path,
    monkeypatch,
    provider,
    endpoint,
    model,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    _write_minimal_config(tmp_path / "config" / "pantheon.yaml")
    (tmp_path / ".env").write_text(
        f"{provider.upper()}_API_KEY=sk-background-secret\n",
        encoding="utf-8",
    )
    calls = []

    async def fake_discover(provider, base_url, api_key):
        calls.append((provider, base_url, api_key))
        return [{"id": model, "label": model}]

    monkeypatch.setattr("pantheon.web.app.discover_provider_models", fake_discover)
    app = create_app()

    first = asyncio.run(app.state.refresh_model_catalogs())
    second = asyncio.run(app.state.refresh_model_catalogs())

    assert first == {"refreshed": [provider], "fresh": [], "failed": []}
    assert second == {"refreshed": [], "fresh": [provider], "failed": []}
    assert calls == [(provider, endpoint, "sk-background-secret")]
    cache_path = tmp_path / ".pantheon" / "model_catalog.json"
    assert cache_path.exists()
    if provider == "gemini":
        cache = json.loads(cache_path.read_text())
        next(iter(cache["catalogs"].values()))["models"].append({"id": "gemini-nano-banana-3"})
        cache_path.write_text(json.dumps(cache))

    response = TestClient(app).get("/api/setup/status")
    updated = next(
        item
        for item in response.json()["providers"]
        if item["id"] == provider
    )
    assert updated["catalog_source"] == "cache"
    assert any(item["id"] == model and item["available"] is True for item in updated["models"])
    assert all(item["id"] != "gemini-nano-banana-3" for item in updated["models"])


def test_background_model_refresh_never_contacts_custom_base_url(
    tmp_path,
    monkeypatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    config_path = tmp_path / "config" / "pantheon.yaml"
    _write_minimal_config(config_path)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["llm_providers"]["openai"]["base_url"] = "https://gateway.example/v1"
    config_path.write_text(
        yaml.safe_dump(config, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    (tmp_path / ".env").write_text(
        "OPENAI_API_KEY=sk-third-party-secret\n",
        encoding="utf-8",
    )

    async def unexpected_discover(provider, base_url, api_key):
        raise AssertionError("custom provider must not be contacted in the background")

    monkeypatch.setattr("pantheon.web.app.discover_provider_models", unexpected_discover)
    app = create_app()

    result = asyncio.run(app.state.refresh_model_catalogs())

    assert result == {"refreshed": [], "fresh": [], "failed": []}
    assert not (tmp_path / ".pantheon" / "model_catalog.json").exists()


def test_setup_status_reports_mixed_provider_matrix(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    _write_mixed_config(tmp_path / "config" / "pantheon.yaml")
    (tmp_path / ".env").write_text("OPENAI_API_KEY=sk-openai-9999\n", encoding="utf-8")

    client = TestClient(create_app())
    status_resp = client.get("/api/setup/status")
    check_resp = client.post("/api/setup/check")

    assert status_resp.status_code == 200
    data = status_resp.json()
    assert data["setup_ready"] is False
    assert data["summary_title"] == "Mixed providers · 4/5 configured · 0 verified"
    roles = {item["role"]: item for item in data["role_statuses"]}
    assert roles["hermes"]["provider_label"] == "OpenAI"
    assert roles["hephaestus"]["provider_label"] == "Anthropic"
    assert roles["hephaestus"]["status"] == "missing_key"
    assert roles["chronos"]["status"] == "no_key_needed"

    assert check_resp.status_code == 200
    check_data = check_resp.json()
    assert check_data["ok"] is False
    assert "ANTHROPIC_API_KEY is not configured." in check_data["problems"]


AUTH_ENV_KEYS = (
    "PANTHEON_UI_AUTH_ENABLED",
    "PANTHEON_UI_USERNAME",
    "PANTHEON_UI_PASSWORD",
    "PANTHEON_UI_PASSWORD_HASH",
    "PANTHEON_UI_SESSION_SECRET",
)


def _clear_auth_env(monkeypatch) -> None:
    for key in AUTH_ENV_KEYS:
        monkeypatch.delenv(key, raising=False)


def test_auth_disabled_by_default_keeps_workspace_available(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_auth_env(monkeypatch)

    client = TestClient(create_app())

    status = client.get("/api/auth/status")
    assert status.status_code == 200
    assert status.json()["enabled"] is False
    assert status.json()["authenticated"] is True

    workspace = client.get("/api/workspace")
    assert workspace.status_code == 200


def test_info_reports_local_runtime_paths(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_auth_env(monkeypatch)

    client = TestClient(create_app())
    resp = client.get("/api/info")

    assert resp.status_code == 200
    data = resp.json()
    assert data["ui_version"] == __version__
    assert data["backend_version"] == __version__
    assert data["python_version"] == sys.version.split()[0]
    assert data["workspace_path"] == str(tmp_path)
    assert data["config_path"] == str(tmp_path / "config" / "pantheon.yaml")
    assert data["env_path"] == str(tmp_path / ".env")


def test_security_save_enables_login_and_protects_sensitive_api(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_auth_env(monkeypatch)
    app = create_app()
    admin = TestClient(app)

    enabled = admin.post(
        "/api/security/save",
        json={"enabled": True, "username": "admin", "password": "local-pass-123"},
    )
    assert enabled.status_code == 200
    data = enabled.json()
    assert data["enabled"] is True
    assert data["authenticated"] is True
    assert data["username"] == "admin"

    env_text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "PANTHEON_UI_AUTH_ENABLED=true" in env_text
    assert "PANTHEON_UI_USERNAME=admin" in env_text
    assert "PANTHEON_UI_PASSWORD_HASH=" in env_text
    assert "pbkdf2_sha256$" in env_text
    assert "local-pass-123" not in env_text

    guest = TestClient(app)
    blocked = guest.get("/api/workspace")
    assert blocked.status_code == 401

    bad_login = guest.post(
        "/api/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    good_login = guest.post(
        "/api/auth/login",
        json={"username": "admin", "password": "local-pass-123"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["authenticated"] is True

    allowed = guest.get("/api/workspace")
    assert allowed.status_code == 200


def test_security_save_can_disable_login_after_authentication(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    _clear_auth_env(monkeypatch)
    app = create_app()
    client = TestClient(app)

    assert client.post(
        "/api/security/save",
        json={"enabled": True, "username": "admin", "password": "local-pass-123"},
    ).status_code == 200

    disabled = client.post(
        "/api/security/save",
        json={"enabled": False, "username": "admin", "password": ""},
    )
    assert disabled.status_code == 200
    assert disabled.json()["enabled"] is False

    guest = TestClient(app)
    workspace = guest.get("/api/workspace")
    assert workspace.status_code == 200


def test_auto_refresh_includes_saved_keys_for_inactive_providers(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / 'config/pantheon.yaml')
    config_path = tmp_path / 'config/pantheon.yaml'
    config = yaml.safe_load(config_path.read_text())
    config['llm_providers']['openai'] = {'base_url': 'https://api.deepseek.com', 'api_key': '${DEEPSEEK_API_KEY}'}
    config_path.write_text(yaml.safe_dump(config))
    (tmp_path / '.env').write_text('OPENAI_API_KEY=test-openai\nANTHROPIC_API_KEY=test-anthropic\n')
    calls = []
    async def discover(provider, base_url, api_key):
        calls.append((provider, base_url, api_key))
        return [{'id': 'gpt-6.1-sol' if provider == 'openai' else 'claude-haiku-5-5'}]
    monkeypatch.setattr('pantheon.web.app.discover_provider_models', discover)
    app = create_app()
    result = asyncio.run(app.state.refresh_model_catalogs())
    assert result['refreshed'] == ['openai', 'anthropic']
    assert calls == [('openai', 'https://api.openai.com/v1', 'test-openai'), ('anthropic', 'https://api.anthropic.com', 'test-anthropic')]
    providers = TestClient(app).get('/api/setup/status').json()['providers']
    assert next(p for p in providers if p['id'] == 'openai')['catalog_refresh_status'] == 'ready'


def test_refresh_failure_retains_cache_and_surfaces_sanitized_error(tmp_path, monkeypatch):
    from pantheon.web.model_catalog import ModelDiscoveryError
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / 'config/pantheon.yaml')
    (tmp_path / '.env').write_text('OPENAI_API_KEY=test-private-secret\n')
    async def success(*args):
        return [{'id': 'gpt-6.1-sol'}]
    monkeypatch.setattr('pantheon.web.app.discover_provider_models', success)
    app = create_app()
    asyncio.run(app.state.refresh_model_catalogs())
    monkeypatch.setattr('pantheon.web.app.time.time', lambda: 2000000000)
    async def failure(*args):
        raise ModelDiscoveryError('rejected test-private-secret')
    monkeypatch.setattr('pantheon.web.app.discover_provider_models', failure)
    assert asyncio.run(app.state.refresh_model_catalogs())['failed'] == ['openai']
    response = TestClient(app).get('/api/setup/status')
    provider = next(p for p in response.json()['providers'] if p['id'] == 'openai')
    assert provider['catalog_refresh_status'] == 'error'
    assert 'test-private-secret' not in response.text
    assert any(item['id'] == 'gpt-6.1-sol' for item in provider['models'])


def test_keyless_public_sync_updates_recommendations_without_claiming_access(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('PANTHEON_MODEL_DOCS_SYNC', '1')
    async def discover(provider):
        return [{'id': 'gpt-6.1-sol' if provider == 'openai' else 'claude-haiku-5-5', 'label': 'new release'}]
    monkeypatch.setattr('pantheon.web.app.discover_documented_models', discover)
    app = create_app()
    asyncio.run(app.state.refresh_documented_catalogs())
    providers = TestClient(app).get('/api/setup/status').json()['providers']
    for provider_id in ['openai', 'anthropic']:
        provider = next(p for p in providers if p['id'] == provider_id)
        assert provider['catalog_source'] == 'documented'
        assert not provider['key_configured']
        assert provider['models'][0]['available'] is None
        assert any(model['label'] == 'new release' for model in provider['models'])
        if provider_id == 'openai':
            assert provider['models'][0]['id'] == 'gpt-6.3-astra'


def test_gemini_verified_choice_is_independent_of_other_role_keys(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PANTHEON_WORKSPACE", str(tmp_path))
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    (tmp_path / 'config').mkdir()
    (tmp_path / 'config/pantheon.yaml').write_text("pantheon:\n  roles: {}\n")
    monkeypatch.setattr(GeminiClient, "complete", lambda *args, **kwargs: "ok")
    client = TestClient(create_app())
    choice = {"provider": "gemini", "model": "gemini-4-hydrogen"}
    assert client.post("/api/connections/save", json={**choice, "api_key": "test-only"}).status_code == 200
    assert client.post("/api/setup/test", json=choice).json()["ok"]
    roles = {name: choice for name in ("hermes", "hephaestus", "athena", "apollo")}
    roles["athena"] = {"provider": "openai", "model": "gpt-6.1-sol"}
    resp = client.post("/api/models/status", json={"overrides": roles})
    statuses = {item["role"]: item for item in resp.json()["role_statuses"]}
    assert statuses["hermes"]["status"] == "verified"
    assert statuses["athena"]["status"] == "missing_key"
    resp = client.post("/api/models/defaults", json={"models": roles})
    assert resp.status_code == 400
    assert "Athena" in resp.text and "OpenAI" in resp.text
    assert client.post("/api/media/settings", json={"vision_provider": "gemini"}).json()["health"]["vision"]["state"] == "untested"


def test_openai_live_and_cached_menus_hide_legacy_preserve_current(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _write_minimal_config(tmp_path / 'config/pantheon.yaml')
    (tmp_path / '.env').write_text('OPENAI_API_KEY=local-catalog-test\n')

    async def discover(*args, **kwargs):
        return [{'id': name} for name in ('gpt-5.4-nano', 'gpt-5.4-mini-2026-03-17', 'gpt-4o',
                                          'gpt-6.2-astra', 'gpt-6.4-preview')]

    monkeypatch.setattr('pantheon.web.app.discover_provider_models', discover)
    client = TestClient(create_app())
    live = client.post('/api/setup/models', json={'provider': 'openai', 'current_model': 'gpt-5.4-nano'})
    cached = next(p for p in client.get('/api/setup/status').json()['providers'] if p['id'] == 'openai')
    assert cached['catalog_source'] == 'cache'
    for source in [live.json()['provider'], cached]:
        models = {item['id']: item for item in source['models']}
        assert models['gpt-6.3-astra']['available'] is False
        assert models['gpt-6.2-astra']['available'] is True
        assert 'gpt-6.4-preview' in models
        assert 'gpt-5.4-mini-2026-03-17' not in models and 'gpt-4o' not in models
        if source is cached:
            assert 'gpt-5.4-nano' not in models
        else:
            assert models['gpt-5.4-nano']['source'] == 'current'
