---
title: Choose a model
description: Use Ollama locally or connect a provider CLI for summaries and questions.
---

The header shows the active provider and model. Click it, choose a provider and select **Use model**. Browsing another provider does not change the saved choice.

![The model picker showing Qwen 3 4B through Ollama](/img/models.png)

## Keep inference local

Install [Ollama](https://ollama.com/download), start it, then run `ollama pull qwen3:4b` or use **Download** in the picker. The default endpoint is `127.0.0.1:11434`. Navi checks for a locally installed model and rejects remote Ollama aliases.

Whisper handles transcription separately. It does not use the model selected here.

## Connect a provider

| Provider | Setup |
|---|---|
| ChatGPT | Install [Codex](https://developers.openai.com/codex/auth/). Use a separate Navi login or explicitly select this computer's Codex profile. Device code is available for the separate profile. |
| Claude | Install [Claude Code](https://code.claude.com/docs/en/authentication). Navi checks its own profile for a personal Max subscription. A Team login is rejected. |
| Google | Install the Google Cloud CLI, sign in and provide a project with the Gemini API enabled. |
| Grok | Install Grok Build and sign in through its CLI. |
| Proton | Install Lumo Code and use a plan with API access. |

The provider CLI must be discoverable on your PATH. Account, model and usage limits vary. **Available** can mean the CLI was found, not that the provider has accepted a request. Check with a synthetic transcript first.

**Summarize** and **Ask Navi** ask before sending the full transcript to a cloud provider. No automatic fallback sends it to another provider. See [privacy](./privacy.md).
