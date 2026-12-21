<p align="center">
  <img src="docs/images/pantheon-banner-pixel.png" alt="Pantheon local multi-agent workspace" width="100%">
</p>

<p align="center">
  <img src="docs/images/pantheon-mark.png" alt="Pantheon emblem" width="112">
</p>

<h1 align="center">Pantheon</h1>

<p align="center">
  <strong>A local AI team that can pick up your project again</strong><br>
  Hermes coordinates five specialists who build, research, write, illustrate and schedule.
</p>

<div align="center">

[![Version](https://img.shields.io/badge/version-0.4.0-6366f1.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](https://www.python.org)
[![CI](https://github.com/RyosukeSAMA/github-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/RyosukeSAMA/github-ai/actions)
[![License](https://img.shields.io/badge/license-MIT-24292f.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-d6a84b.svg)](#current-boundaries)

**English** | [简体中文](README.zh-CN.md)

[Quick Start](#quick-start) | [Agent Roles](#agent-roles) | [Integrations](#integrations) | [Architecture](#architecture) | [Documentation](#documentation)

</div>

![Pantheon model selection](docs/images/pantheon-cli.svg)

*Illustrative configuration, not a live capture. Model availability varies by version and provider; the API calls shown have not been tested.*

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

Pantheon is local-first. Configuration, memory, scheduled jobs, and extension state stay in the selected workspace. Conversations persist locally, with a browser cache; display preferences stay in the browser. Task content is sent only to model providers and external integrations that you enable.

### Desktop · Continue a project and review the delivery

Choose the installer for **Apple Silicon macOS, x64 Windows or x64 Linux**. Desktop bundles Python. [Downloads and first-run instructions](desktop/downloads.md)

Save decisions and open work in [Project overview](desktop/project-continuity.md). For small static websites, [Delivery checks](desktop/delivery-checks.md) records browser observations, screenshots and reviewed repairs. The task can finish, checks can pass, and you can accept the delivery separately.

[Desktop delivery review](docs/desktop/delivery/delivery-overview-light.png) · [Web preview](docs/desktop/delivery/web-delivery.png) · [Project overview screenshot](docs/desktop/continuity/desktop-project-light.png) · [Website trial guide](desktop/website-trial.md)

Project continuity and website checks are also available in this source tree for Web and CLI. [Website checker setup](desktop/delivery-checks.md#browser-availability)

<a id="quick-start"></a>

## Quick Start

This path is for a first-time user starting from a new computer. Pantheon is tested with Python 3.10-3.12; Python 3.11 or 3.12 is recommended.

| Computer | Use | Status |
|---|---|---|
| macOS 13 or newer | Terminal + Homebrew + Python 3.11/3.12 | Recommended |
| Ubuntu 22.04/24.04 | Terminal + system Python | Recommended; covered by CI |
| Windows 11 | Native PowerShell + Python 3.11/3.12 | Native installer, startup and ConPTY checks in CI |
| Windows + WSL2 Ubuntu | Ubuntu 22.04/24.04 | Optional Linux environment |

You also need Git, a modern browser (`curl` is used on macOS/Linux), and either one provider API key or a local Ollama installation. A ChatGPT subscription does not include OpenAI API access. If you do not have a key yet, follow the [provider preparation guide](docs/setup.md).

### One-line install

Prepare Git and Python 3.10–3.12; macOS/Ubuntu also need `curl` and `venv`. The installer checks prerequisites and prints the missing component's installation command.

**macOS / Ubuntu:**

```bash
curl -fsSL https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.sh | bash
```

**Windows 11 (native PowerShell, no WSL required):**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.ps1 | iex"
```

If needed, install Windows prerequisites first and open a new PowerShell window:

```powershell
winget install --id Git.Git -e --source winget
winget install --id Python.Python.3.12 -e --scope user
```

After installation, open a new terminal, run `pantheon web`, open <http://127.0.0.1:8000/>, and follow Settings → Setup. The default checkout is `~/github-ai` on macOS/Ubuntu and `%LOCALAPPDATA%\Pantheon\app` on Windows. A CLI launcher is added to the current user's PATH.

The installer selects the latest stable release. Use `pantheon update` to upgrade and `pantheon update --rollback` to restore the previous installation. New dependencies are verified before promotion; active tasks or uncommitted source changes block updates. Settings and workspace data are preserved. See [installation and updates](docs/setup.md).

To install each component manually, follow the steps below.

### 1. Prepare your computer

**macOS:** open Terminal and run:

```bash
xcode-select --install
```

Finish the system installation window before continuing. Then check for Homebrew:

```bash
brew --version
```

If that command is not found, install Homebrew and follow any shell-path instruction it prints:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Close and reopen Terminal, then run:

```bash
brew install python@3.12 git
python3.12 --version
git --version
```

**Ubuntu Linux:** open Terminal and run:

```bash
sudo apt update
sudo apt install -y git curl python3 python3-venv python3-pip
python3 --version
git --version
```

**Windows 11:** open PowerShell as Administrator, run `wsl --install -d Ubuntu-24.04`, restart the computer, open **Ubuntu 24.04**, and then use the Ubuntu commands above. Clone Pantheon inside the Linux home folder, not under `/mnt/c`.

<a id="source-install"></a>

### 2. Download and install Pantheon

Run these commands in Terminal (or the Ubuntu window on Windows):

```bash
cd ~
git clone https://github.com/RyosukeSAMA/github-ai.git
cd github-ai
```

On **macOS**, create the environment with:

```bash
python3.12 -m venv .venv
```

On **Ubuntu or WSL**, create it with:

```bash
python3 -m venv .venv
```

Then continue on every system:

```bash
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
pantheon --version
```

The last command should print `pantheon 0.4.0` or a newer version.

### 3. Start and configure the Web UI

```bash
pantheon web
```

Keep the terminal open and visit <http://127.0.0.1:8000/>. Then:

1. In **Settings → Setup**, select the provider whose API key you own (or local Ollama), enter the key, and keep its official Base URL.
2. Select a test model, run **Test API**, then **Save provider connection**. A connection save never changes role models.
3. Open **Models**, choose **New chat defaults**, select your provider/model under **Use one model for all chat roles**, and click **Apply to all chat roles → Save new chat defaults**. One provider is enough.
4. Optionally add other provider connections and select a different provider/model for each role. **Current chat only** changes that chat; existing chats retain their choices.

Create a **New Chat** and send a simple first task such as `Write a Python hello world example`. A model response and a completed Activity timeline confirm that the installation works. Press `Control-C` in Terminal to stop Pantheon.

<details>
<summary>Provider connections and role model settings</summary>
<p align="center">
  <img src="docs/images/pantheon-connections.png" alt="Independent provider connections: one provider is enough" width="42%">
  <img src="docs/images/pantheon-role-models.png" alt="Four chat assignments and the separate Iris image settings" width="42%">
</p>
Example configuration. Connection tests verify the selected model; adding providers is optional.
</details>

### Start Pantheon again later

```bash
cd ~/github-ai
source .venv/bin/activate
pantheon web
```

For operating-system commands, expected output, API-key explanations, updating, uninstalling, and step-by-step troubleshooting, use the [complete beginner setup guide](docs/setup.md). A separate [Chinese beginner guide](docs/setup.zh-CN.md) is also available.

<details>
<summary>Optional: start Pantheon automatically after login</summary>

After the manual launch works, macOS and Linux users can run:

```bash
pantheon service install
pantheon service status
```

The service remains bound to `127.0.0.1:8000`. WSL users should keep using the manual start command unless systemd is enabled in their WSL installation.

</details>

<details>
<summary>Advanced: configure files manually</summary>

```bash
cp config/pantheon.example.yaml config/pantheon.yaml
cp .env.example .env
```

Add the required keys to `.env`, then set matching providers, models, and base URLs in `config/pantheon.yaml`. Do not commit either local file.

</details>

### Your First Real Task

1. Select **New Chat** and keep **Auto** mode enabled.
2. Enter a concrete task, such as `Build a responsive personal site and return complete HTML`.
3. Open **Workspace** to follow the Hermes plan, active agent, and execution steps.
4. Use **Preview** for HTML, **Files** for saved artifacts, and **Terminal** for local commands.
5. Type `/` in the composer to access commands such as `/multi`, `/schedule`, `/memory`, `/skills`, and `/preview`.

The Web UI saves API keys to `.env` or supported system credential storage, and writes provider/base URL/model choices to the config. Setup shows the actual paths. Restart `pantheon web` when a backend configuration change needs a complete runtime reload.

<a id="agent-roles"></a>

## Agent Roles

Hermes coordinates the work, Hephaestus builds, Athena researches, Apollo writes, Iris illustrates, and Chronos schedules.

<p align="center">
  <a href="docs/images/posters/pantheon.webp">
    <img src="docs/images/posters/pantheon.webp" alt="Pantheon multi-agent system concept poster" width="420">
  </a>
</p>

<p align="center"><sub>Pantheon concept artwork. The Web UI screenshot above shows the current product interface.</sub></p>

### Concept Posters · Six gods

<p align="center">
  <a href="docs/images/posters/hermes.webp"><img src="docs/images/posters/hermes.webp" alt="Hermes - orchestration and routing" width="30%"></a>
  <a href="docs/images/posters/hephaestus-poster.webp"><img src="docs/images/posters/hephaestus-poster.webp" alt="Hephaestus - engineering and building" width="30%"></a>
  <a href="docs/images/posters/athena.webp"><img src="docs/images/posters/athena.webp" alt="Athena - research and reasoning" width="30%"></a>
</p>

<p align="center">
  <a href="docs/images/posters/apollo.webp"><img src="docs/images/posters/apollo.webp" alt="Apollo - creative direction" width="30%"></a>
  <a href="docs/images/posters/iris.webp"><img src="docs/images/posters/iris.webp" alt="Iris - illustration and image generation" width="30%"></a>
  <a href="docs/images/posters/chronos.webp"><img src="docs/images/posters/chronos.webp" alt="Chronos - scheduling and time" width="30%"></a>
</p>

<p align="center"><sub>Select a poster to open the full image. Artwork expresses each role's product identity; actual model, web, and media capabilities depend on the provider, Skills, and MCP tools configured by the user.</sub></p>

Hermes, Hephaestus, Athena, and Apollo can each use a different provider and model. Values in `config/pantheon.example.yaml` are illustrative rather than required defaults.

| God | Specialty | Model | Execution boundary |
|---|---|---|---|
| **[Hermes](docs/roles/hermes.md)** | Planning, routing, coordination, and final synthesis | Configured independently | Dispatches configured agents and approved extensions |
| **[Hephaestus](docs/roles/hephaestus.md)** | Code generation, debugging, refactoring, and review | Configured per role | File or terminal changes go through Workspace or approved MCP tools |
| **[Athena](docs/roles/athena.md)** | Research, comparison, fact checking, and summarization | Configured per role | Live web access requires an approved MCP or provider tool |
| **[Apollo](docs/roles/apollo.md)** | Creative planning, writing, image prompts, and storyboards | Configured per role | Pass an approved image prompt to Iris for rendering |
| **[Iris](docs/roles/iris.md)** | Generates an image from a visual brief | Separate Gemini or OpenAI image model in Media | One image per request, subject to provider access and budget |
| **[Chronos](docs/roles/chronos.md)** | One-time and recurring local jobs | No LLM required | Runs only while the Pantheon Web service is active |

A role prompt does not grant external capabilities by itself. Third-party tools must be connected, assigned to a god, and allowed by an MCP policy before Pantheon can execute them.

## Workspace

The right-side Workspace is the task operations view:

- **Activity** shows the current task, Hermes plan, typed steps, dependencies, Agent handoffs, deliverables, acceptance criteria, elapsed time, Skills, memory hits, MCP calls, approvals, and completion state.
- **Preview** renders complete HTML and message artifacts in a sandboxed iframe, with desktop/mobile modes and zoom controls.
- **Files** browses, opens, edits, saves, downloads, and previews files inside the workspace root.
- **Terminal** streams local command output, retains command history, supports cancellation, and asks for confirmation on recognized risky commands.

Generated code starts as a message artifact. It becomes a local file only when the user selects **Save to Files** or an approved tool performs a write. This prevents ordinary chat output from silently modifying the project.

## Memory and Scheduling

### Memory

Memory is stored in `.pantheon/memory.sqlite` and can be global or scoped to Hermes, Hephaestus, Athena, Apollo, or Chronos.

- Say "remember..." or use `/remember` to save something explicitly.
- Pantheon can suggest useful memories from ordinary conversation for one-click confirmation.
- Optional auto-capture stores short task/result summaries. It is disabled by default to limit noise.
- Use `/memories <query>` or **Settings -> Memory** to search, edit, pin, and delete entries.

### Chronos

Chronos converts supported natural-language time expressions into persistent jobs stored in `.pantheon/chronos_jobs.json`. Select Chronos or use `/schedule` to create, inspect, pause, resume, run now, or delete jobs.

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

Save a Gemini or OpenAI connection in **Settings → Setup**. In **Settings → Media → Iris · Art studio**, choose the image provider and click **Save Iris settings**. Save a reader separately under **Read images & PDFs**. A Google AI Studio key can serve both features and Gemini chat. Each has its own access check. On desktop, use **Capabilities → Media**. In the CLI, run `pantheon media status` to review your settings and `pantheon media setup` to change one capability. Select Iris to create one image from a brief. This can incur charges. Your four chat roles keep their own models. Choose Apollo for creative text and image prompts. See [multimodal and recovery guide](docs/workflows.md).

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

When no configuration is saved, running `pantheon` in an interactive terminal opens the model wizard. Use `pantheon setup` to revisit it. The wizard shows the configuration path and asks before saving. Changes to shared defaults affect other workspaces using that file. New API keys are stored in the local `.env` file shown by the wizard.

| Command | Purpose |
| --- | --- |
| `pantheon setup` | Choose one model for all four chat roles or change a single role |
| `pantheon setup athena` | Change Athena alone |
| `pantheon setup iris` | Choose the image model for this workspace |
| `pantheon roles` | View model names, API IDs and local check results |
| `pantheon paths` | Find the active configuration file |

Setup and listing make no model requests. `untested` means this workspace has no matching check on record. `missing key` means the provider needs a key. Chronos runs locally.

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
| `.pantheon/conversations.json` | Web conversations; export/import backups from Settings → Info |
| `.pantheon/usage.sqlite` | Provider-reported API call and token statistics |
| `.env` | API keys, Webhook token, and local login settings |
| `config/pantheon.yaml` | Providers, models, roles, Web settings, and logging |
| `.pantheon/memory.sqlite` | Long-term memories and memory suggestions |
| `.pantheon/chronos_jobs.json` | Chronos jobs and run state |
| `.pantheon/mcp_servers.json` | MCP servers and policy; secrets are stored only as environment-variable references |
| `.pantheon/plugins.json` | Local plugin prompt packs |
| `.pantheon/skills/` | Local standard Skills |

These repository-local state files are covered by `.gitignore` and should remain on the user's machine.

> [!IMPORTANT]
> Pantheon includes file-write and terminal-execution APIs and listens on `127.0.0.1` by default. Before binding to `0.0.0.0`, a LAN address, NAS, remote server, or reverse proxy, enable the login lock in **Settings -> Security** and add firewall or proxy access controls. The current login lock protects a single local operator; it is not a public multi-user authentication system.

<a id="current-boundaries"></a>

## Current Boundaries

Pantheon v0.4.0 is still an alpha local workspace. Understand these limits before deployment:

- Independent safe steps run concurrently (default 3, maximum 4); dependencies and side-effecting steps retain order. Model responses arrive as complete messages, not token streams.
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

Web runtime: SSE Activity | Workspace | Preview | Files | Terminal
Local state: .env | pantheon.yaml | .pantheon/ | browser session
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
|-- roles/                 # Hermes, Hephaestus, Athena, Apollo, Iris, and Chronos
|-- skills/                # 6 bundled standard Skills
`-- web/
    |-- app.py             # FastAPI, SSE, Setup, Auth, and local APIs
    `-- static/            # Web UI and god avatars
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
| [Beginner setup guide](docs/setup.md) | OS-specific installation, first launch, updating, uninstalling, and troubleshooting |
| [中文新手安装指南](docs/setup.zh-CN.md) | 中文系统准备、安装、首次配置和逐项排错 |
| [Core readiness and backup (中文)](docs/core-readiness.zh-CN.md) | Development status, data paths, task management, and offline backup/restore |
| [Workflow and media guide](docs/workflows.md) | Budgets, parallel execution, recovery, images/PDFs and audio |
| [Chat platforms](docs/channels.md) | Telegram, Slack and Discord setup |
| [Web UI guide](docs/web-ui.md) | Workspace, Memory, Integrations, testing, and shortcuts |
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
- [ ] **v0.3**: Native channel adapters, MCP resources/prompts, and visual task orchestration
- [ ] **v0.4**: Installable extension catalog, semantic memory retrieval, and observability
- [ ] **v1.0**: Multi-user identity, audit logs, rate limiting, and distributed execution

## Contributing

Contributions to roles, Skills, Integrations, tests, documentation, and accessibility are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT (c) 2024-2026 RyosukeSAMA

Continuous terminal chats: `pantheon chat --session my-project`. Inspect task/role/phase usage with `pantheon usage`. See [interaction upgrades](docs/interaction-upgrades.md) for streaming controls, connection lifecycle and keyboard shortcuts.
