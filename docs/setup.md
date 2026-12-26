# Pantheon Web and CLI · Installation and maintenance

[简体中文](setup.zh-CN.md) · [Home](../README.md) · [Desktop](desktop.md) · [Web](web.md) · [CLI](cli.md)

For the packaged app, follow [Desktop](desktop.md). For Web or CLI, prepare your system, then choose **one** installation below.

[Stable](#install) · [Source](#source-install) · [Paths](#paths) · [Backup](#backup) · [Update](#update) · [Troubleshooting](#troubleshooting)

## Choose one model provider

For chat, use OpenAI, Anthropic, DeepSeek or [local Ollama](#ollama). Gemini requires main. One provider can serve all four chat roles. Keep API keys out of chat, screenshots and Git. A cloud test or task may cost money.

An account or chat subscription is not necessarily an API account. In particular, a ChatGPT subscription does not include OpenAI API credits. Create and fund an API account in the official console of the provider you choose.

If you do not have an API key yet, use the provider's own instructions:

| Provider | Where to start |
|---|---|
| OpenAI | [API quickstart](https://platform.openai.com/docs/quickstart/make-your-first-api-request) |
| Anthropic | [Claude API key instructions](https://platform.claude.com/docs/en/manage-claude/authentication) |
| DeepSeek | [DeepSeek Platform](https://platform.deepseek.com/) |
| Gemini | [Google AI Studio API keys](https://aistudio.google.com/apikey) |
| Ollama | [Official download](https://ollama.com/download) (no cloud API key needed for a local model) |

## Prepare the system

| System | Supported path | Python |
|---|---|---|
| macOS 13 or newer | Terminal and Homebrew | 3.11 or 3.12 recommended |
| Ubuntu 22.04 or 24.04 | Native Terminal | 3.10-3.12 |
| Windows 11 | Native PowerShell | 3.11 or 3.12 |
| Windows + WSL2 | Optional Ubuntu environment | 3.10–3.12 |

Pantheon CI tests Python 3.10, 3.11, and 3.12 on Ubuntu. Python 3.13 and newer may work, but are not yet part of the tested support range.

### macOS 13 or newer

1. Open **Terminal** from Applications → Utilities.
2. Install Apple's command-line tools:

   ```bash
   xcode-select --install
   ```

   A system window may open. Complete it before continuing. If macOS says the tools are already installed, continue.

3. Check whether Homebrew is installed:

   ```bash
   brew --version
   ```

4. If the command is not found, install Homebrew:

   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```

   Follow the final Homebrew instructions if it asks you to add `brew` to your shell path, then close and reopen Terminal.

5. Install Python and Git:

   ```bash
   brew install python@3.12 git
   python3.12 --version
   git --version
   ```

Continue only when `python3.12` reports Python 3.12 and Git prints a version.

### Ubuntu 22.04 or 24.04

1. Open **Terminal**.
2. Install Git, Python, pip, and virtual-environment support:

   ```bash
   sudo apt update
   sudo apt install -y git curl python3 python3-venv python3-pip
   python3 --version
   git --version
   ```

Continue only when Python reports 3.10-3.12 and Git prints a version.

### Windows 11 with native PowerShell

In a regular PowerShell window, prepare prerequisites:

```powershell
winget install --id Git.Git -e --source winget
winget install --id Python.Python.3.12 -e --scope user
```

Finish the installer prompts, open a new PowerShell window, and check:

```powershell
git --version
py -3.12 --version
```

If WinGet is missing, use [Git for Windows](https://git-scm.com/install/windows) and [Python for Windows](https://www.python.org/downloads/windows/) with the launcher enabled.

### Windows with WSL2 (optional)

This optional path is for users choosing WSL. Run the Linux commands below in Ubuntu; native Windows users can use the PowerShell installation above.

1. Open **PowerShell as Administrator**.
2. Install WSL2 and Ubuntu:

   ```powershell
   wsl --install -d Ubuntu-24.04
   ```

3. Restart Windows when requested.
4. Open **Ubuntu 24.04** from the Start menu and create the Linux username and password it requests. The password is not displayed while you type; this is normal.
5. In the Ubuntu window, run:

   ```bash
   sudo apt update
   sudo apt install -y git curl python3 python3-venv python3-pip
   python3 --version
   git --version
   ```

Keep the project in the Linux home folder, such as `/home/your-name/github-ai`. Avoid `/mnt/c/...`, which is slower and can cause file-permission problems.

If PowerShell says `Ubuntu-24.04` is unavailable, run `wsl --list --online` and choose a listed Ubuntu 22.04 or 24.04 distribution. See [Microsoft's WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install) for Windows-specific errors.

<a id="install"></a>

## Option A · Stable Web and CLI

The scripts are hosted on main and select the latest stable release (v0.4.0 when checked). Review the [shell](../scripts/install.sh) or [PowerShell](../scripts/install.ps1) script before running it.

**macOS / Ubuntu**

```bash
curl -fsSL https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.sh | bash
```

**Native Windows 11 PowerShell**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.ps1 | iex"
```

Open a **new terminal** in the project folder. Native Windows users stay in PowerShell. Use Ubuntu only for a WSL installation. No activation is needed. Run `pantheon --version` and `pantheon paths`. Continue to [Web](web.md) or [CLI](cli.md).

<a id="source-install"></a>

## Option B · Install main for the terminal wizard, Iris and Gemini

Keep this checkout separate from the managed installation. Both can share user defaults. Back up existing settings before changing them.

**macOS / Ubuntu / WSL** — In the block below, Ubuntu and WSL users substitute `python3` for `python3.12` when using the supported system Python.

```bash
cd "$HOME"
git clone --branch main https://github.com/RyosukeSAMA/github-ai.git github-ai-main
cd github-ai-main
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
pantheon setup --help
```

In a new terminal, run `source "$HOME/github-ai-main/.venv/bin/activate"`, then change to the target project directory.

**Windows 11 · PowerShell**

```powershell
Set-Location $HOME
git clone --branch main https://github.com/RyosukeSAMA/github-ai.git github-ai-main
Set-Location github-ai-main
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\pantheon.exe setup --help
```

In the target project, replace the leading `pantheon` in subsequent commands with `& "$HOME\github-ai-main\.venv\Scripts\pantheon.exe"`. No activation script is required. For example, check the workspace from any project with this command.

```powershell
& "$HOME\github-ai-main\.venv\Scripts\pantheon.exe" paths
```

Now open the [Web guide](web.md) or [CLI guide](cli.md). For an explicit workspace, put `--workspace` before the command, for example `pantheon --workspace . web`. Both builds can report `0.4.0`. Use `pantheon setup --help` to check for the wizard.

<a id="ollama"></a>

## Use a local model

1. [Install Ollama](https://ollama.com/download) and start it. On WSL, install the Linux version inside the same Ubuntu environment where Pantheon runs.
2. Download a model:

   ```bash
   ollama pull llama3.1
   ollama list
   ```

3. In **Settings → Setup**, select **Ollama**, keep `http://localhost:11434` for a local server, and enter the ID shown by `ollama list`. Follow [model assignment](web.md#models). On main you can also run `pantheon setup` and choose Ollama.

## Optional Web startup service

After a successful manual launch, stop it with **Ctrl+C**. From the same workspace and environment, run the following on macOS, Linux or Windows.

```bash
pantheon service install
pantheon service status
```

The service uses your selected workspace and installation. macOS uses a LaunchAgent, Linux uses user systemd, and Windows uses a current-user Startup shortcut and windowless runner, without administrator rights. Windows jobs run after login; WSL needs systemd for background service management. Stop a manually running Web instance before installing the service.

Inspect with `pantheon service logs`. Use `pantheon service stop` before maintenance, `pantheon service restart` afterwards, or `pantheon service uninstall` to remove automatic startup.

<a id="paths"></a>

## Find data before making changes

Run `pantheon paths` from the same project and environment. Check `workspace` (project), `data` (workspace state), `config` (configuration path) and `legacy` (project-local state mode). For the credential path, check **Settings → Setup**. It is absent from this command's output.

| System | Default user data root |
| --- | --- |
| macOS | `~/Library/Application Support/Pantheon` |
| Windows | `%LOCALAPPDATA%\Pantheon` |
| Linux / WSL | `$XDG_DATA_HOME/pantheon` or `~/.local/share/pantheon` |

- Under this root, `workspaces/<id>` separates state by project path. Moving a folder can change its ID. Defaults in `config/pantheon.yaml` and `.env` can be shared. Existing project copies take precedence independently.
- A project with `.pantheon/` or `PANTHEON_STATE_MODE=workspace` uses project-local state and local configuration by default. Check overrides `PANTHEON_WORKSPACE`, `PANTHEON_DATA_DIR` and `PANTHEON_CONFIG`. Avoid creating empty legacy directories to look for data.

<a id="backup"></a>

## Back up and restore

Finish tasks, stop Web and its startup service, and close any app using the workspace. Check `pantheon paths`. Choose a new filename in a private folder outside the data directory and project. Replace the example path below before running.

```sh
pantheon backup "../private/pantheon-before-update.zip"
```

The ZIP may contain conversations, memory and media. Keep it private. The default excludes model YAML, `.env`, `mcp_servers.json` and `plugins.json`. Add `--include-secrets` only for a protected copy that also includes those files when present. Back up project files separately. Neither mode exports OS keyring secrets. Be ready to reconnect providers.

**Only for recovery** — Back up the current state first. Verify the target workspace and use a trusted archive with `pantheon restore "../private/pantheon-before-update.zip"`. Restore merges files and keeps copies of overwritten files. Check settings, paused schedules and callbacks before re-enabling anything.

<a id="update"></a>

## Update the installation you use

- **Managed stable** — After backup, run `pantheon update`. Check `pantheon --version` and `pantheon paths`. Only if you need the previous managed version, run `pantheon update --rollback`. This changes program files. Data restoration is separate.
- **Source main** — Save local changes, return to `github-ai-main` and run `git pull --ff-only`. If successful, reinstall with `.venv/bin/python -m pip install -e .` on macOS/Linux or `.\.venv\Scripts\python.exe -m pip install -e .` on Windows. Return to your project and restart.
- **Desktop** — Use [Service & updates](desktop.md).

<a id="troubleshooting"></a>

## Troubleshooting

### Command missing or wrong version

- **Stable** — Reopen the terminal. Check `~/.local/bin/pantheon` on macOS/Linux or `%LOCALAPPDATA%\Pantheon\bin\pantheon.cmd` on native Windows. Confirm that the containing folder is on PATH.
- **Source** — Follow the [source steps](#source-install) for your shell. On Ubuntu, install `python3-venv` if virtual environment creation fails. For a missing `setup` subcommand, [check which executable runs](cli.md#version).
- **Missing role key** — Verify the role's provider and exact model ID. Check both the saved connection and [new chat defaults](web.md#models). **Test API** sends a real request and can incur charges.

### Port 8000 is already in use

Start on another port:

```bash
pantheon web --port 8001
```

Then open <http://127.0.0.1:8001/>.

### The browser cannot open Pantheon

Confirm the terminal is still running and shows no traceback. Use the exact URL printed by Uvicorn. On WSL, current Windows versions normally forward `127.0.0.1`; if they do not, save any work in all WSL distributions, run `wsl --shutdown` in PowerShell, reopen Ubuntu, and start Pantheon again.

### `401`, `authentication`, or `invalid API key`

The API key is missing, expired, copied incorrectly, or belongs to a different provider. Create a key in the selected provider's official API console, paste it again, and rerun **Test API**. A consumer chat subscription is not an API key.

### `404` or `model not found`

The model is unavailable to the account or does not match the selected provider. Select **Refresh models**, choose an available model, and rerun **Test API**. Keep the official Base URL unless you intentionally use a compatible gateway.

### `429`, rate limit, or quota error

The provider rejected the request because of account quota, billing, or rate limits. Check that provider's API console or select another configured provider.

### Reset or uninstall

1. Check [paths](#paths) and [back up](#backup). To change one model, edit its assignment. To reset settings, first check which other workspaces share them. Move only the intended files to a new private location and verify the result. Keep originals until recovery is confirmed.
2. To uninstall, run `pantheon service uninstall` if installed. Check for project files and local changes. Remove only the verified launcher above and the managed checkout (default `~/github-ai` or `%LOCALAPPDATA%\Pantheon\app`), or the separate source checkout and its environment.
3. Workspace data, shared settings, OS credentials and installer backups can remain. Do not delete the entire user data root. Removing a key locally does not revoke it at the provider.

## Advanced configuration

Prefer the [Web form](web.md#models) or [main wizard](cli.md). For project-local configuration in a source checkout, first verify paths and back up shared settings. Only when you intend to override those settings, use the following in the checkout on macOS/Linux. Existing files are skipped.

```bash
cp -n .env.example .env
cp -n config/pantheon.example.yaml config/pantheon.yaml
```

On Windows copy the same templates only if the destinations are absent. Edit provider references, model IDs and keys locally. Never commit these files. On main, use `GEMINI_API_KEY` for Gemini.

Here `<data>` means the `data` directory from `pantheon paths`. Pantheon refreshes configured official model catalogs in the background and caches results in `<data>/model_catalog.json`. After a successful refresh, the model menus show only models returned for that API key. A saved model that is absent from the list remains visible with a warning so you can test or change it; refreshing never rewrites your saved configuration. A model-list result alone does not prove that a generation request will succeed, so use **Test API** before saving a new choice. If refresh fails, Pantheon keeps the cached list or the built-in recommendations.

Official account catalogs synchronize at startup and hourly, with failed attempts retried every five minutes. Open pages pick up changes every minute and when refocused, preserving Setup drafts. Without OpenAI or Anthropic keys, public official recommendations still synchronize every six hours; these do not claim account access. Add the matching API key to query the account catalog. Setup shows sync time and failures. Set `PANTHEON_MODEL_DOCS_SYNC=0` to disable public-document synchronization for offline use.

## Contributor installation

Regular users should install only `-e .`. Contributors can add development or browser-test dependencies:

```bash
python -m pip install -e ".[dev]"
python -m pip install -e ".[e2e]"
playwright install chromium
pytest
pytest e2e --browser chromium
```

Normal automated tests use mock clients and do not require API keys. Live provider diagnostics are opt-in and can incur a provider charge.

### Remote access and terminal permissions

Start locally and enable **Settings → Security** before binding with `--host 0.0.0.0`. Remote binds refuse to start without a configured login. Set `PANTHEON_ALLOWED_HOSTS` to a comma-separated list of the IP addresses or domain names used in your browser. Cross-origin UI requests are rejected. Remote terminal execution defaults to disabled; enable it only when intended with `PANTHEON_TERMINAL_ENABLED=true` before startup. Set the same variable to `false` to disable terminal execution locally. Restart after changing these server settings.

Stopping a Web task prevents later agent/tool calls and synthesis. A synchronous model request already accepted by the provider may finish and be billed. Model requests have a 120-second timeout; budget-managed clients disable SDK retries. Web execution has a 10-minute budget. Plans have at most eight steps, bounded recovery is configurable, and long context is summarized with an explicit excerpt fallback. Large tasks may need to be split into smaller requests.


After installation, see [media, budgets and task recovery](workflows.md) and [chat platform setup](channels.md).
