# Changelog

All notable changes to Pantheon are documented in this file.

## [Desktop v0.5.0-beta.28](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.28)

- Accept local phrase matches with Tab or opt into Hermes predictions for the current conversation. Esc dismisses the suggestion without changing the draft.
- Type `/` to switch roles, set thinking effort, manage prompt plugins and MCP servers, or open memory and usage controls.
- Dictate a draft with confirmation before transcription. Use an installed local voice to read the latest reply.
- See the [Desktop guide](docs/desktop.md) or [中文指南](docs/desktop.zh-CN.md) for privacy, costs and model support.

## [Desktop v0.5.0-beta.27](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.27)

- Show one pending suggestion per role for differences in capitalization, whitespace or common sentence endings. Keep the earliest wording. Mark redundant pending copies as ignored on upgrade without editing saved memories.
- Reuse a matching manual save when accepting a suggestion. Concurrent submissions share one pending entry, and failed saves remain available for review.

- Scope direct chat summaries to the selected role, recognize explicit names, and respect manual Global selections. Auto-capture remains off by default.
- Filter keyword results before pagination. Review existing memory by source and role and change one record at a time in Web, Desktop or the CLI. Upgrades preserve historical entries.

## Web and CLI · Unreleased on main

- Refresh the GitHub homepage artwork: Event Horizon Rift app icon, Council of Eight hero poster, seven-orb Hermes poster, and new Mnemosyne and Themis posters and avatars. English and Chinese READMEs now describe the eight-god council. Current runtime still registers Hermes, Hephaestus, Athena, Apollo, Iris and Chronos.
- Add the [CLI model wizard](docs/cli.md). Use `pantheon setup` to choose chat models, `pantheon setup iris` for the workspace image model and `pantheon roles` to inspect assignments and local check results.
- Separate the English and Chinese guides for [Desktop](docs/desktop.md), [Web](docs/web.md) and [CLI](docs/cli.md). The one-line installer still targets [stable v0.4.0](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.4.0).

## [Desktop v0.5.0-beta.26](https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.5.0-beta.26)

The Desktop preview includes the features below. Corresponding standalone Web and CLI changes remain on main until a new stable release.

### Iris and Gemini

- Add [Iris](docs/roles/iris.md) as the sixth member of the council. Render one image from a brief with a separately configured Gemini or OpenAI image model. Keep the four chat assignments and local scheduler independent.
- Add Gemini connections, chat model selection and image/PDF analysis. Show results next to the role or media capability tested. Keep saved model IDs when switching providers.
- Save image generation, file analysis and audio transcription separately. Show confirmation before paid media checks. Add `pantheon media status`, `setup` and `test` while preserving existing JSON commands.
- Refresh the English and Chinese guides, six role posters, desktop and browser screenshots, and CLI roster.

### Checked website delivery (since Desktop beta.22)

- Add versioned user-reviewed website criteria and inject the accepted snapshot into task planning/execution. Preserve existing positional Task arguments and keep running tasks on their original criteria.
- Run actual desktop/mobile browser checks against bounded approved file snapshots, with screenshots, interaction outcomes, overflow and uncaught page-error observations. Keep missing browsers and blocked dependencies unverified.
- Offer up to two explicitly approved text-only coding-model repair requests with cumulative budget accounting and current-task model overrides. Recheck candidates before a separate hash-guarded, reviewed apply; retain evidence when stopped, limited or interrupted.
- Separate execution, current automated verification and user acceptance. Invalidate prior acceptance when files/criteria change. Add reviewed, revision-checked project handoff and CLI summaries/full report access.
- Preserve Web drafts/attachments through both preflight and server-side criteria conflicts, show a checking state, and retain edited criteria on concurrent-save conflicts.

### Project continuity (since Desktop beta.21)

