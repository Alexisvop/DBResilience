import raw from "./data/generated.json";
import type { Lang, Verdict } from "./i18n";

export type Measurement = { name: string; value: number | boolean | null; unit: string; definition: string };
export type Run = {
  run_id: string;
  status: "passed" | "failed";
  status_reason: string | null;
  started_at_utc: string | null;
  finished_at_utc: string | null;
  failure_method: string | null;
  target: string | null;
  notes: string[];
  measurements: Measurement[];
  artifacts: { path: string; sha256: string }[];
};
export type Scenario = {
  id: string;
  phase: number;
  title: string;
  expected: string;
  verdict: Verdict;
  verdict_reason: string;
  evidence: string[];
  runs: Run[];
};
export type TimelineEvent = { event: string; utc: string; t: number; exit_code: number | null; seconds: number | null };
export type Timeline = {
  run_id: string;
  source: string;
  decision: string;
  end: string;
  events: TimelineEvent[];
  facts: Record<string, any>;
};

type Data = {
  project: string;
  data: string;
  runs_total: number;
  runs_failed: number;
  last_run_utc: string | null;
  scenarios: Scenario[];
  timelines: Record<"REPL-02" | "PITR-01", Timeline>;
};

export const data = raw as unknown as Data;

export const REPO = "https://github.com/Alexisvop/DBResilience";
export const HANDLE = "Alexisvop";
export const blob = (path: string) => `${REPO}/blob/main/${path}`;
export const tree = (path: string) => `${REPO}/tree/main/${path}`;

export const VERDICTS: Verdict[] = ["PASS", "PASS WITH LIMITATIONS", "NOT VERIFIED"];
export const verdictKey = (v: Verdict) =>
  v === "PASS" ? "pass" : v === "PASS WITH LIMITATIONS" ? "limited" : v === "NOT VERIFIED" ? "unverified" : "fail";

export const countBy = (v: Verdict) => data.scenarios.filter((s) => s.verdict === v).length;

const nf = (lang: Lang, digits: number) =>
  new Intl.NumberFormat(lang === "es" ? "es-MX" : "en-US", { maximumFractionDigits: digits, minimumFractionDigits: 0 });

export function seconds(lang: Lang, s: number): string {
  if (Math.abs(s) < 1) return `${nf(lang, 1).format(s * 1000)} ms`;
  return `${nf(lang, 3).format(s)} s`;
}

export function measurementValue(
  lang: Lang,
  m: Measurement,
  words: { notMeasured: string; yes: string; no: string },
): string {
  if (m.value === null) return words.notMeasured;
  if (typeof m.value === "boolean") return m.value ? words.yes : words.no;
  switch (m.unit) {
    case "s":
      return seconds(lang, m.value);
    case "ms":
      return `${nf(lang, 1).format(m.value)} ms`;
    case "bytes":
      return m.value >= 1e6
        ? `${nf(lang, 1).format(m.value / 1e6)} MB (${nf(lang, 0).format(m.value)} B)`
        : `${nf(lang, 0).format(m.value)} B`;
    default:
      return nf(lang, 0).format(m.value);
  }
}

export function utcStamp(iso: string): string {
  // 2026-12-05T15:51:17.043825Z -> 2026-12-05 15:51:17.043 UTC
  const m = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})(\.\d{1,3})?/.exec(iso);
  return m ? `${m[1]} ${m[2]}${m[3] ?? ""} UTC` : iso;
}

export const scenarioById = (id: string) => data.scenarios.find((s) => s.id === id)!;
