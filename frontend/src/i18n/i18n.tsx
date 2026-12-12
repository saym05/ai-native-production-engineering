import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { en, kk, plurals, ru, type Key, type Plural } from "./messages";

export const LANGS = ["ru", "kk", "en"] as const;
export type Lang = (typeof LANGS)[number];
export type { Key };

export const LANG_STORAGE_KEY = "turaq.lang";
export const LOCALES: Record<Lang, string> = { en: "en-GB", ru: "ru-RU", kk: "kk-KZ" };
const DICTIONARIES: Record<Lang, Record<Key, string>> = { en, ru, kk };

function isLang(value: unknown): value is Lang {
  return LANGS.includes(value as Lang);
}

/** The stored choice wins, then the browser's languages, then Russian. */
export function detectLang(stored: string | null, preferred: readonly string[]): Lang {
  if (isLang(stored)) return stored;
  for (const tag of preferred) {
    const base = tag.slice(0, 2).toLowerCase();
    if (isLang(base)) return base;
  }
  return "ru";
}

type Params = Record<string, string | number>;

function fill(template: string, params: Params): string {
  return template.replace(/\{(\w+)\}/g, (all, name: string) => String(params[name] ?? all));
}

export type Translate = (key: Key, params?: Params) => string;

export function translator(lang: Lang): Translate {
  return (key, params = {}) => fill(DICTIONARIES[lang][key], params);
}

export function plural(lang: Lang, name: keyof typeof plurals, n: number): string {
  const forms: Plural = plurals[name][lang];
  const rule = new Intl.PluralRules(lang).select(n);
  return fill(forms[rule] ?? forms.other, { n });
}

type I18n = { lang: Lang; setLang: (lang: Lang) => void; t: Translate };

// Components rendered without a provider (unit tests) get English.
const I18nContext = createContext<I18n>({
  lang: "en",
  setLang: () => undefined,
  t: translator("en"),
});

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setState] = useState<Lang>(() =>
    detectLang(localStorage.getItem(LANG_STORAGE_KEY), navigator.languages),
  );

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  // Only an explicit choice is stored.
  const setLang = useCallback((next: Lang) => {
    localStorage.setItem(LANG_STORAGE_KEY, next);
    setState(next);
  }, []);

  const value = useMemo(() => ({ lang, setLang, t: translator(lang) }), [lang, setLang]);
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  return useContext(I18nContext);
}