- Add revisioned project goals, candidate/confirmed/superseded decisions, current outputs, todos and explicitly unverified check notes. New dispatches share a bounded current-state snapshot across planning and role execution; ordinary memory and prior model summaries are not promoted to confirmed decisions.
- Add a shared Project overview in Desktop and Web, editable provenance, correction/deletion and conflict-retaining edits. Explicit reviewed/file saves register actual output references without turning hash matches into passed tests.
- Prepare a new continuation conversation while retaining the previous draft. Validate the reviewed project identity, revision and file observations again before dispatch; stale drafts remain unsent for review. Track only public, bounded, explicitly registered files.
- Keep both Desktop floral themes and Web fresco artwork. Require core API revision 3 for the new Desktop client and add packaged cross-client continuity acceptance with fixture models.

## Web workspace · Unreleased on main

- Add locally bundled morning and moonlit fresco-style temple backgrounds, showing a complete pediment, colonnade and broad steps above the foreground courtyard. Keep artwork centered in narrow panels, fade it during conversations and honor reduced-motion preferences.
- Keep the composer at the viewport bottom with explicit grid areas for the header, update banner, scrolling conversation and input. Contain narrow toolbars so Send remains reachable. Use a lighter welcome group while retaining role controls and draft-only examples.
- Replace the old English and Chinese README screenshot with the current Web UI, link both themes and document artwork provenance and browser verification.

## Desktop beta history

- Run full native, provider UI and toolbar UI checks against packaged apps on all CI platforms. Add bounded per-suite budgets, stage timings and aggregate failure reporting; upload every suite's evidence even on failure.

- Add a non-modal title-bar connection panel separating live project-service access from saved API tests, with timestamps, reconnect and model settings. Keep Focus layouts independent per native window while sharing theme preferences. Save task/editor drafts before Open in new window, support fresh windows without a project, and reconnect sibling windows after a local-service restart.

- Add locally bundled DeepSeek, OpenAI, Anthropic and Ollama marks to connection selectors, saved connection summaries, searchable model menus and configured role details. Retain watercolor role portraits, custom model IDs, native provider selection and single/mixed-provider assignment. Keep verification text separate from brand identity, explain custom endpoints and distinguish local/remote Ollama runtimes.

- Show stored API keys as a fixed display-only mask with Saved/Change controls; support replacement cancellation without losing unrelated edits or submitting the mask as a credential. Keep save-only configuration open for multiple providers, add Done, and close successful defaults/task-model application with a persistent scope-specific workbench confirmation and an Add another provider action.

- Guide native provider setup through two stages: connect/test/save, then choose future-task defaults or current-task models. Keep assignment disabled for unsaved edits, unlock it after saving, clear stale save-first warnings and API-card save instructions, show saved/completed steps, and move manual model refresh into advanced options. Preserve explicit test confirmation and existing role assignments when saving.

- Let desktop conversations sit directly on the selected garden canvas: remove the outer reading panel, use content-sized user bubbles and feathered local text backdrops, float the task tabs and composer, and retain solid surfaces for code, tables, artifacts and change review. Preserve both themes, the compact task header and on-demand details/context.

- Make ongoing conversations quieter: put the task title/status in one header row, collapse actual council-role details, keep task context closed until requested, keep reading content clear within the garden and a smaller growing follow-up composer. Preserve explicit context choices across theme/font changes and keep approval/recovery guidance visible outside collapsed details.

- Keep the selected day/moonlit garden visible after task submission, on Conversation/Result/Activity/Changes, and when reopening a task. Add soft title and reading surfaces without changing the floral assets or light-green/dark-purple send colors. Retain the background through theme, Focus and window-size changes while keeping project-file and utility surfaces separate.

