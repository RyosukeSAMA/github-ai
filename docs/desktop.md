# Pantheon Desktop · First project

[简体中文](desktop.zh-CN.md) · [Home](../README.md) · [Web](web.md) · [CLI](cli.md)

**Desktop v0.5.0-beta.30** includes Python. You can start with just the app and a project folder. Installing or updating Desktop leaves any separately installed `pantheon` command at its own version.

## 1. Install the app

Download the [beta.30 installer](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.30) for your computer. Compare its SHA-256 with the matching entry in `SHA256SUMS.txt` using the [download instructions](../desktop/downloads.md#verify-a-manual-download). The Windows installer is unsigned.

**Mac first launch** — Beta.30 uses an ad-hoc signature without Apple notarization. Skip the withdrawn beta.28 Mac files. Quit Pantheon, open the verified DMG, drag Pantheon to Applications and eject the disk image. Open the copy in Applications. If macOS cannot verify the developer and you trust the download, use **System Settings → Privacy & Security → Open Anyway** for Pantheon if offered. Authenticate if prompted. For a damaged app, malware warning or mismatched checksum, stop and report the version and message. Keep Gatekeeper enabled. [Apple guidance](https://support.apple.com/en-us/102445)

| System | File suffix | Action |
| --- | --- | --- |
| macOS 13+, Apple Silicon | `mac-arm64.dmg` | Drag Pantheon into Applications. See first launch above. |
| Windows 11, x64 | `win-x64.exe` | Run the installer in Windows. |
| Ubuntu 24.04, amd64 | `linux-amd64.deb` | Open with the package manager. |
| Linux x86_64 with AppImage support | `linux-x86_64.AppImage` | Allow execution in file properties and open. |

## 2. Connect a model and verify the first task

1. Open a local project folder. For a trial, use an empty folder. Wait for the folder name and connection confirmation.
2. In **Models & connections**, choose a provider, enter its API key and select a model your account can use. **Test API** is optional, sends a real request and may cost money. Click **Save connection** even if the test passed.
3. Choose **Use this provider for new tasks** and check the confirmation. For a one-off change, use **Assign this task → Apply to this task** instead. Existing tasks retain their own choices.
4. Start a new task with *Suggest three headings for a portfolio homepage. Text only.* Expect three headings in the reply. Cloud requests may incur charges. If the wrong model answers, check the assignment on this task.

## 3. Save work and continue later

- For a file change, choose **Review and save**, inspect the diff in **Changes**, then click **Accept and save** to write the file. In **Project overview**, confirm decisions, outputs and next steps before starting a continuation. Open the same folder next time.
- For a static site, open [Delivery checks](../desktop/delivery-checks.md). Review the browser evidence and any unverified items before accepting. A finished task alone does not establish that the site passed.
- For an illustration, save a Gemini or OpenAI connection, then choose **Capabilities → Media → Iris · Art studio → Save Iris settings**. Select Iris and send a complete brief. Generation can incur a separate charge. [Image settings](desktop/iris-media.png)

![Project overview with decisions and next steps](desktop/continuity/desktop-project-light.png)

## 4. Upgrade or recover

Open **Service & updates** to check the installed version. Select **Beta + Stable** for preview releases. After tasks finish, choose **Update and restart** on compatible builds. If the button says **Back up & open installer**, quit, install, reopen and verify the version. Back up project files separately. The default workspace backup excludes credentials and configuration.

**Version recovery** changes the app version. For a data restore, first use **Backups & recovery → Inspect backup** and check the workspace. Review paused jobs before restarting them. Manage remote services on their host. [Detailed controls (中文)](desktop/controls.zh-CN.md)

## Correct an older memory (beta.27 and later)

Open **Capabilities → Memory**. Select **Global** and **Task summaries** in the filters to review summaries saved before role isolation. For misclassified notes try **Hephaestus** and **Remember requests**. Read each entry, choose the intended role and click **Change scope**. Choosing **Global** shares the entry with every role. This keeps the original text and usage history. Upgrades leave saved memories unchanged.

Within each role, suggestions that differ only in case, whitespace or common trailing punctuation appear once. On first access, Pantheon keeps the earliest pending copy and marks duplicates and suggestions matching saved memories as ignored. Saved entries stay intact.

## Desktop composer (beta.28)

These controls are available on Windows, macOS and Ubuntu. Standalone Web and CLI input stays the same.

- **Tab completion** matches phrases in the current conversation on this device after two characters. Press Tab to accept the gray text or Esc to dismiss it. Accepting only edits your draft. Input method candidate selection takes priority.
- **Model predictions** are optional. Type `/suggest`, choose **Hermes**, then confirm the model and host. After a pause of about 0.9 seconds with no local match, the selected model receives your unsent draft and up to four recent messages. Requests can cost money and are spaced at least four seconds apart. Choose **Off** to disable completion. Switching tasks restores local matching. Remote projects still sync drafts as usual.
- **Commands** open when you type `/` at the start. Use the arrow keys and press Enter or Tab. Use the slash button with an existing draft. Try `/model` to assign models, `/athena` to switch roles, `/memory` to review memory, `/brief` for a task brief or `/usage` to see usage.
- **Plugins** open from the plug button or `/plugins`. Choose **Add plugin** for role instructions or **Connect server** for a trusted local program or remote HTTP MCP service. Inspecting a local program launches it on the project host. Use `/mcp` to inspect tools and review role and approval policies. Removing a server leaves separately stored credentials intact.
- **Voice** requires OpenAI audio transcription in **Capabilities → Media**. Click the microphone or type `/voice` and allow microphone access. Click again to review a recording of up to two minutes or press Esc to discard it. Confirming saves the audio and transcript on the project host and sends audio to the configured transcription service. Charges may apply. Edit the resulting draft before sending. Use `/read` to play the last reply with a compatible installed local voice. Esc stops playback.
- **Thinking effort** is available through `/think` and the dropdown. Auto keeps model defaults. DeepSeek V4 supports switching thinking off. OpenAI Responses, Gemini and DeepSeek V4 receive supported effort parameters. Other settings provide instructions without guaranteeing a different reasoning budget. This control does not apply to Iris or Chronos.

## Eight roles in this source build

Select `/mnemosyne`, then send `/notes launch` to find Markdown or `/decisions` to list decisions. Select `/themis` and put `git diff` or `read README.md` on a separate line. Check that the evidence is safe to share with your configured review model. Effort controls the number of local recall results for Mnemosyne and evidence length and supported model reasoning for Themis.

[Vault commands](roles/mnemosyne.md) · [Read-only checks](roles/themis.md)

Compatible clients verify the installer and back up the workspace before quitting, installing and relaunching. The OS may ask for approval. Upgrading from beta.29 still requires its manual installer step.
