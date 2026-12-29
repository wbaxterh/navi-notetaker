import { useEffect, useState } from "react";
import { ArrowUpRight, Download, FileAudio, Files, Link2, Mic } from "lucide-react";
import { call, ask, files, type Data, type Settings, type Choice } from "./host";
import { Button, Modal } from "./ui";

type Close = { close: () => void };
export function ImportPanel({ close, select }: Close & { select: (id: string) => void }) {
  const [kind, set] = useState("Auto"),
    [title, name] = useState(""),
    [text, write] = useState("");
  async function choose(mode: "notes" | "media") {
    const paths = await files(mode);
    if (!paths.length) return;
    if (mode === "notes") await call("import", { paths, kind });
    else select(await call<string>("media", { path: paths[0] }));
    close();
  }
  async function paste() {
    const heading = title.trim() || text.trim().split("\n")[0].slice(0, 80);
    await call("import", {
      paths: [],
      kind,
      pasted: [heading, kind === "Transcript" ? "" : text, kind === "Transcript" ? text : "", ""],
    });
    close();
  }
  return (
    <Modal title="Import meetings" close={close}>
      <p>
        Bring in Fellow Word notes, Granola CSV exports, Otter transcripts, Markdown or timed captions. Exact
        duplicates are skipped.
      </p>
      <label>
        Import text as
        <select value={kind} onChange={(e) => set(e.target.value)}>
          <option value="Auto">Auto · TXT as transcript, pasted text as notes</option>
          <option>Notes</option>
          <option>Transcript</option>
        </select>
      </label>
      <div className="row">
        <Button variant="primary" onClick={() => choose("notes")}>
          <Files />
          Choose exports
        </Button>
        <Button onClick={() => choose("media")}>
          <FileAudio />
          Audio or video
        </Button>
      </div>
      <hr />
      <label>
        Paste a meeting
        <input value={title} onChange={(e) => name(e.target.value)} placeholder="Title (optional)" />
      </label>
      <textarea
        aria-label="Meeting text"
        rows={5}
        value={text}
        onChange={(e) => write(e.target.value)}
        placeholder="Paste notes or a transcript…"
      />
      <Button variant="primary" disabled={!text.trim()} onClick={paste}>
        Import pasted text
      </Button>
    </Modal>
  );
}

export function JoinPanel({
  close,
  record,
  active,
}: Close & { record: (s: string) => void; active: boolean }) {
  const [invite, set] = useState("");
  async function join(capture: boolean) {
    const platform = await call<string>("join", { invite });
    close();
    if (capture) record(platform);
  }
  return (
    <Modal title="Join a meeting" close={close}>
      <p>Teams, Google Meet, Zoom and Proton Meet</p>
      <textarea
        autoFocus
        value={invite}
        onChange={(e) => set(e.target.value)}
        rows={4}
        placeholder="Paste the invitation or meeting link…"
      />
      <p>
        Opens in your meeting app or browser. Confirm recording in Navi once you’ve joined, then stop it here
        when you leave.
      </p>
      <div className="row">
        <Button disabled={!invite} onClick={() => join(false)}>
          <Link2 />
          Open meeting
        </Button>
        <Button variant="primary" disabled={active || !invite} onClick={() => join(true)}>
          <Mic />
          Open & record
        </Button>
      </div>
    </Modal>
  );
}

export function SettingsPanel({
  data,
  close,
  change,
}: Close & { data: Data; change: (s: Partial<Settings>) => void }) {
  const [devices, set] = useState<string[]>([]);
  const s = data.settings,
    windows = data.platform === "win32";
  useEffect(() => {
    if (!windows) call<string[]>("monitors").then(set);
  }, [windows]);
  function toggle(key: "mic" | "tips" | "floating" | "auto" | "watch", text: string) {
    return (
      <label className="check">
        {text}
        <input
          type="checkbox"
          checked={s[key]}
          onChange={async () => {
            if (
              key === "auto" &&
              !s.auto &&
              !(await ask(
                "Automatically record the microphone and all playback when Teams uses the microphone, including test calls? Obtain participant consent before enabling. Stops 15 seconds after Teams releases the microphone.",
              ))
            )
              return;
            change({ [key]: !s[key] });
          }}
        />
      </label>
    );
  }
  return (
    <Modal title="Settings" close={close}>
      <h3>Recording</h3>
      {toggle("mic", "Microphone only for manual recordings")}
      {windows ? (
        <>
          {toggle("auto", "Automatically record Teams desktop calls")}
          {toggle("watch", "Prompt when another app uses the mic")}
        </>
      ) : (
        <>
          <p>
            For call audio, route playback to a{" "}
            {data.platform === "darwin"
              ? "loopback input such as BlackHole"
              : "monitor input exposed to PortAudio"}{" "}
            and select it below. The default microphone is always recorded.
          </p>
          <label>
            Playback input
            <select disabled={s.mic} value={s.monitor} onChange={(e) => change({ monitor: e.target.value })}>
              <option value="">Select input</option>
              {devices.map((name, i) => (
                <option key={i}>{name}</option>
              ))}
            </select>
          </label>
        </>
      )}
      <p>
        Transcription runs locally. On a new device, download the Whisper small model once before
        transcribing.
      </p>
      <Button
        onClick={async () => {
          await call("whisper");
          close();
        }}
      >
        <Download />
        Download Whisper small
      </Button>
      <hr />
      <h3>Desktop companion</h3>
      {toggle("floating", "Show floating Navi")}
      {toggle("tips", "Occasional to-do reminders")}
      <label>
        Appearance
        <select value={s.style} onChange={(e) => change({ style: e.target.value })}>
          <option value="planet">Feathered orb · 3D</option>
          <option value="firefly">Firefly</option>
          <option value="still">Blue orb · still</option>
        </select>
      </label>
    </Modal>
  );
}

