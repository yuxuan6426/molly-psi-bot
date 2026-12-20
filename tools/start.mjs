import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createServer } from "node:net";
import { strict as assert } from "node:assert";
const here = path.dirname(fileURLToPath(import.meta.url));
const base = path.resolve(here, "..");
const app = path.join(base, "app");
const local = path.join(base, ".local");
const data = path.join(local, "data"), work = path.join(local, "work");
const runtime = path.join(base, "runtime");
const backend = Number(process.env.OMB_PORT || 18833), port = Number(process.env.OMB_UI_PORT || 18832);
assert(backend !== port && [backend, port].every(n => Number.isInteger(n) && n >= 1024 && n <= 65535));
for (const number of [backend, port])
  await new Promise((yes, no) => {
    const s = createServer();
    s.on("error", no);
    s.listen(number, "127.0.0.1", () => s.close(yes));
  });
for (const dir of [data, work]) fs.mkdirSync(dir, { recursive: true });
assert(fs.existsSync(path.join(runtime, "app/ledger.py")));
const env = Object.fromEntries(
  Object.entries(process.env).filter(([key]) =>
    /^(systemroot|windir|comspec|tmp|temp|userprofile|homedrive|homepath|localappdata|appdata|programdata|programfiles.*|pathext|path|username|computername|allusersprofile|processor_architecture|number_of_processors|https?_proxy|no_proxy|lang|playwright_.*)$/i.test(
      key,
    ),
  ),
);
Object.assign(env, {
  OMB_PORT: String(backend),
  OMB_UI_PORT: String(port),
  OMB_DATA_DIR: data,
  OMB_DEV_TRUST_LOCAL_BROWSER: "1",
  OMB_SKILLS_DIR: path.join(app, "skills"),
  STORE_FOLDER: work,
  PSI_RUNTIME: runtime,
  PSI_RUNNER: path.join(runtime, "native/month.py"),
  PSI_PYTHON: path.join(base, ".venv/Scripts/python.exe"),
});
const webEnv = { ...env };
const children = [];
function start(args, file, variables) {
  const log = fs.openSync(path.join(local, file + ".log"), "a");
  const child = spawn(process.execPath, args, {
    cwd: app,
    env: variables,
    windowsHide: true,
    stdio: ["ignore", log, log],
  });
  fs.closeSync(log);
  children.push(child);
  child.once("exit", (code) => {
    console.log(file, "exit", code);
    stop(code || 0);
  });
}
let stopping = false;
function stop(n) {
  if (process.connected) process.disconnect();
  if (stopping) return;
  stopping = true;
  for (const c of children) if (c.exitCode === null) c.kill();
  process.exitCode = n;
}
process.on("message", m => { if (m === "stop") stop(0); });
for (const sig of ["SIGINT", "SIGTERM", "disconnect"]) process.on(sig, () => stop(0));
start(
  [
    "--experimental-strip-types",
    "server/openmausbot.ts",
    "serve",
    "--port",
    String(backend),
    "--data-dir",
    data,
    "--no-pair",
    "--no-open",
  ],
  "server",
  env,
);
start(
  ["node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--strictPort"],
  "web",
  webEnv,
);
console.log(
  "Molly Web",
  port,
  backend,
  children.map((c) => c.pid),
);

// Seed only the new checkout. Subsequent launches keep the local assistant settings.
try {
  const stamp = path.join(data, ".first-run");
  if (!fs.existsSync(stamp)) {
    let ready = false;
    for (let n = 0; !stopping && n < 150; n++) {
      try {
        const res = await fetch("http://127.0.0.1:" + backend + "/api/health", {signal: AbortSignal.timeout(1500)});
        if (res.ok) { ready = true; break; }
      } catch {}
      await new Promise(r => setTimeout(r, 500));
    }
    if (!ready) throw new Error("Backend unavailable. See .local/server.log");
    await import("./seed.mjs");
    fs.writeFileSync(stamp, "ok", {flag:"wx"});
  }
  console.log("http://127.0.0.1:" + port + "/");
} catch(e) { console.error(e.message); stop(1); }
