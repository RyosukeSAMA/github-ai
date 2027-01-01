<p align="center">
  <img src="docs/images/pantheon-banner-pixel.png" alt="Pantheon local multi-agent workspace" width="100%">
</p>

<p align="center">
  <img src="docs/images/pantheon-mark.png" alt="Pantheon Event Horizon Rift emblem" width="112">
</p>

<h1 align="center">Pantheon</h1>

<p align="center">
  <strong>A local AI team that can pick up your project again</strong><br>
  Hermes routes the work. Seven specialists research, write, design, build, schedule, remember and review.
</p>

<div align="center">

[![Version](https://img.shields.io/badge/version-0.4.0-6366f1.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](https://www.python.org)
[![CI](https://github.com/RyosukeSAMA/github-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/RyosukeSAMA/github-ai/actions)
[![License](https://img.shields.io/badge/license-MIT-24292f.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-d6a84b.svg)](#current-boundaries)

**English** | [简体中文](README.zh-CN.md)

[Quick Start](#quick-start) | [Agent Roles](#agent-roles) | [Integrations](#integrations) | [Architecture](#architecture) | [Documentation](#documentation)

**User guides** · [Desktop](docs/desktop.md) · [Web](docs/web.md) · [CLI](docs/cli.md)

</div>

![Pantheon Web UI with Iris in the specialist picker](docs/images/pantheon-web-temple-v2-dark.png)

<p align="center"><a href="docs/images/pantheon-web-temple-v2-light.png">Morning light theme</a> · <a href="docs/images/pantheon-web-temple-v2-dark.png">Moonlit dark theme</a> · <a href="docs/web-appearance.md">More views and verification</a></p>

<p align="center"><sub>Pantheon brings chat, agent orchestration, workspace activity, files, terminal access, and webpage preview into one local interface.</sub></p>

Pantheon turns a request into an observable, controllable local workflow. Use **Auto** to let Hermes select the right specialist, switch to **Multi-role** for an explicit collaboration plan, or talk directly to one god. The same runtime is available through Desktop, the Web UI, CLI and Python SDK.

### Meet Iris, the illustrator

For a travel site, ask **Apollo** for three cover concepts. Pick a favorite and give **[Iris](docs/roles/iris.md)** the brief to render it. Iris uses a separate Gemini or OpenAI image model, so your four chat roles can keep their existing models. Saving settings is free. Generating an image may incur a charge.

![Pantheon Desktop beta.26 with Iris selected alongside the other five gods](docs/desktop/iris-council.png)

[Web image settings](docs/images/pantheon-media.jpg) · [Desktop image settings](docs/desktop/iris-media.png) · [CLI setup and checks](docs/workflows.md)

> **Version note** — These screenshots show the current source and Desktop beta.26. The one-line Web/CLI installer targets stable v0.4.0, which predates Iris. To try Iris on Web or CLI, [install from source](#source-install). For desktop installers, check the assets listed under [Releases](https://github.com/RyosukeSAMA/github-ai/releases).

## What Works Today

| Area | Current implementation |
|---|---|
| Multi-agent orchestration | Dependency-aware parallel steps, bounded failure recovery, structured handoffs and reviews |
| Agent workspace | Live Activity, sandboxed HTML Preview, file browsing/editing, and Terminal |
| Conversations | Multiple chats, first-message titles, Markdown export, attachments, and slash commands |
| Memory | Local SQLite storage, per-role scope, natural-language detection, and save suggestions |
| Chronos | Persistent one-time and recurring jobs with run history |
| Extensions | Shared CLI/Web/SDK Memory, Skills, plugins, MCP approvals and scheduling |
| Multimodal | Image/PDF understanding, Iris image generation with Gemini or OpenAI, audio transcription and private artifacts |
| Chat platforms | Verified Telegram, Slack and Discord callbacks, allowlists, deduplication and optional replies |
| Task control | Checkpoints, resume failed steps, full JSON archives, request and cost estimate limits |
| Local setup | Provider/model wizard, configuration checks, API tests, login lock, and optional auto-start service |

Pantheon stores conversations, memory and jobs locally per workspace. Several workspaces can share provider defaults and credentials. Tasks can send content to the providers and integrations you enable.

### Desktop · Continue a project and review the delivery

Desktop includes Python. Choose the installer for Apple Silicon, x64 Windows or x64 Linux. On Mac use beta.29 or later and review the [first-launch instructions](docs/desktop.md#1-install-the-app).

Save decisions and open work in [Project overview](desktop/project-continuity.md). For small static websites, [Delivery checks](desktop/delivery-checks.md) records browser observations, screenshots and reviewed repairs. The task can finish, checks can pass, and you can accept the delivery separately.

[Desktop delivery review](docs/desktop/delivery/delivery-overview-light.png) · [Web preview](docs/desktop/delivery/web-delivery.png) · [Project overview screenshot](docs/desktop/continuity/desktop-project-light.png) · [Website trial guide](desktop/website-trial.md)

Project continuity and website checks are also available in this source tree for Web and CLI. [Website checker setup](desktop/delivery-checks.md#browser-availability)

<a id="quick-start"></a>

## Quick Start

| Guide | Installation | First action |
| --- | --- | --- |
| [Desktop](docs/desktop.md) | [v0.5.0-beta.29](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.29) · Python included | Choose a project folder, then open **Models & connections** |
| [Web](docs/web.md) | Stable v0.4.0 or main | `pantheon web` → **Settings → Setup** → **Models** |
| [CLI](docs/cli.md) | Stable v0.4.0 | Save defaults in Web, then run `pantheon roles` |
| [CLI](docs/cli.md) | Source main | `pantheon setup` → `pantheon roles` |

Desktop and the Web/CLI installer update independently. For Web or CLI, run commands from your project folder. One cloud API key or a local Ollama model can serve all four chat roles. Live tests and cloud tasks may incur charges.

### Stable Web and CLI

Prepare Git and Python 3.10–3.12, plus `curl` and `venv` on macOS/Linux. See [system prerequisites and installation](docs/setup.md).

**macOS / Ubuntu:**

```bash
curl -fsSL https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.sh | bash
```

**Windows 11 (native PowerShell, no WSL required):**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.ps1 | iex"
```

Open a new terminal, enter your project folder and run `pantheon paths` to confirm the workspace. Choose [Web](docs/web.md) or [CLI](docs/cli.md).

<a id="source-install"></a>

### Web and CLI from main

For the terminal setup wizard, Iris, Gemini and delivery checks, follow the [source instructions for macOS, Linux and Windows](docs/setup.md#source-install). Both builds may report `0.4.0`. Check `pantheon setup --help` to identify wizard support.

<details>
<summary>Provider connections and role model settings</summary>
<p align="center">
  <img src="docs/images/pantheon-connections.png" alt="Independent provider connections: one provider is enough" width="42%">
  <img src="docs/images/pantheon-role-models.png" alt="Four chat assignments and the separate Iris image settings" width="42%">
</p>
Example configuration. Connection tests verify the selected model; adding providers is optional.
</details>

<a id="agent-roles"></a>

## Agent Roles

Hermes orchestrates and routes. Athena handles external research and strategy. Apollo writes and communicates. Iris designs visuals and media. Hephaestus engineers, codes and tests. Chronos owns scheduling, timelines and routines. Mnemosyne keeps the local knowledge vault. Themis reviews, fact-checks and audits; she does not produce the deliverable.

<p align="center">
  <a href="docs/images/posters/pantheon.webp">
    <img src="docs/images/posters/pantheon.webp" alt="Pantheon Council of Eight concept poster" width="420">
  </a>
</p>

<p align="center"><sub>Pantheon Council of Eight concept artwork. The Web UI screenshot above shows the current product interface.</sub></p>

### Concept Posters · Eight gods

<p align="center">
  <a href="docs/images/posters/hermes.webp"><img src="docs/images/posters/hermes.webp" alt="Hermes - orchestrator and router" width="22%"></a>
  <a href="docs/images/posters/athena.webp"><img src="docs/images/posters/athena.webp" alt="Athena - external research and strategy" width="22%"></a>
  <a href="docs/images/posters/apollo.webp"><img src="docs/images/posters/apollo.webp" alt="Apollo - writing and communication" width="22%"></a>
  <a href="docs/images/posters/iris.webp"><img src="docs/images/posters/iris.webp" alt="Iris - visuals and media design" width="22%"></a>
</p>

<p align="center">
  <a href="docs/images/posters/hephaestus-poster.webp"><img src="docs/images/posters/hephaestus-poster.webp" alt="Hephaestus - engineering, coding and testing" width="22%"></a>
  <a href="docs/images/posters/chronos.webp"><img src="docs/images/posters/chronos.webp" alt="Chronos - scheduling, timelines and routines" width="22%"></a>
  <a href="docs/images/posters/mnemosyne.webp"><img src="docs/images/posters/mnemosyne.webp" alt="Mnemosyne - local knowledge vault and memory" width="22%"></a>
  <a href="docs/images/posters/themis.webp"><img src="docs/images/posters/themis.webp" alt="Themis - independent review, fact-checking and security audit" width="22%"></a>
</p>

<p align="center"><sub>Select a poster to open the full image. Artwork expresses each role's product identity; actual model, web, and media capabilities depend on the provider, Skills, and MCP tools configured by the user.</sub></p>

Hermes, Hephaestus, Athena, and Apollo can each use a different provider and model. Values in `config/pantheon.example.yaml` are illustrative rather than required defaults.

| God | Specialty | Model | Execution boundary |
|---|---|---|---|
| **[Hermes](docs/roles/hermes.md)** | Orchestrator and router: planning, dispatch, and final synthesis | Configured independently | Dispatches configured agents and approved extensions |
| **[Athena](docs/roles/athena.md)** | External research and strategy analysis | Configured per role | Live web access requires an approved MCP or provider tool |
| **[Apollo](docs/roles/apollo.md)** | Writing and communication | Configured per role | Pass an approved visual brief to Iris for rendering |
| **[Iris](docs/roles/iris.md)** | Visuals and media design | Separate Gemini or OpenAI image model in Media | One image per request, subject to provider access and budget |
| **[Hephaestus](docs/roles/hephaestus.md)** | Engineering, coding, and testing | Configured per role | File or terminal changes go through Workspace or approved MCP tools |
| **[Chronos](docs/roles/chronos.md)** | Scheduling, timelines, and routines | No LLM required | Runs only while the Pantheon Web service is active |
| **[Mnemosyne](docs/roles/mnemosyne.md)** | Local knowledge vault and SQLite memory | Documented council role | Current source stores memory in `<data>/memory.sqlite`; Mnemosyne is not yet a registered runtime agent |
| **[Themis](docs/roles/themis.md)** | Independent review, fact-checking, and security audit | Documented council role | Reviews only and does not produce the deliverable; Themis is not yet a registered runtime agent |

Current source registers Hermes, Hephaestus, Athena, Apollo, Iris and Chronos. Mnemosyne and Themis now have role guides, posters and avatars. Until those two roles are registered in the runtime, Memory remains the SQLite store and review still runs through the existing specialists and Skills.

A role prompt does not grant external capabilities by itself. Third-party tools must be connected, assigned to a god, and allowed by an MCP policy before Pantheon can execute them.

## Workspace

The right-side Workspace is the task operations view:

- **Activity** shows the current task, Hermes plan, typed steps, dependencies, Agent handoffs, deliverables, acceptance criteria, elapsed time, Skills, memory hits, MCP calls, approvals, and completion state.
- **Preview** renders complete HTML and message artifacts in a sandboxed iframe, with desktop/mobile modes and zoom controls.
- **Files** browses, opens, edits, saves, downloads, and previews files inside the workspace root.
- **Terminal** streams local command output, retains command history, supports cancellation, and asks for confirmation on recognized risky commands.

Generated code starts as a message artifact. It becomes a local file only when the user selects **Save to Files** or an approved tool performs a write. This prevents ordinary chat output from silently modifying the project.

## Memory and Scheduling

For Web and CLI, `<data>` below means the `data` directory reported by `pantheon paths` in your project.

### Memory

Memory is stored in `<data>/memory.sqlite` and can be global or scoped to Hermes, Hephaestus, Athena, Apollo, or Chronos. In the eight-god council, [Mnemosyne](docs/roles/mnemosyne.md) is the named owner of this local knowledge vault. Current source still exposes Memory as a workspace service rather than a selectable Mnemosyne agent.

- Say "remember..." or use `/remember` to save something explicitly.
- Pantheon can suggest useful memories from ordinary conversation for one-click confirmation.
- Optional auto-capture stores short task/result summaries. It is disabled by default to limit noise.
- On main, **Auto** uses the first named role in a note. A note without a name stays global. Choose **Global** or a specific role to override detection. Auto-captured direct chat results stay with that role. Auto and multi-role task summaries remain global.
- Review existing records in **Settings → Memory** on Web or **Capabilities → Memory** on Desktop built from main. Filter by source and role, read the note, select a new role, then choose **Change scope**. No existing records move automatically. [CLI instructions](docs/cli.md#memory-scope)

### Chronos

Chronos converts supported natural-language time expressions into persistent jobs stored in `<data>/chronos_jobs.json`. Select Chronos or use `/schedule` to create, inspect, pause, resume, run now, or delete jobs.

Jobs survive a restart, but Chronos is a local scheduler. Nothing runs while the Pantheon Web service is stopped.

<a id="integrations"></a>

## Integrations

Integrations expose working local capabilities rather than decorative toggles.

| Module | Status | Current purpose |
|---|---|---|
| **Skills** | Available | Loads standard `SKILL.md` files with automatic matching, explicit `/skill` invocation, 6 built-in Skills, and editable local Skills |
| **MCP** | Available | Connects stdio or Streamable HTTP servers, discovers tools, assigns gods, and applies auto-run or per-call approval policies |
| **Plugins** | Available | Injects enabled local prompt packs into selected agent contexts; it does not execute arbitrary Python plugin code |
| **Channels** | Available | Webhook, Telegram text, Slack mentions and Discord `/pantheon` commands; verified callbacks and optional replies |

### Built-in Skills

- `plan-multi-agent-task`: Hermes turns a complex request into an ordered multi-god plan.
- `fix-and-verify`: Hephaestus finds, fixes, and verifies a concrete defect.
- `research-with-sources`: Athena separates evidence from inference and returns traceable sources.
- `build-web-preview`: Apollo and Hephaestus design and implement a previewable webpage.
- `review-code-change`: Athena and Hephaestus review concrete risks in a code change.
- `schedule-and-deliver`: Chronos converts timing requirements into a persistent local job.

### MCP Workflow

1. Open **Settings -> Integrations -> MCP** and add a server.
2. Select **Test connection** to discover tools.
3. Enable only the required tools and assign the gods allowed to use them.
4. Choose automatic execution or approval for every call.
5. Enable **Let agents use approved tools**, then describe the task in a normal conversation.

GitHub, Context7, and Figma Desktop are connection-form presets, not bundled accounts or hosted MCP services. Users still provide credentials and run or connect the corresponding local or remote server.

Configure Telegram, Slack or Discord in **Settings → Integrations → Channels**. These callbacks need a public HTTPS endpoint and explicit user/channel allowlists; they are disconnected until configured. See [chat platform setup](docs/channels.md). Other chat adapters are not bundled.

## Workflow, media and task recovery

In **Settings → Info**, set simultaneous independent steps, recovery attempts and workspace budgets. The same controls are available through `pantheon workflow`, `pantheon budgets` and `p.services`. A zero budget disables that limit; USD limits require your own model/media cost estimates.

**Web/CLI on main and Desktop beta.28** support Iris and Gemini. Stable v0.4.0 uses `pantheon media` for JSON settings and lacks the Iris role. The examples below target main. Run individual commands as needed.

Save a Gemini or OpenAI connection in **Settings → Setup**. In **Settings → Media → Iris · Art studio**, choose the image provider and click **Save Iris settings**. Save a reader separately under **Read images & PDFs**. A Google AI Studio key can serve both features and Gemini chat. Each has its own access check. On desktop, use **Capabilities → Media**. In the CLI, run `pantheon media status` to review your settings and `pantheon media setup` to change one capability. Select Iris to create one image from a brief. This can incur charges. Your four chat roles keep their own models. Choose Apollo for creative text and image prompts. See [multimodal and recovery guide](docs/workflows.md).

Replace sample file paths and `TASK_ID` before use. For exports, choose a new file name to avoid overwriting a previous archive.

```sh
pantheon ask --file report.pdf "Summarize the evidence in this document"
pantheon ask --role iris "A blue glass temple under the stars"
pantheon transcribe recording.wav
pantheon tasks --resume TASK_ID
pantheon tasks --archive TASK_ID > result.json
```

Completed checkpoints are reused. An unfinished external operation needs review before retry. Backups include uploaded/generated media; restore disables chat callbacks and does not replay queued messages.

## CLI and Python SDK

### CLI

![Pantheon CLI with the winged temple and the five specialists available to Hermes](docs/images/pantheon-cli.svg)

*Illustrative configuration, not a live capture. Model availability varies by version and provider; the API calls shown have not been tested.*

**Stable v0.4.0** — [Save model defaults in Web](docs/web.md#models), then run `pantheon roles`. This command displays the roster.

**On main** — When no configuration is saved, running `pantheon` in an interactive terminal opens the model wizard. Use `pantheon setup` to revisit it. The wizard shows the configuration path and asks before saving. Changes to shared defaults affect other workspaces using that file. New API keys are stored in the local `.env` file shown by the wizard.

| Command | Purpose |
| --- | --- |
| `pantheon setup` | Choose one model for all four chat roles or change a single role |
| `pantheon setup athena` | Change Athena alone |
| `pantheon setup iris` | Choose the image model for this workspace |
| `pantheon roles` | View model names, API IDs and local check results |
| `pantheon paths` | Find the active configuration file |

Setup and listing make no model requests. `untested` means this workspace has no matching check on record. `missing key` means the provider needs a key. Chronos runs locally.

Continue a terminal chat with `pantheon chat --session my-project`. Inspect task/role/phase usage with `pantheon usage`. See [interaction upgrades](docs/interaction-upgrades.md) for streaming controls, connection lifecycle and keyboard shortcuts.

The following task examples work on both builds and may incur charges.

```bash
# Let Hermes choose the route
pantheon ask "Research a topic and organize reliable evidence"

# Send a task directly to one god
pantheon ask --role hephaestus "Write a Python palindrome checker"

# Force an ordered multi-agent plan
pantheon ask --multi "Research an AI product, design a page, and generate HTML"

# Inspect and invoke a Skill explicitly
pantheon skills
pantheon ask --skill fix-and-verify "Fix the null-handling regression"
```

### Python SDK

```python
from pantheon import Pantheon

pantheon = Pantheon()

result = pantheon.ask("Design and build a responsive personal site", mode="multi")
print(result["content"])

for step in result["steps"]:
    print(step.role, step.duration_ms, step.success)
```

## Local Data and Security

| Location | Stored data |
|---|---|
| Browser `localStorage` | Conversation cache, display preferences, and selected UI state |
| `<data>/conversations.json` | Web conversations; export/import backups from Settings → Info |
| `<data>/usage.sqlite` | Provider-reported API call and token statistics |
| `.env` or system credential storage | API keys. Check Setup for storage details. Local login settings use `.env`. |
| `config` in `pantheon paths` | Providers, models, roles, Web settings, and logging |
| `<data>/memory.sqlite` | Long-term memories and memory suggestions |
| `<data>/chronos_jobs.json` | Chronos jobs and run state |
| `<data>/mcp_servers.json` | MCP servers and policy; secrets are stored only as environment-variable references |
| `<data>/plugins.json` | Local plugin prompt packs |
| `<data>/skills/` | Local standard Skills |

Keep state and credentials private. Check the [actual paths](docs/setup.md#paths) and [backup exclusions](docs/setup.md#backup) before updating or moving a project.

> [!IMPORTANT]
> Pantheon includes file-write and terminal-execution APIs and listens on `127.0.0.1` by default. Before binding to `0.0.0.0`, a LAN address, NAS, remote server, or reverse proxy, enable the login lock in **Settings -> Security** and add firewall or proxy access controls. The current login lock protects a single local operator; it is not a public multi-user authentication system.

<a id="current-boundaries"></a>

## Current Boundaries

Pantheon is designed for local use. These limits describe the current source.

- Independent safe steps run concurrently (default 3, maximum 4); dependencies and side-effecting steps retain order. Supported connections can stream role replies and summaries. Use `pantheon ask --stream` for a single CLI request.
- Recovery repairs failed instructions within the original plan (default 1 round, maximum 2). It cannot expand scope, change roles/dependencies or silently repeat external actions.
- Image/PDF understanding uses a configured Gemini, OpenAI or Anthropic vision model. Iris supports Gemini and OpenAI image generation. Audio transcription requires OpenAI access. Uploads are local until you send or explicitly invoke a media action. Other binary formats are not supported.
- Chat platforms accept text tasks through verified callbacks while Web/service runs. This release does not forward platform file attachments or maintain a separate conversational transcript per platform thread.
- Browser dictation still depends on SpeechRecognition support. Uploaded audio can instead use Settings → Media transcription.
- HTML Preview is sandboxed, but generated pages should still be treated as untrusted content.
- Plugin packs are prompt-based extensions, not arbitrary executable plugins or a plugin marketplace.
- The Security login lock is single-user local protection, not production identity management.

<a id="architecture"></a>

## Architecture

```text
               Desktop | Web UI | CLI | Python SDK
                              |
                     Pantheon entry point
                              |
                Hermes routing and orchestration
              +---------------+----------------+
              |               |                |
       Skills / Memory   Plugin context   Approved MCP tools
              |               |                |
              +---------------+----------------+
                              |
       Hephaestus | Athena | Apollo | Iris | Chronos
                              |
      Chat models   |   Image model   |   Local scheduler

Council identity also names Mnemosyne (local knowledge vault) and Themis
(independent review). Current runtime registers the six roles above.

Web runtime: SSE Activity | Workspace | Preview | Files | Terminal
Local state: .env | pantheon.yaml | <data>/ | browser session
```

The runtime handles routing, role execution, Memory/Skill context injection, MCP approval and invocation, result synthesis, and SSE progress events. See [docs/architecture.md](docs/architecture.md) for the detailed flow.

## Project Layout

```text
pantheon/
|-- cli.py                 # Typer CLI
|-- core/
|   |-- pantheon.py        # Shared CLI / Web / SDK entry point
|   |-- hermes.py          # Orchestration and streaming events
|   |-- router.py          # Auto and Multi-role planning
|   |-- extensions.py      # Skills, Plugins, and MCP
|   |-- memory.py          # SQLite Memory
|   `-- scheduler.py       # Persistent Chronos jobs
|-- llm/                   # OpenAI-compatible, Gemini, Anthropic, and Ollama clients
|-- roles/                 # Runtime: Hermes, Hephaestus, Athena, Apollo, Iris, Chronos
|-- skills/                # 6 bundled standard Skills
`-- web/
    |-- app.py             # FastAPI, SSE, Setup, Auth, and local APIs
    `-- static/            # Web UI and god avatars, including Mnemosyne and Themis
```

## Testing

Regular use does not require development dependencies. Contributors can run:

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

Browser regression tests use a separate optional dependency and do not call a model:

```bash
python -m pip install -e ".[e2e]"
playwright install chromium
pytest e2e --browser chromium
```

Live provider diagnostics are opt-in because they make a real request and may
incur a small charge:

```bash
pantheon provider-test --role hermes --live
PANTHEON_LIVE_TEST=1 pytest tests/live -m live
```

The GitHub Actions matrix covers Python 3.10, 3.11, and 3.12, with a separate
Chromium E2E job. CI never receives or tests real provider credentials.

<a id="documentation"></a>

## Documentation

| Document | Contents |
|---|---|
| [Desktop](docs/desktop.md) | Install the app, connect a model, review files and recover a project |
| [Web](docs/web.md) | Start a local server, save chat defaults and troubleshoot replies |
| [CLI](docs/cli.md) | Identify the build, configure roles and resume a terminal session |
| [Web and CLI installation](docs/setup.md) | OS-specific installation, first launch, updating, uninstalling, and troubleshooting |
| [Web 与 CLI 安装维护](docs/setup.zh-CN.md) | 中文系统准备、安装、首次配置和逐项排错 |
| [Core readiness and backup (中文)](docs/core-readiness.zh-CN.md) | Development status, data paths, task management, and offline backup/restore |
| [Workflow and media guide](docs/workflows.md) | Budgets, parallel execution, recovery, images/PDFs and audio |
| [Chat platforms](docs/channels.md) | Telegram, Slack and Discord setup |
| [Advanced Web reference (中文)](docs/web-ui.md) | Workspace, Memory, Integrations, testing, and shortcuts |
| [Architecture](docs/architecture.md) | Routing, execution flow, and component design |
| [Role guides](docs/roles/) | Prompts and responsibilities for every god |
| [FAQ](docs/faq.md) | Common configuration and behavior questions |
| [Changelog](CHANGELOG.md) | Version history |
| [Contributing](CONTRIBUTING.md) | Development and contribution workflow |
| [Security policy](SECURITY.md) | Supported versions and vulnerability reporting |

## Roadmap

- [x] **v0.1**: 5 roles, Hermes orchestration, CLI, Web UI, and SDK
- [x] **v0.2**: Multi-conversation workspace, live Activity, Chronos, Memory, Skills, MCP, Webhook input, and local login lock
- [x] **v0.2.1**: Auto-start service, Playwright regression tests, provider smoke tests, and FastAPI lifespan migration
- [ ] MCP resources/prompts and visual task orchestration
- [ ] Installable extension catalog, semantic memory retrieval, and observability
- [ ] **v1.0**: Multi-user identity, audit logs, rate limiting, and distributed execution

## Contributing

Contributions to roles, Skills, Integrations, tests, documentation, and accessibility are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT (c) 2024-2026 RyosukeSAMA
