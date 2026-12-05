import type { ReactNode } from "react";
import { blob } from "../data";
import { useLang } from "../lang";
import { Bookmark, Icon } from "./Icon";

type Node = { x: number; y: number; w: number; label: string; sub?: string; ghost?: boolean };
type Edge = { d: string; kind?: "silk" | "thread" | "cut"; label?: string; lx?: number; ly?: number };

function Schematic({ nodes, edges, title }: { nodes: Node[]; edges: Edge[]; title: string }) {
  return (
    <svg className="schematic" viewBox="0 0 420 170" role="img" aria-label={title}>
      {edges.map((e, i) => (
        <g key={i} className={`edge edge-${e.kind ?? "silk"}`}>
          <path d={e.d} />
          {e.label && (
            <text x={e.lx} y={e.ly}>
              {e.label}
            </text>
          )}
        </g>
      ))}
      {nodes.map((n) => (
        <g key={n.label} className={`node${n.ghost ? " is-ghost" : ""}`}>
          <rect x={n.x} y={n.y} width={n.w} height={n.sub ? 46 : 34} />
          <text x={n.x + 10} y={n.y + 21} className="node-label">
            {n.label}
          </text>
          {n.sub && (
            <text x={n.x + 10} y={n.y + 37} className="node-sub">
              {n.sub}
            </text>
          )}
        </g>
      ))}
    </svg>
  );
}

type Lab = {
  phase: number;
  project: string;
  ports: string;
  doc: string;
  title: Record<"en" | "es", string>;
  proves: Record<"en" | "es", string>;
  guard: Record<"en" | "es", string>;
  diagram: ReactNode;
};

