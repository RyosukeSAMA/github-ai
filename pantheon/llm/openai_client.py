"""OpenAI / OpenAI-compatible client."""

from __future__ import annotations

import re
from typing import Any

from pantheon.llm.base import BaseLLMClient


def is_responses_api_model(model: str) -> bool:
    """Return whether an official OpenAI GPT model requires Responses API handling."""
    match = re.match(r"^gpt-(\d+)(?:[.\-]|$)", (model or "").lower())
    return bool(match and int(match.group(1)) >= 5)


class OpenAIClient(BaseLLMClient):
    """Calls OpenAI APIs. Uses Chat Completions for compatible endpoints."""

    default_model = "gpt-6.3-astra"
    provider_name = "openai"

    def __init__(self, api_key: str = "", base_url: str | None = None) -> None:
        super().__init__(api_key=api_key, base_url=base_url)
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                from openai import OpenAI
            except ImportError as e:
                raise ImportError(
                    "openai package is required: pip install openai"
                ) from e
            kwargs: dict[str, Any] = {"timeout": 120.0, "max_retries": 0 if self.budget is not None else 1}
            if self.api_key:
                kwargs["api_key"] = self.api_key
            if self.base_url:
                kwargs["base_url"] = self.base_url
            self._client = OpenAI(**kwargs)
        return self._client

    def _uses_official_openai_endpoint(self) -> bool:
        if not self.base_url:
            return True
        return "api.openai.com" in self.base_url

    def _uses_responses_api(self, model: str) -> bool:
        return self._uses_official_openai_endpoint() and is_responses_api_model(
            model or self.default_model
        )

    def _chat_completion_options(self, model: str, options: dict[str, Any]) -> dict[str, Any]:
        if self.provider_name == "ollama" and model.lower().startswith("gemma4"):
            # Gemma 4 thinking can consume the entire connection probe budget.
            options.setdefault("reasoning_effort", "none")
        return options

    @staticmethod
    def _flatten_response_text(resp: Any) -> str:
        output_text = getattr(resp, "output_text", None)
        if output_text:
            return str(output_text).strip()

        parts: list[str] = []
        for item in getattr(resp, "output", []) or []:
            for content in getattr(item, "content", []) or []:
                text = getattr(content, "text", None)
                if text:
                    parts.append(str(text))
        return "".join(parts).strip()

    def complete(
        self,
        messages: list[dict[str, str]],
        model: str,
        system: str = "",
        temperature: float = 0.3,
        **kwargs: Any,
    ) -> str:
        client = self._get_client()
        full_messages = list(messages)
        if system:
            full_messages = [{"role": "system", "content": system}] + full_messages

        target_model = model or self.default_model
        if self._uses_responses_api(target_model):
            response_kwargs = dict(kwargs)
            for unsupported in (
                "max_tokens",
                "temperature",
                "top_p",
                "top_logprobs",
                "logprobs",
            ):
                response_kwargs.pop(unsupported, None)
            resp = client.responses.create(
                model=target_model,
                input=list(messages),
                instructions=system or None,
                **response_kwargs,
            )
            self._record_usage(target_model, resp, responses_api=True)
            return self._flatten_response_text(resp)

        resp = client.chat.completions.create(
            model=target_model,
            messages=full_messages,
            temperature=temperature,
            **self._chat_completion_options(target_model, kwargs),
        )
        self._record_usage(target_model, resp)
        return (resp.choices[0].message.content or "").strip()


    def stream_complete(self, messages, model, system='', temperature=.3, **kwargs):
        """Consume provider deltas once; close the stream on stop/error."""
        from pantheon.core.calls import text_delta
        target = model or self.default_model
        responses = self._uses_responses_api(target)
        if responses:
            for key in ('max_tokens', 'temperature', 'top_p', 'top_logprobs', 'logprobs'):
                kwargs.pop(key, None)
            stream = self._get_client().responses.create(model=target, input=messages,
                instructions=system or None, stream=True, **kwargs)
        else:
            full = ([{'role':'system', 'content':system}] if system else []) + list(messages)
            options = kwargs.pop('stream_options', {})
            stream = self._get_client().chat.completions.create(model=target, messages=full,
                temperature=temperature, stream=True, stream_options={**options, 'include_usage':True},
                **self._chat_completion_options(target, kwargs))
        parts, final, completed = [], None, False
        try:
            for event in stream:
                if responses:
                    kind = getattr(event, 'type', '')
                    if kind in {'error', 'response.failed', 'response.incomplete'}:
                        raise RuntimeError('Provider stream failed or returned an incomplete response')
                    if kind == 'response.output_text.delta':
                        delta = getattr(event, 'delta', '')
                        parts.append(delta)
                        text_delta(delta)
                    elif kind == 'response.completed':
                        final, completed = event.response, True
                else:
                    if getattr(event, 'usage', None) is not None:
                        final = event
                    for choice in getattr(event, 'choices', []) or []:
                        delta = getattr(getattr(choice, 'delta', None), 'content', '') or ''
                        if delta:
                            parts.append(delta)
                            text_delta(delta)
                        reason = getattr(choice, 'finish_reason', None)
                        if reason in {'length', 'content_filter'}:
                            raise RuntimeError('Provider stopped before completing the response: ' + reason)
                        completed = completed or reason in {'stop', 'tool_calls', 'function_call'}
            if not completed:
                raise RuntimeError('Provider stream ended without a completion event')
            if final is not None:
                self._record_usage(target, final, responses_api=responses)
            return ''.join(parts).strip()
        finally:
            stream.close()
