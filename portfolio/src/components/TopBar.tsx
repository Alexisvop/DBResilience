import { REPO, HANDLE } from "../data";
import { useLang } from "../lang";
import { Icon } from "./Icon";

export function TopBar() {
  const { t, lang, setLang } = useLang();
  return (
    <div className="topbar">
      <div className="lang" role="group" aria-label={t.langLabel}>
        {(["en", "es"] as const).map((l) => (
          <button key={l} type="button" aria-pressed={lang === l} onClick={() => setLang(l)} lang={l}>
            {l === "en" ? "English" : "Español"}
          </button>
        ))}
      </div>
      <a className="gh" href={REPO} rel="noopener">
        <span className="typed">
          <span className="gh-host">github.com/</span>
          {HANDLE}
        </span>
        <Icon name="external" size={14} />
      </a>
    </div>
  );
}