type Account = { status: string; installed?: string[]; instructions?: string };
export function Models({ data, close, save }: Close & { data: Data; save: (choice: Choice) => void }) {
  const [active, id, profile] = data.choice;
  const [provider, pick] = useState(active),
    [draft, set] = useState<Record<string, string>>({ [active]: id });
  const [pc, usePC] = useState(active === "ChatGPT" && profile === "pc"),
    [project, setProject] = useState(active === "Google" ? profile : "");
  const [email, setEmail] = useState(""),
    [account, status] = useState<Account>({ status: "Checking…" }),
    [nonce, refresh] = useState(0);
  const model = draft[provider] ?? data.options[provider][0],
    local = provider === "Ollama",
    claude = provider === "Claude",
    chat = provider === "ChatGPT";
  const scope = chat && pc ? "pc" : provider === "Google" ? project : "";
  const params = { provider, profile: scope, model: model.trim() };
  useEffect(() => {
    let current = true,
      timer = 0;
    async function check() {
      try {
        const result = await call<Account>("account", { provider, profile: chat && pc ? "pc" : "" });
        if (!current) return;
        status(result);
        if (result.status === "Connecting") timer = window.setTimeout(check, 1300);
      } catch {
        if (current) status({ status: "Could not verify" });
      }
    }
    status({ status: "Checking…" });
    void check();
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [provider, pc, nonce]);
  const busy = account.status === "Connecting",
    missing = account.status === "Setup required";
  const ok =
    account.status === (claude ? "max" : chat ? "connected" : "Available") &&
    (!local || account.installed?.includes(model));
  async function login(device = false) {
    if (local && !busy && !(await ask(`Download ${model} using Ollama? This can use several GB.`))) return;
    await call(busy ? "cancelLogin" : "login", { ...params, email, device });
    refresh((n) => n + 1);
  }
  return (
    <Modal title="Choose model" close={close}>
      <p>
        Active:{" "}
        <strong>
          {active} / {id}
        </strong>
      </p>
      <div className="grid grid-cols-3 gap-2">
        {Object.keys(data.providers).map((p) => (
          <Button key={p} variant={p === provider ? "primary" : "outline"} onClick={() => pick(p)}>
            {p}
          </Button>
        ))}
      </div>
      <p>{data.providers[provider][1]}</p>
      {chat && (
        <label className="check">
          Use this computer’s Codex sign-in
          <input type="checkbox" checked={pc} onChange={() => usePC(!pc)} />
        </label>
      )}
      <div className="rounded-xl bg-mist p-3 text-sm">
        {claude && account.status === "team"
          ? "Claude Team connected. Switch to personal Max in a private browser window."
          : account.status}
        {account.instructions && (
          <pre className="max-h-32 overflow-auto whitespace-pre-wrap break-all text-xs">
            {account.instructions}
          </pre>
        )}
      </div>
      <label>
        Model
        <select value={model} onChange={(e) => set({ ...draft, [provider]: e.target.value })}>
          {[...new Set([...(account.installed ?? []), ...data.options[provider], model])]
            .filter(Boolean)
            .map((x) => (
              <option key={x} value={x}>
                {x === "default" ? "Provider default" : x}
              </option>
            ))}
          <option value="">Custom model…</option>
        </select>
      </label>
      <label>
        Model ID
        <input
          value={model}
          placeholder="Enter a model ID"
          onChange={(e) => set({ ...draft, [provider]: e.target.value })}
        />
      </label>
      {claude && (
        <label>
          Personal Max email (optional)
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </label>
      )}
      {provider === "Google" && (
        <label>
          Google Cloud project
          <input value={project} onChange={(e) => setProject(e.target.value)} />
        </label>
      )}
      <div className="row flex-wrap">
        {chat && pc ? (
          <Button onClick={() => refresh((n) => n + 1)}>Recheck</Button>
        ) : (
          <Button disabled={missing} onClick={() => login()}>
            {busy ? "Cancel" : local ? "Download" : claude ? "Switch account" : "Sign in"}
          </Button>
        )}
        {chat && !pc && !busy && (
          <Button disabled={missing} onClick={() => login(true)}>
            Device code
          </Button>
        )}
        <Button variant="ghost" onClick={() => call("guide", { provider })}>
          Guide
          <ArrowUpRight />
        </Button>
        <Button
          className="ml-auto"
          variant="primary"
          disabled={!ok || !model.trim()}
          onClick={async () => {
            save(await call<Choice>("model", params));
            close();
          }}
        >
          Use model
        </Button>
      </div>
    </Modal>
  );
}
