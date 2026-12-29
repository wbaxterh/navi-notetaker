"""Provider selection. Never fall back to a different destination on failure."""
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.request import ProxyHandler, Request, build_opener

import engine

OLLAMA = "http://127.0.0.1:11434"
GOOGLE = "https://generativelanguage.googleapis.com/v1beta"
PROVIDERS = {
    "Ollama": ("Free on this PC", "Runs locally. Select an installed model or download one with Ollama."),
    "Claude": ("Personal Max", "Sign in with Claude Code using Navi's separate Max profile."),
    "ChatGPT": ("ChatGPT plan", "Sign in with ChatGPT through Codex. Your plan's usage limits apply."),
    "Grok": ("Grok account", "Sign in through Grok Build. Grok may retain session history. Plan limits apply."),
    "Google": ("Cloud project", ("Google Cloud CLI sign-in. Enter a project with Gemini API enabled. "
               "Free quotas depend on the project and model. Paid projects can incur charges.")),
    "Proton": ("Lumo plan", "Sign in with Lumo Code. Requires a Proton plan that includes Lumo API access."),
}
OPTIONS = {
    "Ollama": ["qwen3:4b", "gemma3:4b", "llama3.2:3b"],
    "Claude": ["sonnet", "opus", "haiku"],
    "ChatGPT": ["default"],
    "Grok": ["default"],
    "Google": ["gemini-3.8-flash", "gemini-3.8-flash-lite", "gemini-3.6-flash"],
    "Proton": ["default"],
}
GUIDES = {
    "Ollama": "https://ollama.com/download/windows",
    "Claude": "https://code.claude.com/docs/en/authentication",
    "ChatGPT": "https://developers.openai.com/codex/auth/",
    "Grok": "https://docs.x.ai/build",
    "Google": "https://cloud.google.com/sdk/docs/install",
    "Proton": "https://developer.proton.me/lumo-code/",
}
DEFAULT = ("Ollama", "qwen3:4b", "")


def display_name(choice):
    provider, model, profile = choice
    if provider == "ChatGPT":
        provider += " (PC)" if profile == "pc" else " (Navi)"
    return f"{provider}  /  {model if model != 'default' else 'Provider default'}"


def selected():
    try:
        config = json.loads((engine.ROOT / "model.json").read_text(encoding="utf-8"))
        return validate(*config)
    except (OSError, ValueError, TypeError):
        return DEFAULT


def validate(provider, model, project=""):
    if provider not in PROVIDERS or not re.fullmatch(r"[A-Za-z0-9][\w.:/-]{0,90}", model):
        raise ValueError("Choose a provider and enter a valid model ID.")
    if ".." in model or ("cloud" in model.lower() and provider == "Ollama"):
        raise ValueError("Choose a local model, not a remote Ollama tag.")
    if provider == "Google" and not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        raise ValueError("Enter the Google Cloud project ID, not its display name.")
    if provider == "ChatGPT" and project not in ("", "pc"):
        raise ValueError("Choose a ChatGPT profile.")
    return provider, model, project if provider in ("Google", "ChatGPT") else ""


def request(url, data=None, headers=None, timeout=300):
    opener = build_opener(ProxyHandler({})) if url.startswith(OLLAMA + "/") else build_opener()
    req = Request(url, data=json.dumps(data).encode() if data else None,
                  headers={"Content-Type": "application/json", **(headers or {})})
    with opener.open(req, timeout=timeout) as response:
        return json.load(response)


def installed():
    try:
        entries = request(OLLAMA + "/api/tags", timeout=1)["models"]
        return [m["name"] for m in entries if not m.get("remote_host") and not m.get("remote_model")
                and "cloud" not in m["name"].lower() and m.get("size", 0) > 1000000]
    except (OSError, ValueError, KeyError):
        return []


def executable(provider):
    tool = {"ChatGPT": "codex", "Grok": "grok", "Google": "gcloud", "Proton": "lumo",
            "Claude": "claude", "Ollama": "ollama"}[provider]
    if os.name != "nt":
        return shutil.which(tool)
    if provider == "Claude":
        return shutil.which("claude.exe") or shutil.which("claude.cmd")
    exe = shutil.which(tool + ".exe")
    if provider == "ChatGPT":
        vendor = Path(__file__).parent / ".venv/navi-cli/node_modules/@openai"
        exe = next(vendor.glob("codex-win*/vendor/*/bin/codex.exe"), exe)
    if provider == "Google" and not exe:
        exe = shutil.which("gcloud.cmd")
    return exe


