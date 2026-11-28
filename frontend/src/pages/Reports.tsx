import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api } from "../api";
import { Button, Card, EmptyState, PageHeader, Spinner } from "../components/ui";
import { formatDate } from "../format";

export function Reports() {
  const reports = useQuery({ queryKey: ["reports"], queryFn: api.reports });
  const [manual, setManual] = useState(false);
  if (reports.isPending) return <Spinner />;
  if (reports.isError) return <p className="text-high">Couldn't reach the Vial server.</p>;

  return (
    <>
      <PageHeader
        title="Reports"
        subtitle="Every report you've imported or entered, newest first."
        actions={
          !manual && (
            <Button variant="secondary" onClick={() => setManual(true)}>
              Enter a report by hand
            </Button>
          )
        }
      />
      {manual && <ManualReportForm onCancel={() => setManual(false)} />}
      {reports.data.length === 0 ? (
        <EmptyState title="No reports yet">
          <Link to="/import">Import your first report</Link>, or enter one by hand if Vial can't read your lab's PDFs.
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
                    <span className="text-[13px] text-muted">
                      {r.lab ?? r.filename ?? "Entered by hand"}
                      {r.document_id === null && r.lab ? " · entered by hand" : ""}
                    </span>
                  </div>
                  <span className="text-sm text-muted">
                    {r.observation_count} {r.observation_count === 1 ? "result" : "results"}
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

function ManualReportForm({ onCancel }: { onCancel: () => void }) {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const create = useMutation({
    mutationFn: api.createReport,
    onSuccess: (report) => {
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      navigate({ to: "/reports/$reportId", params: { reportId: String(report.id) } });
    },
  });
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const lab = String(f.get("lab") ?? "").trim();
    create.mutate({ collected_on: String(f.get("collected_on")), ...(lab ? { lab } : {}) });
  }
  const input = "min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink";
  return (
    <Card className="p-6" aria-label="Enter a report by hand">
      <form onSubmit={submit} className="flex flex-wrap items-end gap-4">
        <label className="flex flex-col gap-1.5 text-[13px] text-muted">
          Collected on
          <input name="collected_on" type="date" required className={input} />
        </label>
        <label className="flex min-w-56 flex-1 flex-col gap-1.5 text-[13px] text-muted">
          Lab (optional)
          <input name="lab" maxLength={200} className={input} />
        </label>
        <div className="flex gap-2">
          <Button type="submit" disabled={create.isPending}>
            Start report
          </Button>
          <Button variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
        </div>
        {create.isError && <p className="m-0 w-full text-sm text-high">{create.error.message}</p>}
      </form>
    </Card>
  );
}
