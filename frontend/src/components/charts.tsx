import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Flag, MarkerPoint } from "../api";
import { formatDate, formatNumber, formatUnit } from "../format";

/** Horizontal reference band with a dot for the value. */
export function RangeBar({
  value,
  low,
  high,
  flag,
  history = [],
}: {
  value: number | null;
  low: number | null;
  high: number | null;
  flag: Flag;
  history?: (number | null)[];
}) {
  if (value === null || (low === null && high === null)) {
    return <div className="h-1.5 w-full min-w-28 rounded-full bg-band" aria-hidden="true" />;
  }
  const lo = low ?? 0;
  const hi = high ?? lo * 2;
  const span = hi - lo || Math.abs(hi) || 1;
  const seen = history.filter((v): v is number => v !== null);
  const min = Math.max(0, Math.min(lo - 0.25 * span, value, ...seen));
  const max = Math.max(hi + 0.25 * span, value, ...seen);
  const pos = (x: number) => ((x - min) / (max - min || 1)) * 100;
  const dot = flag === "H" || flag === "HH" ? "bg-high" : flag === "L" || flag === "LL" ? "bg-low" : "bg-ink";
  return (
    <div className="relative h-1.5 w-full min-w-28 rounded-full bg-band" aria-hidden="true">
      <div
        className="absolute inset-y-0 rounded-full bg-band-in"
        style={{ left: `${pos(lo)}%`, width: `${high === null ? 100 - pos(lo) : pos(hi) - pos(lo)}%` }}
      />
      <div
        className={`absolute -top-[5px] size-4 rounded-full border-[3px] border-surface ${dot}`}
        style={{ left: `calc(${pos(value)}% - 8px)` }}
      />
    </div>
  );
}

export function Sparkline({ values, width = 96, height = 28 }: { values: (number | null)[]; width?: number; height?: number }) {
  const vs = values.filter((v): v is number => v !== null);
  if (vs.length < 2) return <span className="text-xs text-muted">{vs.length ? "1 result" : ""}</span>;
  const lo = Math.min(...vs);
  const hi = Math.max(...vs);
  const pts = vs.map((v, i) => [(i * width) / (vs.length - 1), height - 3 - ((v - lo) / (hi - lo || 1)) * (height - 6)]);
  const [lx, ly] = pts[pts.length - 1];
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} aria-hidden="true" className="block">
      <polyline
        points={pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(" ")}
        fill="none"
        stroke="var(--muted)"
        strokeWidth={1.5}
        strokeLinejoin="round"
      />
      <circle cx={lx} cy={ly} r={2.5} fill="var(--ink)" />
    </svg>
  );
}

/** Round up to 1, 2, 2.5 or 5 times a power of ten, for clean axis ticks. */
function niceCeil(x: number): number {
  if (x <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(x));
  return [1, 2, 2.5, 5, 10].map((m) => m * p).find((v) => v >= x) ?? 10 * p;
}

/** A marker's history with its (latest) reference range shaded. */
export function TrendChart({ points, unit, height = 260 }: { points: MarkerPoint[]; unit: string | null; height?: number }) {
  const data = points
    .filter((p) => p.value !== null)
    .map((p) => ({ t: new Date(`${p.collected_on}T00:00:00`).getTime(), value: p.value as number, flag: p.flag }));
  if (!data.length) return <p className="text-sm text-muted">No numeric results to chart.</p>;
  const latest = points[points.length - 1];
  const values = data.map((d) => d.value);
  const top = niceCeil(Math.max(...values, latest.ref_high ?? 0) * 1.1);
  const toIso = (t: number) => new Date(t).toISOString().slice(0, 10);
  const label = `${points.length} results from ${formatDate(points[0].collected_on)} to ${formatDate(latest.collected_on)}`;
  return (
    <div role="img" aria-label={label} style={{ width: "100%", height }}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--line)" vertical={false} />
          {(latest.ref_low !== null || latest.ref_high !== null) && (
            <ReferenceArea
              y1={latest.ref_low ?? 0}
              y2={latest.ref_high ?? top}
              fill="var(--band-in)"
              fillOpacity={0.7}
              ifOverflow="extendDomain"
            />
          )}
          {/* A real time scale, so uneven gaps between reports look uneven. */}
          <XAxis
            dataKey="t"
            type="number"
            scale="time"
            domain={["dataMin", "dataMax"]}
            padding={{ left: 16, right: 16 }}
            tickFormatter={(t) => formatDate(toIso(Number(t)), "short")}
            tick={{ fill: "var(--muted)", fontSize: 12 }}
            axisLine={{ stroke: "var(--line)" }}
            tickLine={false}
          />
          <YAxis
            domain={[0, top]}
            tickCount={6}
            tick={{ fill: "var(--muted)", fontSize: 12 }}
            axisLine={false}
            tickLine={false}
            width={44}
          />
          <Tooltip
            contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8 }}
            labelFormatter={(t) => formatDate(toIso(Number(t)))}
            formatter={(v) => [`${formatNumber(Number(v))}${unit ? ` ${formatUnit(unit)}` : ""}`, "Result"]}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke="var(--ink)"
            strokeWidth={2.25}
            dot={{ r: 4, fill: "var(--surface)", stroke: "var(--ink)", strokeWidth: 2 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
