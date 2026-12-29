"""Local meeting exports and supported conference invitations."""
import csv
import hashlib
import html
import io
import json
import re
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile, BadZipFile

import engine
from notebook import read


def invitation(text):
    for link in re.findall(r"""https://[^\s<>"']+""", text, re.I):
        link = link.rstrip(".,);]")
        try:
            url = urlsplit(link)
        except ValueError:
            continue
        host = url.netloc.lower()
        if not url.path.strip("/") and not url.fragment:
            continue
        if host in ("teams.microsoft.com", "teams.live.com", "teams.cloud.microsoft") and (
                url.path.startswith(("/l/meetup-join/", "/meet/", "/v2/"))):
            return "Teams", link
        if host == "meet.google.com" and url.path not in ("/landing", "/about"):
            return "Google Meet", link
        if (re.fullmatch(r"(?:[a-z0-9-]+\.)*(?:zoom\.us|zoom\.com|zoomgov\.com)", host)
                and url.path.startswith(("/j/", "/my/", "/wc/", "/s/", "/w/", "/join", "/meeting/", "/webinar/"))):
            return "Zoom", link
        if host == "meet.proton.me":
            return "Proton Meet", link
    raise ValueError("Paste a Teams, Google Meet, Zoom or Proton Meet HTTPS invitation.")


def word_text(path):
    with ZipFile(path) as doc:
        if doc.getinfo("word/document.xml").file_size > 32_000_000:
            raise ValueError("Word document is too large. Export as text instead.")
        root = ElementTree.fromstring(doc.read("word/document.xml"))
    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    return "\n".join("".join((node.text or "") if node.tag == w+"t" else "\n" if node.tag == w+"br"
                             else "\t" if node.tag == w+"tab" else "" for node in para.iter())
                     for para in root.iter(w+"p"))


def stamp(value):
    seconds = 0
    for part in value.split(":"):
        seconds = seconds * 60 + int(part)
    return f"[{engine.timestamp(seconds)}]"


def captions(text):
    turns = []
    for block in re.split(r"\n[ \t]*\n", text.strip()):
        match = re.search(r"(?m)^(\d+:\d\d(?::\d\d)?)(?:[.,]\d+)?\s*-->[^\n]*\n", block)
        if match:
            line = re.sub(r"<v ([^>]+)>", r"\1: ", block[match.end():])
            line = html.unescape(re.sub("<[^>]*>", "", line)).strip()
            if line:
                turns.append(stamp(match[1]) + " " + " ".join(line.splitlines()))
    if not turns:
        raise ValueError("No timed captions found.")
    return "\n\n".join(turns)


def records(path, kind):
    suffix = path.suffix.lower()
    if suffix == ".docx":
        text = word_text(path)
    else:
        with path.open(encoding="utf-8-sig") as source:
            text = source.read()
    if suffix == ".csv":
        csv.field_size_limit(16_000_000)
        for i, row in enumerate(csv.DictReader(io.StringIO(text), strict=True), 1):
            fields = {re.sub("[^a-z]", "", key.lower()): (value or "").strip()
                      for key, value in row.items() if key}

            def get(*keys):
                return next((fields[k] for k in keys if fields.get(k)), "")

            title = get("title", "notetitle", "meetingtitle", "name") or f"{path.stem} {i}"
            yield (title, get("notes", "mynotes", "rawnotes", "manualnotes", "content"),
                   get("transcript", "fulltranscript", "transcripttext", "meetingtranscript"),
                   get("summary", "notesummary", "aisummary", "enhancednotes", "summarymarkdown"))
        return
    if suffix in (".vtt", ".srt"):
        yield path.stem, "", captions(text), ""
        return
    transcript = kind == "Transcript" or (kind == "Auto" and (
        suffix == ".txt" or "transcript" in path.stem.lower() or
        re.search(r"(?m)^.{0,45}\b\d+:\d\d\b", text)))
    yield path.stem, "" if transcript else text, text if transcript else "", ""


def import_batch(paths, kind, pasted=None):
    known = {read(p) for p in engine.LIBRARY.glob("*/import.id")}
    added, duplicates, errors = [], 0, []
    for source in paths or [None]:
        path = Path(source) if source else None
        name = path.name if path else "Pasted text"
        try:
            count = 0
            for record in records(path, kind) if path else [pasted]:
                count += 1
                title, notes, transcript, summary = (field.strip() for field in record)
                if not (notes or transcript or summary):
                    errors.append(f"{name}, item {count}: no notes, summary or transcript.")
                    continue
                digest = hashlib.sha256(json.dumps([title, notes, transcript, summary]).encode()).hexdigest()
                if digest in known:
                    duplicates += 1
                    continue
                transcript = re.sub(r"(?m)^([^\n:]{1,50}?)[ \t]+(\d+:\d\d(?::\d\d)?)[ \t]*\n",
                                    lambda m: f"{stamp(m[2])} {m[1].strip()}: ", transcript)
                transcript = re.sub(r"(?m)^\[?(\d+:\d\d(?::\d\d)?)\]?(?=\s)",
                                    lambda m: stamp(m[1]), transcript)
                with tempfile.TemporaryDirectory(dir=engine.ROOT) as tmp:
                    files = {"title.txt": title, "notes.md": notes, "transcript.txt": transcript,
                             "summary.md": summary, "import.id": digest,
                             "highlights.txt": engine.highlights(transcript) if transcript else ""}
                    for filename, value in files.items():
                        if value:
                            engine.save(Path(tmp) / filename, value)
                    folder = engine.LIBRARY / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                    Path(tmp).rename(folder)
                added.append(folder)
                known.add(digest)
            if not count:
                errors.append(f"{name}: no meetings found.")
        except (ValueError, OSError, KeyError, BadZipFile, ElementTree.ParseError, csv.Error, RuntimeError) as exc:
            errors.append(f"{name}: {exc}")
    return added, duplicates, errors
