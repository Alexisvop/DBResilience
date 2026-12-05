import { useLang } from "../lang";

/** Renders `backticked` spans as code so the serif never ligates CLI flags. */
function Rich({ text }: { text: string }) {
  return (
    <>
      {text.split(/(`[^`]+`)/).map((part, i) =>
        part.startsWith("`") ? <code key={i}>{part.slice(1, -1)}</code> : part,
      )}
    </>
  );
}
import { Bookmark } from "./Icon";

export function Method() {
  const { t } = useLang();
  return (
    <section id="method" className="section method" aria-labelledby="method-title">
      <header className="section-head">
        <Bookmark />
        <h2 id="method-title">{t.method.title}</h2>
      </header>
      <p className="section-intro">{t.method.intro}</p>
      <div className="method-grid">
        <section aria-labelledby="limits-title">
          <h3 id="limits-title" className="smallcaps">{t.method.limitsTitle}</h3>
          <ul className="ruled">
            {t.method.limits.map((l) => (
              <li key={l}>{l}</li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="guards-title">
          <h3 id="guards-title" className="smallcaps">{t.method.guardTitle}</h3>
          <ul className="ruled">
            {t.method.guards.map((l) => (
              <li key={l}>
                <Rich text={l} />
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="failed-title" className="failed">
          <h3 id="failed-title" className="smallcaps">{t.method.failedTitle}</h3>
          <ul className="ruled">
            {t.method.failed.map(([id, text]) => (
              <li key={id}>
                <a href={`#s-${id}`} className="typed">{id}</a> {text}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </section>
  );
}
