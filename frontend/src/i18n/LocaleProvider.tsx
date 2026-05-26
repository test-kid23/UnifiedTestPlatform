import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { IntlProvider } from "react-intl";
import { ConfigProvider } from "antd";
import type { ReactNode } from "react";
import { type Locale, messages, antdLocales, getSavedLocale, saveLocale } from "./index";
import type { Locale as AntdLocale } from "antd/es/locale";
import { themeConfig } from "../styles/theme";

interface LocaleContextValue {
  locale: Locale;
  setLocale: (locale: Locale) => void;
  toggleLocale: () => void;
}

const LocaleContext = createContext<LocaleContextValue>({
  locale: "zh-CN",
  setLocale: () => {},
  toggleLocale: () => {},
});

export function useLocale(): LocaleContextValue {
  return useContext(LocaleContext);
}

export function LocaleProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>(getSavedLocale);
  const [antdLocale, setAntdLocale] = useState<AntdLocale | null>(null);

  useEffect(() => {
    let cancelled = false;
    antdLocales[locale]().then((mod) => {
      if (!cancelled) setAntdLocale(mod.default);
    });
    return () => {
      cancelled = true;
    };
  }, [locale]);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    saveLocale(next);
  }, []);

  const toggleLocale = useCallback(() => {
    setLocaleState((prev) => {
      const next: Locale = prev === "zh-CN" ? "en-US" : "zh-CN";
      saveLocale(next);
      return next;
    });
  }, []);

  if (!antdLocale) return null;

  return (
    <LocaleContext.Provider value={{ locale, setLocale, toggleLocale }}>
      <IntlProvider locale={locale} messages={messages[locale]} defaultLocale="zh-CN">
        <ConfigProvider theme={themeConfig} locale={antdLocale}>{children}</ConfigProvider>
      </IntlProvider>
    </LocaleContext.Provider>
  );
}