- Refine the native sidebar, growing composer, task status, reading typography, code/table/list rendering, artifact and diff cards, context/usage sections and settings dialogs while retaining the selected watercolor artwork. Add explicit code/response copy feedback through a bounded write-only native clipboard action, stable result rendering across polling, saved task groups, live preference values and fixed dialog action rows. Keep the task breadcrumb in sync after naming a task.
- Make Focus layout reclaim the sidebar width on new tasks and existing work. Show a persistent Focus indicator, a pressed toolbar state and explicit entry/exit feedback. Keep task context available as an optional drawer, and preserve layout, theme and drafts across reload/restart. The command palette remains available while navigation is hidden.
- Use the selected full-floral botanical watercolor garden for new tasks, with a matching moonlit dark theme, smaller watercolor council portraits, a green light-theme send button and a purple dark-theme send button. Keep all controls interactive and task execution uncluttered. Preserve unsaved text when changing council modes quickly, and prevent the connected-project banner from reappearing over an existing task on reload.
- Introduce an artistic empty-task atelier with local temple/landscape line art, a serif headline, council portraits and a centered composer. Add draft-only task starters, an explained keyboard-accessible mode menu and empty-send protection; retain existing drafts before replacement, and switch to the execution workspace after sending. Collapse the initial context panel and replace letter badges with role portraits.
- Show persistent connection status cards inside Models & connections: pending, green API/save/default confirmations and actionable failures. Include the tested model, response time, affected roles and future-task scope. Invalidate edited API settings, prevent duplicate submissions and retain typed keys when refreshing models.
- Give the native welcome page a quiet architectural illustration, soft sky/sand colors and a council overview. Show the actual project name on a folder tile and retain its full path; open project files without losing the view during status polling.
- Show persistent project-opening progress, selected folder paths, actionable failures and setup-aware next steps. Keep the current task and draft when the folder picker is canceled; reload model readiness when changing projects.
- Use a rounded native application icon with transparent spacing, a soft shadow and the unchanged Pantheon mark; include an editable SVG frame and reproducible PNG/ICNS/ICO export.
- Add a separate English Electron workbench with bundled Python, light/dark themes, icon tooltips, Focus layout, adjustable text/context sizing, native file selection, tray mode, optional notifications and a global shortcut.
- Reuse the shared Web/CLI core through a private desktop bridge. Persist detached runs, incremental events, drafts, attachment IDs and artifacts; reconcile completed core archives after restart without replaying a task. Restore the last viewed conversation and detect conflicting window edits.
- Review real file diffs and recheck disk hashes before writing. Add artifact search, source-task navigation, full task archive export, task rename/pin/archive/filter, model assignment isolation and confirmed terminal commands.
- Expose shared connections, budgets, usage, memory, skills/plugins, MCP tool policies and approvals, schedules, media and Telegram/Slack/Discord callback configuration.
- Add multiple windows, explicit Git worktrees and authenticated HTTPS remote-server access to shared sessions. Reuse compatible local services and stop only owned services on exit. Exclude transient desktop capabilities from every backup.
- Add macOS/Windows/Linux packaging CI and an isolated native smoke test using a localhost model fixture. Native validation is recorded separately from paid-provider, platform callback and signed-installer acceptance.

## [0.4.0] - 2026-10-20

### Added

- Deliver actual incremental role/synthesis text from OpenAI Responses, OpenAI-compatible Chat and Anthropic streaming adapters. Keep planning/context/recovery output internal; close streams on cancellation/failure and retain conservative budget reservations when usage is missing. Connections can disable streaming for unsupported gateways.
- Attribute model attempts to durable task IDs, roles and phases, including failed calls, enhancement, connection probes and media. Expose bounded usage detail in Web Info, `/api/usage/details` and `pantheon usage`; unreported usage/prices remain unknown and costs are estimates.
- Disable, enable or remove provider connections after reviewing references from saved roles, chats and media. Keep assignments unchanged; deletion of a saved key is a separate explicit option. Disabled connections block execution, media, probes and authenticated catalog refresh.
- Continue explicit terminal sessions with `pantheon chat --session ID`, bounded prior context, history isolation, file locking and private persistence. Existing `ask` remains independent; `ask --stream` opts into incremental terminal text.
- Render the latest 80 saved messages and load older pages on demand without dropping transcript/history/export data. Expand long saved replies explicitly and batch streamed Markdown rendering. Add roving chat-list keyboard navigation, new-chat/composer shortcuts and settings focus restoration.

## [0.3.3] - 2026-10-20

### Fixed

- Keep prompt enhancement active when initial conversation loading refreshes the same chat; retain a draft typed before saved conversations arrive.

