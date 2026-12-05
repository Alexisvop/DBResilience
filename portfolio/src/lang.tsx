import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { dict, type Dict, type Lang } from "./i18n";

type Ctx = { lang: Lang; t: Dict; setLang: (l: Lang) => void };
const LangContext = createContext<Ctx | null>(null);

function initialLang(): Lang {
  const q = new URLSearchParams(window.location.search).get("lang");
  if (q === "en" || q === "es") return q;
  try {
    const saved = window.localStorage.getItem("dbr-lang");
    if (saved === "en" || saved === "es") return saved;
  } catch {
    /* storage may be blocked; fall through */
  }
  return navigator.language.toLowerCase().startsWith("es") ? "es" : "en";
}

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(initialLang);
  useEffect(() => {
    document.documentElement.lang = lang;
    document.title =
      lang === "es"
        ? "DBResilience: diecisiete afirmaciones sobre PostgreSQL y su evidencia"
        : "DBResilience: seventeen claims about PostgreSQL and their evidence";
  }, [lang]);
  const setLang = useCallback((l: Lang) => {
    setLangState(l);
    try {
      window.localStorage.setItem("dbr-lang", l);
    } catch {
      /* ignore */
    }
  }, []);
  const value = useMemo(() => ({ lang, t: dict[lang], setLang }), [lang, setLang]);
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>;
}

export function useLang(): Ctx {
  const ctx = useContext(LangContext);
  if (!ctx) throw new Error("useLang outside LangProvider");
  return ctx;
}
