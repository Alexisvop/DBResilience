type Name = "arrow-right" | "arrow-down" | "external" | "prev" | "next" | "play" | "pause" | "restart" | "chevron";

const paths: Record<Name, string> = {
  "arrow-right": "M3 8h10M9 4l4 4-4 4",
  "arrow-down": "M8 3v10M4 9l4 4 4-4",
  external: "M6 3H3v10h10v-3M9 3h4v4M13 3L7 9",
  prev: "M10 4L6 8l4 4",
  next: "M6 4l4 4-4 4",
  play: "M5 3.5v9l7-4.5z",
  pause: "M5 3.5v9M11 3.5v9",
  restart: "M3.5 8a4.5 4.5 0 1 0 1.4-3.3M3.5 3v2.5H6",
  chevron: "M5 6l3 3 3-3",
};

export function Icon({ name, size = 16 }: { name: Name; size?: number }) {
  return (
    <svg
      className={`icon icon-${name}`}
      width={size}
      height={size}
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden="true"
      focusable="false"
    >
      <path d={paths[name]} fill={name === "play" ? "currentColor" : "none"} />
    </svg>
  );
}

/** The bookmark tab that marks a section, drawn as silk ribbon with a notched tail. */
export function Bookmark({ className = "" }: { className?: string }) {
  return (
    <svg className={`bookmark ${className}`} width="14" height="30" viewBox="0 0 14 30" aria-hidden="true" focusable="false">
      <path d="M0 0h14v30l-7-6-7 6z" fill="var(--red)" />
      <path d="M3 0v22" stroke="var(--red-light)" strokeWidth="1" opacity=".55" />
    </svg>
  );
}

/** Knot glyph used wherever a verdict is shown, so verdicts never rely on colour alone. */
export function Knot({ verdict, size = 14 }: { verdict: string; size?: number }) {
  const r = 5.5;
  return (
    <svg className="knot-glyph" width={size} height={size} viewBox="0 0 14 14" aria-hidden="true" focusable="false">
      {verdict === "PASS" && <circle cx="7" cy="7" r={r} fill="var(--red)" />}
      {verdict === "PASS WITH LIMITATIONS" && (
        <>
          <circle cx="7" cy="7" r={r} fill="none" stroke="var(--red)" strokeWidth="1.5" />
          <circle cx="7" cy="7" r="2" fill="var(--red)" />
        </>
      )}
      {verdict === "NOT VERIFIED" && (
        <circle cx="7" cy="7" r={r} fill="none" stroke="var(--thread)" strokeWidth="1.5" strokeDasharray="2.2 2" />
      )}
      {verdict === "FAIL" && <path d="M3 3l8 8M11 3l-8 8" stroke="var(--red)" strokeWidth="1.5" />}
    </svg>
  );
}

/** Digits set apart from Ibarra small caps, whose numerals read as Roman letters. */
export function Figs({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\d+)/).map((part, i) =>
        /^\d+$/.test(part) ? (
          <span key={i} className="fig">
            {part}
          </span>
        ) : (
          part
        ),
      )}
    </>
  );
}
