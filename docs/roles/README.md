# The eight gods of Pantheon

Hermes orchestrates and routes. Seven specialists cover research, writing, visuals, engineering, time, memory and independent review. Use **Auto** to delegate a task or choose the specialist who produces the result you need.

| Role | When to choose it | Configuration |
| --- | --- | --- |
| [Hermes](hermes.md) | Plan a project, route work and summarize results | Chat model |
| [Athena](athena.md) | Research externally, compare options and shape strategy | Chat model |
| [Apollo](apollo.md) | Write copy, explain decisions and prepare communication | Chat model |
| [Iris](iris.md) | Design visuals and turn a brief into an image file | Gemini or OpenAI image model in Media |
| [Hephaestus](hephaestus.md) | Build a feature, refactor code, fix a bug or run engineering checks | Chat model |
| [Chronos](chronos.md) | Schedule one-time and recurring tasks, timelines and routines | Local scheduler |
| [Mnemosyne](mnemosyne.md) | Keep the local knowledge vault and long-term SQLite memory | Documented council role; current source uses the Memory service |
| [Themis](themis.md) | Independently review, fact-check and audit security | Documented council role; reviews only and does not produce |

The four chat roles can share a provider or use different models. [Iris](iris.md) has a separate workspace setting. Chronos can schedule a task without a model, though the task itself may use one.

Current source registers Hermes, Hephaestus, Athena, Apollo, Iris and Chronos. [Mnemosyne](mnemosyne.md) and [Themis](themis.md) are documented here with posters and avatars. Until those two roles are registered in the runtime, Memory remains the SQLite store and review still runs through the existing specialists and Skills.

For example, ask Apollo to draft a cover concept for a travel guide. Review the wording, then send the approved brief to Iris to create the illustration. Image generation may incur charges.
