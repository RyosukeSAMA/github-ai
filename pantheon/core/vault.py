"""On-demand, bounded Markdown index. Notes never become model input implicitly."""
from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

from pantheon.core.project import PRIVATE


def note_cards(project, query, limit):
    cards = []
    budget = 8 * 1024 * 1024
    for index, (root, dirs, files) in enumerate(os.walk(project.workspace)):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in PRIVATE
                         and d not in {"build", "dist", "node_modules", "venv"}
                         and not (Path(root) / d).is_symlink())
        if index >= 512 or len(cards) >= 512 or budget <= 0:
            break
        for name in sorted(files):
            if not name.lower().endswith(".md") or name.startswith("."):
                continue
            if budget <= 0 or len(cards) >= 512:
                break
            path = Path(root) / name
            raw = path.relative_to(project.workspace).as_posix()
            try:
                if path.stat(follow_symlinks=False).st_size > 256 * 1024:
                    continue
                data = project.observe(raw, include_content=True)["content"]
                budget -= len(data)
                text = data.decode("utf-8-sig").replace("\r\n", "\n")
            except (ValueError, OSError):
                continue
            meta = {}
            if text.startswith("---\n") and "\n---\n" in text[4:8192]:
                header, text = text[4:].split("\n---\n", 1)
                try:
                    obj = yaml.safe_load(header)
                    if isinstance(obj, dict):
                        meta = obj
                except (yaml.YAMLError, RecursionError, ValueError):
                    pass
            labels = []
            for key in ("aliases", "alias", "tags"):
                values = meta.get(key, [])
                labels.extend(v for v in (values if isinstance(values, list) else [values]) if isinstance(v, str))
            labels.extend(re.findall(r"(?<!\S)#([\w/-]+)", text))
            links = re.findall(r"\[\[([^#|\]\n]+)[^\]\n]*\]\]", text)
            cards.append((raw, path.stem, labels[:32], links[:32], text))

    backlinks = {}
    for raw, _, _, links, _ in cards:
        for link in links:
            backlinks.setdefault(link.casefold().removesuffix(".md"), set()).add(raw)
    ranked = []
    terms = re.findall(r"[\w-]+", query.casefold())
    for raw, stem, labels, links, text in cards:
        title = " ".join([raw, *labels]).casefold()
        score = sum(4 if t in title else int(t in text.casefold()) for t in terms)
        if terms and not score:
            continue
        refs = set().union(*(backlinks.get(k.casefold(), set()) for k in [raw[:-3], stem, *labels]))
        summary = " ".join(text[:2000].split())[:240]
        card = f"{raw} [{' · '.join(labels)}] {summary}\n→ {', '.join(links)}  ← {', '.join(sorted(refs)[:16])}"
        ranked.append((score, card))
    return [card for _, card in sorted(ranked, reverse=True)[:limit]]
