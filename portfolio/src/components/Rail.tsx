import { useEffect, useState } from "react";
import { Bookmark } from "./Icon";
import { Accession } from "./Accession";
import { Stamp } from "./Stamp";
import { useLang } from "../lang";

const SECTIONS = ["overview", "plain", "record", "replay", "labs", "method"] as const;

export function Rail() {
  const { t } = useLang();
  const [current, setCurrent] = useState<string>("overview");

  useEffect(() => {
    const els = SECTIONS.map((id) => document.getElementById(id)).filter(Boolean) as HTMLElement[];
    const io = new IntersectionObserver(
      (entries) => {
        const visible = entries.filter((e) => e.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
        if (visible[0]) setCurrent(visible[0].target.id);
      },
      { rootMargin: "-30% 0px -60% 0px" },
    );
    els.forEach((el) => io.observe(el));
    return () => io.disconnect();
  }, []);

  return (
    <aside className="rail">
      <a className="brand" href="#overview">
        <Bookmark />
        <span>DBResilience</span>
      </a>
      <nav aria-label={t.nav.label} className="rail-nav">
        <ol>
          {SECTIONS.map((id) => (
            <li key={id}>
              <a href={`#${id}`} aria-current={current === id ? "location" : undefined}>
                {t.nav[id]}
              </a>
            </li>
          ))}
        </ol>
      </nav>
      <div className="rail-record">
        <Accession />
        <Stamp />
      </div>
    </aside>
  );
}
