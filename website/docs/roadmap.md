---
title: Roadmap
description: Track the Windows preview, macOS DMG and Linux Debian package with device acceptance criteria.
---

Windows users can [run the source preview](./start.md) now. The next milestone is a clean install on each desktop platform. Each issue stays open until someone tests the packaged app on that operating system.

## macOS preview

[Track the Apple Silicon DMG in #1](https://github.com/wbaxterh/navi-notetaker/issues/1)

- Install on a clean Mac and handle microphone denial and retry.
- Verify microphone-only mode and optional playback routing through a loopback input.
- Test offline transcription, relaunch, the floating companion and multi-display movement.
- Check signing and notarization before public distribution.

## Linux preview

[Track the Ubuntu package in #2](https://github.com/wbaxterh/navi-notetaker/issues/2)

- Install the `.deb` on Ubuntu 24.04 and verify WebKitGTK and PortAudio dependencies.
- Test monitor selection, pause and resume under PulseAudio and PipeWire.
- Check transparency, drag and always-on-top behavior on Wayland and X11.
- Reopen a recording offline and export its recap.

## Windows installer

[Track the NSIS installer in #3](https://github.com/wbaxterh/navi-notetaker/issues/3)

Verify the bundled engine without a developer environment. Check display scaling, capture, model setup, an existing library and uninstall behavior.

## Release criteria

Record the OS, device, commit and results in [verification](./verification.md). Publish known limitations with each build. Check the product name against other meeting assistants before wider distribution.
