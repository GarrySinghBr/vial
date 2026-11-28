import { useQuery } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { api } from "../api";
import { Card, EmptyState, PageHeader, Spinner } from "../components/ui";
import { formatDate } from "../format";

export function Reports() {
  const reports = useQuery({ queryKey: ["reports"], queryFn: api.reports });
  if (reports.isPending) return <Spinner />;
  if (reports.isError) return <p className="text-high">Couldn't reach the Vial server.</p>;

  return (
    <>
      <PageHeader title="Reports" subtitle="Every report you've imported, newest first." />
      {reports.data.length === 0 ? (
        <EmptyState title="No reports yet">
          <Link to="/import">Import your first report</Link>
        </EmptyState>
      ) : (
        <Card className="overflow-hidden">
          <ul className="m-0 list-none p-0">
            {reports.data.map((r) => (
              <li key={r.id} className="border-b border-line last:border-0">
                <Link
                  to="/reports/$reportId"
                  params={{ reportId: String(r.id) }}
                  className="flex flex-wrap items-center gap-x-6 gap-y-2 px-6 py-4 text-ink no-underline hover:bg-hover"
                >
                  <div className="flex min-w-48 flex-1 flex-col gap-1">
                    <span className="font-serif text-xl">{formatDate(r.collected_on)}</span>
                    <span className="text-[13px] text-muted">{r.lab ?? r.filename ?? "Manual entry"}</span>
                  </div>
                  <span className="text-sm text-muted">
                    {r.observation_count} results
                    {r.out_of_range_count > 0 && `, ${r.out_of_range_count} out of range`}
                  </span>
                  {r.status === "draft" ? (
                    <span className="rounded-full bg-warn-bg px-3 py-1 text-xs font-medium text-clay-ink">
                      Draft{r.needs_review_count ? `, ${r.needs_review_count} to check` : ""}
                    </span>
                  ) : (
                    <span className="rounded-full bg-band px-3 py-1 text-xs font-medium text-muted">Confirmed</span>
                  )}
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}
