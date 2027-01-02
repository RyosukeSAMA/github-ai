# Pantheon Desktop · 第一个项目

[English](desktop.md) · [首页](../README.zh-CN.md) · [Web](web.zh-CN.md) · [CLI](cli.zh-CN.md)

**Desktop v0.5.0-beta.30** 内置 Python。装好应用，选一个项目文件夹，就可以开始配置。安装或更新 Desktop 不会升级单独安装的 `pantheon` 命令。

## 1. 安装应用

从 [beta.30 发布页](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.30) 下载对应的安装包，按[下载说明](../desktop/downloads.md#verify-a-manual-download)对照 `SHA256SUMS.txt` 核对 SHA-256。Windows 安装包尚未签名。

**Mac 首次打开**　beta.30 采用临时签名，未经 Apple 公证。请跳过已停用的 beta.28 Mac 安装包。退出 Pantheon，打开核对过的 DMG，将应用拖到“应用程序”，推出磁盘映像，再从“应用程序”启动。如果系统表示无法验证开发者，且你确认来源可信，可在“系统设置 → 隐私与安全性”中查找 Pantheon 对应的“仍要打开”，按提示验证身份。若提示“已损坏”、恶意软件或校验值不符，请停止安装并反馈版本及提示信息。保持系统安全检查开启。[Apple 官方说明](https://support.apple.com/zh-cn/102445)

| 系统 | 文件名后缀 | 安装方式 |
| --- | --- | --- |
| macOS 13 及以上，Apple 芯片 | `mac-arm64.dmg` | 拖到“应用程序”，按上文说明首次打开。 |
| Windows 11，x64 | `win-x64.exe` | 直接在 Windows 运行安装程序。 |
| Ubuntu 24.04，amd64 | `linux-amd64.deb` | 用软件包管理器打开。 |
| 支持 AppImage 的 Linux x86_64 | `linux-x86_64.AppImage` | 在文件属性中允许执行，再打开。 |

## 2. 连接模型，验证第一个任务

1. 选择本地项目文件夹。初次体验可以用空文件夹。等界面显示文件夹名并确认连接成功。
2. 打开 **Models & connections**，选择供应商，填入 API 密钥，选一个账号可用的模型。可选的 **Test API** 会发出真实请求，可能计费。即使测试成功，也要点 **Save connection** 保存。
3. 点 **Use this provider for new tasks**，核对确认提示中的生效范围。如果只想改当前任务，选 **Assign this task → Apply to this task**。已有任务保留原来的模型选择。
4. 新建任务，发送“给个人作品集首页拟三个标题，只回复文字”。收到三个标题即可确认连接可用。云端请求可能计费。若回复用错了模型，请先核对当前任务的分配。

## 3. 保存成果，下次续做

- 文件有改动时，先点 **Review and save**，在 **Changes** 中查看差异，确认后点 **Accept and save** 才会写入文件。在 **Project overview** 中确认决策、产出和待办后再续做。下次打开同一个文件夹。
- 如果做的是静态网站，打开 [Delivery checks](../desktop/delivery-checks.md)，查看浏览器实测结果和未验证项，再决定是否验收。任务完成和验收通过分别记录。
- 需要绘图时，先保存 Gemini 或 OpenAI 连接，在 **Capabilities → Media → Iris · Art studio** 选择绘图模型，点 **Save Iris settings**。选 Iris 并发送完整画面描述。生成图片可能单独计费。[查看设置示例](desktop/iris-media.png)

![项目概览中的决策与下一步](desktop/continuity/desktop-project-light.png)

## 4. 更新与恢复

在 **Service & updates** 核对已装版本。接收预览版更新请选择 **Beta + Stable**。等任务结束后，支持自动更新的版本可点 **Update and restart**。若显示 **Back up & open installer**，请在备份后退出应用，安装后重新打开并核对版本。项目文件请另行备份。默认工作区备份不含凭据和配置。

**Version recovery** 用于回退应用版本。恢复数据前，先用 **Backups & recovery → Inspect backup** 核对备份所属工作区。恢复后请检查暂停的任务再启用。远程服务需在所在主机上管理。[查看完整按钮说明](desktop/controls.zh-CN.md)

## 纠正历史记忆（beta.27 起）

打开 **Capabilities → Memory**，在筛选区选择 **Global** 和 **Task summaries**，检查旧版本保存的全局任务摘要。检查误归火神的笔记可选 **Hephaestus** 和 **Remember requests**。逐条核对内容，选择正确的角色，点击 **Change scope**。改为 **Global** 后所有角色都能使用这条记忆。修改保留原文和使用记录，升级不会批量迁移旧数据。

同一角色下，只有大小写、空白或常见句末标点不同的建议只显示一次。首次打开记忆库时，系统保留最早的待审核建议，将重复项和已保存过的建议标为已忽略。已保存的记忆不会被改写。

## 桌面输入框（beta.28）

适用于 Windows、macOS 和 Ubuntu 桌面端。独立 Web 和 CLI 的输入方式保持不变。

- **Tab 补全**　输入至少两个字，默认只在当前对话中匹配已有短语。按 Tab 接受灰色文字，按 Esc 关闭。补全只写入草稿。输入法选词时仍由输入法处理按键。
- **模型预测**　输入 `/suggest`，选择 **Hermes**，核对模型与连接地址后确认。停顿约 0.9 秒时，如果没有本地匹配，会将未发送的草稿和最近最多四条消息发给选定的模型。每次请求可能计费，间隔至少四秒。可选 **Off** 关闭补全，切换任务后恢复本地匹配。远程项目仍按原有规则同步草稿。
- **命令**　行首输入 `/`，用上下键选择，Enter 或 Tab 执行。已有草稿时点击斜杠按钮打开菜单。`/model` 分配模型，`/athena` 切换角色，`/memory` 查看记忆，`/brief` 准备任务说明，`/usage` 查看用量。
- **插件**　点击插头或输入 `/plugins`。用 **Add plugin** 添加角色指令，用 **Connect server** 配置可信的本机程序或远程 HTTP MCP 服务。检查本机程序会在项目所在主机上启动它。连接后通过 `/mcp` 检查工具、角色范围和审批策略。移除连接会保留独立保存的凭据。
- **语音**　在 **Capabilities → Media** 配置 OpenAI 音频转写。点击麦克风或输入 `/voice`，允许系统使用麦克风。再次点击停止并确认转写，录音最长两分钟。按 Esc 放弃录音。确认后音频和转写保存在项目所在主机，音频会发送到配置的转写服务，可能计费。文字插入草稿后可继续编辑。`/read` 用系统本地语音朗读最近的回复，Esc 停止。需要安装匹配的系统语音。
- **思考强度**　输入 `/think` 或使用下拉菜单。Auto 沿用模型默认设置。DeepSeek V4 支持关闭思考，OpenAI Responses、Gemini 和 DeepSeek V4 按模型支持程度使用原生参数。其余选项通过任务指令引导，不能保证改变模型的推理预算。Iris 和 Chronos 不使用此设置。

## 本版源码中的八神议会

输入 `/mnemosyne` 选择本地知识库，再发送 `/notes 项目名` 检索 Markdown，或用 `/decisions` 查看决策。输入 `/themis` 选择独立审校，另起一行写 `git diff` 或 `read README.md` 提供证据。审校证据会发给你为 Themis 选择的模型，请先确认资料可分享。思考强度对 Mnemosyne 调节本地召回数量，对 Themis 调节证据长度和模型支持的推理强度。

[本地知识库命令](roles/mnemosyne.md) · [只读验证范围](roles/themis.md)

支持自动重启的客户端会先核验安装包、备份工作区，等旧进程退出再安装并重启。系统可能要求确认。beta.29 仍需按旧流程完成一次手动安装。
