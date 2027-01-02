# Pantheon CLI · From setup to a saved chat

[简体中文](cli.zh-CN.md) · [Home](../README.md) · [Desktop](desktop.md) · [Web](web.md)

`pantheon roles` displays a roster. To choose models in the terminal, follow the **main** path. To use the **stable** installer, set the defaults in Web once and return to the terminal.

<a id="version"></a>

## 1. Identify your command

After [stable installation](setup.md#install) or [source installation](setup.md#source-install), open the project directory. Run these checks separately. They make no model requests.

```sh
pantheon --version
pantheon paths
pantheon setup --help
```

Both builds can report `0.4.0`. If the last command prints **No such command**, follow A. If it describes the model wizard, follow B. If both are installed, check `command -v pantheon` on macOS/Linux or `Get-Command pantheon` in PowerShell. For a Windows source checkout, use its [executable](setup.md#source-install) in place of `pantheon` throughout.

## 2A. Stable v0.4.0 · Configure in Web

Run `pantheon web`. [Save a provider and new chat defaults](web.md#models), then stop the manual server with **Ctrl+C**. Run `pantheon roles` in the same folder. The roster may show example defaults before you save. It does not prove a key works. Use `pantheon media` for JSON settings. This version has no Iris role or `media status` subcommand. Skip to step 3.

## 2B. Main · Configure in the terminal

1. Run `pantheon setup`. With no saved configuration, running `pantheon` alone in an interactive terminal also opens the wizard. Check the configuration path. Other projects may share it.
2. Choose **One model for all five chat roles**, select a provider and enter or select the exact model ID. If prompted for a key, enter it privately. Check the summary and confirm. New keys go to the displayed `.env`. Setup sends no model request.
3. Run `pantheon roles`. Check the provider and API ID. `untested` means no matching check is recorded here. For `missing key`, configure that provider. Chronos schedules locally.

| Change later | Command on main |
| --- | --- |
| Change Athena only | `pantheon setup athena` |
| Choose the image model for this workspace | `pantheon setup iris` |
| Inspect media settings or edit one capability | `pantheon media status` / `pantheon media setup` |

![Example roster on main with the winged temple](images/pantheon-cli.svg)

The illustration uses sample model IDs. Copy the ID from your provider account. A live test such as `pantheon provider-test --role hermes --live` checks only the selected role and may incur charges.

## 3. Send one request or start a conversation

Each `ask` starts independently. Choose one example. Cloud calls may cost money.

```sh
pantheon ask --stream "Suggest three names for a garden app"
pantheon ask --role athena "Compare SQLite and CSV for a plant inventory"
```

To follow up, use a named session. Ask a question, then type `/exit`. Run the same command again in this workspace and ask a follow-up. Use `/help` for session controls.

```sh
pantheon chat --session my-project
```

List sessions with `pantheon chat --list`. If streaming fails, try `pantheon chat --session my-project --no-stream`. Web chats have separate histories.

## 4. Inspect a failed task before retrying

Run `pantheon usage` and `pantheon tasks`. Replace `TASK_ID` with the recorded ID in `pantheon tasks --show TASK_ID`. Check whether external actions already ran. For a recoverable task, `pantheon tasks --resume TASK_ID` reuses completed checkpoints and may make new paid calls.

[Media and recovery](workflows.md) · [Backup](setup.md#backup) · [Updates](setup.md#update) · [FAQ](faq.md)

<a id="memory-scope"></a>

## Review historical memory on main

Older versions could store a single-role summary as global or associate a note with the wrong role. In the original workspace, list automatic summaries visible to every role. For misclassified notes, use `pantheon memory --role hephaestus --source detected` or omit `--source` to include all sources. Use `--query` to search or `--offset 50` for the next page.

```sh
pantheon memory --source auto --role global
```

After checking the content, replace `MEMORY_ID` with one ID. The following example moves a global summary to Athena. Each change requires the previous scope. If that scope changed, list the entries again. Choosing `--role global` makes a memory available to all roles.

```sh
pantheon memory --reassign MEMORY_ID --from-role global --role athena
```

## Eight roles in this source build

Select `/mnemosyne`, then send `/notes launch` to find Markdown or `/decisions` to list decisions. Select `/themis` and put `git diff` or `read README.md` on a separate line. Check that the evidence is safe to share with your configured review model. Effort controls the number of local recall results for Mnemosyne and evidence length and supported model reasoning for Themis.

[Vault commands](roles/mnemosyne.md) · [Read-only checks](roles/themis.md)

```sh
pantheon ask --role mnemosyne --effort high "/notes launch"
pantheon ask --role themis --effort medium "git diff"
pantheon chat
```
