# 常见问题

[English](faq.md) · [首页](../README.zh-CN.md) · [Desktop](desktop.zh-CN.md) · [Web](web.zh-CN.md) · [CLI](cli.zh-CN.md)

## 开始使用

### Pantheon 是什么？

Pantheon 是一个本机工作区，由 Hermes 把任务交给不同专家。八神议会的分工是：Athena 调研，Apollo 写作，Iris 做视觉，Hephaestus 构建，Chronos 调度，Mnemosyne 保管本地记忆，Themis 独立审校。当前源码注册了前六位可运行角色。你可以点名专家、让 Hermes 自动安排，或要求多角色协作。[角色说明](roles/README.md)

### 我安装的是哪一版？

[Desktop](desktop.zh-CN.md) 自带运行环境。[稳定版安装脚本](setup.zh-CN.md#install)一起安装 Web 和 CLI。稳定版 v0.4.0 和 [main](setup.zh-CN.md#source-install) 的版本号可能相同。若 `pantheon setup --help` 提示找不到命令，请用 [Web 模型设置](web.zh-CN.md#models)。在 main 上，`pantheon setup` 配置模型，`pantheon roles` 查看模型。

### Windows 必须安装 WSL 吗？

无需安装。Windows 11 桌面版直接用安装包，Web 与 CLI 使用原生 PowerShell。只有主动选择 WSL 安装时才打开 Ubuntu。

### 可以直接部署给团队共用吗？

建议在本机使用。登录锁面向单人使用。修改本机监听地址前，请先阅读[远程访问要求](setup.zh-CN.md)。不要把项目文件或终端直接开放给公网。

## 配置

### 需要多家 API 密钥吗？

四个聊天角色可共用一家供应商，包括[本机 Ollama](setup.zh-CN.md#ollama)。Chronos 在本地调度。Desktop beta.28 和 main 还提供 [Iris](roles/iris.md)，需单独选择绘图模型。有对应权限的 Gemini 密钥可用于聊天、绘图和文件分析。每项能力需分别验证。

### 模型没出现在列表里，或改完没有生效？

核对供应商、接口地址和准确的模型 ID。若界面提供 **Use custom model ID**，可直接输入。显示名称与 API ID 可能不同。保存连接后还需要分配角色。修改共享默认值前，先检查当前任务或会话的设置。**Test API** 可能计费。

### 怎么更换 Hermes 的模型或停用角色？

使用 Web 的 **Models → New chat defaults**，或在 main 运行 `pantheon setup hermes`。手改 YAML 前先确认[生效文件](setup.zh-CN.md#paths)，只将相关字段合并到现有配置。例如，可按下方示例停用 Chronos。

```yaml
pantheon:
  roles:
    chronos:
      enabled: false
```

## 日常操作

### 能逐段显示回复吗？

支持流式的 Web 连接可逐段显示角色回复和最终总结。规划等内部步骤仍使用完整响应。单次 CLI 提问可用 `pantheon ask --stream "Explain SQLite"`。网关不兼容时，可关闭 **Show incremental output** 或用 `pantheon chat --session my-project --no-stream`。

### 如何保存和续接会话？

Web 会话保存在 `pantheon paths` 返回的 `data` 目录下的 `conversations.json`。可在 **Settings → Info** 导入、导出会话。CLI 在同一工作区重复运行 `pantheon chat --session my-project` 即可续聊。每次 `pantheon ask` 独立执行。SDK 调用者显式传入 `history`。[备份说明](setup.zh-CN.md#backup)

### 角色之间可以互相调用吗？

Hermes 负责协调计划和整合结果。Auto 选错角色时，可在 `pantheon ask` 中用 `--role athena` 指定调研角色，或用 `--multi` 要求多步骤协作。

### 怎么看费用？

规划、执行、总结、恢复和媒体处理都可能产生调用。可查看 **Settings → Info**、`pantheon usage` 和 `pantheon budgets`。费用估算依赖你填写的单价，实际金额以供应商账单为准。中断的请求也可能收费。

### 支持图片、PDF 和音频吗？

OpenAI 和 Anthropic 的兼容模型可分析图片和 PDF。OpenAI 可转写音频和绘图。Desktop beta.28 与 main 还可用 Gemini 分析文件或通过 Iris 绘图。浏览器听写取决于浏览器支持。[媒体设置](workflows.zh-CN.md)

### 失败后能继续吗？

重试前核对任务记录及外部操作。用 **Settings → Info → Task history → Resume failed steps** 或 `pantheon tasks --resume TASK_ID` 续跑。没有检查点的任务需要重新提交。

## 错误排查

- **No API key**　核对分配的连接、凭据存储和工作区。[排查步骤](setup.zh-CN.md#troubleshooting)
- **Role is not registered**　运行 `pantheon roles`，检查拼写、启用状态和版本。稳定版 v0.4.0 没有 Iris。

## 开发

在 Web 应用中复用 `Pantheon()` 实例，调用 `p.ask()` 时传入对应历史。接入新供应商需实现 `BaseLLMClient.complete()`，并在[客户端工厂](../pantheon/llm/__init__.py)注册。另见[架构](architecture.md)、[贡献说明](../CONTRIBUTING.md)和 [MIT 许可](../LICENSE)。