const LABS: Lab[] = [
  {
    phase: 1,
    project: "dbresilience_lab",
    ports: "127.0.0.1:55432",
    doc: "docs/transaction-model.md",
    title: { en: "Transactions", es: "Transacciones" },
    proves: {
      en: "Transfers keep the total, refuse overdrafts, roll back on error, ignore same-ID retries and stay correct under concurrency.",
      es: "Las transferencias conservan el total, rechazan sobregiros, hacen rollback ante errores, ignoran reintentos con el mismo ID y siguen correctas con concurrencia.",
    },
    guard: { en: "SCRAM auth, a restricted application role, loopback only.", es: "Autenticación SCRAM, un rol de aplicación restringido, solo loopback." },
    diagram: (
      <Schematic
        title="Phase 1"
        nodes={[
          { x: 16, y: 62, w: 130, label: "CLI · pytest" },
          { x: 256, y: 56, w: 148, label: "PostgreSQL 18.6", sub: "primary" },
        ]}
        edges={[{ d: "M146 79H256", label: "SCRAM :55432", lx: 160, ly: 70 }]}
      />
    ),
  },
  {
    phase: 2,
    project: "dbresilience_phase2_crash",
    ports: "127.0.0.1:55434",
    doc: "docs/wal-and-crash-recovery.md",
    title: { en: "WAL and crashes", es: "WAL y caídas" },
    proves: {
      en: "Bounded clients run synthetic work while faults are injected (client termination, server SIGKILL); the ledger is reconciled against an independent model after recovery.",
      es: "Clientes acotados ejecutan trabajo sintético mientras se inyectan fallas (terminar el cliente, SIGKILL al servidor); tras la recuperación, el libro se concilia contra un modelo independiente.",
    },
    guard: { en: "Strict resource validation, opt-in fault injection, no Docker socket in any container.", es: "Validación estricta de recursos, inyección de fallas por opt-in, sin socket de Docker en ningún contenedor." },
    diagram: (
      <Schematic
        title="Phase 2"
        nodes={[
          { x: 16, y: 20, w: 130, label: "harness", sub: "clients · IPC" },
          { x: 256, y: 56, w: 148, label: "PostgreSQL 18.6", sub: "crash target" },
          { x: 16, y: 112, w: 130, label: "model", sub: "reconcile" },
        ]}
        edges={[
          { d: "M146 43C200 43 200 79 256 79", label: ":55434", lx: 180, ly: 40 },
          { d: "M330 102V140H146", kind: "thread", label: "SIGKILL → restart", lx: 172, ly: 156 },
        ]}
      />
    ),
  },
  {
    phase: 3,
    project: "dbresilience_pitr",
    ports: "127.0.0.1:55437 · 55438",
    doc: "docs/backup-and-pitr.md",
    title: { en: "Backup and PITR", es: "Respaldo y PITR" },
    proves: {
      en: "pgBackRest 2.60.0 takes a full backup and archives WAL; restores go to a separate, empty volume, to the backup or to a named restore point.",
      es: "pgBackRest 2.60.0 toma un respaldo completo y archiva WAL; las restauraciones van a un volumen aparte y vacío, al respaldo o a un punto de restauración con nombre.",
    },
    guard: { en: "Separate storage for primary, repository, archive and target; restore only into an empty, labelled volume.", es: "Almacenamiento separado para primario, repositorio, archivo y destino; restaurar solo en un volumen vacío y etiquetado." },
    diagram: (
      <Schematic
        title="Phase 3"
        nodes={[
          { x: 10, y: 62, w: 112, label: "primary", sub: ":55437" },
          { x: 160, y: 12, w: 112, label: "repository" },
          { x: 160, y: 120, w: 112, label: "wal archive" },
          { x: 302, y: 62, w: 112, label: "recovery", sub: ":55438" },
        ]}
        edges={[
          { d: "M122 74C140 74 140 29 160 29", label: "backup", lx: 100, ly: 40 },
          { d: "M122 96C140 96 140 137 160 137", label: "archive-push", lx: 60, ly: 158 },
          { d: "M272 29C290 29 286 74 302 74", kind: "thread", label: "restore", lx: 276, ly: 22 },
          { d: "M272 137C290 137 286 96 302 96", kind: "thread", label: "archive-get", lx: 276, ly: 158 },
        ]}
      />
    ),
  },
  {
    phase: 4,
    project: "dbresilience_repl",
    ports: "127.0.0.1:55439 · 55440",
    doc: "docs/replication-and-failover.md",
    title: { en: "Replication and failover", es: "Replicación y failover" },
    proves: {
      en: "Asynchronous streaming to a standby built by pg_basebackup over physical slot standby1, then a manual failover that promotes only after fencing.",
      es: "Streaming asíncrono a un standby creado con pg_basebackup sobre el slot físico standby1, y luego un failover manual que solo promueve después del fencing.",
    },
    guard: {
      en: "Fixed subnet 172.30.4.0/28, replication accepted only from the standby, and promotion_guard: stopped, isolated, unreachable, drained.",
      es: "Subred fija 172.30.4.0/28, replicación aceptada solo desde el standby, y promotion_guard: detenido, aislado, inalcanzable, drenado.",
    },
    diagram: (
      <Schematic
        title="Phase 4"
        nodes={[
          { x: 10, y: 56, w: 140, label: "primary", sub: "172.30.4.2" },
          { x: 270, y: 56, w: 140, label: "standby", sub: "172.30.4.3" },
          { x: 140, y: 128, w: 140, label: "promotion_guard", ghost: true },
        ]}
        edges={[
          { d: "M150 79H270", label: "WAL · slot standby1", lx: 158, ly: 70 },
          { d: "M80 102V145H140", kind: "cut", label: "fence", lx: 38, ly: 160 },
          { d: "M280 145H340V102", kind: "thread" },
        ]}
      />
    ),
  },
];

export function Labs() {
  const { t, lang } = useLang();
  return (
    <section id="labs" className="section labs" aria-labelledby="labs-title">
      <header className="section-head">
        <Bookmark />
        <h2 id="labs-title">{t.labs.title}</h2>
      </header>
      <p className="section-intro">{t.labs.intro}</p>
      <ol className="lab-list">
        {LABS.map((l) => (
          <li key={l.phase} className="lab">
            <div className="lab-plate">{l.diagram}</div>
            <div className="lab-label">
              <h3>
                <span className="smallcaps">
                  {t.phase} <span className="fig">{l.phase}</span>
                </span>
                {l.title[lang]}
              </h3>
              <p className="lab-project typed">
                {l.project} · {l.ports}
              </p>
              <dl>
                <div>
                  <dt className="smallcaps">{t.labs.proves}</dt>
                  <dd>{l.proves[lang]}</dd>
                </div>
                <div>
                  <dt className="smallcaps">{t.labs.guard}</dt>
                  <dd>{l.guard[lang]}</dd>
                </div>
              </dl>
              <a className="link-quiet" href={blob(l.doc)} rel="noopener">
                <span className="typed">{l.doc.replace(/^docs\//, "")}</span>
                <Icon name="external" size={12} />
              </a>
            </div>
          </li>
        ))}
      </ol>
    </section>
  );
}
