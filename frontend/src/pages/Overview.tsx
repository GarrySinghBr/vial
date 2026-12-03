import { useQuery } from "@tanstack/react-query";
import { Link, useSearch } from "@tanstack/react-router";
import { api, type Alert, type Analyte, type LifeEvent, type MarkerSummary, type MarkerView } from "../api";
import { ALERT_LABEL, AlertsCard } from "../components/Alerts";
import { RangeBar, Sparkline, TrendChart } from "../components/charts";
import { Card, EmptyState, PageHeader, Spinner, Stat, StatusFlag } from "../components/ui";
import { formatDate, formatNumber, formatPanel, formatUnit, formatValue, rangeText } from "../format";
import { Welcome } from "./Welcome";

/** One line of the results table: a marker, measured or not yet. */
interface Row {
  key: string;
  name: string;
  note: string | null;
  summary: MarkerSummary | null;
}

export function Overview() {
  const { view: viewId } = useSearch({ from: "/" });
  const markers = useQuery({ queryKey: ["markers"], queryFn: api.markers });
  const reports = useQuery({ queryKey: ["reports"], queryFn: api.reports });
  const views = useQuery({ queryKey: ["views"], queryFn: api.views });
  const analytes = useQuery({ queryKey: ["analytes"], queryFn: api.analytes, staleTime: Infinity });
  const events = useQuery({ queryKey: ["events"], queryFn: api.events });
  const alerts = useQuery({ queryKey: ["alerts"], queryFn: api.alerts });

  if (markers.isPending || reports.isPending || views.isPending) return <Spinner />;
  if (markers.isError || reports.isError || views.isError) return <p className="text-high">Couldn't reach the Vial server.</p>;
  // Until the first report is added, show the welcome page instead.
  if (reports.data.length === 0) return <Welcome />;

  const confirmed = reports.data.filter((r) => r.status === "confirmed");
  const drafts = reports.data.filter((r) => r.status === "draft");
  const latestDate = confirmed.map((r) => r.collected_on).filter(Boolean).sort().at(-1) ?? null;
  const view = views.data.find((v) => v.id === viewId) ?? null;
  const rows = view ? viewRows(view, markers.data, analytes.data ?? []) : markers.data.map((m) => ({ key: m.key, name: m.name, note: null, summary: m }));
  const measured = rows.flatMap((r) => (r.summary ? [r.summary] : []));
  const inScope = new Set(rows.map((r) => r.key));
  const shownAlerts = (alerts.data ?? []).filter((a) => inScope.has(a.key));
  const alertByKey = new Map(shownAlerts.map((a) => [a.key, a]));
  const featured = pickFeatured(measured, shownAlerts);

  return (
    <>
      <PageHeader
        title={view ? view.name : "Your markers"}
        subtitle={latestDate ? `Latest report collected ${formatDate(latestDate)}` : "No confirmed reports yet"}
      />

      {drafts.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line bg-warn-bg px-5 py-4">
          <span className="text-[15px]">
            {drafts.length === 1 ? "1 imported report is" : `${drafts.length} imported reports are`} waiting for review.
          </span>
          <Link to="/reports/$reportId" params={{ reportId: String(drafts[0].id) }} className="text-sm font-medium text-ink">
            Review now
          </Link>
        </div>
      )}

      {markers.data.length === 0 && !view ? (
        <EmptyState title="Nothing to show yet">
          <p className="m-0">
            Import a lab report PDF to get started. Vial reads the results, shows you anything it's unsure of, and
            once you confirm the report, starts tracking each marker over time. Everything stays on this computer.
          </p>
          <Link to="/import" className="mt-4 inline-block text-sm font-medium text-ink">
            Import a report
          </Link>
        </EmptyState>
      ) : (
        <>
          <ViewTabs views={views.data} active={view} />
          <div className="flex flex-wrap gap-4">
            {view ? (
              <>
                <Stat value={`${measured.length} of ${rows.length}`} label="Markers measured" />
                <Stat value={measured.filter((m) => m.latest.flag).length} label="Out of range now" />
              </>
            ) : (
              <>
                <Stat value={markers.data.length} label="Markers tracked" />
                <Stat value={confirmed.length} label={confirmed.length === 1 ? "Report" : "Reports"} />
                <Stat value={markers.data.filter((m) => m.latest.flag).length} label="Out of range now" />
                <Stat value={drafts.length} label="Awaiting review" />
              </>
            )}
          </div>
          <AlertsCard alerts={shownAlerts} />
          <div className="flex flex-wrap items-start gap-6">
            <MarkerTable rows={rows} showNotes={view !== null} alerts={alertByKey} />
            {featured && <FeaturedTrend marker={featured} events={events.data ?? []} />}
          </div>
          {view && (
            <p className="m-0 text-[13px] text-muted">
              Marker descriptions are general information about what each test measures, not advice about your
              results.
            </p>
          )}
        </>
      )}
    </>
  );
}

