import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { api, type EventCategory, type LifeEvent, type LifeEventInput } from "../api";
import { Button, Card, EmptyState, PageHeader, Spinner } from "../components/ui";
import { formatDate } from "../format";

export const CATEGORIES: { id: EventCategory; label: string }[] = [
  { id: "diet", label: "Diet" },
  { id: "medication", label: "Medication" },
  { id: "supplement", label: "Supplement" },
  { id: "illness", label: "Illness" },
  { id: "procedure", label: "Procedure" },
  { id: "other", label: "Other" },
];
const LABEL = Object.fromEntries(CATEGORIES.map((c) => [c.id, c.label]));

export function Timeline() {
  const queryClient = useQueryClient();
  const events = useQuery({ queryKey: ["events"], queryFn: api.events });
  const [editing, setEditing] = useState<LifeEvent | null>(null);
  const refresh = () => {
    setEditing(null);
    queryClient.invalidateQueries({ queryKey: ["events"] });
  };
  const create = useMutation({ mutationFn: api.createEvent, onSuccess: refresh });
  const update = useMutation({
    mutationFn: ({ id, body }: { id: number; body: LifeEventInput }) => api.updateEvent(id, body),
    onSuccess: refresh,
  });
  const remove = useMutation({ mutationFn: api.deleteEvent, onSuccess: refresh });

  return (
    <>
      <PageHeader
        title="Timeline"
        subtitle="Diet changes, medication, supplements and illness. They appear on every trend chart, so you can see what might explain a change."
      />
      <div className="flex flex-wrap items-start gap-6">
        <Card className="min-w-0 flex-[1_1_320px] p-6" aria-label={editing ? "Edit event" : "Add event"}>
          <h2 className="m-0 mb-4 font-serif text-[22px] font-medium">{editing ? "Edit event" : "Add an event"}</h2>
          <EventForm
            key={editing?.id ?? "new"}
            initial={editing}
            pending={create.isPending || update.isPending}
            error={(create.error ?? update.error)?.message}
            onCancel={editing ? () => setEditing(null) : undefined}
            onSubmit={(body) => (editing ? update.mutate({ id: editing.id, body }) : create.mutate(body))}
          />
        </Card>
        <div className="min-w-0 flex-[999_1_480px]">
          {events.isPending ? (
            <Spinner />
          ) : !events.data?.length ? (
            <EmptyState title="No events yet">
              Add the things that might affect your results, like starting a gluten-free diet or a course of iron.
              Give a period an end date to show it as a shaded span.
            </EmptyState>
          ) : (
            <Card className="overflow-hidden" aria-label="Events">
              <ol className="m-0 list-none p-0">
                {events.data.map((e) => (
                  <li key={e.id} className="flex flex-wrap items-start gap-x-6 gap-y-2 border-b border-line px-6 py-4 last:border-0">
                    <div className="flex min-w-32 flex-col">
                      <span className="tabular text-[15px]">{formatDate(e.started_on)}</span>
                      {e.ended_on && <span className="text-xs text-muted">to {formatDate(e.ended_on)}</span>}
                    </div>
                    <div className="flex min-w-48 flex-1 flex-col gap-1">
                      <span className="text-[15px] font-medium">{e.title}</span>
                      <span className="text-xs text-muted">{LABEL[e.category] ?? e.category}</span>
                      {e.notes && <p className="m-0 text-[13px] leading-relaxed text-muted">{e.notes}</p>}
                    </div>
                    <div className="flex gap-1">
                      <Button variant="ghost" className="min-h-9 px-3" onClick={() => setEditing(e)}>
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        className="min-h-9 px-3"
                        onClick={() => {
                          if (window.confirm(`Delete "${e.title}"?`)) remove.mutate(e.id);
                        }}
                      >
                        Delete
                      </Button>
                    </div>
                  </li>
                ))}
              </ol>
            </Card>
          )}
        </div>
      </div>
    </>
  );
}

function EventForm({
  initial,
  pending,
  error,
  onSubmit,
  onCancel,
}: {
  initial: LifeEvent | null;
  pending: boolean;
  error?: string;
  onSubmit: (body: LifeEventInput) => void;
  onCancel?: () => void;
}) {
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const text = (k: string) => String(f.get(k) ?? "").trim();
    onSubmit({
      title: text("title"),
      started_on: text("started_on"),
      ended_on: text("ended_on") || null,
      category: text("category") as EventCategory,
      notes: text("notes") || null,
    });
  }
  const input = "min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink";
  const label = "flex flex-col gap-1.5 text-[13px] text-muted";
  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <label className={label}>
        What happened
        <input name="title" required maxLength={200} defaultValue={initial?.title} placeholder="Started gluten-free diet" className={input} />
      </label>
      <div className="flex flex-wrap gap-3">
        <label className={`${label} flex-1`}>
          From
          <input name="started_on" type="date" required defaultValue={initial?.started_on} className={input} />
        </label>
        <label className={`${label} flex-1`}>
          Until (optional)
          <input name="ended_on" type="date" defaultValue={initial?.ended_on ?? ""} className={input} />
        </label>
      </div>
      <label className={label}>
        Type
        <select name="category" defaultValue={initial?.category ?? "other"} className={input}>
          {CATEGORIES.map((c) => (
            <option key={c.id} value={c.id}>
              {c.label}
            </option>
          ))}
        </select>
      </label>
      <label className={label}>
        Notes (optional)
        <textarea name="notes" rows={3} maxLength={2000} defaultValue={initial?.notes ?? ""} className={`${input} py-2`} />
      </label>
      {error && (
        <p role="alert" className="m-0 text-sm text-high">
          {error}
        </p>
      )}
      <div className="flex gap-2">
        <Button type="submit" disabled={pending}>
          {initial ? "Save" : "Add event"}
        </Button>
        {onCancel && (
          <Button variant="ghost" onClick={onCancel}>
            Cancel
          </Button>
        )}
      </div>
    </form>
  );
}
