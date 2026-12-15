# Frequently Asked Questions

## General

### What is Pantheon, in one sentence?

A framework where multiple specialized AI agents (called "gods") collaborate on tasks, coordinated by an orchestrator (Hermes).

### Why the Greek mythology theme?

It's a memorable mental model: each "god" has a domain (Hephaestus = forge = code, Athena = wisdom = research). You can rename them however you like.

### Is Pantheon production-ready?

**No.** Pantheon is still in alpha. It now includes an optional local login lock and persistent local memory, but it is not a multi-user security boundary and does not yet provide production-grade rate limiting, audit logs, or distributed execution. Use it for local experiments and prototypes.

### How is this different from LangChain / AutoGen / CrewAI?

| Framework | Focus | Pantheon |
|-----------|-------|----------|
| LangChain | Composable LLM chains | Different abstraction (role-based, not chain-based) |
| AutoGen | Multi-agent conversations | Pantheon has one orchestrator, not free-form chats |
| CrewAI | Roles + tasks | Very similar! Pantheon is lighter, has explicit models per role, no CrewAI-specific dependencies |

Pantheon is intentionally **small**. No heavy framework. Read the code in an afternoon.

## Configuration

### Do I need both OpenAI and Anthropic keys?

No. All four chat roles can share a single provider, including a local Ollama installation. Chronos schedules tasks locally. [Iris](roles/iris.md) uses a separately configured Gemini or OpenAI image model.

### Why does Pantheon show six gods but only four chat models?

Hermes, Hephaestus, Athena and Apollo use chat models. Set their assignments in **Models**. Choose the image model for Iris in **Media**. Chronos needs no model to schedule a job. You can use one Google AI Studio key for Gemini chat, file analysis and image generation if the account has access to each model. Test the capabilities separately.

### Can I use a model not in the dropdown?

Yes. In Web Setup, enable `Use custom model ID`, or edit the role's `model:` field directly. Pantheon passes that ID to the provider, so an invalid or unavailable model will fail when the API is tested or called.

### Can I add a new provider (e.g. Cohere, Mistral)?

Yes. Create `pantheon/llm/<provider>_client.py` implementing `BaseLLMClient`, then register it in `pantheon/llm/__init__.py: get_llm_client()`. The interface is two methods: `complete()`.

### Can I disable a role?

In `pantheon.yaml`:
```yaml
pantheon:
  roles:
    chronos:
      enabled: false
```

### How do I change the planner (Hermes's) model?

In `pantheon.yaml`:
```yaml
pantheon:
  hermes:
    model: gpt-5.5
    provider: openai
```

Use your strongest model here — Hermes's planning quality bounds the whole system's quality.

## Usage

### Can I stream the output?

The Web UI streams lifecycle, planning, tool, and completion events over SSE. The current LLM adapters still return each model response as one completed result rather than provider-level token chunks.

### Can roles call each other?

Only via Hermes in `multi` mode. There is no unrestricted role-to-role conversation loop; Hermes owns the plan, executes the steps, and synthesizes the result.

### Can I save conversation history?

Yes in the Web UI. Conversations are stored in `.pantheon/conversations.json` with a browser cache, JSON export/import, archive/restore, and deletion controls, while confirmed long-term memories are stored in `.pantheon/memory.sqlite`. CLI and SDK callers should still manage their own conversation transcript when they need full session history.

### Can I use Pantheon from a FastAPI / Django app?

Yes — just instantiate `Pantheon()` once at startup and call `p.ask()` from your endpoints. Don't create a new instance per request.

### How much do calls cost?

Request counts vary: explicit direct-role tasks skip planning; Auto uses a planner, Multi-role adds synthesis, and tools/context compaction/media or bounded recovery can add calls. Use Settings → Info → Budgets or `pantheon budgets` to inspect actual attempts and set caps. Token rates and per-media-operation prices are user-supplied local estimates, not provider invoices.

### Can I use images, PDFs or audio?

Yes. Gemini, OpenAI and Anthropic can read images and PDFs. Iris uses a Gemini or OpenAI image model. Audio transcription uses OpenAI. See [workflows](workflows.md). Browser dictation is separate and depends on browser support.

### Can I continue a failed task?

Use Web Info → Task history → Resume failed steps or `pantheon tasks --resume ID`. Successful checkpoints are reused. Review uncertain external actions first. Older tasks without checkpoints must be restarted from their saved request.

### Is Windows native now?

Yes: the PowerShell installer, per-user startup service and ConPTY terminal do not require Ubuntu/WSL. WSL remains optional. See [setup](setup.md).

## Errors

### "No API key for provider 'X'"

Set the key in `.env` or the shell. See [setup.md](setup.md).

### "Role 'X' is not registered"

You used `p.ask(..., mode="role:nonexistent")` or the planner hallucinated a role. Check `pantheon.yaml` and `pantheon.roles.__init__`.

### Hermes keeps picking the wrong god

Try lowering the planner temperature (set `hermes.temperature: 0.0` in `pantheon.yaml`). Also check the role `description` strings — Hermes decides based on those.

### Hermes always picks single role and never uses multi

Either your tasks are genuinely single-step, or your task descriptions are too vague. Try `mode="multi"` explicitly first to see if multi-step works, then iterate on task phrasing.

## Contributing

See [CONTRIBUTING.md](../CONTRIBUTING.md). Short version:

- New role? → subclass `Role`, register in YAML.
- Bug? → open an issue with a minimal repro.
- Feature? → open an issue first to discuss; PRs without alignment often stall.

## License

MIT. Do what you want, just keep the copyright notice.
