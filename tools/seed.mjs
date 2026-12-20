import assert from "node:assert/strict";
import path from "node:path";
const base =
  "http://127.0.0.1:" + (process.env.OMB_PORT || "18833") + "/api";
async function api(url, body, method = "POST") {
  const r = await fetch(
    base + url,
    body
      ? {
          method,
          headers: { "content-type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await r.json();
  if (!r.ok)
    throw Error([url, r.status, String(data.error).slice(0, 230)].join(" "));
  return data;
}
const policy = await api("/store/runtime-policy");
assert.equal(policy.brand.name, "茉莉奶白门店月结助手");
assert(policy.builtInBrowserEnabled);
const cwd = path.resolve(import.meta.dirname, "../.local/work");
const bots = async () => (await api("/bots?messages=0")).bots;
const all = await bots();
const name = "茉莉助手";
assert(all.every((b) => b.defaultBot || b.name === name));
if (!all.some((b) => b.name === name)) {
  await api(
    "/config",
    {
      onboarding: {
        completedAt: new Date().toISOString(),
        version: 99,
        reelSeen: true,
        hintsSeen: ["met-chief-v1", "onboarding-cloud-v1"],
      },
      features: { browser: true },
    },
    "PUT",
  );
  await api("/bots", {
    name,
    section: "茉莉奶白",
    title: "门店月结助手",
    description: "核对订货、盘点和营收，准备月结草稿。",
    modelSelection: all.find((b) => b.defaultBot)?.modelSelection,
    useDefaults: false,
    settings: {
      cwd,
      color: "cyan",
      mascotBody: "cursor",
      computer: "browser",
      browser: true,
      approvalMode: "ask",
      soul: "你是茉莉奶白的门店助手，负责日常资料、订货、盘点、营收核对和月结。只根据真实回执报告进度。使用中文，主动说明缺失资料和下一步。请勿推测数据或代替负责人确认定稿。",
    },
  });
}
for (const b of await bots()) {
  if (
    b.name === name &&
    !b.toolScope?.deny?.includes("mcp:agents:propose_profile")
  ) {
    await api(
      "/bots/" + b.id,
      {
        toolScope: {
          ...b.toolScope,
          deny: [...(b.toolScope?.deny ?? []), "mcp:agents:propose_profile"],
        },
      },
      "PATCH",
    );
  }
  if (b.defaultBot && !b.sidebarHidden)
    await api(
      "/bots/" + b.id,
      { welcomed: true, sidebarHidden: true },
      "PATCH",
    );
}
const active = (await bots()).filter((b) => !b.sidebarHidden);
assert.equal(active.length, 1);
assert.equal(active[0].name, name);
assert(active[0].toolScope?.deny?.includes("mcp:agents:propose_profile"));
assert.equal(active[0].cwd, cwd);
assert.equal(active[0].computer, "browser");
console.log("茉莉助手已就绪");
