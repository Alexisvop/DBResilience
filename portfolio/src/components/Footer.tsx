import { HANDLE, REPO, blob, tree } from "../data";
import { useLang } from "../lang";
import { Bookmark, Icon } from "./Icon";

export function Footer() {
  const { t } = useLang();
  return (
    <footer className="footer">
      <div className="footer-mark">
        <Bookmark />
        <span>DBResilience</span>
      </div>
      <p className="footer-built">{t.footer.built}</p>
      <ul className="footer-links">
        <li>
          <a href={REPO} rel="noopener">
            {t.repo} <Icon name="external" size={12} />
          </a>
        </li>
        <li>
          <a href={tree("docs/evidence")} rel="noopener">
            {t.footer.evidence} <Icon name="external" size={12} />
          </a>
        </li>
        <li>
          <a href={blob("results/results.json")} rel="noopener">
            {t.footer.results} <Icon name="external" size={12} />
          </a>
        </li>
      </ul>
      <p className="footer-by">
        {t.footer.by}{" "}
        <a href={`https://github.com/${HANDLE}`} rel="noopener" className="typed">
          @{HANDLE}
        </a>
      </p>
    </footer>
  );
}
