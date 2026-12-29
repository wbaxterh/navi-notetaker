#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
use serde_json::Value;
use std::{
    io::{BufRead, BufReader, Write},
    process::{Child, ChildStdin, ChildStdout, Command, Stdio},
    sync::{Arc, Mutex},
};
use tauri::{Manager, WindowEvent};

struct Engine {
    child: Child,
    input: ChildStdin,
    output: BufReader<ChildStdout>,
}
type Service = Arc<Mutex<Option<Engine>>>;

impl Engine {
    fn start(app: &tauri::AppHandle) -> Result<Self, String> {
        let mut cmd = if cfg!(debug_assertions) {
            let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
                .parent()
                .unwrap();
            let python = if cfg!(windows) {
                ".venv/Scripts/python.exe"
            } else {
                ".venv/bin/python"
            };
            let mut c = Command::new(root.join(python));
            c.arg(root.join("bridge.py"));
            c
        } else {
            let engine = app
                .path()
                .resource_dir()
                .map_err(|e| e.to_string())?
                .join("engine/navi-engine")
                .join(format!("navi-engine{}", std::env::consts::EXE_SUFFIX));
            Command::new(engine)
        };
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            cmd.creation_flags(0x08000000);
        }
        let mut child = cmd
            .env("PYTHONUTF8", "1")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .map_err(|e| format!("Cannot launch Navi engine: {e}"))?;
        Ok(Self {
            input: child.stdin.take().unwrap(),
            output: BufReader::new(child.stdout.take().unwrap()),
            child,
        })
    }
    fn call(&mut self, request: Value) -> Result<Value, String> {
        writeln!(self.input, "{request}").map_err(|e| e.to_string())?;
        let mut line = String::new();
        self.output
            .read_line(&mut line)
            .map_err(|e| e.to_string())?;
        let mut response: Value =
            serde_json::from_str(&line).map_err(|_| "Engine stopped. Restart Navi.")?;
        if let Some(error) = response["error"].as_str() {
            return Err(error.into());
        }
        Ok(response["data"].take())
    }
}

impl Drop for Engine {
    fn drop(&mut self) {
        let _ = writeln!(self.input, "{{\"op\":\"quit\"}}");
        let _ = self.child.wait();
    }
}

#[tauri::command]
async fn request(
    app: tauri::AppHandle,
    window: tauri::WebviewWindow,
    payload: Value,
) -> Result<Value, String> {
    if window.label() != "main" {
        return Err("Main window only".into());
    }
    let state = app.state::<Service>().inner().clone();
    tauri::async_runtime::spawn_blocking(move || {
        let mut service = state.lock().map_err(|_| "Engine unavailable")?;
        if service.is_none() {
            *service = Some(Engine::start(&app)?);
        }
        service.as_mut().unwrap().call(payload)
    })
    .await
    .map_err(|e| e.to_string())?
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(Service::default())
        .invoke_handler(tauri::generate_handler![request])
        .on_window_event(|window, event| {
            if window.label() == "main" && matches!(event, WindowEvent::Destroyed) {
                if let Ok(mut service) = window.state::<Service>().lock() {
                    service.take();
                }
                window.app_handle().exit(0);
            }
        })
        .run(tauri::generate_context!())
        .expect("Failed to launch Navi");
}
