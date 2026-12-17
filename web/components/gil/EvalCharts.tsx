/**
 * Evaluation charts for the track-record page (server-rendered SVG, theme colours, a <title> per mark for
 * hover). The tables beside them carry the same figures as text.
 */

interface Bin {
  bin_low: number;
  bin_high: number;
  n: number;
  mean_predicted: number;
  observed_rate: number;
}

/** Reliability diagram: average forecast (x) against observed frequency (y), with the perfect-calibration diagonal. */
export function CalibrationChart({ bins }: { bins: Bin[] }) {
  const S = 300;
  const pad = 34;
  const x = (v: number) => pad + v * (S - pad - 8);
  const y = (v: number) => S - pad - v * (S - pad - 8);
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  return (
    <svg
      viewBox={`0 0 ${S} ${S}`}
      role="img"
      aria-label="Calibration of the 90-day model: observed frequency plotted against average forecast for each forecast range, with the diagonal for perfect calibration. The table gives the figures."
      className="block h-auto w-full max-w-[340px]"
    >
      {ticks.map((t) => (
        <g key={t}>
          <line x1={x(0)} x2={x(1)} y1={y(t)} y2={y(t)} className="stroke-line" strokeWidth={1} />
          <text x={pad - 6} y={y(t) + 4} textAnchor="end" fontSize={10.5} className="fill-dim">
            {Math.round(t * 100)}
          </text>
          <text
            x={x(t)}
            y={S - pad + 15}
            textAnchor={t === 1 ? "end" : "middle"}
            fontSize={10.5}
            className="fill-dim"
          >
            {Math.round(t * 100)}
          </text>
        </g>
      ))}
      <line
        x1={x(0)}
        y1={y(0)}
        x2={x(1)}
        y2={y(1)}
        className="stroke-dim"
        strokeWidth={1}
        strokeDasharray="4 4"
      />
      <line x1={x(0)} x2={x(1)} y1={y(0)} y2={y(0)} className="stroke-ink" strokeWidth={1} />
      <polyline
        points={bins.map((b) => `${x(b.mean_predicted)},${y(b.observed_rate)}`).join(" ")}
        fill="none"
        className="stroke-bar"
        strokeWidth={2}
      />
      {bins.map((b) => (
        <circle
          key={b.bin_low}
          cx={x(b.mean_predicted)}
          cy={y(b.observed_rate)}
          r={4.5}
          className="fill-bar stroke-bg"
          strokeWidth={2}
        >
          <title>{`Forecasts ${Math.round(b.bin_low * 100)}–${Math.round(b.bin_high * 100)}%: average ${(b.mean_predicted * 100).toFixed(1)}%, observed ${(b.observed_rate * 100).toFixed(1)}% (${b.n.toLocaleString("en-GB")} cases)`}</title>
        </circle>
      ))}
      <text x={x(0.5)} y={S - 2} textAnchor="middle" fontSize={11} className="fill-mut">
        Average forecast (%)
      </text>
      <text
        x={10}
        y={y(0.5)}
        textAnchor="middle"
        fontSize={11}
        className="fill-mut"
        transform={`rotate(-90 10 ${y(0.5)})`}
      >
        Observed (%)
      </text>
      <text x={x(0.62)} y={y(0.5)} fontSize={10.5} className="fill-dim">
        perfect calibration
      </text>
    </svg>
  );
}

/** Brier score per test year for the persistence baseline and the GIL model (lower is better). */
export function YearChart({
  years,
}: {
  years: { year: number; brier: Record<string, number | null | undefined> }[];
}) {
  const W = 900;
  const H = 220;
  const padL = 44;
  const padB = 26;
  const vals = years.flatMap((y) => [y.brier.history ?? 0, y.brier.xgb ?? 0]);
  const max = Math.max(0.01, ...vals) * 1.1;
  const step = (W - padL) / years.length;
  const bw = Math.min(16, step / 3);
  const yy = (v: number) => H - padB - (v / max) * (H - padB - 10);
  const ticks = [0, max / 2, max].map((t) => Math.round(t * 100) / 100);
  const better = years.filter(
    (y) => y.brier.xgb != null && y.brier.history != null && y.brier.xgb < y.brier.history,
  ).length;
  return (
    <figure className="m-0 flex flex-col gap-2">
      <div className="text-mut flex flex-wrap gap-4 text-[13px]" aria-hidden="true">
        <span className="inline-flex items-center gap-1.5">
          <span className="bg-dim inline-block h-2.5 w-2.5" /> Persistence baseline
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="bg-bar inline-block h-2.5 w-2.5" /> GIL model
        </span>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        role="img"
        aria-label={`Brier score by test year, persistence baseline against the GIL model. The GIL model is lower (better) in ${better} of ${years.length} years.`}
        className="block h-auto w-full"
      >
        {ticks.map((t) => (
          <g key={t}>
            <line
              x1={padL}
              x2={W}
              y1={yy(t)}
              y2={yy(t)}
              className={t === 0 ? "stroke-ink" : "stroke-line"}
              strokeWidth={1}
            />
            <text x={padL - 6} y={yy(t) + 4} textAnchor="end" fontSize={11} className="fill-dim">
              {t.toFixed(2)}
            </text>
          </g>
        ))}
        {years.map((y, i) => {
          const cx = padL + step * i + step / 2;
          const h = y.brier.history;
          const g = y.brier.xgb;
          return (
            <g key={y.year}>
              {h != null && (
                <rect x={cx - bw - 1} y={yy(h)} width={bw} height={yy(0) - yy(h)} className="fill-dim">
                  <title>{`${y.year}: persistence ${h.toFixed(4)}`}</title>
                </rect>
              )}
              {g != null && (
                <rect x={cx + 1} y={yy(g)} width={bw} height={yy(0) - yy(g)} className="fill-bar">
                  <title>{`${y.year}: GIL model ${g.toFixed(4)}`}</title>
                </rect>
              )}
              <text x={cx} y={H - 8} textAnchor="middle" fontSize={11} className="fill-dim">
                {String(y.year).slice(2)}
              </text>
            </g>
          );
        })}
      </svg>
      <figcaption className="text-dim text-[12.5px]">
        Brier score, 90-day horizon, by test year (20xx). Lower is better.
      </figcaption>
    </figure>
  );
}
