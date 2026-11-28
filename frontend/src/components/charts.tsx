import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Flag, LifeEvent, MarkerPoint } from "../api";
import { formatDate, formatNumber, formatUnit } from "../format";

const DAY = 86_400_000;
const toTime = (iso: string) => new Date(`${iso}T00:00:00`).getTime();
const toIso = (t: number) => {
  const d = new Date(t);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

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

/** Life events worth drawing on a chart spanning first..last: those inside it,
 * or that started up to a year before the first result (a diet change made
 * before the first test still explains what follows). */
export function eventsInWindow(events: LifeEvent[], first: number, last: number): LifeEvent[] {
  return events.filter((e) => {
    const start = toTime(e.started_on);
    const end = e.ended_on ? toTime(e.ended_on) : start;
    return end >= first - 365 * DAY && start <= last;
  });
}

/** A marker's history with its (latest) reference range shaded, and life
 * events drawn as dashed lines (one day) or shaded spans (a period). */
export function TrendChart({
  points,
  unit,
  events = [],
  height = 260,
}: {
  points: MarkerPoint[];
  unit: string | null;
  events?: LifeEvent[];
  height?: number;
}) {
  const data = points
    .filter((p) => p.value !== null)
    .map((p) => ({ t: toTime(p.collected_on), value: p.value as number, flag: p.flag }));
  if (!data.length) return <p className="text-sm text-muted">No numeric results to chart.</p>;
  const latest = points[points.length - 1];
  const values = data.map((d) => d.value);
  const top = niceCeil(Math.max(...values, latest.ref_high ?? 0) * 1.1);
  const first = data[0].t;
  const last = data[data.length - 1].t;
  const shown = eventsInWindow(events, first, last);
  // Widen the time axis to take in events just before the first result, and
  // give a single result some room either side.
  const minT = Math.min(first, ...shown.map((e) => toTime(e.started_on))) - (first === last ? 30 * DAY : 0);
  const maxT = last + (first === last ? 30 * DAY : 0);
  const label = `${points.length} results from ${formatDate(points[0].collected_on)} to ${formatDate(latest.collected_on)}${
    shown.length ? `, with ${shown.length} life ${shown.length === 1 ? "event" : "events"} marked` : ""
  }`;
  return (
    <div className="flex flex-col gap-3">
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
          {shown.map((e) =>
            e.ended_on ? (
              <ReferenceArea
                key={e.id}
                x1={Math.max(toTime(e.started_on), minT)}
                x2={Math.min(toTime(e.ended_on), maxT)}
                fill="var(--clay)"
                fillOpacity={0.1}
                ifOverflow="hidden"
              />
            ) : (
              <ReferenceLine
                key={e.id}
                x={toTime(e.started_on)}
                stroke="var(--clay)"
                strokeDasharray="4 4"
                strokeWidth={1.5}
                ifOverflow="hidden"
              />
            ),
          )}
          {/* A real time scale, so uneven gaps between reports look uneven. */}
          <XAxis
            dataKey="t"
            type="number"
            scale="time"
            domain={[minT, maxT]}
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
      {shown.length > 0 && (
        <ul className="m-0 flex list-none flex-wrap gap-x-5 gap-y-1.5 p-0 text-[13px] text-muted" aria-label="Life events">
          {shown.map((e) => (
            <li key={e.id} className="flex items-center gap-2">
              <span
                aria-hidden="true"
                className={e.ended_on ? "inline-block h-3 w-4 rounded-sm bg-clay/20" : "inline-block h-3 border-l-2 border-dashed border-clay"}
              />
              <span className="text-ink">{e.title}</span>
              <span>
                {formatDate(e.started_on, "short")}
                {e.ended_on ? ` – ${formatDate(e.ended_on, "short")}` : ""}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
