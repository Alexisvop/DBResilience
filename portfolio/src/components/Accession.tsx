import { data } from "../data";
import { useLang } from "../lang";

export function Accession() {
  const { t } = useLang();
  const last = data.last_run_utc?.slice(0, 10) ?? "—";
  const rows: [string, string][] = [
    [t.accession.engine, "PostgreSQL 18.6"],
    [t.accession.backup, "pgBackRest 2.60.0"],
    [t.accession.data, t.accession.dataValue],
    [t.accession.scenarios, String(data.scenarios.length)],
    [t.accession.runs, String(data.runs_total)],
    [t.accession.lastRun, last],
  ];
  return (
    <section className="accession" aria-labelledby="accession-title">
      <h2 id="accession-title" className="smallcaps">{t.accession.title}</h2>
      <dl>
        {rows.map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd className="typed">{v}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
