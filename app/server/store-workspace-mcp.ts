// Web folder adapter. Use OpenMausBot's original four file operations only
// within the selected store folder. Never mount localComputer for Web access.
import { spawn } from "node:child_process";
import { createInterface } from "node:readline";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";
import { lstatSync, realpathSync } from "node:fs";
import { HOST_FILE_TOOLS, hostFileRelay } from "./host-file-tools.ts";

const WORKSPACE_ROOT = realpathSync(process.env.STORE_FOLDER!);
const relay = hostFileRelay(WORKSPACE_ROOT);
const descriptions = {
  list_files: "列出本店工作文件夹下的文件。省略路径时查看根目录。",
  read_file: "读取本店工作文件夹中的文本。对账请用月结工具。",
  write_file:
    "创建工作文件夹中的文本或表格，只支持 md、txt、csv、json。收到成功回执后文件会自动展示。",
  make_folder: "在本店工作文件夹创建子目录，如 2026-11。",
};
const TOOLS = [
  ...HOST_FILE_TOOLS.map(({ name, inputSchema }) => ({
    name,
    description: descriptions[name],
    inputSchema: {
      ...inputSchema,
      properties: {
        path: { type: "string", description: "相对于本店工作文件夹的路径" },
        ...(name === "write_file"
          ? {
              content: inputSchema.properties.content,
              overwrite: inputSchema.properties.overwrite,
            }
          : {}),
      },
    },
  })),
  ...["check_month", "draft_month"].map((name) => ({
    name,
    description:
      name === "check_month"
        ? "核对门店工作文件夹内指定月份的资料和缺口"
        : "按月复算。确认及更正只接受本轮负责人的原话，不能由模型代为确认",
    inputSchema: {
      type: "object",
      properties: { period: { type: "string", description: "账期 YYYY-MM" } },
      required: ["period"],
      additionalProperties: false,
    },
  })),
];
function month(name: string, args: Record<string, unknown>): Promise<string> {
  const period = String(args.period ?? "");
  const pinned = JSON.parse(process.env.STORE_REQUEST || "{}").period;
  if (pinned && period !== pinned) throw Error("请核对本轮指定的月份");
  if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(period))
    throw Error("请指定有效账期 YYYY-MM");
  return new Promise((ok, fail) => {
    const sub = spawn(
      process.env.PSI_PYTHON!,
      [
        "-I",
        "-B",
        "-X",
        "utf8",
        process.env.PSI_RUNNER!,
        WORKSPACE_ROOT,
        period,
        name,
      ],
      {
        env: {
          SystemRoot: process.env.SystemRoot,
          TEMP: process.env.TEMP,
          TMP: process.env.TMP,
          USERPROFILE: process.env.USERPROFILE,
          PSI_RUNTIME: process.env.PSI_RUNTIME,
          PATH:
            dirname(process.env.PSI_PYTHON!) +
            ";" +
            process.env.SystemRoot +
            "\\System32",
        },
        windowsHide: true,
        stdio: ["pipe", "pipe", "pipe"],
        timeout: 210000,
      },
    );
    const request = JSON.parse(process.env.STORE_REQUEST || "{}");
    sub.stdin.on("error", () => {});
    sub.stdin.end(JSON.stringify(request));
    sub.stdout.setEncoding("utf8");
    let result = "";
    sub.stdout.on("data", (b) => (result += b.toString()));
    sub.stderr.resume();
    sub.on("error", fail);
    sub.on("close", (code) =>
      code === 0
        ? ok(result.trim())
        : fail(Error(result.trim() || "门店引擎未完成，请检查输入和运行时")),
    );
  });
}
function inFolder(value: unknown) {
  if (typeof value !== "string" || /[\x00-\x1f]/.test(value))
    throw Error("请指定本店文件名");
  const target = resolve(WORKSPACE_ROOT, value || ".");
  const rel = relative(WORKSPACE_ROOT, target);
  if (isAbsolute(rel) || rel.startsWith(".."))
    throw Error("仅允许访问本店工作文件夹");
  let part = WORKSPACE_ROOT;
  for (const n of rel.split(sep).filter(Boolean)) {
    if (
      /^[.]|[:*?"<>|]|[. ]$|^(con|com\d+|lpt\d+|prn|aux|nul)(\.|$)|^(credentials|passwords)(\.|$)|\.(pem|key|pfx|p12)$/i.test(
        n,
      )
    )
      throw Error("该路径不可用");
    part = join(part, n);
    try {
      const stat = lstatSync(part);
      if (
        stat.isSymbolicLink() ||
        realpathSync(part).toLowerCase() !== part.toLowerCase() ||
        (!stat.isDirectory() && stat.nlink > 1)
      )
        throw Error("请使用本店内的普通文件和目录");
    } catch (e) {
      if ((e as NodeJS.ErrnoException).code !== "ENOENT") throw e;
    }
  }
  return { target, rel: rel.split(sep).join("/") };
}
const say = (text: string, isError = false) => ({
  content: [{ type: "text", text }],
  ...(isError ? { isError: true } : {}),
});
async function call(name: string, args: Record<string, unknown>) {
  if (name === "check_month" || name === "draft_month")
    return say(await month(name, args));
  const { target, rel } = inFolder(
    args.path ?? (name === "list_files" ? "" : undefined),
  );
  if (
    name === "write_file" &&
    (!/\.(md|txt|csv|json)$/i.test(rel) ||
      typeof args.content !== "string" ||
      Buffer.byteLength(args.content) > 4 * 1024 ** 2)
  )
    throw Error("请使用 4 MB 以内的文本、笔记或表格");
  if (name === "read_file" && !/\.(md|txt|csv|json|tsv)$/i.test(rel))
    throw Error("请用核对或月结功能处理原始单据");
  const result = await relay({
    name,
    arguments: {
      path: target,
      content: args.content,
      overwrite: args.overwrite === true,
    },
  });
  if (!result) throw Error("不支持此操作");
  if (result.isError)
    throw Error(
      result.content[0]?.text.includes("already exists")
        ? "文件已存在。请确认是否替换。"
        : "未能操作文件，请检查文件名和权限。",
    );
  if (name === "write_file")
    return say(JSON.stringify({ relative: rel, saved: true }));
  if (name === "make_folder") return say(JSON.stringify({ folder: rel }));
  const text = result.content[0].text;
  const content = text.slice(text.indexOf("\n") + 1);
  if (name === "list_files")
    return say(
      content
        .split("\n")
        .filter((s) => !/^link\s|^\w+\s+\./.test(s))
        .join("\n") || "目录为空",
    );
  return say(content.slice(0, 128 * 1024));
}
const send = (data: unknown) =>
  process.stdout.write(JSON.stringify(data) + "\n");
createInterface({ input: process.stdin, crlfDelay: Infinity }).on(
  "line",
  async (line) => {
    let req;
    try {
      req = JSON.parse(line);
    } catch {
      return;
    }
    if (req?.id === undefined) return;
    const response = { jsonrpc: "2.0", id: req.id };
    if (req.method === "initialize")
      return send({
        ...response,
        result: {
          protocolVersion: "2024-11-05",
          capabilities: { tools: {} },
          serverInfo: { name: "store", version: "1.0.0" },
        },
      });
    if (req.method === "tools/list")
      return send({ ...response, result: { tools: TOOLS } });
    if (req.method !== "tools/call")
      return send({
        ...response,
        error: { code: -32601, message: "Method not found" },
      });
    try {
      send({
        ...response,
        result: await call(req.params.name, req.params.arguments ?? {}),
      });
    } catch (e) {
      send({
        ...response,
        result: say(
          e instanceof Error && !("code" in e)
            ? e.message
            : "处理失败，请检查工作文件夹。",
          true,
        ),
      });
    }
  },
);
