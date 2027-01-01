# Mnemosyne · The knowledge vault

<p align="center"><img src="../images/posters/mnemosyne.webp" alt="Mnemosyne keeps a luminous local archive of memory crystals" width="300"></p>

Mnemosyne is the council role for the local knowledge vault and long-term memory. She keeps what the workspace already knows: saved notes, scoped memories and the SQLite archive that later tasks can reuse.

## Intended specialty

- Local, Obsidian-style knowledge keeping
- Long-term SQLite memory
- Recalling workspace notes without sending them to an outside research role

Athena researches the outside world. Mnemosyne keeps what this workspace has already stored.

## Current source

This repository documents Mnemosyne with a role guide, [poster](../images/posters/mnemosyne.webp) and [avatar](../../pantheon/web/static/avatars/mnemosyne.png). The current runtime does **not** register Mnemosyne as a selectable agent.

Memory today is a workspace service:

- Records live in `<data>/memory.sqlite`.
- Notes can be global or scoped to Hermes, Hephaestus, Athena, Apollo or Chronos.
- Save with "remember..." or `/remember`. Review records in **Settings → Memory** on Web.

Until Mnemosyne is registered in `pantheon/roles/`, use those Memory controls. Do not expect `pantheon ask --role mnemosyne` to succeed.

[All eight roles](README.md) · [Memory notes in the README](../../README.md#memory-and-scheduling)
