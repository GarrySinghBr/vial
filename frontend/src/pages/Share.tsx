import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState, type ReactNode } from "react";
import { api, type Profile, type ShareOptions } from "../api";
import { Button, Card, PageHeader, Spinner } from "../components/ui";

const input = "min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink";
const label = "flex flex-col gap-1.5 text-[13px] text-muted";
const linkButton =
  "inline-flex min-h-11 items-center justify-center rounded-full border border-ink px-5 text-sm font-medium text-ink no-underline hover:bg-hover";

function isoDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

export function Share() {
  const profiles = useQuery({ queryKey: ["profiles"], queryFn: api.profiles });
  const views = useQuery({ queryKey: ["views"], queryFn: api.views });
  const [o, setO] = useState<ShareOptions>({ start: "", end: "", view: null, events: true, pdfs: true });
  const [copied, setCopied] = useState<"idle" | "done" | "failed">("idle");
  const [previewKey, setPreviewKey] = useState(0);
  const frame = useRef<HTMLIFrameElement>(null);
  const set = (patch: Partial<ShareOptions>) => {
    setO((prev) => ({ ...prev, ...patch }));
    setCopied("idle");
  };

  async function copyText() {
    try {
      const res = await fetch(api.shareUrl("summary.txt", o));
      await navigator.clipboard.writeText(await res.text());
      setCopied("done");
    } catch {
      setCopied("failed");
    }
  }

  return (
    <>
      <PageHeader
        title="For your doctor"
        subtitle="One summary instead of a stack of reports: every result side by side, what's worth a look, and your life events."
      />

      <div className="flex flex-wrap items-start gap-6">
        <Card className="flex min-w-0 flex-[1_1_320px] flex-col gap-5 p-6" aria-label="What to include">
          <h2 className="m-0 font-serif text-[22px] font-medium">What to include</h2>
          {profiles.data?.[0] && <PersonFields profile={profiles.data[0]} onSaved={() => setPreviewKey((k) => k + 1)} />}

          <fieldset className="m-0 flex flex-col gap-3 border-0 p-0">
            <legend className="mb-2 text-[13px] text-muted">Period</legend>
            <div className="flex flex-wrap gap-2">
              <Button variant={!o.start && !o.end ? "primary" : "secondary"} className="min-h-9 px-4" onClick={() => set({ start: "", end: "" })}>
                All results
              </Button>
              <Button
                variant={o.start === isoDaysAgo(365) && !o.end ? "primary" : "secondary"}
                className="min-h-9 px-4"
                onClick={() => set({ start: isoDaysAgo(365), end: "" })}
              >
                Last 12 months
              </Button>
            </div>
            <div className="flex flex-wrap gap-3">
              <label className={`${label} flex-1`}>
                From
                <input type="date" value={o.start} onChange={(e) => set({ start: e.target.value })} className={input} />
              </label>
              <label className={`${label} flex-1`}>
                To
                <input type="date" value={o.end} onChange={(e) => set({ end: e.target.value })} className={input} />
              </label>
            </div>
          </fieldset>

          <label className={label}>
            Markers
            <select
              value={o.view ?? ""}
              onChange={(e) => set({ view: e.target.value ? Number(e.target.value) : null })}
              className={input}
            >
              <option value="">All markers</option>
              {views.data?.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name}
                </option>
              ))}
            </select>
          </label>

          <div className="flex flex-col gap-2">
            <Check checked={o.events} onChange={(events) => set({ events })}>
              Life events
            </Check>
            <Check checked={o.pdfs} onChange={(pdfs) => set({ pdfs })}>
              Original lab reports (PDFs), in the zip and email
            </Check>
          </div>
        </Card>

        <div className="grid min-w-0 flex-[999_1_480px] gap-4 [grid-template-columns:repeat(auto-fill,minmax(240px,1fr))]">
          <Way title="Print or save as PDF" text="Opens your browser's print dialog. Choose “Save as PDF” to keep a file.">
            <Button onClick={() => frame.current?.contentWindow?.print()}>Print summary</Button>
          </Way>
          <Way title="Everything in a zip" text="The summary, a spreadsheet of every result and, if chosen, the original reports.">
            <a href={api.shareUrl("bundle.zip", o)} download className={linkButton}>
              Download .zip
            </a>
          </Way>
          <Way
            title="Email draft"
            text="Opens in your own mail app (Outlook, Apple Mail, Thunderbird) with the files attached. Add your doctor's address and send. Vial never sends anything itself."
          >
            <a href={api.shareUrl("email.eml", o)} download className={linkButton}>
              Download email draft
            </a>
          </Way>
          <Way title="Copy as text" text="For a patient portal message or an email body. Copies the summary to your clipboard.">
            <Button variant="secondary" onClick={copyText}>
              {copied === "done" ? "Copied" : "Copy summary"}
            </Button>
            {copied === "failed" && <p className="m-0 text-[13px] text-high">Your browser blocked the clipboard.</p>}
          </Way>
          <Way title="Spreadsheet" text="Every result you've ever imported, with the text exactly as printed, as CSV.">
            <a href={api.exportUrls.results} download className={linkButton}>
              Download .csv
            </a>
          </Way>
        </div>
      </div>

      <Card className="overflow-hidden" aria-label="Preview">
        <div className="flex flex-wrap items-baseline justify-between gap-3 border-b border-line px-6 py-4">
          <h2 className="m-0 font-serif text-[22px] font-medium">Preview</h2>
          <a href={api.shareUrl("summary.html", o)} target="_blank" rel="noreferrer" className="text-sm text-muted">
            Open in a new tab
          </a>
        </div>
        <iframe
          key={previewKey}
          ref={frame}
          title="Summary preview"
          src={api.shareUrl("summary.html", o)}
          className="block h-[720px] w-full border-0 bg-white"
        />
      </Card>
    </>
  );
}

