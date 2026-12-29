import { invoke, isTauri } from "@tauri-apps/api/core";
import { getCurrentWindow, Window, PhysicalPosition, availableMonitors } from "@tauri-apps/api/window";
import { emitTo, listen } from "@tauri-apps/api/event";
import { confirm, open, save } from "@tauri-apps/plugin-dialog";

export type Settings = {
  mic: boolean;
  auto: boolean;
  watch: boolean;
  monitor: string;
  floating: boolean;
  style: string;
  tips: boolean;
};
export type Choice = [string, string, string];
export type Task = { key?: string; text: string; owner: string; due: string; done: boolean };
export type Meeting = { id: string; date: number; title: string; tasks: Task[]; suggestions: string[] };
export type Data = {
  platform: string;
  settings: Settings;
  choice: Choice;
  items: Meeting[];
  providers: Record<string, [string, string]>;
  options: Record<string, string[]>;
};
export type Detail = {
  notes: string;
  summary: string;
  transcript: string;
  highlights: string;
  questions: string;
  media: boolean;
};
export type Status = {
  busy: string;
  recording?: { id: string; elapsed: string; paused: boolean; levels: Record<string, number> };
  failure?: string;
  finished?: {
    label: string;
    id: string;
    value?: { id: string; count: number; skipped: number; errors: string[] };
  };
};
export type Sprite = Pick<Settings, "floating" | "style" | "tips"> & { label: string; count: number };
type Host = {
  request: (payload: object) => Promise<unknown>;
  files: (mode: string) => Promise<string[] | null>;
  confirm: (text: string) => Promise<boolean>;
  focus: (page: string) => Promise<void>;
  companion: (data: Sprite) => Promise<void>;
  finish: () => void;
};
declare global {
  interface Window {
    pywebview?: { api: Host };
    receive?: (data: Sprite) => void;
    navigate?: (page: string) => void;
    closeNavi?: () => void;
  }
}
const tauri = isTauri();
export const ready =
  tauri || window.pywebview?.api
    ? Promise.resolve()
    : new Promise<void>((resolve) =>
        window.addEventListener("pywebviewready", () => resolve(), { once: true }),
      );
const host = () => window.pywebview!.api;
export async function call<T = void>(op: string, params: object = {}): Promise<T> {
  await ready;
  const payload = { op, ...params };
  return (tauri ? invoke("request", { payload }) : host().request(payload)) as Promise<T>;
}
export function ask(text: string) {
  return tauri ? confirm(text, { title: "Navi" }) : host().confirm(text);
}
export async function files(mode: "export" | "notes" | "media") {
  if (!tauri) return (await host().files(mode)) ?? [];
  const notes = mode === "notes";
  const result =
    mode === "export"
      ? await save({ defaultPath: "Recap.md", filters: [{ name: "Markdown", extensions: ["md"] }] })
      : await open({
          multiple: notes,
          filters: [
            {
              name: notes ? "Meeting exports" : "Recordings",
              extensions: (notes ? "csv md txt docx srt vtt" : "wav mp3 mp4 m4a webm ogg flac mkv mov").split(
                " ",
              ),
            },
          ],
        });
  return result ? (Array.isArray(result) ? result : [result]) : [];
}
export async function companion(data: Sprite) {
  await ready;
  if (!tauri) return host().companion(data);
  const win = await Window.getByLabel("companion");
  if (!win) return;
  await emitTo("companion", "state", data);
  if (data.floating) await win.show();
  else await win.hide();
}
export async function focus(page: string) {
  if (!tauri) return host().focus(page);
  const win = await Window.getByLabel("main");
  await win?.unminimize();
  await win?.show();
  await win?.setFocus();
  await emitTo("main", "navigate", page);
}
export function drag() {
  if (tauri) void getCurrentWindow().startDragging();
}
export async function listenHost() {
  await ready;
  if (!tauri) return;
  if (location.hash === "#companion") {
    const win = getCurrentWindow();
    await listen<Sprite>("state", (e) => window.receive?.(e.payload));
    await emitTo("main", "navigate", "sync");
    const saved = localStorage.getItem("companion-position");
    if (saved) {
      const [x, y] = JSON.parse(saved);
      const visible = (await availableMonitors()).some(
        ({ position: p, size: s }) =>
          x >= p.x && x + 100 < p.x + s.width && y >= p.y && y + 100 < p.y + s.height,
      );
      if (visible) await win.setPosition(new PhysicalPosition(x, y));
    }
    await win.onMoved(({ payload }) =>
      localStorage.setItem("companion-position", JSON.stringify([payload.x, payload.y])),
    );
  } else {
    await listen<string>("navigate", (e) => window.navigate?.(e.payload));
    await getCurrentWindow().onCloseRequested((e) => {
      if (window.closeNavi) {
        e.preventDefault();
        window.closeNavi();
      }
    });
  }
}
export function finish() {
  if (tauri) void getCurrentWindow().destroy();
  else host().finish();
}
