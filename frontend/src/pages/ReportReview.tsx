import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "@tanstack/react-router";
import { useState, type FormEvent } from "react";
import { api, type Observation, type ReportDetail } from "../api";
import { PdfPreview } from "../components/PdfPreview";
import { Button, Card, PageHeader, Spinner, StatusFlag } from "../components/ui";
import { formatDate, formatPanel, formatUnit, formatValue, namesDiffer, rangeText } from "../format";

export function ReportReview() {
  const { reportId } = useParams({ from: "/reports/$reportId" });
  const id = Number(reportId);
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const report = useQuery({ queryKey: ["report", id], queryFn: () => api.report(id) });
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const refresh = (updated?: ReportDetail) => {
    if (updated) queryClient.setQueryData(["report", id], updated);
    else queryClient.invalidateQueries({ queryKey: ["report", id] });
    queryClient.invalidateQueries({ queryKey: ["reports"] });
    queryClient.invalidateQueries({ queryKey: ["markers"] });
  };

  const update = useMutation({ mutationFn: (body: { collected_on?: string | null; lab?: string }) => api.updateReport(id, body), onSuccess: refresh });
  const confirm = useMutation({ mutationFn: () => api.confirmReport(id), onSuccess: refresh });
  const remove = useMutation({
    mutationFn: () => api.deleteReport(id),
    onSuccess: () => {
      queryClient.invalidateQueries();
      navigate({ to: "/reports" });
    },
  });

  if (report.isPending) return <Spinner />;
  if (report.isError) return <p className="text-high">This report couldn't be loaded.</p>;
  const r = report.data;
  const toCheck = r.observations.filter((o) => o.needs_review).length;
  const selected = r.observations.find((o) => o.id === selectedId) ?? null;

  return (
    <>
      <PageHeader
        title={r.status === "draft" ? "Review report" : formatDate(r.collected_on)}
        subtitle={
          r.status === "draft"
            ? toCheck
              ? `${toCheck} of ${r.observations.length} results need a look before you confirm.`
              : `All ${r.observations.length} results were read cleanly. Check them against the original, then confirm.`
            : `${r.lab ?? r.filename ?? "Manual entry"} · ${r.observations.length} results`
        }
        actions={
          <>
            <Button
              variant="danger"
              disabled={remove.isPending}
              onClick={() => {
                if (window.confirm("Delete this report and its stored PDF? This can't be undone.")) remove.mutate();
              }}
            >
              Delete
            </Button>
            {r.status === "draft" && (
              <Button onClick={() => confirm.mutate()} disabled={confirm.isPending || !r.collected_on}>
                Confirm report
              </Button>
            )}
          </>
        }
      />

      {confirm.isError && (
        <p role="alert" className="m-0 text-sm text-high">
          {confirm.error.message}
        </p>
      )}

      <Card className="flex flex-wrap gap-x-10 gap-y-4 px-6 py-5">
        <label className="flex flex-col gap-1.5 text-[13px] text-muted">
          Collected on
          <input
            type="date"
            defaultValue={r.collected_on ?? ""}
            onChange={(e) => update.mutate({ collected_on: e.target.value || null })}
            className="min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink"
          />
        </label>
        <label className="flex min-w-64 flex-1 flex-col gap-1.5 text-[13px] text-muted">
          Lab
          <input
            type="text"
            defaultValue={r.lab ?? ""}
            onBlur={(e) => e.target.value !== (r.lab ?? "") && update.mutate({ lab: e.target.value })}
            className="min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink"
          />
        </label>
        <div className="flex flex-col gap-1.5 text-[13px] text-muted">
          Read with
          <span className="min-h-11 content-center text-[15px] text-ink">
            {r.extractor === "generic_table" ? "Generic table reader" : r.extractor ?? "Manual entry"}
            {r.parser_version ? ` · parser ${r.parser_version}` : ""}
          </span>
        </div>
      </Card>

      <div className="flex flex-wrap items-start gap-6">
        <Card className="min-w-0 flex-[999_1_560px] overflow-hidden" aria-label="Results">
          <ul className="m-0 list-none p-0">
            {r.observations.map((o) => (
              <ObservationRow
                key={o.id}
                obs={o}
                selected={o.id === selectedId}
                onSelect={() => setSelectedId(o.id)}
                onChanged={() => refresh()}
              />
            ))}
          </ul>
        </Card>
        {r.document_id !== null && (
          <Card className="min-w-0 flex-[1_1_420px] p-4 lg:sticky lg:top-4">
            <PdfPreview url={api.documentUrl(r.document_id)} selected={selected} />
          </Card>
        )}
      </div>
    </>
  );
}

