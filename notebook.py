"""User-authored content is separate from regenerated transcripts and summaries."""
import json
from pathlib import Path
from uuid import uuid4

import engine


def read(path: Path):
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def actions(folder):
    return json.loads(read(folder / "actions.json") or "[]")


def suggestions(folder, rows):
    """Keep uncertain transcript excerpts separate from accepted commitments."""
    known = {row["text"] for row in rows}
    known.update(read(folder / "dismissed.txt").splitlines())
    section = False
    for line in read(folder / "highlights.txt").splitlines():
        if line and not line.startswith("["):
            section = line == "Possible actions"
        elif section and line and line not in known:
            known.add(line)
            yield line


def update(folder, text, owner="", due="", *, key=None, done=False):
    rows = actions(folder)
    item = dict(key=key or uuid4().hex, text=text.strip(), owner=owner.strip(), due=due.strip(), done=done)
    if not item["text"]:
        raise ValueError("Give the action a title.")
    if key:
        rows = [item if row["key"] == key else row for row in rows]
    else:
        rows.append(item)
    engine.save(folder / "actions.json", json.dumps(rows, ensure_ascii=False, indent=2))


def recap(folder):
    sections = ["# " + (read(folder / "title.txt") or folder.name)]
    for name, file in [("My notes", "notes.md"), ("AI summary", "summary.md")]:
        content = read(folder / file).strip()
        if content:
            sections.append(f"## {name}\n\n{content}")
    tasks = []
    for row in actions(folder):
        detail = " | ".join(part for part in (row["text"], row["owner"], row["due"]) if part)
        tasks.append(f"- [{'x' if row['done'] else ' '}] {detail}")
    if tasks:
        sections.append("## Actions\n\n" + "\n".join(tasks))
    if len(sections) == 1:
        return ""
    return "\n\n".join(sections) + "\n"
