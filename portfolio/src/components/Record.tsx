import { useState } from "react";
import { VERDICTS, blob, countBy, data, measurementValue, utcStamp, verdictKey, type Run, type Scenario } from "../data";
import { prose, scenarioEs, type Verdict } from "../i18n";
import { useLang } from "../lang";
import { Bookmark, Figs, Icon, Knot } from "./Icon";

type Filter = "all" | Verdict;

function P({ text }: { text: string }) {
  const { lang } = useLang();
  const p = prose(lang, text);
  return <span lang={p.lang}>{p.text}</span>;
}

function RunRecord({ run }: { run: Run }) {
  const { t, lang } = useLang();
  const words = { notMeasured: t.record.notMeasured, yes: t.record.yes, no: t.record.no };
  const failed = run.status === "failed";
  return (
    <li className={`run${failed ? " run-failed" : ""}`}>
      <div className="run-head">
        <span className={`run-status${failed ? " is-failed" : ""}`}>{failed ? t.record.failed : t.record.passed}</span>
        <code className="typed run-id">{run.run_id}</code>
        {run.started_at_utc && (
          <span className="run-time">
            {t.record.started} <span className="typed">{utcStamp(run.started_at_utc)}</span>
          </span>
        )}
      </div>
      {(run.failure_method || run.target || run.status_reason) && (
        <dl className="run-facts">
          {run.failure_method && (
            <div>
              <dt>{t.record.method}</dt>
              <dd>
                <P text={run.failure_method} />
              </dd>
            </div>
          )}
          {run.target && (
            <div>
              <dt>{t.record.target}</dt>
              <dd className="typed">{run.target}</dd>
            </div>
          )}
          {run.status_reason && (
            <div>
              <dt>{t.record.reason}</dt>
              <dd className="typed">{run.status_reason}</dd>
            </div>
          )}
        </dl>
      )}
      {run.measurements.length > 0 && (
        <div className="table-wrap">
          <table className="measures">
            <thead>
              <tr>
                <th scope="col">{t.record.measurement}</th>
                <th scope="col">{t.record.value}</th>
                <th scope="col">{t.record.definition}</th>
              </tr>
            </thead>
            <tbody>
              {run.measurements.map((m) => (
                <tr key={m.name} className={m.value === null ? "is-null" : undefined}>
                  <th scope="row" className="typed">{m.name}</th>
                  <td className="num">{measurementValue(lang, m, words)}</td>
                  <td>
                    <P text={m.definition} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {run.notes.length > 0 && (
        <ul className="run-notes" aria-label={t.record.notes}>
          {run.notes.map((n) => (
            <li key={n}>
              <P text={n} />
            </li>
          ))}
        </ul>
      )}
      {run.artifacts.length > 0 && (
        <ul className="artifacts" aria-label={t.record.artifacts}>
          {run.artifacts.map((a) => (
            <li key={a.path}>
              <a href={blob(a.path)} rel="noopener" className="typed">
                {a.path.replace(/^docs\/evidence\//, "")}
              </a>
              <span className="sha typed" title={`sha256 ${a.sha256}`}>
                sha256 {a.sha256.slice(0, 12)}…
              </span>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

function Evidence({ s }: { s: Scenario }) {
  const { t } = useLang();
  return (
    <p className="entry-evidence">
      <span className="smallcaps">{t.record.evidence}</span>
      {s.evidence.map((e) => (
        <a key={e} href={blob(e)} rel="noopener" className="typed">
          {e.replace(/^docs\//, "")}
          <Icon name="external" size={12} />
        </a>
      ))}
    </p>
  );
}

function Entry({ s, dim }: { s: Scenario; dim: boolean }) {
  const { t, lang } = useLang();
  const es = lang === "es" ? scenarioEs[s.id] : null;
  const v = verdictKey(s.verdict);
  return (
    <li id={`s-${s.id}`} className={`entry e-${v}${dim ? " is-dim" : ""}`}>
      <div className="entry-thread" aria-hidden="true">
        <span className="thread" />
        <span className="entry-knot">
          <Knot verdict={s.verdict} size={18} />
        </span>
      </div>
      <div className="entry-id typed">{s.id}</div>
      <div className="entry-body">
        <h4>{es ? es.title : s.title}</h4>
        <p className="entry-expected">
          <span className="smallcaps">{t.record.expected}</span> {es ? es.expected : s.expected}
        </p>
        <p className="entry-why">
          <span className="smallcaps">{t.record.why}</span> {es ? es.reason : s.verdict_reason}
          {s.runs.length === 0 && <em className="entry-noruns"> {t.record.noRuns}</em>}
        </p>
        {s.runs.length === 0 ? (
          <Evidence s={s} />
        ) : (
          <details className="entry-more">
            <summary>
              <Icon name="chevron" size={14} />
              {t.record.open}
              <span className="entry-runcount"><Figs text={t.record.runs(s.runs.length)} /></span>
            </summary>
            <ol className="runs">{s.runs.map((r) => <RunRecord key={r.run_id} run={r} />)}</ol>
            <Evidence s={s} />
          </details>
        )}
      </div>
      <div className={`entry-verdict v-${v}`}>
        <Knot verdict={s.verdict} />
        <span>{s.verdict}</span>
      </div>
    </li>
  );
}

export function Record() {
  const { t } = useLang();
  const [filter, setFilter] = useState<Filter>("all");
  const shown = data.scenarios.filter((s) => filter === "all" || s.verdict === filter).length;
  const options: { value: Filter; label: string; n: number }[] = [
    { value: "all", label: t.record.all, n: data.scenarios.length },
    ...VERDICTS.map((v) => ({ value: v as Filter, label: v, n: countBy(v) })),
  ];

  return (
    <section id="record" className="section record" aria-labelledby="record-title">
      <header className="section-head">
        <Bookmark />
        <h2 id="record-title">{t.record.title}</h2>
      </header>
      <p className="section-intro">{t.record.intro}</p>

      <fieldset className="filter">
        <legend className="smallcaps">{t.record.filter}</legend>
        {options.map((o) => (
          <label key={o.value} className={`chip${filter === o.value ? " is-on" : ""}`}>
            <input type="radio" name="verdict" value={o.value} checked={filter === o.value} onChange={() => setFilter(o.value)} />
            {o.value !== "all" && <Knot verdict={o.value} />}
            <span>{o.label}</span>
            <span className="chip-n fig">{o.n}</span>
          </label>
        ))}
        <output className="filter-count" aria-live="polite">
          <Figs text={t.record.shown(shown)} />
        </output>
      </fieldset>

      {[1, 2, 3, 4].map((p) => (
        <section key={p} className="phase" aria-labelledby={`phase-${p}`}>
          <h3 id={`phase-${p}`} className="phase-title">
            <span className="smallcaps">
              {t.phase} <span className="fig">{p}</span>
            </span>
            {t.phases[p]}
          </h3>
          <ol className="entries">
            {data.scenarios
              .filter((s) => s.phase === p)
              .map((s) => (
                <Entry key={s.id} s={s} dim={filter !== "all" && s.verdict !== filter} />
              ))}
          </ol>
        </section>
      ))}
    </section>
  );
}
