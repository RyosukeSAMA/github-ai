# Pantheon Web 与 CLI · 安装与维护

[English](setup.md) · [首页](../README.zh-CN.md) · [Desktop](desktop.zh-CN.md) · [Web](web.zh-CN.md) · [CLI](cli.zh-CN.md)

桌面应用请看 [Desktop](desktop.zh-CN.md)。使用 Web 或 CLI 时，先准备系统环境，再从下方选择**一种**安装方式。

[稳定版](#install) · [源码版](#source-install) · [数据路径](#paths) · [备份](#backup) · [更新](#update) · [排错](#troubleshooting)

## 选择一家模型供应商

聊天可选 OpenAI、Anthropic、DeepSeek 或[本机 Ollama](#ollama)。Gemini 需要 main。四个聊天角色可以共用一家供应商。请勿把 API 密钥发到聊天、截图或 Git。云端测试和任务可能计费。

普通聊天账号或订阅不一定包含 API。特别是 ChatGPT 订阅不包含 OpenAI API 额度。请在所选 Provider 的官方 API 控制台创建 key，并按需要开通 API 计费。

如果还没有 API key，可以从服务商的官方入口开始：

| Provider | 官方入口 |
|---|---|
| OpenAI | [API 入门指南](https://platform.openai.com/docs/quickstart/make-your-first-api-request) |
| Anthropic | [Claude API key 说明](https://platform.claude.com/docs/en/manage-claude/authentication) |
| DeepSeek | [DeepSeek 开放平台](https://platform.deepseek.com/) |
| Gemini | [Google AI Studio API 密钥](https://aistudio.google.com/apikey) |
| Ollama | [官方下载页面](https://ollama.com/download)（本地模型不需要云端 API key） |

## 准备系统环境

| 系统 | 支持方式 | Python |
|---|---|---|
| macOS 13 或更新版本 | Terminal + Homebrew | 推荐 3.11 或 3.12 |
| Ubuntu 22.04 或 24.04 | 原生终端 | 3.10-3.12 |
| Windows 11 | 原生 PowerShell | 3.11 或 3.12 |
| Windows + WSL2 | 可选 Ubuntu 环境 | 3.10–3.12 |

Pantheon 的 GitHub CI 会在 Ubuntu 上测试 Python 3.10、3.11 和 3.12。Python 3.13 或更新版本可能可以运行，但目前不属于已测试范围。

### macOS 13 或更新版本

1. 从“应用程序 → 实用工具”打开**终端**。
2. 安装 Apple 命令行工具：

   ```bash
   xcode-select --install
   ```

   系统可能弹出安装窗口，请完成安装后再继续。如果系统提示已经安装，可以直接继续。

3. 检查 Homebrew：

   ```bash
   brew --version
   ```

4. 如果提示找不到 `brew`，安装 Homebrew：

   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```

   如果安装结束时提示需要把 `brew` 添加到 shell 环境，请复制执行它给出的命令，然后关闭并重新打开终端。

5. 安装 Python 和 Git：

   ```bash
   brew install python@3.12 git
   python3.12 --version
   git --version
   ```

只有 `python3.12` 显示 Python 3.12，并且 Git 显示版本号时，才继续下一步。

### Ubuntu 22.04 或 24.04

1. 打开**终端**。
2. 安装 Git、Python、pip 和虚拟环境组件：

   ```bash
   sudo apt update
   sudo apt install -y git curl python3 python3-venv python3-pip
   python3 --version
   git --version
   ```

只有 Python 显示 3.10-3.12，并且 Git 显示版本号时，才继续下一步。

### Windows 11 原生 PowerShell

打开普通 PowerShell，准备基础组件：

```powershell
winget install --id Git.Git -e --source winget
winget install --id Python.Python.3.12 -e --scope user
```

完成安装提示后，关闭并重新打开 PowerShell，确认：

```powershell
git --version
py -3.12 --version
```

没有 WinGet 时，可安装 [Git for Windows](https://git-scm.com/install/windows) 和 [Python for Windows](https://www.python.org/downloads/windows/)，安装 Python 时启用 launcher。

### Windows + WSL2（可选）

此路径仅用于主动选择 WSL 的用户。以下 Linux 命令在 Ubuntu 窗口执行；原生 Windows 用户使用上方 PowerShell 安装即可。

1. 以管理员身份打开 **PowerShell**。
2. 安装 WSL2 和 Ubuntu：

   ```powershell
   wsl --install -d Ubuntu-24.04
   ```

3. 按提示重启 Windows。
4. 从开始菜单打开 **Ubuntu 24.04**，按提示创建 Linux 用户名和密码。输入密码时屏幕不会显示字符，这是正常现象。
5. 在 Ubuntu 窗口中执行：

   ```bash
   sudo apt update
   sudo apt install -y git curl python3 python3-venv python3-pip
   python3 --version
   git --version
   ```

请把项目放在 Linux 主目录，例如 `/home/你的用户名/github-ai`。不要放在 `/mnt/c/...`，否则速度较慢，也更容易遇到文件权限问题。

如果 PowerShell 提示没有 `Ubuntu-24.04`，执行 `wsl --list --online`，从列表中选择 Ubuntu 22.04 或 24.04。Windows 安装错误可参照 [Microsoft 的 WSL 安装指南](https://learn.microsoft.com/en-us/windows/wsl/install)。

<a id="install"></a>

## 方案 A · 安装稳定版 Web 和 CLI

安装脚本存放在 main，默认选择最新稳定发行版（核查时为 v0.4.0）。运行前可先查看 [Shell](../scripts/install.sh) 或 [PowerShell](../scripts/install.ps1) 脚本。

**macOS / Ubuntu：**

```bash
curl -fsSL https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.sh | bash
```

**Windows 11 原生 PowerShell：**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.ps1 | iex"
```

在项目文件夹**新开终端**。原生 Windows 用户继续使用 PowerShell，只有 WSL 安装才打开 Ubuntu。无需激活虚拟环境。运行 `pantheon --version` 和 `pantheon paths`，再进入 [Web](web.zh-CN.md) 或 [CLI](cli.zh-CN.md) 指南。

<a id="source-install"></a>

## 方案 B · 从 main 安装，使用终端向导、Iris 和 Gemini

请让源码目录与稳定版安装目录分开。两者可能共用用户默认配置，修改前请先备份已有设置。

**macOS / Ubuntu / WSL**　Ubuntu 和 WSL 使用受支持的系统 Python 时，将下方的 `python3.12` 换成 `python3`。

```bash
cd "$HOME"
git clone --branch main https://github.com/RyosukeSAMA/github-ai.git github-ai-main
cd github-ai-main
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
pantheon setup --help
```

下次打开终端时运行 `source "$HOME/github-ai-main/.venv/bin/activate"`，再进入目标项目文件夹。

**Windows 11 · PowerShell**

```powershell
Set-Location $HOME
git clone --branch main https://github.com/RyosukeSAMA/github-ai.git github-ai-main
Set-Location github-ai-main
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
.\.venv\Scripts\pantheon.exe setup --help
```

进入项目目录后，把后续命令开头的 `pantheon` 换成 `& "$HOME\github-ai-main\.venv\Scripts\pantheon.exe"`。无需执行激活脚本。例如，可在任意项目目录内这样核对工作区。

```powershell
& "$HOME\github-ai-main\.venv\Scripts\pantheon.exe" paths
```

接下来请看 [Web 指南](web.zh-CN.md)或 [CLI 指南](cli.zh-CN.md)。显式指定工作区时，把 `--workspace` 放在子命令之前，例如 `pantheon --workspace . web`。两版都可能显示 `0.4.0`。可用 `pantheon setup --help` 判断是否支持向导。

<a id="ollama"></a>

## 使用本机模型

1. 从 [Ollama 官方网站](https://ollama.com/download)安装并启动 Ollama。WSL 用户应在运行 Pantheon 的同一个 Ubuntu 环境中安装 Linux 版 Ollama。
2. 下载模型：

   ```bash
   ollama pull llama3.1
   ollama list
   ```

3. 在 **Settings → Setup** 中选 **Ollama**。使用本机服务时保留 `http://localhost:11434`，填写 `ollama list` 显示的模型 ID，再按[模型分配步骤](web.zh-CN.md#models)保存。main 也可运行 `pantheon setup` 选择 Ollama。

## 可选的 Web 登录自启动

手动启动成功后用 **Ctrl+C** 停止服务。在同一个工作区和环境中执行以下命令，适用于 macOS、Linux 和 Windows。

```bash
pantheon service install
pantheon service status
```

服务使用选定工作区和当前安装。macOS 使用 LaunchAgent，Linux 使用 user systemd，Windows 使用当前用户 Startup 快捷方式与 windowless runner，不需要管理员权限。Windows 的后台任务在登录后运行；WSL 需要启用 systemd 才使用后台服务。先停止手动运行的 Web，再安装服务，避免同一工作区重复启动。

用 `pantheon service logs` 查看日志。维护前运行 `pantheon service stop`，完成后运行 `pantheon service restart`。取消自启动用 `pantheon service uninstall`。

<a id="paths"></a>

## 修改前先定位数据

在同一项目和环境中运行 `pantheon paths`，核对 `workspace`（项目）、`data`（工作区数据）、`config`（配置路径）和 `legacy`（是否使用项目内数据目录）。此命令不显示凭据路径，请在 **Settings → Setup** 底部查看。

| 系统 | 默认用户数据根目录 |
| --- | --- |
| macOS | `~/Library/Application Support/Pantheon` |
| Windows | `%LOCALAPPDATA%\Pantheon` |
| Linux / WSL | `$XDG_DATA_HOME/pantheon`，未设置时为 `~/.local/share/pantheon` |

- 根目录下的 `workspaces/<id>` 按项目路径区分数据。移动文件夹可能改变 ID。默认的 `config/pantheon.yaml` 和 `.env` 可由多个项目共用。项目内已有的同名文件分别优先。
- 项目已有 `.pantheon/` 或设置了 `PANTHEON_STATE_MODE=workspace` 时，默认使用项目内数据与配置。还需核对 `PANTHEON_WORKSPACE`、`PANTHEON_DATA_DIR` 和 `PANTHEON_CONFIG` 等覆盖项。查找数据时不要新建空的旧版目录。

<a id="backup"></a>

## 备份与恢复

等任务结束，停止 Web 和自启动服务，关闭占用工作区的应用。核对 `pantheon paths`。请在数据目录和项目之外的私有文件夹中选一个新文件名，执行前替换示例路径。

```sh
pantheon backup "../private/pantheon-before-update.zip"
```

压缩包可能含会话、记忆和媒体，请妥善保管。普通备份排除模型 YAML、`.env`、`mcp_servers.json` 和 `plugins.json`。只有能安全保管含密钥的副本时才加 `--include-secrets`，纳入这些已存在的文件。项目文件要另行备份。两种模式都不会导出系统钥匙串密钥，请准备好重新连接供应商。

**仅在需要恢复时执行**。先另存当前状态，确认目标工作区并选用可信备份，再运行 `pantheon restore "../private/pantheon-before-update.zip"`。恢复会合并文件，保留被覆盖文件的副本。重新启用前请检查配置、暂停的计划和回调。

<a id="update"></a>

## 更新正在使用的版本

- **一行安装的稳定版**　备份后运行 `pantheon update`，用 `pantheon --version` 和 `pantheon paths` 核对。只有确实需要回退到安装器保留的上个版本时，才运行 `pantheon update --rollback`。程序回退和数据恢复分开进行。
- **main 源码版**　先保存本地修改，回到 `github-ai-main` 运行 `git pull --ff-only`。成功后，macOS/Linux 运行 `.venv/bin/python -m pip install -e .`，Windows 运行 `.\.venv\Scripts\python.exe -m pip install -e .`。再回到项目目录重新启动。
- **桌面应用**　使用 [Service & updates](desktop.zh-CN.md)。

<a id="troubleshooting"></a>

## 常见问题排查

### 找不到命令或版本不对

- **稳定版**　重新打开终端，检查 macOS/Linux 的 `~/.local/bin/pantheon`，或原生 Windows 的 `%LOCALAPPDATA%\Pantheon\bin\pantheon.cmd`。确认所在目录已加入 PATH。
- **源码版**　按[源码步骤](#source-install)选择对应终端。Ubuntu 无法创建虚拟环境时请安装 `python3-venv`。缺少 `setup` 子命令时，[检查实际运行的程序](cli.zh-CN.md#version)。
- **某个角色缺少密钥**　检查角色对应的供应商和准确模型 ID，核对已保存的连接和[新会话默认值](web.zh-CN.md#models)。**Test API** 会发出真实请求，可能计费。

### 端口 8000 已被占用

换一个端口启动：

```bash
pantheon web --port 8001
```

然后打开 <http://127.0.0.1:8001/>。

### 浏览器无法打开 Pantheon

确认启动 Pantheon 的终端仍在运行，并且没有显示 traceback。使用 Uvicorn 实际打印的 URL。新版 Windows 通常会自动转发 WSL 的 `127.0.0.1`；如果没有，在 PowerShell 中执行 `wsl --shutdown`，重新打开 Ubuntu，再启动 Pantheon。

### 出现 `401`、`authentication` 或 `invalid API key`

API key 缺失、过期、复制不完整，或者属于其他 Provider。到当前所选 Provider 的官方 API 控制台重新创建 key，粘贴后再次运行 **Test API**。普通聊天订阅不是 API key。

### 出现 `404` 或 `model not found`

当前账户无法使用该模型，或者模型与 Provider 不匹配。点击 **Refresh models**，选择可用模型，再运行 **Test API**。除非有意使用兼容网关，否则不要修改官方 Base URL。

### 出现 `429`、rate limit 或 quota 错误

Provider 因为账户额度、计费或频率限制拒绝请求。检查该 Provider 的 API 控制台，或者选择另一个已配置 Provider。

### 重置或卸载

1. 先查[路径](#paths)并[备份](#backup)。只改一个模型时，调整角色分配即可。重置配置前先确认还有哪些工作区共用这些文件。只把目标文件移到新的私有位置，确认恢复成功前请保留原件。
2. 卸载前，如已启用自启动，先运行 `pantheon service uninstall`。确认没有遗漏项目文件和本地改动。稳定版仅移除核实过的启动器和安装目录（默认 `~/github-ai` 或 `%LOCALAPPDATA%\Pantheon\app`）。源码版移除对应源码目录和虚拟环境。
3. 工作区数据、共享设置、系统凭据和安装器备份可能保留。不要删除整个用户数据根目录。本地移除密钥后，如需吊销，还须到供应商处操作。

## 高级配置

优先使用 [Web 表单](web.zh-CN.md#models)或 [main 向导](cli.zh-CN.md)。在源码目录内手动配置时，先核对路径并备份共享设置。只有希望此目录单独使用本地配置时，才在 macOS/Linux 的源码目录内执行以下命令，已有文件会跳过。

```bash
cp -n .env.example .env
cp -n config/pantheon.example.yaml config/pantheon.yaml
```

Windows 用户只在目标文件不存在时复制相同模板。按需修改本地供应商引用、模型 ID 和密钥。请勿提交这两个文件。main 的 Gemini 使用 `GEMINI_API_KEY`。

这里的 `<data>` 指 `pantheon paths` 显示的 `data` 目录。Pantheon 会在后台刷新已配置的官方模型目录，并把结果缓存在 `<data>/model_catalog.json`。成功刷新后，模型菜单只显示该 API key 的模型列表返回的模型。若已保存的模型未出现在列表中，它仍会保留并显示提示，方便你测试或手动更换；刷新不会自动改写已保存的配置。仅出现在模型列表中不代表生成请求一定成功，选择新模型后请先点击 **Test API**。如果刷新失败，Pantheon 会保留缓存列表或内置推荐项。

默认在启动时同步，然后每小时更新官方 API 账号目录，失败时每五分钟重试；已打开的网页每分钟及回到前台时同步下拉框。即使没有 OpenAI、Anthropic 密钥，官方公开文档推荐项也会每六小时更新。这些推荐项不表示账号已有调用权限；添加对应 API key 后才会查询账号目录。设置区会显示更新时间及失败状态。需要离线运行时可以设置 `PANTHEON_MODEL_DOCS_SYNC=0`，关闭公开文档同步。

## 贡献者安装

普通用户只需要安装 `-e .`。参与开发时再安装开发或浏览器测试依赖：

```bash
python -m pip install -e ".[dev]"
python -m pip install -e ".[e2e]"
playwright install chromium
pytest
pytest e2e --browser chromium
```

普通自动化测试使用 Mock Client，不需要 API key。实时 Provider 诊断需要用户主动开启，并可能产生 Provider 费用。

### 远程访问与终端权限

先在本机启动并开启 **Settings → Security**，再使用 `--host 0.0.0.0`。未配置登录时，远程绑定会拒绝启动。通过 `PANTHEON_ALLOWED_HOSTS` 设置浏览器访问使用的 IP 或域名，多个值用逗号分隔；跨来源 UI 请求会被拒绝。远程终端默认关闭，确有需要时在启动前设置 `PANTHEON_TERMINAL_ENABLED=true`；本机也可设置为 `false` 禁用。修改这些服务设置后需重启。

停止 Web 任务后，不会再启动后续角色、工具或汇总。供应商已接受的同步模型请求可能继续完成并计费。模型请求超时为 120 秒，预算管理下关闭 SDK 内部重试；Web 任务总执行预算为 10 分钟。计划最多八步，可配置有限恢复；长上下文按来源摘要，失败时明确使用节选，大任务可拆成多个请求。


安装后可继续阅读[媒体、预算和任务恢复](workflows.zh-CN.md)及[聊天平台配置](channels.zh-CN.md)。
