import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "@tanstack/react-router";
import { api, type Alert } from "../api";
import { formatDate } from "../format";
import { Card } from "./ui";

export const ALERT_LABEL: Record<Alert["kind"], string> = {
  out_of_range: "Out of range",
  steady_change: "Steady change",
  near_limit: "Near a limit",
  off_baseline: "Unusual for you",
};

function AlertIcon({ alert }: { alert: Alert }) {
  const tone = alert.severity === "attention" ? (alert.direction === "down" ? "text-low" : "text-high") : "text-clay-ink";
  const glyph = alert.direction === "up" ? "▲" : alert.direction === "down" ? "▼" : "●";
  return (
    <span aria-hidden="true" className={`mt-0.5 text-sm ${tone}`}>
      {glyph}
    </span>
  );
}

function useDismiss() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: api.dismissAlert,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["alerts"] }),
  });
}

/** "Worth a look": results out of range, or drifting while still in range. */
export function AlertsCard({ alerts }: { alerts: Alert[] }) {
  const dismiss = useDismiss();
  if (!alerts.length) return null;
  return (
    <Card className="overflow-hidden" aria-label="Worth a look">
      <div className="flex flex-wrap items-baseline justify-between gap-3 px-6 pt-5 pb-2">
        <h2 className="m-0 font-serif text-[22px] font-medium">Worth a look</h2>
        <span className="text-[13px] text-muted">
          {alerts.length} {alerts.length === 1 ? "marker" : "markers"}
        </span>
      </div>
      <ul className="m-0 list-none p-0">
        {alerts.map((a) => (
          <li key={`${a.key}-${a.kind}`} className="flex flex-wrap items-start gap-x-4 gap-y-2 border-t border-line px-6 py-3.5">
            <AlertIcon alert={a} />
            <div className="flex min-w-60 flex-1 flex-col gap-0.5">
              <div className="flex flex-wrap items-baseline gap-x-2">
                <Link to="/markers/$key" params={{ key: a.key }} className="text-[15px] font-medium text-ink no-underline hover:underline">
                  {a.name}
                </Link>
                <span className="text-xs text-muted">
                  {ALERT_LABEL[a.kind]} · {formatDate(a.latest_on)}
                </span>
              </div>
              <p className="m-0 text-sm leading-relaxed text-muted">{a.message}</p>
            </div>
            <button
              type="button"
              onClick={() => dismiss.mutate(a)}
              className="min-h-9 cursor-pointer rounded-full border-0 bg-transparent px-3 text-[13px] text-muted hover:bg-hover hover:text-ink"
              aria-label={`Dismiss the ${a.name} alert until the next result`}
            >
              Dismiss
            </button>
          </li>
        ))}
      </ul>
      <p className="m-0 border-t border-line px-6 py-3 text-xs text-muted">
        Vial compares each result with your own history. These notes help you decide what to ask about; they aren't
        a diagnosis. A dismissed note comes back if a newer result still qualifies.
      </p>
    </Card>
  );
}

/** The alert for one marker, shown on its page. */
export function AlertBanner({ alert }: { alert: Alert }) {
  const dismiss = useDismiss();
  return (
    <div
      role="note"
      className={`flex flex-wrap items-start gap-x-3 gap-y-2 rounded-xl border px-5 py-4 ${
        alert.severity === "attention" ? "border-line bg-warn-bg" : "border-line bg-surface"
      }`}
    >
      <AlertIcon alert={alert} />
      <div className="flex min-w-60 flex-1 flex-col gap-0.5">
        <span className="text-sm font-medium">{ALERT_LABEL[alert.kind]}</span>
        <p className="m-0 text-sm leading-relaxed text-muted">{alert.message}</p>
      </div>
      <button
        type="button"
        onClick={() => dismiss.mutate(alert)}
        className="min-h-9 cursor-pointer rounded-full border-0 bg-transparent px-3 text-[13px] text-muted hover:bg-hover hover:text-ink"
      >
        Dismiss
      </button>
    </div>
  );
}
