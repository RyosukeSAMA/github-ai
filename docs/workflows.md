# Media, workflow and task recovery

[简体中文](workflows.zh-CN.md) · [Desktop](desktop.md) · [Web](web.md) · [CLI](cli.md)

> For **stable v0.4.0**, run `pantheon media` to read JSON settings. Use OpenAI for image generation with `pantheon image`. The Gemini and Iris examples below require **main** or **Desktop beta.26**. [Source installation](setup.md#source-install)

Task success flags, CLI exit codes and Web interruption recovery are described in [Task outcomes and recovery](task-results.md).

Finish [installation](setup.md), then save a chat provider in Settings → Setup. Workspace settings are shared by Web, CLI and SDK; model overrides in one conversation do not change other chats or global defaults.

Web follow-ups include recent text from the active chat: up to 16 user/assistant messages and 24,000 characters, with individual messages limited to 12,000 characters. Long text uses labelled head/tail excerpts; full messages remain in the chat. Council runs include the final reply from each earlier turn, rather than repeating every intermediate step. This adds input tokens to the next request but makes no extra summarization call. This history is separate from workspace memory, is preserved on task resume, and never automatically includes other chats. The SDK accepts the same explicit `history=[{"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]` argument to `ask()`.

Prompt enhancement uses the Hermes model assigned to the current chat. Models supports saved custom model IDs and optional exact-ID entry for one role or all chat roles. A model being absent from a supplier catalog does not prove it is unusable; use Test this role to check access. Reply model labels record the execution model and survive model changes and reloads. Older messages without that record display “Model not recorded.”

Use `pantheon chat --session my-project` for an explicit continuous CLI conversation (see [continuous sessions](interaction-upgrades.md)). Each `pantheon ask` CLI command remains an independent task; it does not automatically continue a Web chat or an earlier CLI command. CLI tasks read the saved role defaults and provider connections from the same workspace. Web “Current chat only” selections do not change CLI models; saving “New chat defaults” updates the workspace defaults used by subsequent CLI tasks as well. These defaults can use one provider or different providers per role.

## Images and PDFs

1. Save a Gemini, OpenAI or Anthropic connection in **Settings → Setup**. A single Google AI Studio key can be used for chat, reading files and Iris. Gemini file analysis requires the default Google AI Studio endpoint.
2. In **Settings → Media → Read images & PDFs**, select the provider and model (for example, Google Gemini and `gemini-4-hydrogen`). Click **Save image & PDF settings**. To check access with a real file, choose one and click **Analyze file · paid request**. The result appears here without starting a chat.
3. Attach PNG/JPEG/WebP/PDF in the composer: 8 MiB per file, 20 MiB combined, up to six files. File signatures must match their extensions.
4. Write a question and send. Uploading only saves locally; sending invokes the vision provider and passes its interpretation into the task.
5. Missing credentials, unsupported inputs, unavailable models and exceeded budgets produce an error; file metadata is never presented as successfully read content.

Private UUID artifacts live in the workspace state's `media/` directory. Conversations store IDs/metadata, not base64. Successful interpretation is checkpointed and reused on task resume.

```sh
pantheon ask --file report.pdf --file chart.png "Compare the evidence"
```

```python
from pathlib import Path
from pantheon import Pantheon
p = Pantheon()
result = p.ask("Explain this chart", attachments=[Path("chart.png")])
```

## Image generation and transcription

Web saves each section independently without calling a model. To verify generation, enter a prompt and click **Generate · paid request**. For audio, save an OpenAI connection, choose **Save audio settings**, select a recording and click **Transcribe · paid request**. Each check sends one request to the selected provider. Chat tests and media checks are tracked separately for 24 hours, per capability, model, endpoint and key.

Save a Gemini or OpenAI connection and select an image model in Web **Settings → Media** or desktop **Capabilities → Media**. Click **Save Iris settings**. On desktop, use **Save image & PDF settings** and **Save audio settings** to update the other two capabilities independently. Iris remembers the last saved model for each provider in this workspace. Switching providers leaves chat assignments unchanged.

| Provider | Default image model | Alternate |
| --- | --- | --- |
| Google Gemini | Nano Banana 3 (`gemini-nano-banana-3`) | Custom model ID |
| OpenAI | GPT Image 2.6 Flare (`gpt-image-2.6-flare`) | GPT Image 2.6 Sunburst (`gpt-image-2.6-sunburst`) or a custom ID |

Existing IDs remain selected. To upgrade, choose a preset and save it. The official Google connection uses the native Gemini API for Nano Banana. A custom gateway must support the OpenAI-compatible image endpoint.

**Media subcommands on main only**

For the CLI, configure the provider key in your workspace. Run `pantheon media status` to see each saved model, test result and time. Run `pantheon media setup` to change one selection. Neither command contacts a provider.

Each check below sends one request after confirmation. It may incur charges and does not start a chat. Supply your own file or prompt, or omit the option to enter it interactively. Use `--live` only to explicitly authorize a paid check without a prompt for confirmation.

```sh
pantheon media test vision --file report.pdf
pantheon media test image --prompt "A watercolour iris"
pantheon media test audio --file recording.wav
```

For scripts, `pantheon media` and `pantheon media status --json` print JSON. Save `{"image_provider":"gemini","image_model":"gemini-nano-banana-3"}` in `media.json`, then run `pantheon media --settings media.json`. Omit `image_model` to reuse the saved choice or the provider default.

Select Iris or use `pantheon ask --role iris "A watercolour temple"` to generate one image. A direct Iris request uses the current brief. Use Apollo to draft a prompt first if needed. The CLI prints the private file path. In the UI, you can preview and save your result. Gemini uses the selected aspect ratio and may return different pixel dimensions. Transcribe accepts WAV/MP3/M4A/MP4/WebM up to 24 MiB. Download the result or prepare it in the composer for review; transcription does not automatically send a chat.

These are paid provider requests. DeepSeek credentials are never reused for OpenAI. Audio/video generation and image editing are not bundled.

```sh
pantheon image "A blue glass temple under the stars"
pantheon transcribe recording.wav
pantheon media
```

```python
artifact = p.services.media.generate_image("A blue glass temple under the stars")
metadata, image_path = p.services.media.get(artifact["id"])
audio = p.services.media.upload_path("recording.wav")
transcript = p.services.media.transcribe(audio["id"])
```

## Parallel execution and bounded recovery

Settings → Info → Workflow controls independent workers (1–4, default 3) and recovery rounds (0–2, default 1). Only dependency-ready safe steps overlap; unrelated step context stays isolated. Scheduling, image generation and roles with write/approval tools run exclusively.

Recovery repairs failed instructions in the existing plan, retains successes and cannot change roles/dependencies or expand scope. Key/quota/approval errors and unfinished external operations are not automatically replayed.

```sh
pantheon workflow --parallel 3 --recovery 1
```

## Budgets

Info → Budgets controls task/24-hour attempts, output tokens and local cost estimates. Zero disables a limit. Planning, synthesis, recovery, media and failed attempts count; concurrent requests reserve capacity atomically.

Token prices use your input/output USD rates per million tokens. Media uses your conservative USD estimate per request rather than counting base64 as text tokens. A USD cap blocks unpriced models before sending. Failed/unmetered calls retain reservations; estimates are not provider invoices.

```json
{
  "task_requests": 12,
  "daily_requests": 100,
  "prices": {},
  "operation_prices": {}
}
```

Save a JSON policy with `pantheon budgets --policy policy.json`. Prices are keyed by `provider/model-id`: `prices` values contain `input`/`output` rates, while `operation_prices` values are USD per media request. Request limits can be used without price estimates.

## Resume and archives

Use Info → Task history → Resume failed steps / Download full archive, or run one of these commands. Replace `TASK_ID` with the recorded ID. Choose a new filename for the archive to avoid overwriting an earlier export.

```sh
pantheon tasks
pantheon tasks --show TASK_ID
pantheon tasks --resume TASK_ID
pantheon tasks --archive TASK_ID > result.json
```

Resume uses saved defaults and the original plan; successful checkpoints are reused. Review unfinished external operations before acknowledging a retry in Web or with `--acknowledge-effects`. Continue the child task instead of retrying an already resumed parent twice. Older tasks without checkpoints must start a new request.

Task details may show a marked 200,000-character excerpt; full JSON archives are not truncated. Stop prevents subsequent calls, but an accepted synchronous provider request can still finish and be billed.

Offline backups include uploaded/generated media. Restore disables chat callbacks and marks queued events interrupted, preventing automatic message replay. It merges saved files without deleting files absent from the backup. [Backup instructions](setup.md#backup)


Current Media page, without configured keys or a claimed successful generation:

![Pantheon Media](images/pantheon-media.jpg)
