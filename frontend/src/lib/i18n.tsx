"use client";
// Three-language switch for the WHOLE site: Urdu script (default), Roman Urdu, English.
// UI texts live in dictionary.ts; text that comes from the API already carries all 3 languages.
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import type { Lang, Tri } from "./types";
import { DICT } from "./dictionary";

type Ctx = { lang: Lang; setLang: (l: Lang) => void; t: (key: keyof typeof DICT) => string; pick: (x: Tri) => string };
const I18n = createContext<Ctx>(null as unknown as Ctx);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>("ur");

  useEffect(() => {
    // "ro" used to be on the top switch; it now lives in the result's "Read in" picker, so fall back to Urdu.
    try { const s = localStorage.getItem("sn-lang") as Lang | null; if (s) setLangState(s === "ro" ? "ur" : s); } catch {}
  }, []);

  useEffect(() => {
    // Urdu script flips the layout to right-to-left; Roman and English read left-to-right.
    document.documentElement.dir = lang === "ur" ? "rtl" : "ltr";
    document.documentElement.lang = lang === "ur" ? "ur" : lang === "ro" ? "ur-Latn" : "en";
    document.body.dataset.lang = lang;     // CSS switches fonts/line-height by this attribute
  }, [lang]);

  const setLang = (l: Lang) => { setLangState(l); try { localStorage.setItem("sn-lang", l); } catch {} };
  const t = (key: keyof typeof DICT) => DICT[key][lang];
  const pick = (x: Tri) => x[lang] || x.en || x.ur;
  return <I18n.Provider value={{ lang, setLang, t, pick }}>{children}</I18n.Provider>;
}

export const useI18n = () => useContext(I18n);