function viewRows(view: MarkerView, markers: MarkerSummary[], analytes: Analyte[]): Row[] {
  const byKey = new Map(markers.map((m) => [m.key, m]));
  const catalog = new Map(analytes.map((a) => [a.id, a]));
  return view.markers.map((key) => {
    const summary = byKey.get(key) ?? null;
    const analyte = catalog.get(key);
    return {
      key,
      name: summary?.name ?? analyte?.name ?? key.replace(/^name:/, ""),
      note: analyte?.note ?? null,
      summary,
    };
  });
}

function ViewTabs({ views, active }: { views: MarkerView[]; active: MarkerView | null }) {
  const tab = "rounded-full border px-4 py-2 text-sm no-underline whitespace-nowrap";
  const on = `${tab} border-ink bg-ink text-ivory`;
  const off = `${tab} border-line text-ink hover:bg-hover`;
  return (
    <nav aria-label="Views" className="flex flex-wrap items-center gap-2">
      <Link to="/" search={{}} className={active ? off : on} aria-current={active ? undefined : "page"}>
        All markers
      </Link>
      {views.map((v) => (
        <Link key={v.id} to="/" search={{ view: v.id }} className={active?.id === v.id ? on : off} aria-current={active?.id === v.id ? "page" : undefined}>
          {v.name}
        </Link>
      ))}
      <Link to="/views/new" className={`${tab} border-dashed border-line text-muted hover:bg-hover hover:text-ink`}>
        + New view
      </Link>
      {active && (
        <Link to="/views/$viewId" params={{ viewId: String(active.id) }} className="ml-auto text-sm text-muted">
          Edit view
        </Link>
      )}
    </nav>
  );
}

/**
 * The marker most worth a closer look, in order: out of range now; back in
 * range since the previous result; otherwise the biggest recent change,
 * measured against the width of its reference range.
 */
function pickFeatured(markers: MarkerSummary[], alerts: Alert[]): MarkerSummary | null {
  const charted = markers.filter((m) => m.history.filter((v) => v !== null).length > 1);
  const outside = (v: number, m: MarkerSummary) =>
    (m.latest.ref_high !== null && v > m.latest.ref_high) || (m.latest.ref_low !== null && v < m.latest.ref_low);
  const previous = (m: MarkerSummary) => m.history.filter((v): v is number => v !== null).at(-2) as number;
  const change = (m: MarkerSummary) => {
    const { ref_low, ref_high, value } = m.latest;
    const span = ref_low !== null && ref_high !== null ? ref_high - ref_low : Math.abs(ref_high ?? ref_low ?? previous(m)) || 1;
    return Math.abs((value ?? 0) - previous(m)) / span;
  };
  return (
    charted.find((m) => m.latest.flag) ??
    alerts.map((a) => charted.find((m) => m.key === a.key)).find(Boolean) ??
    charted.find((m) => !m.latest.flag && outside(previous(m), m)) ??
    [...charted].sort((a, b) => change(b) - change(a))[0] ??
    markers[0] ??
    null
  );
}

