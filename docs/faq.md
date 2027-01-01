# Frequently asked questions

[简体中文](faq.zh-CN.md) · [Home](../README.md) · [Desktop](desktop.md) · [Web](web.md) · [CLI](cli.md)

## Getting started

### What is Pantheon?

Pantheon is a local workspace where Hermes routes tasks to specialists. The eight-god council names the jobs: Athena researches, Apollo writes, Iris designs visuals, Hephaestus builds, Chronos schedules, Mnemosyne keeps local memory, and Themis reviews. Current source registers the first six runtime roles. You can pick a role, let Hermes plan or request a multi-role task. [Role guides](roles/README.md)

### Which installation do I have?

[Desktop](desktop.md) bundles its own runtime. The [stable installer](setup.md#install) installs Web and CLI together. Stable v0.4.0 and [main](setup.md#source-install) may print the same version. If `pantheon setup --help` reports an unknown command, use [Web model settings](web.md#models). On main, `pantheon setup` edits models and `pantheon roles` displays them.

### Does Windows require WSL?

No. Use the native Windows 11 installer for Desktop or PowerShell for Web and CLI. Open Ubuntu only if you deliberately chose WSL.

### Can I deploy this for a team?

Use Pantheon for local work. The optional login lock is designed for one operator. Before changing the local bind address, review the [remote access requirements](setup.md). Do not expose project files or the terminal to public access.

## Configuration

### Do I need multiple API keys?

One provider can serve the four chat roles, including [local Ollama](setup.md#ollama). Chronos runs locally. Desktop beta.28 and main also include [Iris](roles/iris.md), which needs a separate image model. A suitable Gemini key can cover chat, image generation and file analysis. Verify each capability separately.

### Why is a model missing or unchanged?

Check the provider, endpoint and exact model ID. Where available, choose **Use custom model ID**. A display label may differ from the API ID. A saved connection still needs a role assignment. Check the current task or chat before changing shared defaults. **Test API** may incur charges.

### How do I change Hermes or disable a role?

Use **Models → New chat defaults** in Web or `pantheon setup hermes` on main. For manual YAML edits, check the [active file](setup.md#paths) and merge only the relevant keys into the existing sections. For example, disable Chronos as follows.

```yaml
pantheon:
  roles:
    chronos:
      enabled: false
```

## Usage

### Can I stream the output?

Supported Web connections stream role replies and final summaries. Planning and some internal operations still use complete responses. Use `pantheon ask --stream "Explain SQLite"` for one CLI task. For incompatible gateways, turn off **Show incremental output** or use `pantheon chat --session my-project --no-stream`.

### Can I save conversation history?

Web stores conversations in `conversations.json` under the `data` directory from `pantheon paths`. Use **Settings → Info** to export or import chats. For CLI history, reuse `pantheon chat --session my-project` in the same workspace. Each `pantheon ask` starts independently. SDK callers supply `history` explicitly. [Backups](setup.md#backup)

### Can roles call each other?

Hermes coordinates the plan and combines results. If Auto chooses the wrong role, specify `--role athena` for research or `--multi` for a multi-step task with `pantheon ask`.

### How much do calls cost?

Planning, execution, synthesis, recovery and media can each make calls. Inspect **Settings → Info**, `pantheon usage` and `pantheon budgets`. Estimates depend on the prices you enter. Check the provider's bill for actual charges. Interrupted requests may still be billed.

### Can I use images, PDFs or audio?

OpenAI and Anthropic support image and PDF analysis with compatible models. OpenAI supports transcription and image generation. Desktop beta.28 and main add Gemini for file analysis and image generation with Iris. Browser dictation depends on the browser. [Media settings](workflows.md)

### Can I continue a failed task?

Check the task record and external actions before retrying. Use **Settings → Info → Task history → Resume failed steps** or `pantheon tasks --resume TASK_ID`. Tasks without checkpoints require a new request.

## Errors

- **No API key** — Check the assigned connection, credential store and workspace. [Troubleshooting](setup.md#troubleshooting)
- **Role is not registered** — Check `pantheon roles`, spelling, enabled roles and build. Stable v0.4.0 lacks Iris.

## Development

Reuse a `Pantheon()` instance in a web application and call `p.ask()` with the intended history. For a new provider, implement `BaseLLMClient.complete()` and register the client in [the factory](../pantheon/llm/__init__.py). See [architecture](architecture.md), [contributing](../CONTRIBUTING.md) and the [MIT license](../LICENSE).
