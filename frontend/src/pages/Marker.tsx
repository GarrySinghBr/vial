import { useQuery } from "@tanstack/react-query";
import { Link, useParams } from "@tanstack/react-router";
import { api } from "../api";
import { AlertBanner } from "../components/Alerts";
import { TrendChart } from "../components/charts";
import { Card, PageHeader, Spinner, StatusFlag } from "../components/ui";
import { formatDate, formatUnit, formatValue, rangeText } from "../format";

export function Marker() {
  const { key } = useParams({ from: "/markers/$key" });
  const marker = useQuery({ queryKey: ["marker", key], queryFn: () => api.marker(key) });
  const alerts = useQuery({ queryKey: ["alerts"], queryFn: api.alerts });
  const events = useQuery({ queryKey: ["events"], queryFn: api.events });
  const analytes = useQuery({ queryKey: ["analytes"], queryFn: api.analytes, staleTime: Infinity });

  if (marker.isPending) return <Spinner />;
  if (marker.isError) return <p className="text-high">No confirmed results for this marker.</p>;
  const m = marker.data;
  const latest = m.points.at(-1);
  const note = analytes.data?.find((a) => a.id === m.analyte_id)?.note;
  const alert = alerts.data?.find((a) => a.key === key);

  return (
    <>
      <PageHeader
        title={m.name}
        subtitle={
          <>
            {note && <span className="mb-1 block max-w-prose text-ink">{note}</span>}
            {m.points.length} {m.points.length === 1 ? "result" : "results"}
            {m.loinc && <> · LOINC {m.loinc}</>}
          </>
        }
      />
      {alert && <AlertBanner alert={alert} />}
      <div className="flex flex-wrap items-start gap-6">
        <Card className="flex min-w-0 flex-[999_1_560px] flex-col gap-5 p-6" aria-label="Trend">
          {latest && (
            <div className="flex flex-wrap items-baseline gap-3">
              <span className="font-serif text-6xl leading-none">
                {formatValue(latest.value, latest.comparator, latest.value_text)}
              </span>
              <span className="text-[15px] text-muted">
                {formatUnit(m.unit)} on {formatDate(latest.collected_on)}
              </span>
              <StatusFlag flag={latest.flag} hasRange={latest.ref_low !== null || latest.ref_high !== null} />
            </div>
          )}
          <TrendChart points={m.points} unit={m.unit} events={events.data ?? []} />
          {m.unconvertible > 0 && (
            <p className="m-0 text-[13px] text-muted">
              {m.unconvertible} {m.unconvertible === 1 ? "result is" : "results are"} not shown because their unit
              couldn't be converted to {formatUnit(m.unit)}.
            </p>
          )}
        </Card>
        <Card className="min-w-0 flex-[1_1_320px] overflow-hidden" aria-label="All results">
          <h2 className="m-0 px-6 pt-5 pb-3 font-serif text-[22px] font-medium">All results</h2>
          <ul className="m-0 list-none p-0">
            {[...m.points].reverse().map((p) => (
              <li key={p.observation_id} className="border-t border-line">
                <Link
                  to="/reports/$reportId"
                  params={{ reportId: String(p.report_id) }}
                  className="flex items-center justify-between gap-4 px-6 py-3 text-ink no-underline hover:bg-hover"
                >
                  <span className="flex flex-col">
                    <span className="text-[15px]">{formatDate(p.collected_on)}</span>
                    <span className="tabular text-xs text-muted">{rangeText(p.ref_low, p.ref_high, p.unit)}</span>
                  </span>
                  <span className="flex flex-col items-end">
                    <span className="tabular text-lg font-medium">
                      {formatValue(p.value, p.comparator, p.value_text)}
                    </span>
                    <StatusFlag flag={p.flag} hasRange={p.ref_low !== null || p.ref_high !== null} />
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </>
  );
}