function Way({ title, text, children }: { title: string; text: string; children: ReactNode }) {
  return (
    <Card className="flex flex-col gap-3 p-5">
      <h3 className="m-0 font-serif text-lg font-medium">{title}</h3>
      <p className="m-0 flex-1 text-sm leading-relaxed text-muted">{text}</p>
      <div className="flex flex-col items-start gap-2">{children}</div>
    </Card>
  );
}

function Check({ checked, onChange, children }: { checked: boolean; onChange: (v: boolean) => void; children: ReactNode }) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-3 text-[15px]">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} className="size-4 accent-[var(--ink)]" />
      {children}
    </label>
  );
}

/** Name, birth year and sex, as printed at the top of the summary. */
function PersonFields({ profile, onSaved }: { profile: Profile; onSaved: () => void }) {
  const queryClient = useQueryClient();
  const save = useMutation({
    mutationFn: (body: Partial<Omit<Profile, "id">>) => api.updateProfile(profile.id, body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["profiles"] });
      onSaved();
    },
  });
  if (!profile) return <Spinner />;
  return (
    <fieldset className="m-0 flex flex-col gap-3 border-0 p-0">
      <legend className="mb-2 text-[13px] text-muted">On the summary</legend>
      <label className={label}>
        Name
        <input
          defaultValue={profile.name}
          maxLength={100}
          onBlur={(e) => e.target.value.trim() && e.target.value !== profile.name && save.mutate({ name: e.target.value.trim() })}
          className={input}
        />
      </label>
      <div className="flex flex-wrap gap-3">
        <label className={`${label} flex-1`}>
          Year of birth
          <input
            type="number"
            min={1900}
            max={2100}
            defaultValue={profile.birth_year ?? ""}
            onBlur={(e) => {
              const v = e.target.value ? Number(e.target.value) : null;
              if (v !== profile.birth_year) save.mutate({ birth_year: v });
            }}
            className={input}
          />
        </label>
        <label className={`${label} flex-1`}>
          Sex
          <select
            defaultValue={profile.sex ?? ""}
            onChange={(e) => save.mutate({ sex: (e.target.value || null) as Profile["sex"] })}
            className={input}
          >
            <option value="">Not shown</option>
            <option value="F">Female</option>
            <option value="M">Male</option>
          </select>
        </label>
      </div>
      {save.isError && <p className="m-0 text-[13px] text-high">{save.error.message}</p>}
    </fieldset>
  );
}