- Return nonzero CLI exit codes for failed, partially failed and stopped tasks, including resumed tasks; do not display a successful completion for failed work.
- Serialize raw CLI steps as JSON objects and keep constructor/execution errors in a JSON envelope with explicit success, status and error fields.
- Share terminal outcome rules between task history, CLI, HTTP, SSE and webhooks. Validation failures emit failed stream steps; webhook `ok` reflects execution success.
- Detect unexpected Web stream EOF/network interruption, retain partial replies and task IDs, and query saved task status/results without automatically resubmitting work.
- Preserve custom model drafts, expanded controls, focus and text selection during catalog refresh, with drafts isolated by chat/settings scope, role and provider.
- Bind prompt enhancement responses and undo state to the initiating chat, draft revision and Hermes choice. Ignore stale responses after navigation, edits or model changes.

## [0.3.2] - 2026-10-19

### Fixed

- Include bounded history from the active Web chat in follow-up requests, planning, role execution and synthesis. Preserve it in task checkpoints and resumed work; keep workspace memory and other chats separate. History uses at most 16 messages / 24,000 characters without an extra model call.
- Enhance prompts with the current chat's Hermes provider/model and report the model used, without retargeting saved defaults or requiring unrelated role connections.
- Keep saved custom connection models assignable after catalog refresh; accept exact custom IDs for individual roles and bulk model assignment. Retain configured empty drafts on reload.
- Test specialist CLI connections through their actual `llm_client` rather than an absent role attribute.
- Record execution providers/models in results and stream events, and persist reply provenance across reloads and model changes. Older replies without recorded metadata show that their model was not recorded; adding optional metadata does not create transcript conflict copies.
- Correct the English and Chinese setup guides to use `pantheon backup <path>` and `pantheon restore <path>`.

## [0.3.1] - 2026-10-14

- Save provider connections independently of role models; keep legacy configuration and credential storage usable without a mandatory migration.
- Let all AI roles share one provider/model or mix providers per role, including Hermes. Separate current-chat choices from explicitly saved new-chat defaults.
- Keep existing chats pinned to their model assignments across default changes and reloads; show and test each selected role's actual connection.
- Preserve provider/key/endpoint drafts when initial settings or catalog requests return after editing begins.
- Resolve DeepSeek and OpenAI credentials/endpoints independently across Web, CLI, SDK and media. Additional provider keys are optional; test probes never imply access to all models.

## [0.3.0] - 2026-10-14

- Share Memory, Skills, plugins, MCP policy/approvals and scheduling between CLI, Web and SDK; serialize cross-process state writes.
- Separate configured keys, catalog visibility and time-limited API verification; add dismissible first-run onboarding and supported OS credential storage with explicit migration.
- Add atomic request/cost reservations, task/daily caps and media-operation estimates; unknown prices remain unknown and SDK retries are disabled for budget-managed calls.
- Install/update in a staged environment with health checks and rollback; add native Windows PowerShell installation, startup service and ConPTY terminal.
- Persist step checkpoints, reuse successful steps on resume, review uncertain external actions and download full result archives.
- Run safe independent steps concurrently (up to four) and repair failed instructions within the existing plan (up to two rounds).
- Understand images/PDFs through OpenAI or Anthropic; generate actual images through Apollo/OpenAI; transcribe audio and save private media artifacts across entry points.
- Verify Telegram, Slack and Discord callbacks with identity/destination allowlists, durable deduplication, bounded queues and optional replies. Do not replay uncertain deliveries or restored queues.
- Refresh installation, workflow and platform documentation and screenshots. Keep WSL checks manually runnable; native Windows/Linux/macOS checks remain automatic.

## [0.2.6] - 2026-10-12

### Added

- Source-labelled continuation summaries for long multi-agent outputs, while retaining original step results. Failed summaries use explicit excerpts; summary calls count as normal model usage.
- Hashed runtime dependency locks shared by installers and CI.
- Stable per-workspace data locations shared by CLI, Web and SDK, preserving existing project data and configuration. `pantheon --workspace <path> paths` shows the effective paths.
- Exclusive Web runtime ownership, durable task status, cross-process stop requests, and interrupted-owner recovery after a crash.
- Task results in Web Settings → Info and `pantheon tasks --show <id>`. Stored results are limited to 200,000 characters and mark excerpts explicitly.
- Offline backup and restore, SQLite snapshots, retained recovery copies, and rollback after a failed restore. Maintenance prevents new CLI tasks from starting while data is copied.

