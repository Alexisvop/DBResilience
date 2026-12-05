import { useMemo, useState } from "react";
import { data, verdictKey, type Scenario } from "../data";
import { scenarioEs } from "../i18n";
import { useLang } from "../lang";
import { Icon } from "./Icon";

const W = 1200;
const H = 250;
const MID = 118;
const AMP = 30;
const PHASE_GAP = 1.15;

const wave = (x: number) => MID + AMP * Math.sin((x / W) * Math.PI * 3.1 - 0.6);

function poly(x0: number, x1: number, dy = 0): string {
  const pts: string[] = [];
  const step = 6;
  for (let x = x0; x < x1; x += step) pts.push(`${x.toFixed(1)},${(wave(x) + dy).toFixed(1)}`);
  pts.push(`${x1.toFixed(1)},${(wave(x1) + dy).toFixed(1)}`);
  return `M${pts.join("L")}`;
}

type Knot = { s: Scenario; x: number; y: number; i: number; above: boolean };

function useLayout() {
  return useMemo(() => {
    const list = data.scenarios;
    let u = 0;
    let lastPhase = list[0].phase;
    const units = list.map((s, i) => {
      if (i > 0) u += s.phase !== lastPhase ? 1 + PHASE_GAP : 1;
      lastPhase = s.phase;
      return u;
    });
    const total = units[units.length - 1];
    const pad = 46;
    const knots: Knot[] = list.map((s, i) => {
      const x = pad + (units[i] / total) * (W - pad * 2);
      return { s, x, y: wave(x), i, above: i % 2 === 0 };
    });
    const bounds = knots.map((k, i) => {
      const left = i === 0 ? 0 : (knots[i - 1].x + k.x) / 2;
      const right = i === knots.length - 1 ? W : (k.x + knots[i + 1].x) / 2;
      return [left, right] as const;
    });
    const phases = [1, 2, 3, 4].map((p) => {
      const ks = knots.filter((k) => k.s.phase === p);
      return { p, x0: ks[0].x - 14, x1: ks[ks.length - 1].x + 14, n: ks.length };
    });
    return { knots, bounds, phases };
  }, []);
}

function Segment({ verdict, x0, x1 }: { verdict: Scenario["verdict"]; x0: number; x1: number }) {
  const k = verdictKey(verdict);
  if (k === "pass") {
    return (
      <g className="seg seg-pass">
        <path d={poly(x0, x1)} className="silk" />
        <path d={poly(x0, x1, -2.6)} className="silk-sheen" />
        <path d={poly(x0, x1, 3.4)} className="silk-shade" />
      </g>
    );
  }
  if (k === "limited") {
    return (
      <g className="seg seg-limited">
        <path d={poly(x0, x1, -2.5)} />
        <path d={poly(x0, x1, 2.5)} />
      </g>
    );
  }
  return (
    <g className="seg seg-unverified">
      <path d={poly(x0, x1, -4)} />
      <path d={poly(x0, x1, 0)} />
      <path d={poly(x0, x1, 4)} />
    </g>
  );
}

export function CustodyRibbon() {
  const { t, lang } = useLang();
  const { knots, bounds, phases } = useLayout();
  const [active, setActive] = useState<string | null>(null);
  const current = active ? knots.find((k) => k.s.id === active)!.s : null;
  const title = (s: Scenario) => (lang === "es" ? scenarioEs[s.id].title : s.title);

  return (
    <figure className="custody">
      <div className="custody-scroll">
        <svg
          className="custody-svg"
          viewBox={`0 0 ${W} ${H}`}
          role="group"
          aria-label={t.hero.ribbonLabel}
          onMouseLeave={() => setActive(null)}
        >
          <defs>
            <mask id="ink-reveal">
              <rect className="ink-reveal" x="0" y="0" width={W} height={H} fill="#fff" />
            </mask>
          </defs>
          <g mask="url(#ink-reveal)">
            {phases.map((ph) => (
              <g key={ph.p} className="phase-mark" aria-hidden="true">
                <path d={`M${ph.x0} ${H - 46}v6H${ph.x1}v-6`} />
                <text x={ph.p === 4 ? ph.x1 : ph.x0} y={H - 20} textAnchor={ph.p === 4 ? "end" : "start"}>
                  <tspan className="phase-num">
                    {t.phase} <tspan className="fig">{ph.p}</tspan>
                  </tspan>
                  <tspan dx="8">{t.phases[ph.p]}</tspan>
                </text>
              </g>
            ))}
            {knots.map((k, i) => (
              <Segment key={k.s.id} verdict={k.s.verdict} x0={bounds[i][0]} x1={bounds[i][1]} />
            ))}
            {knots.map((k) => {
              const v = verdictKey(k.s.verdict);
              const on = active === k.s.id;
              return (
                <a
                  key={k.s.id}
                  href={`#s-${k.s.id}`}
                  className={`rk rk-${v}${on ? " is-on" : ""}`}
                  aria-label={`${k.s.id}, ${title(k.s)}, ${k.s.verdict}`}
                  onMouseEnter={() => setActive(k.s.id)}
                  onFocus={() => setActive(k.s.id)}
                  onBlur={() => setActive(null)}
                >
                  <line x1={k.x} x2={k.x} y1={k.above ? k.y - 12 : k.y + 12} y2={k.above ? k.y - 24 : k.y + 24} className="rk-tick" />
                  <circle cx={k.x} cy={k.y} r="15" className="rk-hit" />
                  <circle cx={k.x} cy={k.y} r="6.5" className="rk-dot" />
                  {v === "limited" && <circle cx={k.x} cy={k.y} r="2.2" className="rk-core" />}
                  <text x={k.x} y={k.above ? k.y - 31 : k.y + 39} className="rk-label" textAnchor="middle">
                    {k.s.id}
                  </text>
                </a>
              );
            })}
          </g>
        </svg>
      </div>
      <p className="swipe-hint" aria-hidden="true">
        {t.hero.swipe}
        <Icon name="arrow-right" size={14} />
      </p>
      <figcaption className="custody-caption" aria-hidden="true">
        {current ? (
          <>
            <span className="typed">{current.id}</span>
            <span className="cap-title">{title(current)}</span>
            <span className={`cap-verdict v-${verdictKey(current.verdict)}`}>{current.verdict}</span>
          </>
        ) : (
          <span className="cap-hint">{t.hero.hint}</span>
        )}
      </figcaption>
    </figure>
  );
}
