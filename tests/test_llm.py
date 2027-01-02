"""Tests for LLM clients without real provider requests."""

import json
from contextlib import nullcontext
from unittest.mock import MagicMock, patch

import httpx
import pytest
from openai import OpenAI

from pantheon.core.calls import call_scope
from pantheon.llm import get_llm_client
from pantheon.llm.anthropic_client import AnthropicClient
from pantheon.llm.base import BaseLLMClient
from pantheon.llm.gemini_client import GEMINI_BASE_URL, GEMINI_DEFAULT_MODEL, GeminiClient
from pantheon.llm.ollama_client import OllamaClient
from pantheon.llm.openai_client import OpenAIClient


def test_factory_creates_openai():
    c = get_llm_client("openai", api_key="sk-test")
    assert isinstance(c, OpenAIClient)
    assert c.api_key == "sk-test"


def test_factory_creates_anthropic():
    c = get_llm_client("anthropic", api_key="sk-ant-test")
    assert isinstance(c, AnthropicClient)
    assert c.api_key == "sk-ant-test"


def test_factory_creates_ollama():
    c = get_llm_client("ollama")
    assert isinstance(c, OllamaClient)
    assert "11434" in c.base_url


@pytest.mark.parametrize("streaming", [False, True], ids=["complete", "stream"])
def test_gemini_chat_completions_uses_google_endpoint(streaming):
    client = get_llm_client("gemini", api_key="gemini-fixture")
    assert isinstance(client, GeminiClient)
    assert client.default_model == GEMINI_DEFAULT_MODEL

    def handle(request):
        assert str(request.url) == f"{GEMINI_BASE_URL}/chat/completions"
        assert request.headers["authorization"] == "Bearer gemini-fixture"
        body = json.loads(request.content)
        assert body["model"] == GEMINI_DEFAULT_MODEL
        assert body["max_tokens"] == 4096
        assert "reasoning_effort" not in body
        assert body.get("stream", False) is streaming
        message = {"content": "Gemini reply", "role": "assistant"}
        choice = {"index": 0, "finish_reason": "stop"}
        response = {"id": "gemini-test", "created": 0, "model": GEMINI_DEFAULT_MODEL}
        if streaming:
            assert body["stream_options"] == {"include_usage": True}
            response.update(object="chat.completion.chunk", choices=[{**choice, "delta": message}])
            return httpx.Response(
                200, headers={"content-type": "text/event-stream"},
                text=f"data: {json.dumps(response)}\n\ndata: [DONE]\n\n",
            )
        response.update(object="chat.completion", choices=[{**choice, "message": message}])
        return httpx.Response(200, json=response)

    deltas = []
    with httpx.Client(transport=httpx.MockTransport(handle)) as http_client:
        client._client = OpenAI(api_key=client.api_key, base_url=client.base_url, http_client=http_client)
        scope = call_scope("hermes", "execution", sink=deltas.append) if streaming else nullcontext()
        with scope:
            assert client.complete([{"role": "user", "content": "Hi"}], "", max_tokens=4096) == "Gemini reply"
    assert deltas == (["Gemini reply"] if streaming else [])


def test_gemini_does_not_use_openai_key_as_fallback(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "an-unrelated-key")
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        get_llm_client("gemini").complete([{"role": "user", "content": "Hi"}], "")


@pytest.mark.parametrize("streaming", [False, True], ids=["complete", "stream"])
@pytest.mark.parametrize(
    ("provider", "model", "options", "expected"),
    [
        ("ollama", "gemma4:12b", {}, {"reasoning_effort": "none"}),
        ("ollama", "gemma4-local:12b", {}, {"reasoning_effort": "none"}),
        ("ollama", "gemma4:12b", {"reasoning_effort": "low"}, {"reasoning_effort": "low"}),
        ("ollama", "qwen3:8b", {}, {}),
        ("ollama", "gpt-oss:20b", {}, {}),
        ("openai", "gemma4:12b", {}, {}),
        ("deepseek", "gemma4:12b", {}, {}),
    ],
)
def test_chat_reasoning_effort_is_scoped_to_ollama_gemma4(provider, model, options, expected, streaming):
    base_url = "http://fixture.test"
    if provider == "ollama":
        client = OllamaClient(base_url=base_url)
    else:
        client = OpenAIClient(api_key="fixture", base_url=f"{base_url}/v1")
        client.provider_name = provider

    requests = []

    def handle(request):
        assert request.url.path == "/v1/chat/completions"
        requests.append(json.loads(request.content))
        response = {"id": "fixture", "created": 0, "model": model}
        choice = {"index": 0, "finish_reason": "stop"}
        message = {"role": "assistant", "content": "ok"}
        if streaming:
            response.update(object="chat.completion.chunk", choices=[{**choice, "delta": message}])
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                text=f"data: {json.dumps(response)}\n\ndata: [DONE]\n\n",
            )
        response.update(object="chat.completion", choices=[{**choice, "message": message}])
        return httpx.Response(200, json=response)

    deltas = []
    transport = httpx.MockTransport(handle)
    with OpenAI(api_key=client.api_key, base_url=client.base_url, http_client=httpx.Client(transport=transport)) as sdk:
        client._client = sdk
        scope = call_scope("hermes", "execution", sink=deltas.append) if streaming else nullcontext()
        with scope:
            result = client.complete([{"role": "user", "content": "Reply with exactly: ok"}], model, max_tokens=8, **options)

    assert result == "ok"
    assert deltas == (["ok"] if streaming else [])
    assert len(requests) == 1
    body = requests[0]
    assert body["model"] == model
    assert body["max_tokens"] == 8
    assert body.get("stream", False) is streaming
    assert {key: body[key] for key in ("reasoning_effort", "think") if key in body} == expected


