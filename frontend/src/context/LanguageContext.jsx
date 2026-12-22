import React, { createContext, useContext, useState } from "react";
import en from "../translations/en";
import te from "../translations/te";
import hi from "../translations/hi";

const DICTS = { en, te, hi };

const LanguageContext = createContext({
  lang: "en",
  setLang: () => {},
  t: (path) => path,
  tStatus: (s) => s,
});

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState(() => localStorage.getItem("eca_lang") || "en");

  const setLang = (nextLang) => {
    const valid = DICTS[nextLang] ? nextLang : "en";
    localStorage.setItem("eca_lang", valid);
    setLangState(valid);
  };

  const t = (path) => {
    const parts = path.split(".");
    let cur = DICTS[lang] || en;
    let fallback = en;
    for (const p of parts) {
      cur = cur?.[p];
      fallback = fallback?.[p];
    }
    return cur ?? fallback ?? path;
  };

  const tStatus = (statusStr) => {
    return DICTS[lang]?.status?.[statusStr] ?? en.status?.[statusStr] ?? statusStr;
  };

  return (
    <LanguageContext.Provider value={{ lang, setLang, t, tStatus }}>
      {children}
    </LanguageContext.Provider>
  );
}

export const useLanguage = () => useContext(LanguageContext);