def cli(provider, account=""):
    tool, home = {
        "ChatGPT": ("codex", "CODEX_HOME"), "Grok": ("grok", "GROK_HOME"),
        "Google": ("gcloud", "CLOUDSDK_CONFIG"), "Proton": ("lumo", "LUMO_HOME"),
    }[provider]
    exe = executable(provider)
    if not exe:
        raise RuntimeError(f"Install {tool} first. See Choose model > Setup guide.")
    profile = engine.ROOT / ("personal-" + tool)
    profile.mkdir(exist_ok=True, parents=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ("GROK", "XAI_", "CLAUDE", "ANTHROPIC", "OPENAI", "CODEX", "LUMO", "GOOGLE_", "CLOUDSDK", "GEMINI_", "OPENROUTER"))}
    if provider != "ChatGPT" or account != "pc":
        env[home] = str(profile)
    if provider == "Grok":
        env["HOME"] = env["USERPROFILE"] = str(profile)
    return str(exe), env


_codex_login = None


def pending_codex():
    if _codex_login is not None and _codex_login.poll() is None:
        return _codex_login


def codex_status(account):
    exe, env = cli("ChatGPT", account)
    status = subprocess.run([exe, "login", "status"], check=False, cwd=engine.ROOT, env=env, timeout=15,
                            capture_output=True, encoding="utf-8", errors="replace",
                            creationflags=engine.HIDDEN)
    output = (status.stdout + status.stderr).lower()
    if not status.returncode and re.search(r"\blogged in (using|with) chatgpt\b", output):
        return "connected"
    if "api key" in output:
        return "API key"
    return "signed out" if "not logged in" in output else "could not verify"


def connect(provider, model, *, email="", device=False):
    global _codex_login
    if provider == "Claude":
        return engine.login(email)
    if provider == "ChatGPT" and pending_codex():
        return _codex_login
    if provider == "Ollama":
        exe = executable(provider)
        if not exe:
            raise RuntimeError("Install Ollama first. See Setup guide.")
        validate(provider, model)
        args, env = [exe, "pull", model], None
    else:
        exe, env = cli(provider)
        args = [exe, *{"Google": ["auth", "login"], "Grok": ["login", "--oauth"],
                      "Proton": ["login"], "ChatGPT": ["login"]}[provider]]
    if provider == "ChatGPT" and device:
        args.append("--device-auth")
    process = engine.launch_login(args, env)
    if provider == "ChatGPT":
        _codex_login = process
    return process


def local(model, prompt, payload):
    if model not in installed():
        raise RuntimeError(f"Start Ollama and download {model} in Choose model. No cloud request was made.")
    def complete(data):
        content = json.dumps(data, ensure_ascii=False)
        schema = {"type": "object", "properties": {"answer": {"type": "string"}},
                  "required": ["answer"], "additionalProperties": False}
        instruction = ' Return JSON {"answer":"..."} with final Markdown only, no preamble.'
        stamps = list(dict.fromkeys(re.findall(r"\[\d+:\d\d\]", data["transcript"])))
        if data.get("question") and stamps:
            schema["properties"]["sources"] = {"type": "array", "items": {"type": "string", "enum": stamps},
                                                "maxItems": 5}
            schema["required"].append("sources")
            instruction = (' Return JSON {"answer":"short answer","sources":["[00:04]"]}. '
                           'Use the actual matching timestamps. If evidence is missing use an empty array.')
        result = request(OLLAMA + "/api/chat", {
            "model": model, "stream": False, "think": False,
            "format": schema,
            "messages": [{"role": "system", "content": prompt + instruction},
                         {"role": "user", "content": content}],
            "options": {"temperature": .15, "num_ctx": 8192, "num_predict": 1200},
        })
        if result.get("done_reason") == "length":
            raise RuntimeError("Local answer reached its length limit. Try a shorter recording.")
        output = result["message"]["content"].rsplit("</think>", 1)[-1].strip()
        parsed = json.loads(output)
        answer = parsed["answer"].strip()
        if not answer or "<think>" in answer:
            raise RuntimeError("Local model returned no final answer. Try another model.")
        sources = [s for s in dict.fromkeys(parsed.get("sources", [])) if s in stamps and s not in answer]
        return answer + ("\n\nSources: " + " ".join(sources) if sources else "")

    # Bound the input to small models and reduce long meetings in chronological order.
    text = payload["transcript"]
    question = payload.get("question")
    if question and len(question.encode()) > 1000:
        raise ValueError("Shorten the question to under 1,000 bytes.")
    for _ in range(5):
        if len(text.encode()) <= 12000:
            return complete({**payload, "transcript": text})
        parts = []
        while text:
            stop = len(text.encode()[:12000].decode(errors="ignore"))
            if stop < len(text):
                boundary = text.rfind("\n", 0, stop)
                if boundary > 0:
                    stop = boundary
            parts.append(complete({**payload, "transcript": text[:stop]}))
            text = text[stop:].lstrip()
        text = "\n".join(parts)
    raise RuntimeError("The local model could not condense the meeting. Try a larger model.")