function MarkerTable({ rows, showNotes, alerts }: { rows: Row[]; showNotes: boolean; alerts: Map<string, Alert> }) {
  const th = "px-3 py-3 text-left text-xs font-medium text-muted border-b border-line";
  return (
    <Card className="min-w-0 flex-[999_1_560px] overflow-hidden" aria-label="Latest results">
      <div className="flex flex-wrap items-baseline justify-between gap-3 px-6 pt-5 pb-2">
        <h2 className="m-0 font-serif text-[22px] font-medium">Latest results</h2>
        <span className="text-[13px] text-muted">{rows.length} markers</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] border-collapse">
          <thead>
            <tr>
              <th scope="col" className={`${th} pl-6`}>Marker</th>
              <th scope="col" className={th}>Latest</th>
              <th scope="col" className={th}>Reference range</th>
              <th scope="col" className={th}>History</th>
              <th scope="col" className={`${th} pr-6`}>Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ key, name, note, summary: m }) => {
              const tone = m?.latest.flag?.startsWith("H") ? "text-high" : m?.latest.flag?.startsWith("L") ? "text-low" : "";
              return (
                <tr key={key} className="border-b border-line align-top last:border-0 hover:bg-hover">
                  <td className="max-w-80 py-3.5 pr-3 pl-6">
                    {m ? (
                      <Link to="/markers/$key" params={{ key }} className="text-[15px] font-medium text-ink no-underline hover:underline">
                        {name}
                      </Link>
                    ) : (
                      <span className="text-[15px] font-medium">{name}</span>
                    )}
                    {showNotes && note ? (
                      <div className="mt-1 text-xs leading-snug text-muted">{note}</div>
                    ) : (
                      m?.panel && <div className="mt-1 text-xs text-muted">{formatPanel(m.panel)}</div>
                    )}
                  </td>
                  {m ? (
                    <>
                      <td className="px-3 py-3.5 whitespace-nowrap">
                        <span className={`tabular text-lg font-medium ${tone}`}>
                          {formatValue(m.latest.value, m.latest.comparator, m.latest.value_text)}
                        </span>{" "}
                        <span className="text-xs text-muted">{formatUnit(m.unit)}</span>
                      </td>
                      <td className="w-[30%] px-3 py-3.5">
                        <RangeBar value={m.latest.value} low={m.latest.ref_low} high={m.latest.ref_high} flag={m.latest.flag} history={m.history} />
                        <div className="tabular mt-2 text-xs text-muted">{rangeText(m.latest.ref_low, m.latest.ref_high, m.unit)}</div>
                      </td>
                      <td className="px-3 py-3.5">
                        <Sparkline values={m.history} />
                      </td>
                      <td className="py-3.5 pr-6 pl-3">
                        <StatusFlag flag={m.latest.flag} hasRange={m.latest.ref_low !== null || m.latest.ref_high !== null} />
                        {alerts.get(key) && alerts.get(key)!.kind !== "out_of_range" && (
                          <div className="mt-1 text-xs font-medium whitespace-nowrap text-clay-ink">{ALERT_LABEL[alerts.get(key)!.kind]}</div>
                        )}
                      </td>
                    </>
                  ) : (
                    <td colSpan={4} className="py-3.5 pr-6 pl-3 text-[13px] text-muted">
                      Not measured yet
                    </td>
                  )}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function FeaturedTrend({ marker, events }: { marker: MarkerSummary; events: LifeEvent[] }) {
  const detail = useQuery({ queryKey: ["marker", marker.key], queryFn: () => api.marker(marker.key) });
  const first = marker.history.find((v) => v !== null);
  return (
    <Card className="flex min-w-0 flex-[1_1_340px] flex-col gap-4 p-6" aria-label={`${marker.name} trend`}>
      <div className="flex flex-col gap-1.5">
        <Link to="/markers/$key" params={{ key: marker.key }} className="text-[13px] text-muted">
          {marker.name}
        </Link>
        <div className="flex items-baseline gap-2.5">
          <span className="font-serif text-5xl leading-none">{formatValue(marker.latest.value, marker.latest.comparator, marker.latest.value_text)}</span>
          <span className="text-sm text-muted">
            {formatUnit(marker.unit)}
            {first !== undefined && first !== marker.latest.value ? `, from ${formatNumber(first)}` : ""}
          </span>
        </div>
      </div>
      {detail.data ? <TrendChart points={detail.data.points} unit={detail.data.unit} events={events} height={220} /> : <Spinner />}
    </Card>
  );
}
