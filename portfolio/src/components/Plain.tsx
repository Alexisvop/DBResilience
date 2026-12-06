import { useLang } from "../lang";
import { Bookmark } from "./Icon";

/** The project explained with an everyday analogy, for readers outside databases. */
export function Plain() {
  const { t } = useLang();
  return (
    <section id="plain" className="section plain" aria-labelledby="plain-title">
      <header className="section-head">
        <Bookmark />
        <h2 id="plain-title">{t.plain.title}</h2>
      </header>
      <p className="section-intro">{t.plain.intro}</p>
      <ol className="plain-list">
        {t.plain.items.map((item, i) => (
          <li key={item.title} className="plain-item">
            <p className="plain-phase smallcaps">
              {t.phase} <span className="fig">{i + 1}</span> · {item.topic}
            </p>
            <h3 className="plain-title">{item.title}</h3>
            <p className="plain-text">{item.text}</p>
          </li>
        ))}
      </ol>
      <p className="plain-moral">{t.plain.moral}</p>
    </section>
  );
}
