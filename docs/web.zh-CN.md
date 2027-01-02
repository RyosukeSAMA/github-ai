# Pantheon Web · 第一次对话

[English](web.md) · [首页](../README.zh-CN.md) · [Desktop](desktop.zh-CN.md) · [CLI](cli.zh-CN.md)

在自己的电脑上运行 Pantheon，用浏览器操作。体验普通聊天可用**稳定版 v0.4.0**。需要 Gemini、Iris 或项目交付检查时，选 **main 源码版**。两个版本都可能显示 `0.4.0`。[判断本机版本](cli.zh-CN.md#version)

## 1. 在项目文件夹启动

按[稳定版安装步骤](setup.zh-CN.md#install)或[源码安装步骤](setup.zh-CN.md#source-install)准备环境。稳定版打开新终端，源码版使用对应虚拟环境。进入希望 Pantheon 操作的项目文件夹，依次运行下面两条命令。

```sh
pantheon paths
pantheon web
```

确认 `workspace` 指向目标项目，再打开终端打印的网址，默认是 <http://127.0.0.1:8000/>。保持终端开启。端口被占用时，改用 `pantheon web --port 8001`，打开 <http://127.0.0.1:8001/>。首次使用请保留本机地址。

<a id="models"></a>

## 2. 先保存连接，再分配模型

1. 在 **Settings → Setup** 选择 OpenAI、Anthropic、DeepSeek 或[本机 Ollama](setup.zh-CN.md#ollama)。main 还可选 Gemini。云端供应商需填入对应的 API 密钥。没有自建网关时保留默认 Base URL。
2. 选择模型。**Check setup** 只检查本机设置。**Test API** 会向该模型发出真实请求，可能计费。选择本地 `.env` 或受支持的系统凭据存储，再点 **Save provider connection**。
3. 打开 **Models → New chat defaults**，选中刚保存的连接和准确的模型 ID。根据界面选择下表对应的一行。

| 版本 | 所在区域 | 应用并保存 |
| --- | --- | --- |
| v0.4.0 | Use one model for all AI roles | **Apply to all AI roles → Save new chat defaults** |
| main | Use one model for all chat roles | **Apply to all chat roles → Save new chat defaults** |

一个连接就能供 Hermes、Hephaestus、Athena、Apollo 和 Themis 使用。Chronos 和 Mnemosyne 在本机运行。**Current chat only** 仅改当前会话。保存默认值后，新会话和读取同一配置的后续 CLI 任务会使用新设置。已有会话保留原来的选择。

[查看连接示例](images/pantheon-connections.png) · [查看 main 模型分配示例](images/pantheon-role-models.png)

## 3. 验证回复与追问

选 **New Chat → Auto**，发送“列出三种测试登录表单的方法”。收到回复后确认 **Activity** 已完成，再在同一会话追问“展开第二种”。只需一位专家时可直接指定角色，多人协作选 **Multi-role**。一次云端任务可能产生多次收费调用，可在 **Settings → Info** 查看用量和预算。

**使用 main 时**，在 **Settings → Media → Iris · Art studio** 选择已保存的 Gemini 或 OpenAI 连接与绘图模型，点 **Save Iris settings**。选 Iris，发送完整画面描述。绘图单独计费。[媒体与文件分析](workflows.zh-CN.md)

## 4. 停止、重启与恢复

- 手动启动的服务用 **Ctrl+C** 停止。下次回到同一项目运行 `pantheon web`。历史为空时，先用 [pantheon paths](setup.zh-CN.md#paths) 核对 `workspace` 和 `data`，暂时不要重置。
- 如果网关在流式输出时断开，可编辑连接，关闭 **Show incremental output**。重试前先看 **Settings → Info → Task history**。选择 **Resume failed steps** 前核实外部操作是否已完成，以免重复执行或计费。
- 如果某个角色提示缺少密钥，先核对分配的模型和连接。愿意发出真实请求时再点 **Test this role**。[安装排错](setup.zh-CN.md#troubleshooting) · [备份](setup.zh-CN.md#backup) · [Web 进阶参考](web-ui.md)

## 纠正历史记忆（main 构建版本）

打开 **Settings → Memory**，在筛选区选择 **Global** 和 **Task summaries**，检查旧版本保存的全局任务摘要。检查误归火神的笔记可选 **Hephaestus** 和 **Remember requests**。逐条核对内容，选择正确的角色，点击 **Change scope**。改为 **Global** 后所有角色都能使用这条记忆。修改保留原文和使用记录，升级不会批量迁移旧数据。

## 本版源码中的八神议会

输入 `/mnemosyne` 选择本地知识库，再发送 `/notes 项目名` 检索 Markdown，或用 `/decisions` 查看决策。输入 `/themis` 选择独立审校，另起一行写 `git diff` 或 `read README.md` 提供证据。审校证据会发给你为 Themis 选择的模型，请先确认资料可分享。思考强度对 Mnemosyne 调节本地召回数量，对 Themis 调节证据长度和模型支持的推理强度。

[本地知识库命令](roles/mnemosyne.md) · [只读验证范围](roles/themis.md)
