# Pantheon CLI · 从配置模型到连续对话

[English](cli.md) · [首页](../README.zh-CN.md) · [Desktop](desktop.zh-CN.md) · [Web](web.zh-CN.md)

`pantheon roles` 用于查看角色和模型。想在终端里选模型，请走 **main 源码版**流程。使用**稳定版**时，可以先在 Web 保存一次默认模型，再回到终端。

<a id="version"></a>

## 1. 确认正在用哪个版本

完成[稳定版安装](setup.zh-CN.md#install)或[源码安装](setup.zh-CN.md#source-install)后进入项目文件夹。逐条运行下面的检查。它们不会调用模型。

```sh
pantheon --version
pantheon paths
pantheon setup --help
```

两个版本都可能显示 `0.4.0`。最后一条提示 **No such command** 时走 A，显示模型向导帮助时走 B。装过两版时，可在 macOS/Linux 用 `command -v pantheon`、在 PowerShell 用 `Get-Command pantheon` 检查命令来源。Windows 源码用户请把全文的 `pantheon` 换成[虚拟环境中的程序路径](setup.zh-CN.md#source-install)。

## 2A. 稳定版 v0.4.0 · 在 Web 配置

运行 `pantheon web`，按[连接与分配步骤](web.zh-CN.md#models)保存供应商和新会话默认值，用 **Ctrl+C** 停掉手动启动的服务。在同一文件夹运行 `pantheon roles`。未保存配置时也可能列出示例默认值，看到名单不能证明密钥可用。用 `pantheon media` 查看 JSON 设置。此版本没有 Iris 角色和 `media status` 子命令。接下来跳到第 3 步。

## 2B. main 源码版 · 在终端配置

1. 运行 `pantheon setup`。没有已保存的配置时，在交互终端直接运行 `pantheon` 也会打开向导。先看配置路径，其他项目可能共用此文件。
2. 选 **One model for all five chat roles**，选择供应商，再选或输入准确的模型 ID。若提示输入密钥，在隐藏输入框中填写。核对摘要并确认保存。新密钥写入向导显示的 `.env`。配置过程不会调用模型。
3. 运行 `pantheon roles`，核对供应商和 API ID。`untested` 表示当前工作区没有匹配的测试记录。看到 `missing key` 时，补齐对应的密钥。Chronos 在本地调度。

| 后续调整 | main 命令 |
| --- | --- |
| 只改 Athena | `pantheon setup athena` |
| 单独设置此工作区的绘图模型 | `pantheon setup iris` |
| 查看媒体设置或修改单项能力 | `pantheon media status` / `pantheon media setup` |

![main 飞翼神殿角色列表示例](images/pantheon-cli.svg)

图中是示例模型。请以供应商账号提供的 ID 为准。`pantheon provider-test --role hermes --live` 会真实测试指定角色，可能计费。

## 3. 单次提问或连续对话

每次 `ask` 都是独立任务。任选一条例子尝试即可。云端调用可能计费。

```sh
pantheon ask --stream "Suggest three names for a garden app"
pantheon ask --role athena "Compare SQLite and CSV for a plant inventory"
```

需要追问时，开启一个命名会话。提问后输入 `/exit` 退出。下次在这个工作区重复运行同一条命令即可续聊。输入 `/help` 查看会话操作。

```sh
pantheon chat --session my-project
```

用 `pantheon chat --list` 列出会话。如果流式输出失败，可试 `pantheon chat --session my-project --no-stream`。Web 聊天历史独立保存。

## 4. 先检查失败任务，再重试

运行 `pantheon usage` 和 `pantheon tasks`，把记录中的任务编号代入 `pantheon tasks --show TASK_ID`。先核对外部操作是否已经执行。可恢复的任务可用 `pantheon tasks --resume TASK_ID` 复用已完成的检查点，续跑可能产生新的费用。

[媒体与恢复](workflows.zh-CN.md) · [备份](setup.zh-CN.md#backup) · [更新](setup.zh-CN.md#update) · [常见问题](faq.zh-CN.md)

<a id="memory-scope"></a>

## 在 main 上检查历史记忆

旧版本可能把单角色任务摘要存为全局，或把笔记归错角色。进入原工作区，先列出所有角色都能使用的自动摘要。检查误归火神的笔记可用 `pantheon memory --role hephaestus --source detected`。去掉 `--source` 即包含所有来源。用 `--query` 搜索，`--offset 50` 查看下一页。

```sh
pantheon memory --source auto --role global
```

核对内容后，将 `MEMORY_ID` 替换为一条记忆的编号。下例把一条全局摘要改归雅典娜。每次修改都要提供原作用范围。如果别人已修改，请重新查看记录。选用 `--role global` 会让所有角色都能使用这条记忆。

```sh
pantheon memory --reassign MEMORY_ID --from-role global --role athena
```

## 本版源码中的八神议会

输入 `/mnemosyne` 选择本地知识库，再发送 `/notes 项目名` 检索 Markdown，或用 `/decisions` 查看决策。输入 `/themis` 选择独立审校，另起一行写 `git diff` 或 `read README.md` 提供证据。审校证据会发给你为 Themis 选择的模型，请先确认资料可分享。思考强度对 Mnemosyne 调节本地召回数量，对 Themis 调节证据长度和模型支持的推理强度。

[本地知识库命令](roles/mnemosyne.md) · [只读验证范围](roles/themis.md)

```sh
pantheon ask --role mnemosyne --effort high "/notes launch"
pantheon ask --role themis --effort medium "git diff"
pantheon chat
```
