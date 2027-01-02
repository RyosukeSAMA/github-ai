"""Fixed, local evidence readers. Never interpret model output as a command."""
from __future__ import annotations

import os
import re
import shutil
import sqlite3
import subprocess
import tempfile
from contextlib import closing

_SECRET = re.compile(
    r"(?i)(?:\b(?:api[_-]?key|token|password|secret|authorization)\b[\"']?\s*[:=]\s*.*"
    r"|(?:sk-|gh[pousr]_|github_pat_|AKIA)[\w-]{8,}|Bearer\s+\S+)"
)


def redact(text):
    text = re.sub(r"(?s)-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|$)",
                  "[REDACTED PRIVATE KEY]", text)
    return _SECRET.sub("[REDACTED CREDENTIAL]", text)


def inspect_local(paths, project, line, limit):
    if line in ("sqlite memory", "sqlite project"):
        memory = line.endswith("memory")
        db = paths.state / ("memory.sqlite" if memory else "project.sqlite")
        if db.is_symlink() or not db.is_file():
            raise ValueError("Database unavailable")
        sql = ("SELECT kind,count(*) FROM memories GROUP BY kind" if memory else
               "SELECT status,count(*) FROM project_entries WHERE kind='decision' GROUP BY status")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
            conn.execute("PRAGMA query_only=ON")
            conn.execute("PRAGMA trusted_schema=OFF")
            return repr(conn.execute(sql).fetchmany(20)), True
    data = b""
    if line in ("git diff", "git status"):
        args = ["git", "--no-pager", "--no-optional-locks", "-c", "core.fsmonitor=false",
                "-c", "core.untrackedCache=false", "-c", "submodule.recurse=false"]
        args += (["diff", "--no-textconv", "--no-ext-diff", "--ignore-submodules=all"] if line.endswith("diff")
                 else ["status", "--short", "--ignore-submodules=all"])
    else:
        action, path = next(((x, line[len(x):].strip()) for x in ("read ", "node --check ", "ruff check ")
                             if line.startswith(x)), ("", ""))
        if not action or not path.lower().endswith((".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".rs", ".patch", ".diff",
                                                    ".go", ".md", ".txt", ".json", ".yaml", ".toml", ".css", ".html")):
            raise ValueError("Unsupported check or path")
        if re.search(r"credential|secret|password|token|private[_-]?key", path, re.I):
            raise ValueError("Private path")
        data = project.observe(path, include_content=True)["content"]
        if action == "read ":
            text = redact(data.decode("utf8"))
            snippet = "\n".join(f"{i}: {s}" for i, s in enumerate(text[:limit].splitlines(), 1))
            return snippet[:limit], bool(text.strip()) and len(snippet) <= limit and len(text) <= limit
        args = (["node", "--check", "-"] if action.startswith("node")
                else ["ruff", "check", "--isolated", "--no-cache", "-"])
    exe = shutil.which(args[0])
    if not exe or not os.path.isabs(exe):
        raise ValueError("Verifier unavailable")
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "PATH", "WINDIR") if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")
    if args[0] == "git":
        # Do not allow repository-configured clean/process filters to run on a diff.
        config = subprocess.run([exe, "config", "--includes", "--get-regexp", r"^filter\..*\.(clean|process)$"],
                                cwd=project.workspace, env=env, timeout=5,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if config.returncode != 1:
            raise ValueError("Unavailable or unsafe Git configuration")
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile() as output:
        proc = subprocess.run([exe, *args[1:]], cwd=project.workspace if args[0] == "git" else tmp,
                              env=env, timeout=15, input=data, stdout=output, stderr=subprocess.STDOUT)
        output.seek(0)
        text = output.read(limit + 1).decode(errors="replace")
        return f"exit={proc.returncode}\n{text[:limit]}", proc.returncode == 0 and len(text) <= limit and (line != "git diff" or bool(text.strip()))