### Fixed

- Task identifiers are unique across process restarts and available during direct-mode Web execution.
- Explicit configuration paths are resolved against the selected workspace.

## [0.2.5] - 2026-10-10

### Changed

- The top bar shows the Pantheon server connection state and opens Models for the current chat. Full model IDs no longer repeat in the top bar.
- Agent navigation shows each role's responsibility. Setup shows provider and readiness, with saved model IDs and key variable names in a collapsed details section.
- Saved model details flag defaults absent from the latest account model list. Catalog updates continue to preserve saved defaults and per-chat selections.

## [0.2.4] - 2026-10-10

### Fixed

- OpenAI and Anthropic recommendations now sync from public official model documents every six hours, including when no API key is configured. Published recommendations remain distinct from account-listed models.
- Official account catalogs refresh hourly, retry failures every five minutes, and include saved provider keys even when another provider handles the current chat. Custom endpoint credentials are never sent to official endpoints.
- Open Web pages pick up changed model catalogs every minute and when refocused, preserving unsaved Setup fields and per-chat model choices. Refresh errors and last successful sync time are visible.
- Anthropic discovery reads every page, excludes retired models, and retains the previous cache when pagination fails. OpenAI discovery excludes models whose shutdown date has passed.
- Current Claude models omit unsupported sampling parameters.

### Added

- GPT-6.1 Sol, Claude Sonnet 5.5, Claude Haiku 5.5, and Claude Fable 5.1 to the startup recommendations. Saved execution models remain unchanged.

## [0.2.3] - 2026-10-10

### Fixed

- Per-conversation model overrides now use independent execution snapshots, including concurrent and non-streaming requests.
- Disconnected Web tasks stop before further role/tool calls or synthesis. Web tasks have a 10-minute budget; model requests have a 120-second timeout and at most one SDK retry. Already accepted requests may still complete and be billed.
- Failed dependencies skip downstream steps; independent work continues and final results explicitly report partial failure. Plans are limited to eight steps and prior-result context is bounded.
- Conversation deletion persists tombstones to prevent stale tabs from restoring deleted chats. Archive/restore, visible save errors, capacity notices, and conflict copies improve local chat management.
- Tool descriptions reflect actual connected capabilities instead of claiming built-in browsing or multimedia generation.
- Remote Web binds require authentication; Host and Origin checks protect local APIs. Remote terminal execution requires explicit server opt-in, and terminal disconnects kill the process group.
- The installer selects stable release tags and supports explicit versions, updates, and rollback. WSL CI tests the proposed commit.

### Added

- Web update notices based on the latest published GitHub Release, with a manual check in Settings → Info.
- Durable Web conversations with browser-history migration, JSON export/import, and a previous-snapshot backup.
- Local 30-day API call and provider-reported token usage statistics in Settings → Info.

- Claude Opus 5.5 (`claude-opus-5-5`) and DeepSeek V4.1 Flash (`deepseek-flash`)
  in the shared Setup and per-role model catalogs.
- A one-line installer for macOS, Ubuntu, and WSL Ubuntu that checks Git and Python,
  creates an isolated virtual environment, and leaves existing directories untouched.
- GPT-6 Sol (`gpt-6-sol`) and GPT-6 Luna (`gpt-6-luna`) in the shared OpenAI
  Setup and per-role model catalog, using the existing Responses API path.
- GPT-6 Astra (`gpt-6-astra`) in the shared OpenAI Setup and per-role catalog,
  with coverage for discovery, cached availability, and Responses API requests.
- Composer prompt enhancement powered by the configured Hermes model, with a
  review-before-send flow and one-click undo to restore the original draft.
- Structured Multi-role contracts with typed work, question, review, and revision
  steps, explicit dependencies, expected deliverables, and acceptance criteria.
- Hermes-mediated agent messages for handoffs, targeted questions, review or
  revision requests, and step results, all visible in Workspace Activity.

### Changed