def test_factory_unknown_provider_raises():
    with pytest.raises(ValueError, match="Unknown LLM provider"):
        get_llm_client("nonexistent")


def test_openai_complete():
    fake_response = MagicMock()
    fake_response.choices = [MagicMock()]
    fake_response.choices[0].message.content = "hello from gpt"

    fake_client = MagicMock()
    fake_client.chat.completions.create.return_value = fake_response

    with patch("openai.OpenAI", return_value=fake_client):
        c = OpenAIClient(api_key="sk-test")
        result = c.complete(
            messages=[{"role": "user", "content": "hi"}],
            model="gpt-4o",
        )
    assert result == "hello from gpt"
    fake_client.chat.completions.create.assert_called_once()
    fake_client.responses.create.assert_not_called()


@pytest.mark.parametrize(
    "model", ["gpt-5.5", "gpt-6.3-astra", "gpt-6.2-astra", "gpt-6-astra", "gpt-6-sol", "gpt-6-luna"]
)
def test_openai_latest_models_use_responses_api(model):
    fake_response = MagicMock()
    fake_response.output_text = "hello from responses"

    fake_client = MagicMock()
    fake_client.responses.create.return_value = fake_response

    with patch("openai.OpenAI", return_value=fake_client):
        c = OpenAIClient(api_key="sk-test")
        result = c.complete(
            messages=[{"role": "user", "content": "hi"}],
            model=model,
            system="be brief",
            temperature=0.2,
            top_p=0.9,
            top_logprobs=3,
            logprobs=True,
        )
    assert result == "hello from responses"
    fake_client.responses.create.assert_called_once()
    call_kwargs = fake_client.responses.create.call_args.kwargs
    assert call_kwargs["model"] == model
    assert call_kwargs["instructions"] == "be brief"
    assert call_kwargs["input"] == [{"role": "user", "content": "hi"}]
    assert "temperature" not in call_kwargs
    assert "top_p" not in call_kwargs
    assert "top_logprobs" not in call_kwargs
    assert "logprobs" not in call_kwargs
    fake_client.chat.completions.create.assert_not_called()


def test_future_openai_major_models_use_responses_api():
    fake_response = MagicMock()
    fake_response.output_text = "hello from the future"
    fake_client = MagicMock()
    fake_client.responses.create.return_value = fake_response

    with patch("openai.OpenAI", return_value=fake_client):
        c = OpenAIClient(api_key="sk-test")
        result = c.complete(
            messages=[{"role": "user", "content": "hi"}],
            model="gpt-6",
        )

    assert result == "hello from the future"
    fake_client.responses.create.assert_called_once()
    fake_client.chat.completions.create.assert_not_called()


def test_anthropic_complete():
    # Mock the response with content blocks
    fake_block = MagicMock()
    fake_block.text = "hello from claude"
    fake_response = MagicMock()
    fake_response.content = [fake_block]

    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_response

    with patch("anthropic.Anthropic", return_value=fake_client):
        c = AnthropicClient(api_key="sk-ant-test")
        result = c.complete(
            messages=[{"role": "user", "content": "hi"}],
            model="claude-sonnet-4-20250514",
            system="be brief",
        )
    assert result == "hello from claude"
    # Verify system prompt was passed
    call_kwargs = fake_client.messages.create.call_args.kwargs
    assert call_kwargs["system"] == "be brief"


@pytest.mark.parametrize("model", ["claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5", "claude-fable-5-1"])
def test_anthropic_current_models_omit_unsupported_sampling_parameters(model):
    fake_response = MagicMock()
    fake_response.content = [MagicMock(text="hello from opus 5.5")]
    fake_client = MagicMock()
    fake_client.messages.create.return_value = fake_response

    with patch("anthropic.Anthropic", return_value=fake_client):
        client = AnthropicClient(api_key="sk-ant-test")
        result = client.complete(
            messages=[{"role": "user", "content": "hi"}],
            model=model,
            temperature=0.3,
            top_p=0.8,
            top_k=10,
        )

    assert result == "hello from opus 5.5"
    call_kwargs = fake_client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == model
    assert call_kwargs["max_tokens"] == 4096
    assert "temperature" not in call_kwargs
    assert "top_p" not in call_kwargs
    assert "top_k" not in call_kwargs


def test_anthropic_compatible_gateway_uses_bearer_auth_token():
    fake_client = MagicMock()

    with patch("anthropic.Anthropic", return_value=fake_client) as constructor:
        client = AnthropicClient(
            api_key="Bearer sk-kie-test",
            base_url="https://api.kie.ai/claude",
        )
        assert client._get_client() is fake_client

    constructor.assert_called_once_with(
        auth_token="sk-kie-test",
        base_url="https://api.kie.ai/claude",
        timeout=120.0,
        max_retries=1,
    )


def test_openai_uses_default_model_when_empty():
    c = OpenAIClient(api_key="sk-test")
    assert c.default_model == "gpt-6.3-astra"


def test_anthropic_uses_default_model_when_empty():
    c = AnthropicClient(api_key="sk-ant-test")
    assert c.default_model.startswith("claude")


def test_base_client_is_abstract():
    with pytest.raises(TypeError):
        BaseLLMClient()
