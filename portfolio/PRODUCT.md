# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static site in this folder (`portfolio/`): Vite + React + TypeScript, no backend and no database
connection. Planned host: Cloudflare Pages, published only after explicit owner
authorization. Results come from the committed `results/results.json`, imported at build
time.

## Users

- Primary: a technical recruiter or hiring manager. In one to two minutes they must
  understand what was tested, how rigorously, and what the outcome was.
- Secondary: a software or database engineer who digs in to verify the evidence, the
  verdicts, the RPO/RTO definitions and the stated limits.

## Product Purpose

DBResilience is a local PostgreSQL 18.6 reliability lab with exclusively synthetic
financial data. It demonstrates and measures four things:

- transactional correctness (Phase 1);
- WAL and crash consistency (Phase 2);
- physical backup and point-in-time recovery with pgBackRest (Phase 3);
- streaming replication with fenced manual failover (Phase 4).

The site is the project's showcase. It succeeds when a visitor leaves knowing what each
scenario proved, which claims carry limitations, and where the raw evidence lives.

## Positioning

Honest, evidence-backed reliability engineering:

- Every number comes from a recorded run, with a hashed artifact.
- Failed attempts are kept and shown.
- Verdicts say PASS, PASS WITH LIMITATIONS or NOT VERIFIED; they are not rounded up.
- Destructive experiments run behind dry-run, identity validation and explicit operator
  confirmation.

## Operating Context

Visitors arrive from a CV, LinkedIn or the GitHub repository, on desktop or mobile.
Engineers follow links into the repository docs and `docs/evidence/`.

## Capabilities and Constraints

- The site must render the 17 scenarios with verdicts and run records from
  `results/results.json`, including failed attempts.
- `null` measurements display as "Not measured", never as zero.
- Show the architecture of the four labs, and a recovery timeline for PITR and fenced
  failover built from recorded events.
- Bilingual: English and Spanish, with a language switch. Technical identifiers (scenario
  IDs, verdict labels, SQL/WAL terms, measurement names) stay untranslated.
- No secrets, private endpoints or invented telemetry in the bundle.
- Single-run observations are presented as observations, not benchmarks.

## Brand Commitments

- Name: DBResilience.
- Author identity: only the GitHub handle `Alexisvop` and links to the repository. No full
  name, email or other personal data.

## Evidence on Hand

- `results/results.json`, `results/catalog.json` and `results/schema.json`.
- `docs/evidence/pitr/`, `docs/evidence/replication/` and `docs/evidence/phase2/runs/`,
  each with `artifacts.sha256`.
- Architecture diagrams (Mermaid) in `docs/architecture.md`.
- Absent and not to be fabricated: testimonials, users, production deployments,
  benchmarks, uptime figures, and a license (still undecided).

## Product Principles

1. Evidence before claims: every figure links to the run and artifact that produced it.
2. Limits are content: NOT VERIFIED and PASS WITH LIMITATIONS are shown as prominently as
   PASS.
3. Failures stay visible: failed attempts and corrections are part of the story.
4. Synthetic and local, said plainly: no implied production HA or zero data loss.

## Accessibility & Inclusion

- Target WCAG 2.2 AA (assumed standard; no specific user need was stated).
- Verdicts must not rely on color alone.
- Respect `prefers-reduced-motion`.
