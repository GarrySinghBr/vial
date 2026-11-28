import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { api, type MarkerView, type ViewTemplate } from "../api";
import { Button, Card, PageHeader, Spinner } from "../components/ui";

/** Create a view from a template or by picking markers; or edit one. */
export function NewView() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const templates = useQuery({ queryKey: ["view-templates"], queryFn: api.viewTemplates, staleTime: Infinity });
  const analytes = useQuery({ queryKey: ["analytes"], queryFn: api.analytes, staleTime: Infinity });
  const [custom, setCustom] = useState(false);

  const create = useMutation({
    mutationFn: api.createView,
    onSuccess: (view) => {
      queryClient.invalidateQueries({ queryKey: ["views"] });
      navigate({ to: "/", search: { view: view.id } });
    },
  });

  if (custom) {
    return (
      <>
        <PageHeader title="Build a view" subtitle="Name it and choose the markers to keep an eye on, in the order you want them." />
        <ViewForm
          pending={create.isPending}
          error={create.error?.message}
          submitLabel="Create view"
          onCancel={() => setCustom(false)}
          onSubmit={(name, markers) => create.mutate({ name, markers })}
        />
      </>
    );
  }

  const names = new Map((analytes.data ?? []).map((a) => [a.id, a.name]));
  return (
    <>
      <PageHeader
        title="New view"
        subtitle="A view focuses the overview on the markers that matter for a condition or a question you're following."
        actions={<Button onClick={() => setCustom(true)}>Pick markers yourself</Button>}
      />
      {templates.isPending ? (
        <Spinner />
      ) : (
        <div className="grid gap-4 [grid-template-columns:repeat(auto-fill,minmax(280px,1fr))]">
          {templates.data?.map((t) => (
            <TemplateCard
              key={t.id}
              template={t}
              names={names}
              pending={create.isPending}
              onUse={() => create.mutate({ template: t.id })}
            />
          ))}
        </div>
      )}
      {create.isError && (
        <p role="alert" className="m-0 text-sm text-high">
          {create.error.message}
        </p>
      )}
    </>
  );
}

function TemplateCard({
  template,
  names,
  pending,
  onUse,
}: {
  template: ViewTemplate;
  names: Map<string, string>;
  pending: boolean;
  onUse: () => void;
}) {
  return (
    <Card className="flex flex-col gap-3 p-5">
      <h2 className="m-0 font-serif text-[22px] font-medium">{template.name}</h2>
      <p className="m-0 text-sm leading-relaxed text-muted">{template.description}</p>
      <p className="m-0 text-[13px] text-ink">{template.markers.map((k) => names.get(k) ?? k).join(", ")}</p>
      <div className="mt-auto pt-2">
        <Button variant="secondary" onClick={onUse} disabled={pending}>
          Use this view
        </Button>
      </div>
    </Card>
  );
}

export function EditView() {
  const { viewId } = useParams({ from: "/views/$viewId" });
  const id = Number(viewId);
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const views = useQuery({ queryKey: ["views"], queryFn: api.views });
  const done = (view?: MarkerView) => {
    queryClient.invalidateQueries({ queryKey: ["views"] });
    navigate({ to: "/", search: view ? { view: view.id } : {} });
  };
  const update = useMutation({
    mutationFn: ({ name, markers }: { name: string; markers: string[] }) => api.updateView(id, { name, markers }),
    onSuccess: done,
  });
  const remove = useMutation({ mutationFn: () => api.deleteView(id), onSuccess: () => done() });

  if (views.isPending) return <Spinner />;
  const view = views.data?.find((v) => v.id === id);
  if (!view) return <p className="text-high">This view doesn't exist.</p>;

  return (
    <>
      <PageHeader
        title="Edit view"
        actions={
          <Button
            variant="danger"
            onClick={() => {
              if (window.confirm(`Delete the "${view.name}" view? Your results aren't affected.`)) remove.mutate();
            }}
          >
            Delete view
          </Button>
        }
      />
      <ViewForm
        initialName={view.name}
        initialMarkers={view.markers}
        pending={update.isPending}
        error={update.error?.message}
        submitLabel="Save"
        onCancel={() => navigate({ to: "/", search: { view: view.id } })}
        onSubmit={(name, markers) => update.mutate({ name, markers })}
      />
    </>
  );
}

