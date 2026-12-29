---
title: Import meetings
description: Move notes and transcripts from Fellow, Granola, Otter and other apps using files or pasted text.
---

Choose **Import → Choose exports** to select one or more files. Importing reads local copies. Navi does not connect to the source workspace.

| Source | What to export | How Navi reads it |
|---|---|---|
| [Fellow](https://help.fellow.ai/en/articles/4332509-export-notes-to-word-docs) | Export → Word | DOCX paragraph text. Select **Notes** for agendas. |
| [Granola](https://docs.granola.ai/help-center/sharing/exporting-notes) | Desktop settings → Profile → Generate CSV | One meeting per row. Recognized title, notes, summary and transcript columns stay separate. |
| [Otter](https://help.otter.ai/hc/en-us/articles/360047733634-Export-conversations) | TXT, DOCX or SRT | Select **Transcript** for untimed transcripts. SRT preserves cue times. |
| Other tools | Markdown, TXT, VTT, SRT or pasted text | Use **Transcript** for material you want to summarize or ask about. |

## Choose the destination

**Auto** treats TXT as a transcript. Word and Markdown files with time markers or “transcript” in the filename are treated as transcripts; other documents become notes. Pasted text defaults to notes. CSV and caption files follow their own structure.

An exact repeat of the same imported title and content is skipped, even after you edit your local copy. A changed export may create another meeting. Check the import result for skipped rows or unreadable files.

## Import a recording

Choose **Audio or video** for WAV, MP3, MP4, M4A, WebM, OGG, FLAC, MKV or MOV. Navi copies the file to your library and runs Whisper locally. [Download the model first](./start.md).