- New DeepSeek configurations use `deepseek-flash`; Claude Opus 5.5 requests omit
  sampling parameters that its always-on adaptive thinking rejects.
- New OpenAI selections recommend GPT-6 Astra while preserving saved models and
  existing role defaults. Setup explains when an API key is needed to discover
  models and verify account access.
- Multi-role execution now passes structured collaboration context together with
  prior results while keeping Hermes in control of routing and final synthesis.

## [0.2.1] - 2026-08-14

### Added

- Runtime model discovery for OpenAI, Anthropic, DeepSeek, and Ollama, with a
  `Refresh models` control in local Setup and a per-key local cache.
- Background model-catalog refresh for configured official provider endpoints;
  stale catalogs are checked every 24 hours without changing the saved model.
- GPT-5.6 Sol, Terra, and Luna in the OpenAI recommendation catalog.
- Claude Opus 5 and Claude Sonnet 5 in the Anthropic model catalog.
- Per-user background service management for macOS LaunchAgent and Linux systemd:
  `pantheon service install|status|start|stop|restart|logs|uninstall`.
- Opt-in `pantheon provider-test --role <god> --live` diagnostics and a live pytest
  smoke test that never runs without explicit consent.
- Playwright end-to-end coverage for session/mode navigation, panel behavior, Files,
  and HTML Preview, plus a dedicated GitHub Actions job.

### Changed

- Setup and per-agent model selectors now share the backend model catalog instead
  of maintaining separate frontend and backend lists.
- Refreshing a catalog preserves the saved/current model; selecting and saving a
  different model remains an explicit user action.
- Future official OpenAI GPT major versions (GPT-5 and later) use the Responses API
  path instead of relying on a GPT-5-only name check.
- Anthropic-compatible custom base URLs remain available without adding separate
  provider entries to the Setup UI.
- Migrated the Web scheduler lifecycle from deprecated FastAPI event hooks to a
  lifespan context with deterministic Chronos cleanup.
- Background services remain loopback-only by default and preserve the install
  environment's command path for local tools and MCP servers.

### Fixed

- Pantheon Web can now restart automatically after user login instead of requiring
  a manual terminal launch after every computer restart.
- Multi-role steps now retain the complete original request instead of relying on
  abbreviated planner labels. Decisions that genuinely require confirmation use
  2-4 explicit choices, per-option guidance, and a recommended option.
- A reply containing only `1`, `2`, `3`, or `4` can now continue an immediately
  preceding numbered-choice answer with the relevant task and selection restored.

[0.2.1]: https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.2.1

## [0.2.0] - 2026-07-27

### Added

- Multi-session Web UI with first-prompt titles and per-chat routing/model state.
- Real-time multi-agent Activity timeline, HTML Preview, file browser/editor, and terminal.
- Structured agent responses, artifacts, attachments, voice input, slash commands, and Markdown export.
- Persistent Chronos jobs and local SQLite memory with suggestions and role-scoped recall.
- Six built-in `SKILL.md` workflows plus local Skill and prompt-pack management.
- MCP stdio and Streamable HTTP connections with tool discovery, per-god policies, approvals, and execution traces.
- Token-protected Webhook channel and optional local UI login lock.
- Guided provider setup with local config saving, setup checks, and live API connection tests.

### Changed

- Reworked the Web UI into a responsive three-pane agent workspace with Light and Dark themes.
- Improved Auto and Multi-role routing visibility, model metadata, progress heartbeats, and cancellation.
- Unified package, backend, and UI versions at `0.2.0`.
- Removed retired DeepSeek model aliases from the setup and per-role model pickers.

### Fixed

- Fixed authenticated Streamable HTTP MCP connections for the current MCP SDK client API.
- Fixed stale running states, HTML link handling, preview controls, session restoration, and display settings.

### Security

- API keys and integration secrets stay in the local `.env`; registries retain environment variable names only.
- Workspace paths are confined to the configured root, previews are sandboxed, and risky MCP tools require approval by default.
- The Web UI still defaults to loopback-only access. Enable the local login lock before exposing it to another device.

[0.2.0]: https://github.com/RyosukeSAMA/github-ai/releases/tag/v0.2.0
