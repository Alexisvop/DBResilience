import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { blob, data, seconds, utcStamp, type Timeline } from "../data";
import { useLang } from "../lang";
import { Bookmark, Figs, Icon } from "./Icon";

type Key = "REPL-02" | "PITR-01";
const KEYS: Key[] = ["REPL-02", "PITR-01"];

const W = 1000;
const H = 190;
const Y = 112;
const PAD = 34;

function signed(lang: "en" | "es", t: number) {
  if (t === 0) return "0 s";
  const s = seconds(lang, Math.abs(t));
  return t < 0 ? `−${s}` : `+${s}`;
}

function Track({ tl, idx, onPick }: { tl: Timeline; idx: number; onPick: (i: number) => void }) {
  const { t } = useLang();
  const { x, tmin, tmax, spans, ticks } = useMemo(() => {
    const starts = tl.events.map((e) => e.t - (e.seconds ?? 0));
    const tmin = Math.min(...starts, ...tl.events.map((e) => e.t));
    const tmax = Math.max(...tl.events.map((e) => e.t));
    const x = (v: number) => PAD + ((v - tmin) / (tmax - tmin)) * (W - PAD * 2);
    // Command spans (the event time is when the command returned).
    const rows: number[] = [];
    const spans = tl.events
      .map((e, i) => ({ e, i }))
      .filter(({ e }) => (e.seconds ?? 0) >= 0.3)
      .map(({ e, i }) => {
        const x0 = x(e.t - (e.seconds ?? 0));
        const x1 = x(e.t);
        // Label must fit inside its bracket (about 6.9 px per character at 11.5 px).
        const full = `${e.event} · ${seconds("en", e.seconds ?? 0)}`;
        const short = seconds("en", e.seconds ?? 0);
        const fits = (s: string) => s.length * 6.9 + 4 <= x1 - x0;
        const label = fits(full) ? full : fits(short) ? short : null;
        if (label === null) return null;
        let row = 0;
        while (rows[row] !== undefined && rows[row] > x0 - 6) row++;
        rows[row] = x1;
        return { i, x0, x1, row, e, label };
      })
      .filter((s): s is NonNullable<typeof s> => s !== null);
    const ticks: number[] = [];
    for (let v = Math.ceil(tmin); v <= Math.floor(tmax); v++) ticks.push(v);
    return { x, tmin, tmax, spans, ticks };
  }, [tl]);

  const cur = tl.events[idx];
  const inkTo = (x(cur.t) - x(tmin)) / (x(tmax) - x(tmin));

  return (
    <svg className="track" viewBox={`0 0 ${W} ${H}`} aria-hidden="true" focusable="false">
      <defs>
        <clipPath id={`ink-${tl.run_id}`}>
          <rect className="ink-rect" x={x(tmin) - 8} y="0" width={x(tmax) - x(tmin) + 16} height={H} style={{ transform: `scaleX(${Math.max(inkTo, 0.0001)})` }} />
        </clipPath>
      </defs>
      {ticks.map((v) => (
        <g key={v} className={`tick${v === 0 ? " tick-zero" : ""}`}>
          <line x1={x(v)} x2={x(v)} y1={Y + 26} y2={v === 0 ? 30 : Y + 34} />
          <text x={x(v)} y={Y + 52} textAnchor="middle">
            {v === 0 ? "0 s" : `${v > 0 ? "+" : "−"}${Math.abs(v)}`}
          </text>
        </g>
      ))}
      <text x={W - PAD} y={H - 6} textAnchor="end" className="axis-label">
        {t.replay.axis}
      </text>
      {spans.map((s) => (
        <g key={s.i} className={`span${s.i <= idx ? " is-past" : ""}${s.i === idx ? " is-cur" : ""}`}>
          <path d={`M${s.x0} ${62 - s.row * 26}v-6H${s.x1}v6`} />
          <text x={s.x0 + 2} y={50 - s.row * 26}>
            {s.label}
          </text>
        </g>
      ))}
      <g className="thread-future">
        <path d={`M${x(tmin) - 8} ${Y - 2.5}H${x(tmax) + 8}`} />
        <path d={`M${x(tmin) - 8} ${Y + 2.5}H${x(tmax) + 8}`} />
      </g>
      <g clipPath={`url(#ink-${tl.run_id})`} className="ink">
        <path d={`M${x(tmin) - 8} ${Y}H${x(tmax) + 8}`} className="silk" />
        <path d={`M${x(tmin) - 8} ${Y - 2.6}H${x(tmax) + 8}`} className="silk-sheen" />
        <path d={`M${x(tmin) - 8} ${Y + 3.4}H${x(tmax) + 8}`} className="silk-shade" />
      </g>
      {tl.events.map((e, i) => (
        <circle
          key={i}
          cx={x(e.t)}
          cy={Y}
          r={i === idx ? 8 : 5}
          className={`ev${i < idx ? " is-past" : ""}${i === idx ? " is-cur" : ""}${e.event === tl.decision ? " is-decision" : ""}`}
          onClick={() => onPick(i)}
        />
      ))}
      <text
        x={x(cur.t)}
        y={Y - 22}
        textAnchor={x(cur.t) < 140 ? "start" : x(cur.t) > W - 140 ? "end" : "middle"}
        dx={x(cur.t) < 140 ? -6 : x(cur.t) > W - 140 ? 6 : 0}
        className="ev-label"
      >
        {cur.event}
      </text>
    </svg>
  );
}