function ObservationRow({
  obs,
  selected,
  onSelect,
  onChanged,
}: {
  obs: Observation;
  selected: boolean;
  onSelect: () => void;
  onChanged: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const save = useMutation({
    mutationFn: (body: Parameters<typeof api.updateObservation>[1]) => api.updateObservation(obs.id, body),
    onSuccess: () => {
      setEditing(false);
      onChanged();
    },
  });
  const accept = useMutation({ mutationFn: () => api.acceptObservation(obs.id), onSuccess: onChanged });
  const remove = useMutation({ mutationFn: () => api.deleteObservation(obs.id), onSuccess: onChanged });

  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    save.mutate({
      name: String(f.get("name")),
      value_text: String(f.get("value")),
      unit: String(f.get("unit")),
      ref_text: String(f.get("range")),
    });
  }

  const tone = obs.flag?.startsWith("H") ? "text-high" : obs.flag?.startsWith("L") ? "text-low" : "";
  return (
    <li
      className={`border-b border-line last:border-0 ${obs.needs_review ? "bg-warn-bg" : ""} ${
        selected ? "outline-2 -outline-offset-2 outline-clay" : ""
      }`}
    >
      <div className="grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-5 gap-y-1.5 px-6 py-3 md:grid-cols-[minmax(9rem,1fr)_7.5rem_7rem_5.5rem_auto]">
        <button
          type="button"
          onClick={onSelect}
          className="col-span-2 flex min-w-0 cursor-pointer flex-col items-start gap-0.5 border-0 bg-transparent p-0 text-left text-ink md:col-span-1"
          aria-pressed={selected}
        >
          <span className="text-[15px] font-medium">{obs.display_name}</span>
          <span className="text-xs text-muted">
            {namesDiffer(obs.raw_name, obs.display_name) ? `Printed as "${obs.raw_name}"` : formatPanel(obs.panel)}
          </span>
        </button>
        <span className="whitespace-nowrap">
          <span className={`tabular text-lg font-medium ${tone}`}>
            {formatValue(obs.value, obs.comparator, obs.value_text)}
          </span>{" "}
          <span className="text-xs text-muted">{formatUnit(obs.unit)}</span>
        </span>
        <span className="tabular text-[13px] text-muted">
          {obs.ref_low !== null || obs.ref_high !== null ? rangeText(obs.ref_low, obs.ref_high) : obs.ref_text ?? "No range"}
        </span>
        <span>
          <StatusFlag flag={obs.flag} hasRange={obs.ref_low !== null || obs.ref_high !== null} />
        </span>
        <div className="flex justify-end gap-1">
          {obs.needs_review && (
            <Button variant="ghost" className="min-h-9 px-3" onClick={() => accept.mutate()}>
              Looks right
            </Button>
          )}
          <Button variant="ghost" className="min-h-9 px-3" onClick={() => setEditing((v) => !v)} aria-expanded={editing}>
            {editing ? "Cancel" : "Edit"}
          </Button>
        </div>
      </div>

      {obs.needs_review && obs.issues.length > 0 && (
        <ul className="m-0 list-none px-6 pb-3 text-[13px] text-clay-ink">
          {obs.issues.map((i) => (
            <li key={i.code}>{i.message}</li>
          ))}
        </ul>
      )}
      {obs.notes && !editing && <p className="m-0 px-6 pb-3 text-[13px] leading-relaxed text-muted">{obs.notes}</p>}

      {editing && (
        <form onSubmit={submit} className="flex flex-wrap items-end gap-3 border-t border-line bg-surface px-6 py-4">
          <Field name="name" label="Name" defaultValue={obs.display_name} wide />
          <Field name="value" label="Result" defaultValue={obs.value_text} />
          <Field name="unit" label="Unit" defaultValue={obs.unit ?? ""} />
          <Field name="range" label="Reference range" defaultValue={obs.ref_text ?? ""} placeholder="e.g. 30 - 400" />
          <div className="flex gap-2">
            <Button type="submit" disabled={save.isPending}>
              Save
            </Button>
            <Button
              variant="danger"
              onClick={() => {
                if (window.confirm(`Remove ${obs.display_name} from this report?`)) remove.mutate();
              }}
            >
              Remove
            </Button>
          </div>
          {save.isError && <p className="m-0 w-full text-sm text-high">{save.error.message}</p>}
        </form>
      )}
    </li>
  );
}

function Field({
  name,
  label,
  defaultValue,
  placeholder,
  wide = false,
}: {
  name: string;
  label: string;
  defaultValue: string;
  placeholder?: string;
  wide?: boolean;
}) {
  return (
    <label className={`flex flex-col gap-1.5 text-[13px] text-muted ${wide ? "min-w-56 flex-[2_1_14rem]" : "min-w-28 flex-1"}`}>
      {label}
      <input
        name={name}
        defaultValue={defaultValue}
        placeholder={placeholder}
        className="min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink"
      />
    </label>
  );
}
