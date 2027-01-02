"""Per-request reasoning preferences shared by CLI, Web and Desktop."""
import copy

EFFORTS = {
    "off": "Respond directly without an extended reasoning phase.",
    "low": "Use a lightweight approach. Avoid unnecessary investigation.",
    "medium": "Check the main assumptions and verify the result.",
    "high": "Reason carefully, evaluate alternatives and verify edge cases before answering.",
}


def _with_effort(client, effort):
    # Never mutate a shared provider or bypass its streaming, usage or budget wrappers.
    client = getattr(client, "_pantheon_original_client", client)
    scoped = copy.copy(client)
    scoped._pantheon_original_client = client

    def complete(messages, model="", system="", **options):
        target = model or client.default_model
        provider = getattr(client, "provider_name", "")
        if provider == "deepseek" and (target == "deepseek-flash" or target.startswith("deepseek-v4")):
            options["extra_body"] = {**(options.get("extra_body") or {}),
                                     "thinking": {"type": "disabled" if effort == "off" else "enabled"}}
            if effort != "off":
                options.setdefault("reasoning_effort", effort)
        elif effort != "off" and getattr(client, "_uses_responses_api", lambda _: False)(target):
            options.setdefault("reasoning", {"effort": effort})
        elif provider == "gemini" and effort != "off":
            options.setdefault("reasoning_effort", effort)
        else:
            system = f"{system}\n{EFFORTS[effort]} Preserve the required output format.".strip()
        return client.complete(messages=messages, model=model, system=system, **options)

    scoped.complete = complete
    return scoped


def configure_effort(snapshot, effort):
    """The router and roles belong to this request. Their clients may be shared."""
    for owner in [snapshot.router, *snapshot.roles.values()]:
        if getattr(owner, "name", "") in {"mnemosyne", "themis"}:
            owner.config = {**owner.config, "effort": effort}
        if getattr(owner, "llm_client", None) is not None:
            owner.llm_client = _with_effort(owner.llm_client, effort)
