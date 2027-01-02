# Mnemosyne · The knowledge vault

<p align="center"><img src="../images/posters/mnemosyne.webp" alt="Mnemosyne keeps a luminous local archive of memory crystals" width="300"></p>

Mnemosyne is the council role for the local knowledge vault and long-term memory. She keeps what the workspace already knows: saved notes, scoped memories and the SQLite archive that later tasks can reuse.

## Specialty

- Local, Obsidian-style knowledge keeping
- Long-term SQLite memory
- Recalling workspace notes without sending them to an outside research role

Athena researches the outside world. Mnemosyne keeps what this workspace has already stored.

## Local commands

Select `/mnemosyne` or run `pantheon ask --role mnemosyne "/notes launch"`. Recall uses global and Mnemosyne memories. It never opens another role’s private memory or a network search. Athena handles external research and Chronos owns schedules. Iris has no memory scope.

| Request | Effect |
| --- | --- |
| `/index` or `/notes topic` | Build bounded, in-memory Markdown cards with paths, front matter aliases, tags, short excerpts, wiki links and backlinks. No note is modified. |
| `/tag ID topic` or `/alias ID short replies` | Add searchable labels for later scoped recall by other roles. |
| `/duplicates` then `/merge COPY_ID KEEP_ID` | Hide a normalized duplicate in the same scope and keep both originals. |
| `/archive ID`, `/expire ID`, `/archived`, `/restore ID` | Hide, list and restore one record at a time. Actions are logged in `<data>/memory.sqlite`. There is no bulk delete command. Web asks for a reviewed list before clearing active memories. |
| `/extract keyword`, `/suggest fact`, `/pending` | Extract the first matching sentence from the preceding turn or propose a fact for review. |
| `/accept ID` or `/ignore ID` | Resolve a pending suggestion. Use `remember that …` for an explicit save. |
| `/decisions`, `/candidate text`, `/confirm ID`, `/supersede ID new text` | Review and revise decisions in `<data>/project.sqlite`. Superseded decisions remain available. |

The Markdown index reads up to 512 files, 512 directories and 8 MiB per request. It skips hidden paths, symlinks and files over 256 KiB. Off, low, medium and high return up to 3, 5, 8 and 16 matches per source. Auto returns 6. Local recall needs no key. Sharing later chat history with a model can share recalled text.

[All eight roles](README.md)