function Facts({ k, tl }: { k: Key; tl: Timeline }) {
  const { t, lang } = useLang();
  const f = tl.facts;
  const rows: [string, string][] =
    k === "REPL-02"
      ? [
          [t.repl.acked, String(f.acknowledged)],
          [t.repl.lost, `${f.excluded_acknowledged} / ${f.acknowledged}`],
          [t.repl.uncertain, String(f.uncertain)],
          [t.repl.rto, seconds(lang, f.rto.total_rto_seconds)],
          [t.repl.timeline, `${f.timeline_before} → ${f.timeline_after}`],
        ]
      : [
          [t.pitr.point, `${f.restore_point} @ ${f.restore_point_lsn}`],
          [t.pitr.included, String(f.included)],
          [t.pitr.excluded, String(f.excluded_acknowledged)],
          [t.pitr.window, seconds(lang, f.ack_window_seconds)],
          [t.pitr.rto, seconds(lang, f.rto.total_rto_seconds)],
        ];
  const caveats = k === "REPL-02" ? t.repl.caveats : t.pitr.caveats;
  return (
    <div className="facts">
      <dl className="ledger">
        {rows.map(([a, b]) => (
          <div key={a}>
            <dt>{a}</dt>
            <dd className="typed">{b}</dd>
          </div>
        ))}
      </dl>
      <ul className="caveats">
        {caveats.map((c) => (
          <li key={c}>{c}</li>
        ))}
      </ul>
      <p className="facts-source">
        <span className="smallcaps">{t.replay.source}</span>
        <a href={blob(tl.source)} rel="noopener" className="typed">
          {tl.source.replace(/^docs\/evidence\//, "")}
          <Icon name="external" size={12} />
        </a>
        <span className="typed run-id">{tl.run_id}</span>
      </p>
    </div>
  );
}

function Detail({ k, tl, idx }: { k: Key; tl: Timeline; idx: number }) {
  const { t, lang } = useLang();
  const e = tl.events[idx];
  const showFence = k === "REPL-02" && ["promotion-decision", "promoted"].includes(e.event);
  const showChecks = k === "PITR-01" && e.event === "validated";
  const fence = tl.facts.fencing as Record<string, unknown>;
  const fmt = (v: unknown) =>
    Array.isArray(v) ? (v.length ? v.join(", ") : t.replay.none) : typeof v === "boolean" ? (v ? t.record.yes : t.record.no) : String(v);
  return (
    <div className="detail" key={k}>
      <p className="detail-t">
        <span className="detail-num typed">{signed(lang, e.t).replace(/ (m?s)$/, "")}</span>
        <span className="detail-unit">{/ (m?s)$/.exec(signed(lang, e.t))?.[1]}</span>
        <span>{e.t < 0 ? t.replay.beforeDecision : t.replay.afterDecision}</span>
      </p>
      <p className="detail-code typed">{e.event}</p>
      <p className="detail-desc">{t.events[e.event] ?? e.event}</p>
      <p className="detail-meta typed">
        <span>{utcStamp(e.utc)}</span>
        {e.seconds !== null && <span>{t.replay.ran(seconds(lang, e.seconds))}</span>}
        {e.exit_code !== null && (
          <span>
            {t.replay.exit} {e.exit_code}
          </span>
        )}
      </p>
      {showFence && (
        <>
        <p className="smallcaps fence-title">{t.replay.fencing}</p>
        <dl className="ledger fence">
          {Object.entries(fence).map(([key, v]) => (
            <div key={key}>
              <dt>{t.replay.fence[key] ?? key}</dt>
              <dd className="typed">{fmt(v)}</dd>
            </div>
          ))}
        </dl>
        </>
      )}
      {showChecks && (
        <ul className="checks typed">
          {Object.entries(tl.facts.checks as Record<string, boolean>).map(([c, ok]) => (
            <li key={c} className={ok ? "ok" : "bad"}>
              {c}: {ok ? "true" : "false"}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function Replay() {
  const { t } = useLang();
  const [k, setK] = useState<Key>("REPL-02");
  const [idx, setIdx] = useState(0);
  const [playing, setPlaying] = useState(false);
  const tl = data.timelines[k];
  const n = tl.events.length;
  const listRef = useRef<HTMLOListElement>(null);

  useEffect(() => {
    if (!playing) return;
    if (idx >= n - 1) {
      setPlaying(false);
      return;
    }
    const id = window.setTimeout(() => setIdx((i) => Math.min(i + 1, n - 1)), 1300);
    return () => window.clearTimeout(id);
  }, [playing, idx, n]);

  const pick = (key: Key) => {
    setK(key);
    setIdx(0);
    setPlaying(false);
  };
  const go = (i: number) => {
    setPlaying(false);
    setIdx(Math.max(0, Math.min(n - 1, i)));
  };
  const onListKey = (ev: KeyboardEvent<HTMLOListElement>) => {
    if (ev.key !== "ArrowDown" && ev.key !== "ArrowUp") return;
    ev.preventDefault();
    const next = Math.max(0, Math.min(n - 1, idx + (ev.key === "ArrowDown" ? 1 : -1)));
    go(next);
    listRef.current?.querySelectorAll("button")[next]?.focus();
  };
  const onTabKey = (ev: KeyboardEvent<HTMLDivElement>) => {
    if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
    const next = KEYS[(KEYS.indexOf(k) + 1) % KEYS.length];
    pick(next);
    document.getElementById(`tab-${next}`)?.focus();
  };

  return (
    <section id="replay" className="section replay" aria-labelledby="replay-title">
      <header className="section-head">
        <Bookmark />
        <h2 id="replay-title">{t.replay.title}</h2>
      </header>
      <p className="section-intro">{t.replay.intro}</p>

      <div className="tabs" role="tablist" aria-label={t.replay.title} onKeyDown={onTabKey}>
        {KEYS.map((key) => (
          <button
            key={key}
            id={`tab-${key}`}
            role="tab"
            type="button"
            aria-selected={k === key}
            aria-controls="replay-panel"
            tabIndex={k === key ? 0 : -1}
            onClick={() => pick(key)}
          >
            <span className="typed">{key}</span>
            <span>{t.replay.tabs[key]}</span>
          </button>
        ))}
      </div>

      <div id="replay-panel" role="tabpanel" aria-labelledby={`tab-${k}`} className="replay-panel">
        <Track tl={tl} idx={idx} onPick={go} />
        <div className="controls">
          <button type="button" className="ctl" onClick={() => go(idx - 1)} disabled={idx === 0} aria-label={t.replay.prev}>
            <Icon name="prev" />
          </button>
          <button
            type="button"
            className="ctl ctl-play"
            onClick={() => {
              if (idx >= n - 1) setIdx(0);
              setPlaying((p) => !p);
            }}
          >
            <Icon name={playing ? "pause" : idx >= n - 1 ? "restart" : "play"} />
            <span>{playing ? t.replay.pause : idx >= n - 1 ? t.replay.restart : t.replay.play}</span>
          </button>
          <button type="button" className="ctl" onClick={() => go(idx + 1)} disabled={idx === n - 1} aria-label={t.replay.next}>
            <Icon name="next" />
          </button>
          <span className="step" aria-live="polite">
            <Figs text={t.replay.step(idx + 1, n)} />
          </span>
        </div>
        <div className="replay-body">
          <Detail k={k} tl={tl} idx={idx} />
          <ol className="events" aria-label={t.replay.eventsLabel} ref={listRef} onKeyDown={onListKey}>
            {tl.events.map((e, i) => (
              <li key={i} className={i < idx ? "is-past" : i === idx ? "is-cur" : "is-future"}>
                <button type="button" onClick={() => go(i)} aria-current={i === idx ? "step" : undefined} tabIndex={i === idx ? 0 : -1}>
                  <span className="ev-t typed">{e.t < 0 ? "−" : "+"}{Math.abs(e.t).toFixed(3)}</span>
                  <span className="ev-name typed">{e.event}</span>
                </button>
              </li>
            ))}
          </ol>
        </div>
        <Facts k={k} tl={tl} />
      </div>
    </section>
  );
}
