import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { motion } from "motion/react";
import Markdown from "react-markdown";
import {
  ArrowRight,
  AudioLines,
  Check,
  ChevronDown,
  ChevronRight,
  Circle,
  CircleCheck,
  Cloud,
  Download,
  FileText,
  FolderOpen,
  HardDrive,
  Inbox,
  Link2,
  ListChecks,
  LoaderCircle,
  Mic,
  Pause,
  Pencil,
  Play,
  Plus,
  Search,
  Settings2,
  Sparkles,
  Square,
  SquarePen,
  Upload,
  X,
} from "lucide-react";
import {
  ask,
  call,
  companion,
  files,
  finish,
  listenHost,
  type Data,
  type Detail,
  type Meeting,
  type Settings,
  type Status,
  type Task,
} from "./host";
import { Button, Modal } from "./ui";
import { Companion, Orb } from "./Orb";
import { ImportPanel, JoinPanel, Models, SettingsPanel } from "./Panels";
import logo from "../navi.png";
import "./style.css";

const tabs = {
  notes: "My notes",
  transcript: "Transcript",
  summary: "Summary",
  highlights: "Highlights",
  questions: "Ask Navi",
  tasks: "To-dos",
};
type Tab = keyof typeof tabs;
const blank: Detail = { notes: "", transcript: "", summary: "", questions: "", highlights: "", media: false };
const emptyTask: Task = { text: "", owner: "", due: "", done: false };
function date(m: Meeting) {
  const parts = /^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)/.exec(m.id);
  const d = parts ? new Date(+parts[1], +parts[2] - 1, +parts[3], +parts[4], +parts[5]) : new Date(m.date);
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}
function Main() {
  const [data, setData] = useState<Data>(),
    [items, list] = useState<Meeting[]>([]),
    [selected, select] = useState(""),
    [detail, load] = useState<Detail>(blank);
  const [page, go] = useState("home"),
    [panel, open] = useState(""),
    [tab, show] = useState<Tab>("notes");
  const [query, search] = useState(""),
    [matches, results] = useState<Meeting[]>([]);
  const [status, setStatus] = useState<Status>({ busy: "" }),
    [notice, notify] = useState(""),
    [saved, saveLabel] = useState("");
  const [question, askText] = useState(""),
    [title, name] = useState(""),
    [task, edit] = useState<Task>(emptyTask);
  const [taskId, target] = useState(""),
    [stamp, jump] = useState(""),
    [selection, mark] = useState("");
  const pending = useRef(new Map<string, string>()),
    chain = useRef(Promise.resolve()),
    timer = useRef(0),
    sequence = useRef(0),
    closing = useRef(false);
  const current = items.find((m) => m.id === selected),
    rec = status.recording,
    busy = !!status.busy;
  const count = items.reduce((n, m) => n + m.tasks.filter((t) => !t.done).length, 0);
  const sprite = {
    floating: false,
    style: "planet",
    tips: false,
    ...data?.settings,
    count,
    label: rec ? (rec.paused ? "HOLD" : "REC") : busy ? "WORK" : "",
  };
  const latest = useRef({ selected, data, status, sprite, panel });
  latest.current = { selected, data, status, sprite, panel };
  function error(e: unknown) {
    notify(e instanceof Error ? e.message : String(e));
  }
  async function refresh() {
    list(await call<Meeting[]>("list"));
  }
  function flush() {
    clearTimeout(timer.current);
    chain.current = chain.current
      .catch(() => {})
      .then(async () => {
        for (const [id, text] of pending.current) {
          await call("notes", { id, text });
          if (pending.current.get(id) === text) pending.current.delete(id);
        }
        if (!pending.current.size) saveLabel("Saved locally");
      });
    return chain.current;
  }
  function changeText(text: string) {
    pending.current.set(selected, text);
    load((d) => ({ ...d, notes: text }));
    saveLabel("Saving…");
    clearTimeout(timer.current);
    timer.current = window.setTimeout(() => flush().catch(error), 350);
  }
  async function view(id: string, next?: Tab) {
    const version = ++sequence.current;
    await flush();
    const result = await call<Detail>("read", { id });
    if (version !== sequence.current) return;
    select(id);
    go("meeting");
    search("");
    mark("");
    askText("");
    load({ ...result, notes: pending.current.get(id) ?? result.notes });
    show(
      next ??
        (result.notes ? "notes" : result.summary ? "summary" : result.transcript ? "transcript" : "notes"),
    );
  }
  function navigate(dest: string) {
    if (dest === "sync") {
      void companion(latest.current.sprite);
      return;
    }
    if (dest === "settings") {
      open(dest);
      return;
    }
    sequence.current++;
    void flush();
    go(dest);
    search("");
    open("");
    select("");
    mark("");
  }
  async function create() {
    const id = await call<string>("new", { title: "Untitled meeting" });
    await refresh();
    await view(id);
    name("");
    open("rename");
  }
  async function record(platform = "") {
    const settings = latest.current.data!.settings;
    if (
      !(await ask(
        `Record ${platform || "this meeting"} locally with ${settings.mic ? "the microphone" : "the microphone and playback audio"}? Confirm participant consent before starting.`,
      ))
    )
      return;
    const id = await call<string>("record", { platform });
    await refresh();
    await view(id, "notes");
  }
  async function change(changes: Partial<Settings>) {
    const settings = await call<Settings>("settings", { changes });
    setData((d) => d && { ...d, settings });
  }
  useEffect(() => {
    const onError = (e: PromiseRejectionEvent) => {
      e.preventDefault();
      error(e.reason);
    };
    window.addEventListener("unhandledrejection", onError);
    window.navigate = navigate;
    window.closeNavi = async () => {
      await flush();
      const s = await call<{ recording: boolean; busy: boolean }>("canClose");
      if (s.recording) {
        if (await ask("Stop and transcribe before closing? Navi will stay open until you close it again."))
          await call("stop");
        return;
      }
      if (s.busy) {
        notify("Wait for processing to finish before closing.");
        return;
      }
      closing.current = true;
      finish();
    };
    void listenHost();
    call<Data>("init")
      .then((d) => {
        setData(d);
        list(d.items);
      })
      .catch(error);
    let lastDetect = 0,
      timeout = 0;
    async function tick() {
      if (closing.current) return;
      try {
        const s = await call<Status>("status");
        setStatus(s);
        if (s.failure) notify(s.failure);
        if (s.finished) {
          const { id, label, value } = s.finished;
          await refresh();
          if (value) {
            notify(
              `Imported: ${value.count} · Duplicates skipped: ${value.skipped} ${value.errors.join(" ")}`,
            );
            if (value.id && !s.recording) await view(value.id);
          } else if (id && id === latest.current.selected)
            await view(
              id,
              label === "Answering" ? "questions" : label === "Summarizing" ? "summary" : "transcript",
            );
          else notify(`${label} complete`);
        }
        const { data, panel } = latest.current;
        if (data && (data.settings.auto || data.settings.watch) && Date.now() - lastDetect > 3000) {
          lastDetect = Date.now();
          const action = await call<{ id?: string; prompt?: string } | null>("detect");
          if (action?.id) {
            await refresh();
            await view(action.id, "notes");
          } else if (action?.prompt && !panel) await record(action.prompt);
        }
      } catch (e) {
        error(e);
      }
      timeout = window.setTimeout(tick, latest.current.status.recording ? 260 : 600);
    }
    void tick();
    const shortcuts = (e: KeyboardEvent) => {
      if (!e.metaKey && !e.ctrlKey) return;
      if (e.key === "k") {
        e.preventDefault();
        document.querySelector<HTMLInputElement>("#search")?.focus();
      }
      if (e.key === "n") {
        e.preventDefault();
        if (!latest.current.panel) void create();
      }
      if (e.key === "r") {
        e.preventDefault();
        if (latest.current.status.recording) void call("stop");
        else void record();
      }
    };
    window.addEventListener("keydown", shortcuts);
    return () => {
      clearTimeout(timeout);
      window.removeEventListener("keydown", shortcuts);
      window.removeEventListener("unhandledrejection", onError);
    };
  }, []);
  useEffect(() => {
    if (data) void companion(sprite);
  }, [data, count, sprite.label]);
  useEffect(() => {
    if (!query) return;
    let live = true;
    const t = setTimeout(
      () =>
        call<Meeting[]>("list", { query }).then((m) => {
          if (live) results(m);
        }),
      160,
    );
    return () => {
      live = false;
      clearTimeout(t);
    };
  }, [query, items]);
  useEffect(() => {
    if (stamp && tab === "transcript") {
      const line = document.getElementById(stamp);
      line?.scrollIntoView({ block: "center" });
      line?.animate([{ background: "#f9df91" }, { background: "transparent" }], 2500);
      jump("");
    }
  }, [stamp, tab]);
  useEffect(() => {
    if (!notice) return;
    const t = setTimeout(() => notify(""), 9000);
    return () => clearTimeout(t);
  }, [notice]);
  if (!data)
    return (
      <div className="flex h-screen items-center justify-center gap-3">
        {notice || (
          <>
            <LoaderCircle className="animate-spin" />
            Opening your notebook…
          </>
        )}
      </div>
    );
  const [provider, model, profile] = data.choice;
  const local = provider === "Ollama";
  const modelLabel =
    provider + (provider === "ChatGPT" ? (profile ? " (PC)" : " (Navi)") : "") + " / " + model;
  const disabled = busy || !!rec;
  async function generate(q = "") {
    const text = local
      ? `Process locally with ${model}?`
      : `Send the full transcript${q ? " and question" : ""} to ${modelLabel}? Plan limits or charges may apply.`;
    if (!(await ask(text + (!q && detail.summary ? " Replace the saved summary?" : "")))) return;
    await call("generate", { id: selected, choice: data!.choice, question: q });
    askText("");
  }
  async function exportFile() {
    await flush();
    const [path] = await files("export");
    if (path) {
      await call("export", { id: selected, path });
      notify("Recap exported");
    }
  }
  function startTask(id: string, t = emptyTask) {
    edit(t);
    target(id);
    open("task");
  }
  async function saveTask(id: string, t: Task) {
    await call("task", { id, task: t });
    await refresh();
    open("");
  }
  function tasks(m: Meeting, all = false) {
    const rows = m.tasks.filter((t) => !all || !t.done);
    if (all && !rows.length && !m.suggestions.length) return null;
    return (
      <section key={m.id} className="mb-5">
        {all && (
          <button className="row mb-2 font-semibold" onClick={() => view(m.id, "tasks")}>
            {m.title}
            <ChevronRight />
          </button>
        )}
        {rows.map((t) => (
          <div className="task" key={t.key}>
            <Button
              size="icon"
              variant="ghost"
              aria-label={t.done ? "Reopen" : "Complete"}
              onClick={() => saveTask(m.id, { ...t, done: !t.done })}
            >
              {t.done ? <CircleCheck /> : <Circle />}
            </Button>
            <button
              className={`grow text-left ${t.done ? "line-through opacity-60" : ""}`}
              onClick={() => startTask(m.id, t)}
            >
              {t.text}
            </button>
            <small>{[t.owner, t.due].filter(Boolean).join(" · ")}</small>
          </div>
        ))}
        {m.suggestions.map((line) => (
          <div className="task" key={line}>
            <Sparkles />
            <span className="grow">{line}</span>
            <Button size="sm" onClick={() => saveTask(m.id, { ...emptyTask, text: line })}>
              Add
            </Button>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Dismiss"
              onClick={async () => {
                await call("dismiss", { id: m.id, text: line });
                await refresh();
              }}
            >
              <X />
            </Button>
          </div>
        ))}
        {!all && (
          <Button className="mt-4" onClick={() => startTask(m.id)}>
            <Plus />
            Add to-do
          </Button>
        )}
      </section>
    );
  }
  const close = () => open("");
  const dashboard = page === "home" && !query;
  const displayed = query ? matches : items;
  const lines = (text: string) =>
    text.split("\n").map((line, i) => {
      const parts = line.split(/(\[\d+:\d\d\])/g);
      return (
        <div className="leading-7" key={i} id={tab === "transcript" ? parts[1] : undefined}>
          {parts.map((s, j) =>
            j % 2 ? (
              <button
                key={j}
                className="stamp"
                onClick={() => {
                  jump(s);
                  show("transcript");
                }}
              >
                {s}
              </button>
            ) : (
              s
            ),
          )}
        </div>
      );
    });
  return (
    <div className="shell">
      <aside>
        <button className="brand" onClick={() => navigate("home")}>
          <img src={logo} alt="" />
          Navi
        </button>
        <div className="search">
          <Search />
          <input
            id="search"
            value={query}
            onChange={(e) => search(e.target.value)}
            placeholder="Search meetings"
            onKeyDown={(e) => {
              if (e.key === "Escape") search("");
            }}
          />
          {query ? (
            <button onClick={() => search("")}>
              <X />
            </button>
          ) : (
            <kbd>{data.platform === "darwin" ? "⌘" : "Ctrl "}K</kbd>
          )}
        </div>
        <button className={`nav ${dashboard ? "active" : ""}`} onClick={() => navigate("home")}>
          <Inbox />
          Meetings
        </button>
        <button
          className={`nav ${page === "tasks" && !query ? "active" : ""}`}
          onClick={() => navigate("tasks")}
        >
          <ListChecks />
          To-dos{count > 0 && <small>{count}</small>}
        </button>
        <button className="nav" disabled={disabled} onClick={() => open("import")}>
          <Upload />
          Import
        </button>
        <div className="kicker">Recent</div>
        <div className="min-h-0 grow overflow-auto">
          {items.slice(0, 20).map((m) => (
            <button
              key={m.id}
              className={`nav recent ${selected === m.id ? "active" : ""}`}
              onClick={() => view(m.id)}
            >
              <FileText />
              <span className="truncate">{m.title}</span>
            </button>
          ))}
          {!items.length && <p className="px-3 text-xs text-muted">Your meetings will appear here.</p>}
        </div>
        <button className="nav" onClick={() => open("settings")}>
          <Settings2 />
          Settings
        </button>
      </aside>
      <main>
        <header>
          <div className="row min-w-0 text-sm text-muted">
            <button onClick={() => navigate("home")}>Workspace</button>
            <ChevronRight />
            <span className="truncate text-ink">
              {query ? "Search" : (current?.title ?? (page === "tasks" ? "To-dos" : "Meetings"))}
            </span>
          </div>
          <div className="row ml-auto">
            <Button variant="ghost" size="sm" title="Choose model" onClick={() => open("models")}>
              {local ? <HardDrive /> : <Cloud />}
              <span className="max-w-45 truncate">{modelLabel}</span>
              <ChevronDown />
            </Button>
            <Button size="sm" onClick={create}>
              <SquarePen />
              New note
            </Button>
          </div>
        </header>
        {rec ? (
          <div className="transport">
            <button className="row" onClick={() => view(rec.id, "notes")}>
              <i />
              {rec.paused ? "Paused" : "Recording"} · {rec.elapsed}
            </button>
            {Object.entries(rec.levels).map(([k, v]) => (
              <span className="row" key={k}>
                {k}
                <meter value={rec.paused ? 0 : Math.sqrt(v / 32768)} />
              </span>
            ))}
            <Button variant="ghost" size="sm" onClick={() => call("pause")}>
              {rec.paused ? <Play /> : <Pause />}
              {rec.paused ? "Resume" : "Pause"}
            </Button>
            <Button variant="danger" size="sm" onClick={() => call("stop")}>
              <Square />
              Stop
            </Button>
          </div>
        ) : (
          busy && (
            <div className="transport">
              <LoaderCircle className="animate-spin" />
              {status.busy}…
            </div>
          )
        )}
        <div className="min-h-0 grow overflow-auto" key={query ? "query" : selected || page}>
          <motion.article
            initial={{ opacity: 0, y: 5 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            {query || page === "home" ? (
              <>
                <h1>{query ? `Results for “${query}”` : "Meetings"}</h1>
                {dashboard && (
                  <div className="hero">
                    <div className="sky" />
                    <Orb />
                    <div className="relative z-1">
                      <h2>Start a meeting</h2>
                      <p>Record and transcribe on this device.</p>
                      <div className="row">
                        <Button disabled={!!rec} variant="cream" onClick={() => record()}>
                          <Mic />
                          Record
                        </Button>
                        <Button variant="glass" onClick={() => open("join")}>
                          <Link2 />
                          Join meeting
                        </Button>
                      </div>
                    </div>
                  </div>
                )}
                <div className="row mb-3 mt-8">
                  <h3 className="grow">{query ? `${displayed.length} results` : "Meeting library"}</h3>
                  <Button size="sm" variant="ghost" disabled={disabled} onClick={() => open("import")}>
                    <Upload />
                    Import
                  </Button>
                </div>
                {displayed.map((m) => (
                  <button className="meeting" key={m.id} onClick={() => view(m.id)}>
                    <span className="tile">
                      <AudioLines />
                    </span>
                    <span className="grow truncate text-left">{m.title}</span>
                    <small>{date(m)}</small>
                    <ChevronRight />
                  </button>
                ))}
                {!displayed.length && (
                  <div className="empty">
                    <div className="tile">
                      <FileText />
                    </div>
                    <h3>{query ? "No matching meetings" : "Your first meeting starts here"}</h3>
                    <p>
                      {query
                        ? "Try a different search."
                        : "Import past notes, transcripts or audio from Fellow, Granola, Otter and more."}
                    </p>
                    {!query && (
                      <Button onClick={() => open("import")} disabled={disabled}>
                        Import meetings
                        <ArrowRight />
                      </Button>
                    )}
                  </div>
                )}
              </>
            ) : page === "tasks" ? (
              <>
                <h1>To-dos</h1>
                <p className="mb-8">Open tasks and suggested follow-ups from your meetings.</p>
                {items.map((m) => tasks(m, true))}
                {!count && !items.some((m) => m.suggestions.length) && (
                  <div className="empty">
                    <CircleCheck />
                    You’re all caught up.
                  </div>
                )}
              </>
            ) : (
              current && (
                <>
                  <div className="row justify-between">
                    <small>{date(current)}</small>
                    <div className="row">
                      <Button
                        size="icon"
                        variant="ghost"
                        title="Open meeting folder"
                        onClick={() => call("folder", { id: selected })}
                      >
                        <FolderOpen />
                      </Button>
                      <Button size="sm" onClick={exportFile}>
                        <Download />
                        Export
                      </Button>
                      {!rec && (
                        <Button
                          variant="primary"
                          size="sm"
                          onClick={() => record()}
                          title="Start a separate recording"
                        >
                          <Mic />
                          New recording
                        </Button>
                      )}
                    </div>
                  </div>
                  <h1 className="group">
                    <button
                      className="text-left"
                      onClick={() => {
                        name(current.title);
                        open("rename");
                      }}
                    >
                      {current.title} <Pencil className="inline opacity-40 group-hover:opacity-100" />
                    </button>
                  </h1>
                  <div className="tabs">
                    {(Object.keys(tabs) as Tab[]).map((key) => (
                      <button
                        key={key}
                        className={tab === key ? "chosen" : ""}
                        onClick={() => {
                          show(key);
                          mark("");
                        }}
                      >
                        {tabs[key]}
                      </button>
                    ))}
                  </div>
                  {tab === "tasks" ? (
                    tasks(current)
                  ) : (
                    <div
                      className="editor"
                      onMouseUp={() => {
                        if (tab !== "notes") mark(window.getSelection()?.toString().trim() ?? "");
                      }}
                    >
                      {tab === "notes" ? (
                        <>
                          <div className="row mb-3">
                            <small className="grow">{saved}</small>
                            {rec?.id === selected && (
                              <Button
                                size="sm"
                                onClick={() => changeText(`${detail.notes}\n[${rec.elapsed}] `)}
                              >
                                Insert timestamp
                              </Button>
                            )}
                          </div>
                          <textarea
                            aria-label="My notes"
                            className="notes"
                            placeholder="Write notes, ideas, and follow-ups…"
                            value={detail.notes}
                            onSelect={(e) => {
                              const el = e.currentTarget;
                              mark(el.value.slice(el.selectionStart, el.selectionEnd));
                            }}
                            onChange={(e) => changeText(e.target.value)}
                          />
                        </>
                      ) : tab === "questions" ? (
                        <>
                          <form
                            className="row mb-7"
                            onSubmit={(e) => {
                              e.preventDefault();
                              void generate(question.trim());
                            }}
                          >
                            <input
                              placeholder="Ask a question about the transcript…"
                              value={question}
                              onChange={(e) => askText(e.target.value)}
                            />
                            <Button
                              variant="primary"
                              type="submit"
                              disabled={disabled || !detail.transcript || !question.trim()}
                            >
                              Ask Navi
                            </Button>
                          </form>
                          {!detail.transcript && <p>A transcript is required.</p>}
                          <Prose text={detail.questions} />
                        </>
                      ) : tab === "summary" ? (
                        <>
                          <Button
                            className="mb-5"
                            disabled={disabled || !detail.transcript}
                            variant="primary"
                            onClick={() => generate()}
                          >
                            <Sparkles />
                            {detail.summary ? "Regenerate" : "Summarize"}
                          </Button>
                          {!detail.transcript && !detail.summary && <p>A transcript is required.</p>}
                          <Prose text={detail.summary} />
                        </>
                      ) : (
                        <>
                          {tab === "transcript" && detail.media && (
                            <Button
                              size="sm"
                              className="mb-4"
                              disabled={disabled}
                              onClick={() => call("transcribe", { id: selected })}
                            >
                              Transcribe locally
                            </Button>
                          )}
                          {detail[tab] ? (
                            lines(detail[tab])
                          ) : (
                            <p>
                              {rec?.id === selected
                                ? "Transcription starts when recording stops."
                                : "No transcript available."}
                            </p>
                          )}
                        </>
                      )}
                      {selection && (
                        <Button
                          variant="primary"
                          className="fixed right-10 bottom-8"
                          onClick={() => startTask(selected, { ...emptyTask, text: selection })}
                        >
                          <Plus />
                          Make to-do
                        </Button>
                      )}
                    </div>
                  )}
                </>
              )
            )}
          </motion.article>
        </div>
      </main>
      {panel === "import" && (
        <ImportPanel
          close={close}
          select={async (id) => {
            await refresh();
            await view(id);
          }}
        />
      )}
      {panel === "join" && <JoinPanel close={close} active={!!rec} record={record} />}
      {panel === "models" && (
        <Models data={data} close={close} save={(choice) => setData({ ...data, choice })} />
      )}
      {panel === "settings" && <SettingsPanel data={data} close={close} change={change} />}
      {panel === "rename" && (
        <Modal title="Meeting title" close={close}>
          <form
            className="row"
            onSubmit={async (e) => {
              e.preventDefault();
              await call("rename", { id: selected, text: title.trim() });
              await refresh();
              close();
            }}
          >
            <input
              autoFocus
              placeholder="Meeting title"
              value={title}
              onChange={(e) => name(e.target.value)}
            />
            <Button type="submit" variant="primary" disabled={!title.trim()}>
              Save
            </Button>
          </form>
        </Modal>
      )}
      {panel === "task" && (
        <Modal title={task.key ? "Edit to-do" : "Add to-do"} close={close}>
          {(["text", "owner", "due"] as const).map((k) => (
            <label key={k}>
              {{ text: "Task", owner: "Owner", due: "Due date" }[k]}
              <input value={task[k]} onChange={(e) => edit({ ...task, [k]: e.target.value })} />
            </label>
          ))}
          <Button variant="primary" disabled={!task.text.trim()} onClick={() => saveTask(taskId, task)}>
            <Check />
            Save to-do
          </Button>
        </Modal>
      )}
      {notice && (
        <div className="toast" role="status">
          {notice}
          <button aria-label="Dismiss" onClick={() => notify("")}>
            <X />
          </button>
        </div>
      )}
    </div>
  );
}
function Prose({ text }: { text: string }) {
  return (
    <div className="prose">
      <Markdown skipHtml disallowedElements={["img", "a"]} unwrapDisallowed>
        {text}
      </Markdown>
    </div>
  );
}
const floating = location.hash === "#companion";
document.body.classList.toggle("floating", floating);
createRoot(document.getElementById("root")!).render(floating ? <Companion /> : <Main />);
