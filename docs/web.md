# Pantheon Web · First chat

[简体中文](web.zh-CN.md) · [Home](../README.md) · [Desktop](desktop.md) · [CLI](cli.md)

Use a browser to run Pantheon on your computer. Choose **stable v0.4.0** for a first chat. For Gemini, Iris or project delivery checks, use **main**. Both builds can display `0.4.0`. [Check your installation](cli.md#version)

## 1. Start in the project folder

Follow the [stable installer](setup.md#install) or [source instructions](setup.md#source-install). Open a new terminal for stable, or use the source environment for main. In the folder you want Pantheon to work in, run these in order.

```sh
pantheon paths
pantheon web
```

Check `workspace` before opening the URL printed in the terminal, normally <http://127.0.0.1:8000/>. Keep the terminal open. If the port is taken, use `pantheon web --port 8001` and open <http://127.0.0.1:8001/>. Keep the local address for first use.

<a id="models"></a>

## 2. Save a connection, then assign models

1. In **Settings → Setup**, select OpenAI, Anthropic, DeepSeek or [local Ollama](setup.md#ollama). On main you can also choose Gemini. Enter the matching API key for a cloud provider. Keep its default Base URL unless you use a gateway.
2. Choose a model. **Check setup** checks local settings. **Test API** sends a real request for that model and may incur charges. Choose local `.env` or supported system credential storage, then click **Save provider connection**.
3. In **Models → New chat defaults**, select the saved connection and exact model ID. Use the row below that matches your screen.

| Version | Section | Apply, then save |
| --- | --- | --- |
| v0.4.0 | Use one model for all AI roles | **Apply to all AI roles → Save new chat defaults** |
| main | Use one model for all chat roles | **Apply to all chat roles → Save new chat defaults** |

One connection can serve Hermes, Hephaestus, Athena, Apollo and Themis. Chronos and Mnemosyne run locally. **Current chat only** changes just that conversation. Saved defaults affect new chats and subsequent CLI tasks that read the same configuration. Existing chats keep their selections.

[Connection example](images/pantheon-connections.png) · [Model assignments on main](images/pantheon-role-models.png)

## 3. Check a reply and follow up

Choose **New Chat → Auto**. Send *List three ways to test a login form.* Wait for the reply and a completed **Activity** timeline. Ask *Expand on the second one* in the same chat. For one specialist, select a role directly. Use **Multi-role** for a planned collaboration. Cloud tasks may make several billable calls. Check **Settings → Info** for usage and budgets.

**On main**, to create an image, choose a saved Gemini or OpenAI connection in **Settings → Media → Iris · Art studio**, select an image model and click **Save Iris settings**. Choose Iris and send a complete brief. Image generation is separately billed. [Media and file analysis](workflows.md)

## 4. Stop, restart or recover

- Stop a manually started server with **Ctrl+C**. Run `pantheon web` from the same project next time. If history seems empty, compare `workspace` and `data` from [pantheon paths](setup.md#paths) before resetting anything.
- If a gateway drops streamed text, edit the connection and turn off **Show incremental output**. Check **Settings → Info → Task history** before retrying. Review external actions before **Resume failed steps** to avoid duplicate work or charges.
- If one role lacks a key, check its model assignment and connection, then use **Test this role** only if you accept a real request. [Troubleshooting](setup.md#troubleshooting) · [Backup](setup.md#backup) · [Advanced Web reference (中文)](web-ui.md)

## Correct an older memory (builds from main)

Open **Settings → Memory**. Select **Global** and **Task summaries** in the filters to review summaries saved before role isolation. For misclassified notes try **Hephaestus** and **Remember requests**. Read each entry, choose the intended role and click **Change scope**. Choosing **Global** shares the entry with every role. This keeps the original text and usage history. There is no automatic migration.

## Eight roles in this source build

Select `/mnemosyne`, then send `/notes launch` to find Markdown or `/decisions` to list decisions. Select `/themis` and put `git diff` or `read README.md` on a separate line. Check that the evidence is safe to share with your configured review model. Effort controls the number of local recall results for Mnemosyne and evidence length and supported model reasoning for Themis.

[Vault commands](roles/mnemosyne.md) · [Read-only checks](roles/themis.md)
