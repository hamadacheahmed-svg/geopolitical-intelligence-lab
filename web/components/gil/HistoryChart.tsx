/**
 * Monthly bar chart of UCDP state-based events for one country (server-rendered SVG).
 * Each bar has a <title> so hovering shows the month and count; the caption states the source.
 */
export function HistoryChart({
  months,
  counts,
  label,
}: {
  months: string[];
  counts: number[];
  label: string;
}) {
  const W = 900;
  const H = 230;
  const padL = 36;
  const padB = 22;
  const max = Math.max(1, ...counts);
  const bw = (W - padL) / counts.length;
  const y = (v: number) => H - padB - (v / max) * (H - padB - 8);
  const years = months
    .map((m, i) => ({ m, i }))
    .filter(({ m }) => m.endsWith("-01") && Number(m.slice(0, 4)) % 2 === 0);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} className="h-auto w-full">
      <line x1={padL} x2={W} y1={y(max)} y2={y(max)} className="stroke-line" strokeWidth={1} />
      {max >= 4 && (
        <line
          x1={padL}
          x2={W}
          y1={y(Math.round(max / 2))}
          y2={y(Math.round(max / 2))}
          className="stroke-line"
          strokeWidth={1}
        />
      )}
      <line x1={padL} x2={W} y1={H - padB} y2={H - padB} className="stroke-ink" strokeWidth={1} />
      <text x={padL - 6} y={y(max) + 4} textAnchor="end" fontSize={11} className="fill-dim">
        {max}
      </text>
      {max >= 4 && (
        <text x={padL - 6} y={y(Math.round(max / 2)) + 4} textAnchor="end" fontSize={11} className="fill-dim">
          {Math.round(max / 2)}
        </text>
      )}
      <text x={padL - 6} y={H - padB + 4} textAnchor="end" fontSize={11} className="fill-dim">
        0
      </text>
      {counts.map((v, i) =>
        v > 0 ? (
          <rect
            key={i}
            x={padL + i * bw + 0.5}
            y={y(v)}
            width={Math.max(1, bw - 1)}
            height={H - padB - y(v)}
            className="fill-bar"
          >
            <title>{`${months[i]}: ${v} event${v === 1 ? "" : "s"}`}</title>
          </rect>
        ) : (
          <rect key={i} x={padL + i * bw} y={8} width={bw} height={H - padB - 8} fill="transparent">
            <title>{`${months[i]}: 0 events`}</title>
          </rect>
        ),
      )}
      {years.map(({ m, i }) => (
        <text key={m} x={padL + i * bw} y={H - 6} fontSize={11} className="fill-dim">
          {m.slice(0, 4)}
        </text>
      ))}
    </svg>
  );
}
