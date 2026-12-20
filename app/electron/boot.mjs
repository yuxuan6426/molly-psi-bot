import { app } from "electron";
import fs from "node:fs";
import path from "node:path";
app.setName("茉莉奶白门店月结助手");
app.setAppUserModelId("com.ascbot.mollypsibot.native");
const home = path.join(app.getPath("appData"), "MollyStore");
const work = path.join(app.getPath("documents"), "茉莉奶白工作区");
const data = path.join(home, "data");
const runtime = path.join(process.resourcesPath, "runtime");
for (const d of [home, data, work]) fs.mkdirSync(d, { recursive: true });
app.setPath("userData", home);
const seed = (file, value) => {
  if (!fs.existsSync(file))
    fs.writeFileSync(file, JSON.stringify(value), { flag: "wx" });
};
seed(path.join(home, "desktop-prefs.json"), {
  language: "zh",
  analytics: false,
  seen: [
    "whats-new-2026-11",
    "boat-credit-2026-11",
    "grok-move-2026-11",
    "modelgo-offer-2026-11",
    "teams-2026-11b",
    "whats-new-2026-11b",
  ],
});
seed(path.join(data, "config.json"), {
  language: "zh",
  features: { browser: true },
  onboarding: {
    completedAt: new Date().toISOString(),
    version: 99,
    reelSeen: true,
    hintsSeen: ["met-chief-v1", "onboarding-cloud-v1"],
  },
});
Object.assign(process.env, {
  MOLLY_DESKTOP: "1",
  OMB_DATA_DIR: data,
  STORE_FOLDER: work,
  PSI_RUNTIME: runtime,
  PSI_PYTHON: path.join(runtime, "office/program/python.exe"),
  PSI_RUNNER: path.join(runtime, "native/month.py"),
});
await import("./main.mjs");