/** Name plus a searchable marker picker with an ordered selection. */
function ViewForm({
  initialName = "",
  initialMarkers = [],
  pending,
  error,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initialName?: string;
  initialMarkers?: string[];
  pending: boolean;
  error?: string;
  submitLabel: string;
  onSubmit: (name: string, markers: string[]) => void;
  onCancel: () => void;
}) {
  const analytes = useQuery({ queryKey: ["analytes"], queryFn: api.analytes, staleTime: Infinity });
  const markers = useQuery({ queryKey: ["markers"], queryFn: api.markers });
  const [name, setName] = useState(initialName);
  const [selected, setSelected] = useState<string[]>(initialMarkers);
  const [query, setQuery] = useState("");

  // Everything that can go in a view: markers you've measured (including ones
  // Vial doesn't recognize), then every other marker Vial knows.
  const options = useMemo(() => {
    const measured = new Map((markers.data ?? []).map((m) => [m.key, m.name]));
    const all = new Map<string, { name: string; measured: boolean }>();
    for (const [key, n] of measured) all.set(key, { name: n, measured: true });
    for (const a of analytes.data ?? []) if (!all.has(a.id)) all.set(a.id, { name: a.name, measured: false });
    return all;
  }, [markers.data, analytes.data]);

  const label = (key: string) => options.get(key)?.name ?? key.replace(/^name:/, "");
  const q = query.trim().toLowerCase();
  const visible = [...options.entries()]
    .filter(([, o]) => !q || o.name.toLowerCase().includes(q))
    .sort(([, a], [, b]) => Number(b.measured) - Number(a.measured) || a.name.localeCompare(b.name));

  const toggle = (key: string) => setSelected((s) => (s.includes(key) ? s.filter((k) => k !== key) : [...s, key]));
  const move = (i: number, d: -1 | 1) =>
    setSelected((s) => {
      const next = [...s];
      [next[i], next[i + d]] = [next[i + d], next[i]];
      return next;
    });
  const input = "min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink";

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        onSubmit(name.trim(), selected);
      }}
      className="flex flex-col gap-6"
    >
      <Card className="flex flex-col gap-4 p-6">
        <label className="flex max-w-md flex-col gap-1.5 text-[13px] text-muted">
          Name
          <input value={name} onChange={(e) => setName(e.target.value)} required maxLength={100} placeholder="e.g. Iron and energy" className={input} />
        </label>
      </Card>

      <div className="flex flex-wrap items-start gap-6">
        <Card className="flex min-w-0 flex-[999_1_420px] flex-col" aria-label="Markers">
          <div className="flex flex-col gap-3 border-b border-line p-5">
            <h2 className="m-0 font-serif text-[22px] font-medium">Markers</h2>
            <label className="flex flex-col gap-1.5 text-[13px] text-muted">
              Search
              <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Ferritin, TSH…" className={input} />
            </label>
          </div>
          {analytes.isPending || markers.isPending ? (
            <div className="p-5">
              <Spinner />
            </div>
          ) : (
            <ul className="m-0 max-h-[28rem] list-none overflow-y-auto p-0">
              {visible.map(([key, o]) => (
                <li key={key} className="border-b border-line last:border-0">
                  <label className="flex min-h-11 cursor-pointer items-center gap-3 px-5 py-2 hover:bg-hover">
                    <input type="checkbox" checked={selected.includes(key)} onChange={() => toggle(key)} className="size-4 accent-[var(--ink)]" />
                    <span className="flex-1 text-[15px]">{o.name}</span>
                    <span className="text-xs text-muted">{o.measured ? "Measured" : "Not measured yet"}</span>
                  </label>
                </li>
              ))}
              {visible.length === 0 && <li className="px-5 py-4 text-sm text-muted">No markers match "{query}".</li>}
            </ul>
          )}
        </Card>

        <Card className="flex min-w-0 flex-[1_1_300px] flex-col" aria-label="In this view">
          <h2 className="m-0 border-b border-line p-5 font-serif text-[22px] font-medium">In this view ({selected.length})</h2>
          {selected.length === 0 ? (
            <p className="m-0 p-5 text-sm text-muted">Tick markers on the left to add them.</p>
          ) : (
            <ol className="m-0 list-none p-0">
              {selected.map((key, i) => (
                <li key={key} className="flex items-center gap-2 border-b border-line px-5 py-2 last:border-0">
                  <span className="tabular w-6 text-xs text-muted">{i + 1}</span>
                  <span className="flex-1 text-[15px]">{label(key)}</span>
                  <Button variant="ghost" className="min-h-9 px-2" aria-label={`Move ${label(key)} up`} disabled={i === 0} onClick={() => move(i, -1)}>
                    ↑
                  </Button>
                  <Button
                    variant="ghost"
                    className="min-h-9 px-2"
                    aria-label={`Move ${label(key)} down`}
                    disabled={i === selected.length - 1}
                    onClick={() => move(i, 1)}
                  >
                    ↓
                  </Button>
                  <Button variant="ghost" className="min-h-9 px-2" aria-label={`Remove ${label(key)}`} onClick={() => toggle(key)}>
                    ✕
                  </Button>
                </li>
              ))}
            </ol>
          )}
        </Card>
      </div>

      {error && (
        <p role="alert" className="m-0 text-sm text-high">
          {error}
        </p>
      )}
      <div className="flex gap-2">
        <Button type="submit" disabled={pending || !name.trim() || selected.length === 0}>
          {submitLabel}
        </Button>
        <Button variant="ghost" onClick={onCancel}>
          Cancel
        </Button>
      </div>
    </form>
  );
}
