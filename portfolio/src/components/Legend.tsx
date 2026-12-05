import { VERDICTS, countBy, verdictKey } from "../data";
import { useLang } from "../lang";

/** Inline key under the ribbon: the ribbon form, the verdict word and its count. */
export function Legend() {
  const { t, lang } = useLang();
  return (
    <ul className="legend">
      {VERDICTS.map((v) => (
        <li key={v} className={`lg lg-${verdictKey(v)}`}>
          <svg width="40" height="14" viewBox="0 0 40 14" aria-hidden="true" focusable="false">
            {verdictKey(v) === "pass" && <path d="M0 7h40" className="lg-pass" />}
            {verdictKey(v) === "limited" && <path d="M0 4.5h40M0 9.5h40" className="lg-limited" />}
            {verdictKey(v) === "unverified" && <path d="M0 3h40M0 7h40M0 11h40" className="lg-unverified" />}
          </svg>
          <span className="lg-name">{v}</span>
          <span className="lg-count fig">{countBy(v)}</span>
          {lang === "es" && <span className="lg-gloss">{t.legend[v]}</span>}
        </li>
      ))}
    </ul>
  );
}
