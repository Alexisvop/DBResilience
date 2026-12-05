// Builds src/data/generated.json from the committed results and evidence.
// Deterministic: same inputs give the same bytes. Fails loudly on missing data.
import { readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const repo = join(here, "..", "..");
const read = (p) => JSON.parse(readFileSync(join(repo, p), "utf8"));
const fail = (msg) => {
  console.error(`build-data: ${msg}`);
  process.exit(1);
};

const results = read("results/results.json");
if (results.schema_version !== 1) fail("unexpected results schema_version");
if (results.data !== "synthetic") fail("results are not marked synthetic");
if (results.scenarios.length !== 17) fail(`expected 17 scenarios, got ${results.scenarios.length}`);

const VERDICTS = new Set(["PASS", "PASS WITH LIMITATIONS", "NOT VERIFIED", "FAIL"]);
const checkPath = (p) => {
  if (!existsSync(join(repo, p))) fail(`missing file referenced by results: ${p}`);
  return p;
};

const scenarios = results.scenarios.map((s) => {
  if (!VERDICTS.has(s.verdict)) fail(`unknown verdict ${s.verdict} on ${s.id}`);
  return {
    id: s.id,
    phase: s.phase,
    title: s.title,
    expected: s.expected,
    verdict: s.verdict,
    verdict_reason: s.verdict_reason,
    evidence: s.evidence.map(checkPath),
    runs: s.runs.map((r) => ({
      run_id: r.run_id,
      status: r.status,
      status_reason: r.status_reason,
      started_at_utc: r.started_at_utc,
      finished_at_utc: r.finished_at_utc,
      failure_method: r.failure_method,
      target: r.target,
      notes: r.notes.filter((n) => !n.startsWith("Raw run status")),
      measurements: r.measurements.map((m) => ({
        name: m.name,
        value: m.value,
        unit: m.unit,
        definition: m.definition,
      })),
      artifacts: r.artifacts.map((a) => ({ path: checkPath(a.path), sha256: a.sha256 })),
    })),
  };
});

// Recovery timelines: the event log of the passing run, with times relative to the
// operator's recovery decision. UUID lists are reduced to counts.
const HIDDEN = (e) => e === "rng-seed" || e.startsWith("logs-");
const timeline = (path, decision, end) => {
  const doc = read(checkPath(path));
  if (doc.status !== "passed") fail(`${path} is not a passing run`);
  const t0 = Date.parse(doc.events.find((e) => e.event === decision)?.utc ?? "");
  if (Number.isNaN(t0)) fail(`${path} has no ${decision} event`);
  const events = doc.events
    .filter((e) => !HIDDEN(e.event))
    .map((e) => {
      // Date.parse keeps milliseconds only; recover microseconds from the string.
      const frac = /\.(\d+)Z$/.exec(e.utc)?.[1] ?? "0";
      const micro = Number(frac.padEnd(6, "0").slice(0, 6)) / 1e6;
      const whole = Date.parse(e.utc.replace(/\.\d+Z$/, "Z")) / 1000 + micro;
      return {
        event: e.event,
        utc: e.utc,
        whole,
        exit_code: e.exit_code ?? null,
        seconds: e.seconds ?? null,
      };
    });
  const base = events.find((e) => e.event === decision).whole;
  if (!events.some((e) => e.event === end)) fail(`${path} has no ${end} event`);
  return {
    run_id: doc.run_id,
    source: path,
    decision,
    end,
    events: events.map(({ whole, ...e }) => ({ ...e, t: Math.round((whole - base) * 1e6) / 1e6 })),
    output: doc.output,
  };
};

const repl = timeline("docs/evidence/replication/repl02.json", "primary-loss-decision", "first-write-validated");
const pitr = timeline("docs/evidence/pitr/pitr01.json", "recovery-decision", "validated");

const o = repl.output;
const replFacts = {
  acknowledged: o.load.acknowledged,
  uncertain: o.load.uncertain,
  failures_after_kill: o.load.failures_after_kill,
  excluded_acknowledged: o.rpo.excluded_acknowledged_count,
  timeline_before: o.timeline.before,
  timeline_after: o.timeline.after,
  fencing: o.fencing_facts_at_promotion,
  rto: o.rto,
  checks: o.evaluation.checks,
  integrity_ok: o.integrity.ok,
};
const p = pitr.output;
const pitrFacts = {
  backup_label: p.backup_label,
  restore_point: p.restore_point,
  restore_point_lsn: p.restore_point_lsn,
  included: p.rpo.included_uuids.length,
  excluded_acknowledged: p.rpo.excluded_acknowledged_count,
  ack_window_seconds: p.rpo.ack_window_seconds,
  rto: p.rto,
  checks: p.evaluation.checks,
  integrity_ok: p.integrity.ok,
};

const allRuns = scenarios.flatMap((s) => s.runs);
const out = {
  project: results.project,
  data: results.data,
  runs_total: allRuns.length,
  runs_failed: allRuns.filter((r) => r.status === "failed").length,
  last_run_utc: allRuns.map((r) => r.finished_at_utc).filter(Boolean).sort().at(-1) ?? null,
  scenarios,
  timelines: {
    "REPL-02": { run_id: repl.run_id, source: repl.source, decision: repl.decision, end: repl.end, events: repl.events, facts: replFacts },
    "PITR-01": { run_id: pitr.run_id, source: pitr.source, decision: pitr.decision, end: pitr.end, events: pitr.events, facts: pitrFacts },
  },
};

const outDir = join(here, "..", "src", "data");
mkdirSync(outDir, { recursive: true });
writeFileSync(join(outDir, "generated.json"), JSON.stringify(out, null, 1) + "\n");
console.log(`build-data: ${scenarios.length} scenarios, ${out.runs_total} runs, ${repl.events.length}+${pitr.events.length} timeline events`);
