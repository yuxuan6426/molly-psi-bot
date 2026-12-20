export const STORE_PRODUCT_MODE = true;
export const STORE_BRAND_NAME = "茉莉奶白门店月结助手";
export const STORE_VERSION_LABEL = "2.0.0-web";
export const STORE_TAGLINE = "订货、盘点、营收核对与月结";
export const STORE_BROWSER_ENABLED = true;
export const STORE_HIDE_SPONSORS = true;

export const STORE_ALLOWED_SETTINGS_PAGES = new Set(["ai", "desktops", "appearance", "app"]);

/** In product mode, expose only local / domestic OpenAI-compatible model endpoints across settings and pickers. */
export function isStoreAllowedInstance(instance: { driverKind: string }): boolean {
  return !STORE_PRODUCT_MODE || instance.driverKind === "openai-compat";
}
