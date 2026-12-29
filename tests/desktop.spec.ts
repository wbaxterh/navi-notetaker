import { test, expect } from "@playwright/test";
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

test("real engine: edit, import, accept a task and search", async ({ page }) => {
  const root = mkdtempSync(join(tmpdir(), "navi-test-"));
  const python =
    process.env.NAVI_TEST_PYTHON ??
    (process.platform === "win32" ? ".venv/Scripts/python.exe" : ".venv/bin/python");
  const child = spawn(python, ["bridge.py"], {
    env: { ...process.env, HOME: root, LOCALAPPDATA: root, XDG_DATA_HOME: root, PYTHONUTF8: "1" },
  });
  const pending: ((r: unknown) => void)[] = [];
  const done = new Promise<void>((resolve) => child.on("close", () => resolve()));
  createInterface({ input: child.stdout }).on("line", (line) => pending.shift()?.(JSON.parse(line)));
  try {
    await page.exposeFunction(
      "rpc",
      (payload: unknown) =>
        new Promise((resolve) => {
          pending.push(resolve);
          child.stdin.write(JSON.stringify(payload) + "\n");
        }),
    );
    await page.addInitScript(() => {
      const w = window as any;
      w.pywebview = {
        api: {
          request: async (payload: unknown) => {
            const r = await w.rpc(payload);
            if (r.error) throw Error(r.error);
            return r.data;
          },
          companion: () => {},
          confirm: () => true,
        },
      };
    });
    await page.goto("/");
    const click = (name: string) => page.getByRole("button", { name, exact: true }).first().click();
    await click("New note");
    await page.getByPlaceholder("Meeting title").fill("Product sync");
    await click("Save");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await page.getByLabel("My notes").fill("Wind tunnel");
    await expect(page.getByLabel("My notes")).toHaveValue("Wind tunnel");
    await click("Meetings");
    await click("Import");
    await page.getByRole("combobox").selectOption("Transcript");
    await page.getByLabel("Meeting text").fill("[00:23] Sam: I will ship the prototype.");
    await page.getByPlaceholder("Title (optional)").fill("Prototype");
    await click("Import pasted text");
    await expect(page.getByRole("heading", { name: "Prototype" })).toBeVisible();
    await click("To-dos");
    await click("Add");
    await expect(page.getByRole("button", { name: "Complete" })).toBeVisible();
    await page.getByPlaceholder("Search meetings").fill("wind tunnel");
    const hit = page.locator(".meeting").filter({ hasText: "Product sync" });
    await expect(hit).toBeVisible();
    await hit.click();
    await expect(page.getByLabel("My notes")).toHaveValue("Wind tunnel");
  } finally {
    await page.close();
    child.stdin.end();
    await done;
    rmSync(root, { recursive: true, force: true });
  }
});
