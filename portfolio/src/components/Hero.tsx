import { CustodyRibbon } from "./CustodyRibbon";
import { Legend } from "./Legend";
import { Icon } from "./Icon";
import { Accession } from "./Accession";
import { Stamp } from "./Stamp";
import { useLang } from "../lang";

export function Hero() {
  const { t } = useLang();
  return (
    <section id="overview" className="hero" aria-labelledby="hero-title">
      <h1 id="hero-title">
        <span className="h-solid">{t.hero.titleA}</span> <em>{t.hero.titleB}</em>
      </h1>
      <p className="hero-sub">{t.hero.sub}</p>
      <div className="hero-actions">
        <a className="btn-ribbon" href="#record">
          <span>{t.hero.primary}</span>
          <Icon name="arrow-down" />
        </a>
        <a className="link-quiet" href="#replay">
          {t.hero.secondary}
          <Icon name="arrow-right" size={14} />
        </a>
      </div>
      <CustodyRibbon />
      <Legend />
      <div className="mobile-record">
        <Accession />
        <Stamp />
      </div>
    </section>
  );
}
