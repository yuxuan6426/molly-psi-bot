// Keep month-close progress human-readable. Other actions use the native labels.
export type StoreToolStage = "data" | "workspace" | "browser" | "compute" | "collab";
export interface StoreToolMeta {
  stage: StoreToolStage;
  runningLabel: string;
  doneLabel: string;
  shortTag: string;
  paramHint?: string;
}
export function describeStoreTool(name: string, _input?: string): StoreToolMeta | null {
  const op = name.split(/__|:/).at(-1);
  if (op === "check_month") return { stage: "data", shortTag: "核对", runningLabel: "正在核对本月资料", doneLabel: "资料已核对" };
  if (op === "draft_month") return { stage: "workspace", shortTag: "月结", runningLabel: "正在核算月结草稿", doneLabel: "核算结束，请检查结果" };
  return null;
}
