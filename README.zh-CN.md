<p align="center">
  <img src="docs/images/pantheon-banner-pixel.png" alt="Pantheon local multi-agent workspace" width="100%">
</p>

<p align="center">
  <img src="docs/images/pantheon-mark.png" alt="Pantheon 事件视界裂隙徽记" width="112">
</p>

<h1 align="center">Pantheon</h1>

<p align="center">
  <strong>一支能接着做项目的本地 AI 团队</strong><br>
  Hermes 负责调度与路由。七位专家分别承担调研、写作、视觉、工程、日程、记忆与审校。
</p>

<div align="center">

[![Version](https://img.shields.io/badge/version-0.4.0-6366f1.svg)](CHANGELOG.md)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](https://www.python.org)
[![CI](https://github.com/RyosukeSAMA/github-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/RyosukeSAMA/github-ai/actions)
[![License](https://img.shields.io/badge/license-MIT-24292f.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-alpha-d6a84b.svg)](#current-boundaries)

[English](README.md) | **简体中文**

[快速开始](#quick-start) · [神祇角色](#agent-roles) · [扩展中心](#integrations) · [架构](#architecture) · [文档](#documentation)

**使用手册** · [Desktop](docs/desktop.zh-CN.md) · [Web](docs/web.zh-CN.md) · [CLI](docs/cli.zh-CN.md)

</div>

![Pantheon Web UI 的月光神殿与 Iris 绘图入口](docs/images/pantheon-web-temple-v2-dark.png)

<p align="center"><a href="docs/images/pantheon-web-temple-v2-light.png">晨光浅色</a> · <a href="docs/images/pantheon-web-temple-v2-dark.png">月光暗色</a> · <a href="docs/web-appearance.md">更多截图与验证说明</a></p>

<p align="center"><sub>Pantheon Web UI：对话、Agent 编排、Workspace、文件、终端与网页预览集中在同一个本地工作区。</sub></p>

Pantheon 把一个需求变成可观察、可控制的本地协作流程。使用 **Auto** 让 Hermes 自动选择合适的神，切换到 **Multi-role** 发起明确的多角色协作，也可以直接与某位神对话。桌面端、Web UI、CLI 和 Python SDK 共用同一套核心。

### Iris 加入 Pantheon

为旅行网站做封面时，可以先让 **Apollo** 写三版构图，选好一版，再交给 **[Iris](docs/roles/iris.md)** 生成图片。Iris 单独使用 Gemini 或 OpenAI 绘图模型，四个聊天角色可以继续用原来的模型。保存设置不调用 API，生成图片可能收费。

![Pantheon 桌面端 beta.26，已选中绘图角色 Iris](docs/desktop/iris-council.png)

[Web 绘图设置](docs/images/pantheon-media.jpg) · [桌面端绘图设置](docs/desktop/iris-media.png) · [CLI 配置与测试](docs/workflows.zh-CN.md)

> **版本提示**　以上截图来自当前源码和桌面端 beta.26。下方一行安装使用稳定版 v0.4.0，不包含 Iris。要在 Web 或 CLI 试用，请按[源码安装步骤](#source-install)操作。桌面安装包以 [Releases](https://github.com/RyosukeSAMA/github-ai/releases) 实际附件为准。

## 当前能力

| 模块 | 当前实现 |
|---|---|
| 多 Agent 调度 | Auto 自动路由、指定角色，以及带交接与复核约定的结构化 Multi-role 计划 |
| Agent 工作区 | 实时 Activity、HTML Preview、文件浏览/编辑和 Terminal |
| 会话 | 多会话、首条消息自动命名、Markdown 导出、附件和 `/` 命令 |
| Memory | 本地 SQLite、角色范围、自然语言记忆识别和保存建议 |
| Chronos | 持久化的单次/周期任务和运行记录 |
| 扩展 | 6 个内置 Skills、本地 Skills、Plugin prompt packs、MCP 工具和 Webhook |
| 本地配置 | Provider/模型向导、配置检查、API 测试、登录锁和可选自动启动服务 |

新增能力：图片/PDF 理解、Iris 图片生成（Gemini 或 OpenAI）、音频转文字、Telegram/Slack/Discord 回调、任务检查点与完整归档、工作区预算、系统凭据存储和原生 Windows 安装。CLI、Web、SDK 共用这些能力。

Pantheon 按工作区在本机保存会话、记忆和定时任务。多个工作区可能共用供应商默认配置和凭据。任务内容可能发送给你启用的供应商和外部集成。

### 桌面端 · 续做项目，检查交付

桌面端内置 Python，支持 Apple 芯片 Mac、x64 Windows 和 x64 Linux。Mac 请选 beta.29 或更高版本，先阅读[首次打开说明](docs/desktop.zh-CN.md#1-安装应用)。

在[项目概览](desktop/project-continuity.md)里保存已确认的决定和待办。小型静态网站可运行[交付检查](desktop/delivery-checks.md)，查看浏览器观测、截图和经过审阅的修复。任务完成、检查通过和用户验收分别记录。

[桌面端验收截图](docs/desktop/delivery/delivery-overview-light.png) · [Web 版截图](docs/desktop/delivery/web-delivery.png) · [项目概览截图](docs/desktop/continuity/desktop-project-light.png) · [网站试用指引](desktop/website-trial.md)

本分支的 Web 和 CLI 也支持项目续做和网站检查。 [网站检查环境](desktop/delivery-checks.md#browser-availability)

<a id="quick-start"></a>

## 快速开始

| 使用指南 | 安装方式 | 第一步 |
| --- | --- | --- |
| [Desktop](docs/desktop.zh-CN.md) | [v0.5.0-beta.29](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.29) · 内置 Python | 选择项目文件夹，打开 **Models & connections** |
| [Web](docs/web.zh-CN.md) | 稳定版 v0.4.0 或 main | `pantheon web` → **Settings → Setup** → **Models** |
| [CLI](docs/cli.zh-CN.md) | 稳定版 v0.4.0 | 先在 Web 保存默认模型，再运行 `pantheon roles` |
| [CLI](docs/cli.zh-CN.md) | 源码版 main | `pantheon setup` → `pantheon roles` |

Desktop 与单独安装的 Web/CLI 分别更新。Web 和 CLI 命令请在目标项目文件夹内执行。四个聊天角色可共用一个云端 API 密钥或本地 Ollama 模型。真实测试和云端任务可能计费。

### Web 与 CLI 稳定版

准备 Git 和 Python 3.10–3.12，macOS/Linux 还需 `curl` 和 `venv`。详见 [分系统安装步骤](docs/setup.zh-CN.md)。

**macOS / Ubuntu：**

```bash
curl -fsSL https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.sh | bash
```

**Windows 11（原生 PowerShell，无需 WSL）：**

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/RyosukeSAMA/github-ai/main/scripts/install.ps1 | iex"
```

新开终端，进入项目目录，运行 `pantheon paths` 核对工作区。接下来请选择 [Web](docs/web.zh-CN.md) 或 [CLI](docs/cli.zh-CN.md)。

<a id="source-install"></a>

### Web 与 CLI 源码版

需要终端配置向导、Iris、Gemini 或交付检查时，请按 [macOS、Linux 和 Windows 源码步骤](docs/setup.zh-CN.md#source-install)安装。两版可能都显示 `0.4.0`，请用 `pantheon setup --help` 确认是否支持向导。

<details>
<summary>查看供应商连接与角色模型设置</summary>
<p align="center">
  <img src="docs/images/pantheon-connections.png" alt="独立供应商连接：配置一家即可使用" width="42%">
  <img src="docs/images/pantheon-role-models.png" alt="四个聊天角色的模型分配和 Iris 独立绘图入口" width="42%">
</p>
示例配置。连接测试验证所选模型，添加多家供应商是可选功能。
</details>

<a id="agent-roles"></a>

## 神祇角色

Pantheon 用八位神表达互不重叠的职责：Hermes 负责调度与路由，Athena 负责外部调研与策略分析，Apollo 负责写作与表达，Iris 负责视觉与多媒体，Hephaestus 负责工程开发与构建，Chronos 负责时间、日程与巡检，Mnemosyne 负责内置本地知识库与长期记忆，Themis 负责独立审校、事实核查与安全把关，只审不产。

<p align="center">
  <a href="docs/images/posters/pantheon.webp">
    <img src="docs/images/posters/pantheon.webp" alt="Pantheon 八神议会概念海报" width="420">
  </a>
</p>

<p align="center"><sub>Pantheon 八神议会概念图。README 顶部的 Web UI 截图展示当前真实产品界面。</sub></p>

### 八神概念海报

<p align="center">
  <a href="docs/images/posters/hermes.webp"><img src="docs/images/posters/hermes.webp" alt="Hermes — 调度与路由" width="22%"></a>
  <a href="docs/images/posters/athena.webp"><img src="docs/images/posters/athena.webp" alt="Athena — 外部调研与策略分析" width="22%"></a>
  <a href="docs/images/posters/apollo.webp"><img src="docs/images/posters/apollo.webp" alt="Apollo — 写作与表达" width="22%"></a>
  <a href="docs/images/posters/iris.webp"><img src="docs/images/posters/iris.webp" alt="Iris — 视觉与多媒体" width="22%"></a>
</p>

<p align="center">
  <a href="docs/images/posters/hephaestus-poster.webp"><img src="docs/images/posters/hephaestus-poster.webp" alt="Hephaestus — 工程开发与构建" width="22%"></a>
  <a href="docs/images/posters/chronos.webp"><img src="docs/images/posters/chronos.webp" alt="Chronos — 时间、日程与巡检" width="22%"></a>
  <a href="docs/images/posters/mnemosyne.webp"><img src="docs/images/posters/mnemosyne.webp" alt="Mnemosyne — 本地知识库与长期记忆" width="22%"></a>
  <a href="docs/images/posters/themis.webp"><img src="docs/images/posters/themis.webp" alt="Themis — 独立审校、事实核查与安全把关" width="22%"></a>
</p>

<p align="center"><sub>点击海报查看大图。角色图用于表达产品定位；实际模型、联网能力和媒体生成能力取决于用户配置的 Provider、Skills 与 MCP 工具。</sub></p>

Hermes、Hephaestus、Athena 和 Apollo 都可以在 Settings 中分别设置不同 Provider 和模型。`config/pantheon.example.yaml` 中的值仅用于展示混合 Provider 配置方式，并不是强制默认值。

| 神祇 | 专长 | 模型 | 可执行工具边界 |
|---|---|---|---|
| **[Hermes](docs/roles/hermes.md)** | 调度与路由：规划、分派和结果汇总 | 独立配置 | 调度已配置的 Agent 和获准扩展 |
| **[Athena](docs/roles/athena.md)** | 外部调研与策略分析 | 按角色配置 | 实时联网需要已授权的 MCP 或 Provider 工具 |
| **[Apollo](docs/roles/apollo.md)** | 写作与表达 | 按角色配置 | 可把审定的视觉说明交给 Iris 出图 |
| **[Iris](docs/roles/iris.md)** | 视觉与多媒体设计 | 在 Media 单独选择 Gemini 或 OpenAI 绘图模型 | 每次生成一张，受账户权限和预算限制 |
| **[Hephaestus](docs/roles/hephaestus.md)** | 工程开发、编码与测试 | 按角色配置 | 文件或终端改动通过 Workspace 或已授权 MCP 完成 |
| **[Chronos](docs/roles/chronos.md)** | 时间、日程与巡检 | 无 LLM | 仅在 Pantheon Web 服务运行时执行 |
| **[Mnemosyne](docs/roles/mnemosyne.md)** | 内置 Obsidian 式本地知识库与长期记忆 | 已文档化的议会角色 | 当前源码把记忆保存在 `<data>/memory.sqlite`；Mnemosyne 尚未注册为可运行角色 |
| **[Themis](docs/roles/themis.md)** | 独立审校、事实核查与安全把关 | 已文档化的议会角色 | 只审不产；Themis 尚未注册为可运行角色 |

当前源码注册了 Hermes、Hephaestus、Athena、Apollo、Iris 和 Chronos。Mnemosyne 与 Themis 现已具备角色说明、海报和头像。在这两位神接入运行时之前，Memory 仍是 SQLite 存储服务，审校仍由现有专家和 Skills 完成。

角色 Prompt 本身不会自动获得外部工具。第三方工具必须先连接，再分配给对应神，并通过 MCP 策略授权后，Pantheon 才会执行。

## Workspace

右侧 Workspace 是任务的操作视图：

- **Activity**：显示当前任务、Hermes 计划、步骤类型、依赖关系、Agent 交接、交付物、验收条件、耗时、Skills、Memory 命中、MCP 调用、审批和完成状态。
- **Preview**：在沙箱 iframe 中渲染完整 HTML 和消息产物，支持桌面/移动视图与缩放。
- **Files**：在工作区根目录内浏览、打开、编辑、保存、下载和预览文件。
- **Terminal**：流式显示本地命令输出，保留命令历史，支持取消，并在识别到风险命令时要求确认。

生成的代码默认只是消息 Artifact。只有用户点击 **Save to Files**，或获准工具执行写入后，代码才会变成本地文件。这可以避免普通聊天输出意外修改项目。

## Memory 与定时任务

下文的 `<data>` 指在目标项目运行 `pantheon paths` 得到的 `data` 目录，适用于 Web 和 CLI。

### Memory

Memory 保存在 `<data>/memory.sqlite`，可以设为全局，或只作用于 Hermes、Hephaestus、Athena、Apollo、Chronos 中的某个角色。在八神议会中，[Mnemosyne](docs/roles/mnemosyne.md) 是这座本地知识库的命名主人。当前源码仍把 Memory 作为工作区服务提供，还不能直接点选 Mnemosyne 对话。

- 说“记住……”或使用 `/remember` 可以明确保存记忆。
- Pantheon 可以从普通对话中提出记忆建议，由用户一键确认。
- 可选的自动捕获会保存简短的任务/结果摘要；默认关闭，避免记忆库被噪声污染。
- 在 main 版本中，**Auto** 按笔记中第一个明确点名的角色保存，没有点名就存为全局。手动选择 **Global** 或具体角色优先。直接指定聊天角色时，自动保存的任务摘要仅归该角色。自动路由和多角色任务摘要仍属全局。
- 查看历史记录时，打开 Web 的 **Settings → Memory** 或从 main 构建的桌面端 **Capabilities → Memory**。按来源和角色筛选，核对内容后选新角色，点 **Change scope**。现有记忆不会自动改写。[CLI 纠正步骤](docs/cli.zh-CN.md#memory-scope)

### Chronos

Chronos 会把支持的自然语言时间表达转换为持久化任务，并保存到 `<data>/chronos_jobs.json`。选择 Chronos 或使用 `/schedule`，可以创建、查看、暂停、恢复、立即运行和删除任务。

定时任务会在重启后恢复，但它是本地调度器：Pantheon Web 服务停止期间不会执行任务。

<a id="integrations"></a>

## Integrations 扩展中心

Integrations 提供的是真实本地能力，不是静态展示开关。

| 模块 | 状态 | 当前作用 |
|---|---|---|
| **Skills** | 可用 | 加载标准 `SKILL.md`；支持自动匹配、显式 `/skill` 调用、6 个内置 Skill 和可编辑本地 Skill |
| **MCP** | 可用 | 连接 stdio 或 Streamable HTTP server，发现工具、分配神祇，并设置自动执行/每次审批策略 |
| **Plugins** | 可用 | 把启用的本地 Prompt Pack 注入指定 Agent 上下文；不会执行任意 Python 插件代码 |
| **Channels** | 可用 | Webhook、Telegram 文本、Slack 提及和 Discord `/pantheon` 命令；回调验证、白名单及可选回复 |

### 内置 Skills

- `plan-multi-agent-task`：Hermes 把复杂需求拆成有顺序的多神计划。
- `fix-and-verify`：Hephaestus 定位、修复并验证一个具体缺陷。
- `research-with-sources`：Athena 区分证据与推断，并给出可追踪来源。
- `build-web-preview`：Apollo 与 Hephaestus 设计并实现可预览网页。
- `review-code-change`：Athena 与 Hephaestus 审查代码改动中的具体风险。
- `schedule-and-deliver`：Chronos 把时间要求转换为持久化本地任务。

### MCP 使用流程

1. 打开 **Settings → Integrations → MCP**，添加一个 Server。
2. 点击 **Test connection** 发现工具。
3. 只启用需要的工具，并指定允许使用它们的神。
4. 选择自动执行或每次调用审批。
5. 开启 **Let agents use approved tools**，然后在普通对话中描述任务。

GitHub、Context7 和 Figma Desktop 是连接表单预设，不是 Pantheon 内置账号或托管 MCP 服务。用户仍需提供凭据，并准备对应的本地或远程 Server。

在 **Settings → Integrations → Channels** 配置 Telegram、Slack 或 Discord。需要公网 HTTPS 回调、用户和聊天/频道白名单；没有配置时显示未连接。详见[聊天平台配置](docs/channels.zh-CN.md)。其他聊天平台尚未内置。

## 工作流、多模态与任务恢复

在 **Settings → Info** 设置独立步骤并发数、失败恢复次数和预算；CLI 的 `pantheon workflow`、`pantheon budgets` 及 SDK 的 `p.services` 共用这些设置。额度为 0 表示不限；金额额度需要用户提供模型单价或每次媒体请求的费用估算。

**Web/CLI 的 main 源码版和 Desktop beta.28** 支持 Iris、Gemini。稳定版 v0.4.0 用 `pantheon media` 查看 JSON 设置，没有 Iris 角色。下方命令以 main 为例，请按需单独执行。

在 **Settings → Setup** 保存 Gemini 或 OpenAI 连接，然后打开 **Settings → Media → Iris · Art studio**，选择绘图供应商并点击 **Save Iris settings**。在 **Read images & PDFs** 单独保存读图模型。Gemini 聊天、读图和 Iris 绘图可共用一把 Google AI Studio 密钥，三项能力分别验证。桌面版入口是 **Capabilities → Media**。命令行用 `pantheon media status` 查看状态，用 `pantheon media setup` 逐项设置。选择 Iris 并输入画面描述即可生成一张图片，可能产生费用。四个聊天角色的模型保持不变。只需要提示词时可以选 Apollo。详见[多模态与恢复指南](docs/workflows.zh-CN.md)。

请替换示例路径和 `TASK_ID`。导出时使用新文件名，避免覆盖之前的归档。

```sh
pantheon ask --file report.pdf "总结这个文件中的关键证据"
pantheon ask --role iris "星空下的蓝色玻璃神殿"
pantheon transcribe recording.wav
pantheon tasks --resume TASK_ID
pantheon tasks --archive TASK_ID > result.json
```

恢复会复用已成功的步骤和附件识别结果；未完成的外部操作需要先核对再重试。备份包含上传文件和媒体成果，恢复后聊天平台关闭、队列不自动重放。

## CLI 与 Python SDK

### CLI

![Pantheon 命令行的飞翼神殿图标，以及 Hermes 可调度的五位专家和各自的模型](docs/images/pantheon-cli.svg)

*这是配置示意图，并非实时截图。模型可用性取决于版本和提供商；图中的 API 调用尚未测试。*

**稳定版 v0.4.0**　[在 Web 保存默认模型](docs/web.zh-CN.md#models)，再用 `pantheon roles` 查看名单。

**main 源码版**　首次在交互终端运行 `pantheon` 时，如果没有已保存的配置，会进入模型向导。已有配置时，运行 `pantheon setup` 可重新选择。向导先显示配置文件路径，保存前会请你确认。共享配置会影响使用它的其他工作区。新增的 API 密钥保存在向导显示的本机 `.env` 文件中。

| 命令 | 用途 |
| --- | --- |
| `pantheon setup` | 给四个聊天角色统一选择模型，或只改一个角色 |
| `pantheon setup athena` | 只改 Athena，其他角色保持原样 |
| `pantheon setup iris` | 单独设置当前工作区的绘图模型 |
| `pantheon roles` | 查看模型名称、API 调用 ID 和本地记录的验证状态 |
| `pantheon paths` | 查看当前使用的配置路径 |

配置和查看列表都不会调用模型。`untested` 表示当前工作区没有匹配的验证记录，`missing key` 表示缺少密钥，`local` 表示 Chronos 在本地运行。

使用 `pantheon chat --session my-project` 续接终端会话。按任务/角色/阶段查看用量：`pantheon usage`。流式开关、连接管理及键盘操作见[交互增强说明](docs/interaction-upgrades.md)。

以下任务示例两版均可使用，调用模型可能产生费用。

```bash
# 让 Hermes 自动决定路由
pantheon ask "调研一个主题并整理可靠证据"

# 直接交给指定神
pantheon ask --role hephaestus "写一个 Python 回文检查器"

# 强制执行有顺序的多 Agent 计划
pantheon ask --multi "调研一个 AI 产品、设计页面并生成 HTML"

# 查看并显式调用 Skill
pantheon skills
pantheon ask --skill fix-and-verify "修复空值处理回归"
```

### Python SDK

```python
from pantheon import Pantheon

pantheon = Pantheon()

result = pantheon.ask("设计并实现一个响应式个人主页", mode="multi")
print(result["content"])

for step in result["steps"]:
    print(step.role, step.duration_ms, step.success)
```

## 本地数据与安全

| 位置 | 保存内容 |
|---|---|
| 浏览器 `localStorage` | 会话缓存、显示偏好和部分 UI 状态 |
| `<data>/conversations.json` | Web 会话；在 Settings → Info 导出或导入备份 |
| `<data>/usage.sqlite` | Provider 返回的 API 调用及 token 统计 |
| `.env` 或系统凭据存储 | API 密钥，实际位置见 Setup。本地登录设置保存在 `.env`。 |
| `pantheon paths` 的 `config` | Provider、模型、角色、Web 和日志配置 |
| `<data>/memory.sqlite` | 长期记忆和记忆建议 |
| `<data>/chronos_jobs.json` | Chronos 任务和运行状态 |
| `<data>/mcp_servers.json` | MCP Server 与策略；密钥只保存环境变量名引用 |
| `<data>/plugins.json` | 本地 Plugin Prompt Packs |
| `<data>/skills/` | 本地标准 Skills |

请妥善保管数据和凭据。更新或移动项目前，核对[实际路径](docs/setup.zh-CN.md#paths)和[备份范围](docs/setup.zh-CN.md#backup)。

> [!IMPORTANT]
> Pantheon 包含文件写入和终端执行 API，默认只监听 `127.0.0.1`。使用 `0.0.0.0`、局域网地址、NAS、远程服务器或反向代理前，请先在 **Settings → Security** 开启登录锁，并增加防火墙或代理访问控制。当前登录锁面向单个本地操作者，不是公网多用户鉴权系统。

<a id="current-boundaries"></a>

## 当前边界

Pantheon 面向本机使用。以下限制对应当前源码。

- 安全的独立步骤可并行，默认 3 个、最多 4 个；依赖步骤和有外部操作的步骤保持顺序。支持流式的连接可逐段显示角色回复和总结。单次 CLI 提问可用 `pantheon ask --stream`。
- 失败恢复默认最多 1 轮，可设置 0–2 轮；仅修复原计划内失败指令，不扩大任务、不改变角色或依赖、不静默重跑外部操作。
- 图片/PDF 理解使用配置的 Gemini、OpenAI 或 Anthropic 视觉模型。Iris 支持 Gemini 或 OpenAI 绘图，音频转写需要 OpenAI API 权限。上传只保存在本地，发送任务或明确点击媒体操作才调用供应商。其他二进制格式暂不支持。
- 聊天平台支持文本任务，Web 或后台服务需要运行。本版不转发平台附件，也不为每个平台线程维护独立连续对话。
- 浏览器语音输入仍依赖 SpeechRecognition。音频文件可在 Settings → Media 使用 API 转文字。
- HTML Preview 使用沙箱，但仍应把生成页面视为不可信内容。
- Plugin Pack 是 Prompt 型扩展，不包含任意可执行插件或插件市场。
- Security 登录锁是本地单用户保护，不是生产级身份管理。

<a id="architecture"></a>

## 架构

```text
               Desktop · Web UI · CLI · Python SDK
                              │
                       Pantheon 统一入口
                              │
                  Hermes 路由与任务编排
              ┌───────────────┼────────────────┐
              │               │                │
       Skills / Memory   Plugin 上下文    已授权 MCP 工具
              │               │                │
              └───────────────┼────────────────┘
                              │
       Hephaestus · Athena · Apollo · Iris · Chronos
                              │
            聊天模型   ·   绘图模型   ·   本地调度

议会身份还包括 Mnemosyne（本地知识库）与 Themis（独立审校）。当前运行时注册上表六位角色。

Web 运行时：SSE Activity · Workspace · Preview · Files · Terminal
本地状态：.env · pantheon.yaml · <data>/ · 浏览器会话
```

运行时负责路由、角色执行、Memory/Skill 上下文注入、MCP 审批与调用、结果汇总和 SSE 进度事件。详细流程见 [docs/architecture.md](docs/architecture.md)。

## 项目结构

```text
pantheon/
├── cli.py                 # Typer CLI
├── core/
│   ├── pantheon.py        # CLI / Web / SDK 共用入口
│   ├── hermes.py          # 编排与流式事件
│   ├── router.py          # Auto 与 Multi-role 计划
│   ├── extensions.py      # Skills、Plugins 与 MCP
│   ├── memory.py          # SQLite Memory
│   └── scheduler.py       # 持久化 Chronos 任务
├── llm/                   # OpenAI-compatible、Gemini、Anthropic、Ollama 客户端
├── roles/                 # 运行时：Hermes、Hephaestus、Athena、Apollo、Iris、Chronos
├── skills/                # 6 个内置标准 Skills
└── web/
    ├── app.py             # FastAPI、SSE、Setup、Auth 与本地 API
    └── static/            # Web UI 与神祇头像，含 Mnemosyne 与 Themis
```

## 测试

普通使用不需要安装开发依赖：

```bash
python -m pip install -e ".[dev]"
ruff check .
pytest
```

浏览器回归测试使用单独的可选依赖，不会调用模型：

```bash
python -m pip install -e ".[e2e]"
playwright install chromium
pytest e2e --browser chromium
```

真实 Provider 诊断必须显式开启，因为它会发出真实请求，并可能产生极小费用：

```bash
pantheon provider-test --role hermes --live
PANTHEON_LIVE_TEST=1 pytest tests/live -m live
```

GitHub Actions 覆盖 Python 3.10、3.11、3.12，并单独运行 Chromium E2E；
CI 不会获取或测试真实 Provider 密钥。

<a id="documentation"></a>

## 文档

| 文档 | 内容 |
|---|---|
| [Desktop](docs/desktop.zh-CN.md) | 安装桌面应用、连接模型、审阅文件和恢复项目 |
| [Web](docs/web.zh-CN.md) | 启动本机服务、保存新会话默认值和排查回复问题 |
| [CLI](docs/cli.zh-CN.md) | 判断版本、配置角色和续接终端会话 |
| [Web 与 CLI 安装维护](docs/setup.zh-CN.md) | 按系统准备环境、安装、首次配置、更新、卸载和逐项排错 |
| [Desktop 按钮说明](docs/desktop/controls.zh-CN.md) | 英文界面逐项中文说明 |
| [核心补齐进度与数据备份](docs/core-readiness.zh-CN.md) | 开发进度、数据路径、任务管理和离线备份恢复 |
| [English setup guide](docs/setup.md) | English OS-specific installation and troubleshooting |
| [工作流与媒体指南](docs/workflows.zh-CN.md) | 预算、并行、恢复、图片/PDF 和音频 |
| [聊天平台](docs/channels.zh-CN.md) | Telegram、Slack、Discord 配置 |
| [Web 进阶参考](docs/web-ui.md) | Workspace、Memory、Integrations、测试和快捷键 |
| [架构说明](docs/architecture.md) | 路由、执行流程与组件设计 |
| [角色说明](docs/roles/) | 各神祇 Prompt 与职责 |
| [FAQ](docs/faq.zh-CN.md) | 常见配置和行为问题 |
| [Changelog](CHANGELOG.md) | 版本更新记录 |
| [贡献指南](CONTRIBUTING.md) | 开发与贡献流程 |

## Roadmap

- [x] **v0.1**：5 个角色、Hermes 调度、CLI、Web UI 和 SDK
- [x] **v0.2**：多会话工作区、实时 Activity、Chronos、Memory、Skills、MCP、Webhook 和本地登录锁
- [x] **v0.2.1**：自动启动服务、Playwright 回归、Provider smoke test 和 FastAPI lifespan 迁移
- [ ] MCP resources/prompts 和可视化任务编排
- [ ] 可安装扩展目录、语义记忆检索和可观测性
- [ ] **v1.0**：多用户身份、审计日志、限流和分布式执行

## 贡献

欢迎贡献角色、Skills、Integrations、测试、文档和无障碍改进。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## License

MIT © 2024–2026 RyosukeSAMA
