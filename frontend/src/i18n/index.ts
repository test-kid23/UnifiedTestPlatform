import type { Locale as AntdLocale } from "antd/es/locale";
import enUS from "./en-US.json";
import zhCN from "./zh-CN.json";

export type Locale = "zh-CN" | "en-US";

export const messages: Record<Locale, Record<string, string>> = {
  "zh-CN": zhCN,
  "en-US": enUS,
};

export const antdLocales: Record<Locale, () => Promise<{ default: AntdLocale }>> = {
  "zh-CN": () => import("antd/locale/zh_CN"),
  "en-US": () => import("antd/locale/en_US"),
};

const STORAGE_KEY = "utp-locale";

export function getSavedLocale(): Locale {
  const saved = localStorage.getItem(STORAGE_KEY);
  if (saved === "en-US" || saved === "zh-CN") return saved;
  return "zh-CN";
}

export function saveLocale(locale: Locale): void {
  localStorage.setItem(STORAGE_KEY, locale);
}
