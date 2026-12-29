---
title: Data and privacy
description: Where audio, notes and sign-in profiles live and what cloud requests include.
---

## Where the library lives

| Platform | Data root |
|---|---|
| Windows | `%LOCALAPPDATA%\MeetingNotesPersonal` |
| macOS | `~/Library/Application Support/MeetingNotesPersonal` |
| Linux | `$XDG_DATA_HOME/MeetingNotesPersonal` or `~/.local/share/MeetingNotesPersonal` |

Open a meeting and use the folder icon to inspect it. Under `meetings/`, each meeting has its own folder. Recordings can include `Mic.wav`, `System.wav` or an imported media file. Text files store the transcript, highlights, notes, summaries and questions. Tasks are JSON.

These are ordinary local files. Navi does not encrypt the library or automatically discard recordings. To back up a library, close Navi and copy the `meetings/` folder to protected storage. To remove a meeting, close Navi and delete its folder. Keep provider profiles out of shared backups.

## When data leaves the device

Installing dependencies and downloading models need network access. Opening a meeting sends its invitation to the meeting app or browser. Local Whisper transcription does not upload the recording.

Cloud summaries send the transcript. Questions send the question and transcript. The request does not attach your separate notes or audio. Provider retention and charges follow your account terms. Exported recaps can include sensitive text even though they omit the transcript.

Use fictional data in bug reports. [Report security issues privately](https://github.com/wbaxterh/navi-notetaker/security/advisories/new).