def generate(folder, choice, question=None):
    provider, model, project = validate(*choice)
    if provider == "Claude":
        return engine.ask_claude(folder, question, model)
    prompt, payload = engine.meeting_prompt(folder, question)
    if provider == "Ollama":
        return local(model, prompt, payload)
    if provider == "ChatGPT":
        status = codex_status(project)
        if status != "connected":
            profile = "PC" if project else "Navi"
            raise RuntimeError(f"ChatGPT ({profile}): {status}. Check the profile in Choose model. Nothing sent.")
    exe, env = cli(provider, project)
    text = json.dumps(payload, ensure_ascii=False)
    override = [] if model == "default" else ["--model", model]
    with tempfile.TemporaryDirectory(dir=engine.ROOT) as tmp:
        def run(args, stdin=""):
            result = subprocess.run([exe, *args], check=False, cwd=tmp, env=env, input=stdin, timeout=300,
                                    capture_output=True, encoding="utf-8", errors="replace",
                                    creationflags=engine.HIDDEN)
            if result.returncode:
                raise RuntimeError(f"{provider} failed. Check sign-in, available models and plan limits in Choose model.")
            return result.stdout.strip()

        if provider == "Google":
            token = run(["auth", "print-access-token"])
            result = request(f"{GOOGLE}/models/{model}:generateContent", {
                "systemInstruction": {"parts": [{"text": prompt}]},
                "contents": [{"role": "user", "parts": [{"text": text}]}],
            }, {"Authorization": f"Bearer {token}", "x-goog-user-project": project})
            return "".join(part.get("text", "") for part in result["candidates"][0]["content"]["parts"]
                           if not part.get("thought"))
        if provider == "ChatGPT":
            output = Path(tmp) / "reply.txt"
            run(["exec", "--ephemeral", "--ignore-user-config", "--ignore-rules", "--no-read-memories",
                 "--skip-git-repo-check", "--sandbox", "read-only", "--web-search", "disabled",
                 "--no-subagents", "--disable", "apps", "--disable", "shell_tool",
                 "--disable", "unified_exec", "--disable", "plugins", *override,
                 "--output-last-message", str(output), "-"], prompt + "\n" + text)
            return output.read_text(encoding="utf-8").strip()
        if provider == "Grok":
            path = Path(tmp) / "prompt.txt"
            path.write_text(prompt + "\n" + text, encoding="utf-8")
            return run(["--prompt-file", str(path), "--disable-web-search", "--no-subagents",
                        "--tools", "", "--permission-mode", "dontAsk", "--verbatim", *override])
        if provider == "Proton":
            (Path(tmp) / "meeting.json").write_text(text, encoding="utf-8")
            return run(["--mode", "plan", "--no-sync", *override, "-p",
                        "Read only meeting.json in this folder. " + prompt])
    raise ValueError("Unknown provider")


def process(folder, choice, question=None):
    result = generate(folder, choice, question).strip()
    if not result:
        raise RuntimeError("The model returned an empty answer.")
    if question:
        engine.save_answer(folder, question, result)
    else:
        engine.save(folder / "summary.md", result)
