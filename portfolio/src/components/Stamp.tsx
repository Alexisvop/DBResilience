import { data } from "../data";
import { useLang } from "../lang";

/** Round archive stamp: three failed runs out of twenty are kept in the record. */
export function Stamp() {
  const { t, lang } = useLang();
  const id = `stamp-ring-${lang}`;
  return (
    <figure className="stamp" aria-label={`${data.runs_failed} / ${data.runs_total} ${t.stamp.of}`}>
      <svg viewBox="0 0 160 160" aria-hidden="true" focusable="false">
        <defs>
          <path id={id} d="M80 80m-58 0a58 58 0 1 1 116 0a58 58 0 1 1-116 0" />
        </defs>
        <circle cx="80" cy="80" r="74" className="stamp-ring" />
        <circle cx="80" cy="80" r="44" className="stamp-ring thin" />
        <text className="stamp-text" style={{ fontSize: `${Math.min(11.5, 352 / (t.stamp.ring.length * 0.66)).toFixed(2)}px` }}>
          <textPath href={`#${id}`} textLength="352" lengthAdjust="spacing">
            {t.stamp.ring}
          </textPath>
        </text>
        <text x="80" y="88" textAnchor="middle" className="stamp-num">
          {data.runs_failed}/{data.runs_total}
        </text>
      </svg>
      <figcaption>{t.stamp.of}</figcaption>
    </figure>
  );
}
