import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { api } from "../api";
import { Button } from "../components/ui";

const STEPS = [
  {
    title: "Add a report",
    text: "Import the PDF from your lab or doctor. Vial reads it on this computer. If it can't, type the results in by hand.",
  },
  {
    title: "Check and confirm",
    text: "Each result sits beside the original page, with anything Vial is unsure of marked for a quick look.",
  },
  {
    title: "Follow your markers",
    text: "Trends across every report and lab, notes when something drifts, your life events on every chart, and a summary to take to your doctor.",
  },
];

/** Shown in place of the overview until the first report is added. */
export function Welcome() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const profiles = useQuery({ queryKey: ["profiles"], queryFn: api.profiles });
  const profile = profiles.data?.[0];
  const [name, setName] = useState("");
  const saveName = useMutation({
    mutationFn: (value: string) => api.updateProfile(profile!.id, { name: value }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["profiles"] }),
  });

  function go(to: "/import" | "/reports") {
    const trimmed = name.trim();
    if (trimmed && profile && trimmed !== profile.name) saveName.mutate(trimmed);
    navigate({ to });
  }

  return (
    <div className="mx-auto flex w-full max-w-[880px] flex-col gap-10 py-6 sm:py-12">
      <section className="flex flex-col gap-5">
        <p className="m-0 text-sm font-medium tracking-wide text-clay-ink">Welcome to Vial</p>
        <h1 className="m-0 font-serif text-[44px] leading-[1.08] font-normal sm:text-[56px]">
          All your lab results, <br className="hidden sm:inline" />
          one clear history.
        </h1>
        <p className="m-0 max-w-[60ch] text-[17px] leading-relaxed text-muted">
          Vial turns the PDFs your lab sends into a record you can follow over time: every marker, every report, side
          by side. It runs entirely on this computer. There's no account, and nothing is uploaded anywhere.
        </p>
      </section>

      <ol className="m-0 grid list-none gap-4 p-0 [grid-template-columns:repeat(auto-fit,minmax(220px,1fr))]">
        {STEPS.map((s, i) => (
          <li key={s.title} className="flex flex-col gap-2 rounded-xl border border-line bg-surface p-5">
            <span className="font-serif text-2xl text-clay-ink">{i + 1}</span>
            <h2 className="m-0 text-base font-semibold">{s.title}</h2>
            <p className="m-0 text-sm leading-relaxed text-muted">{s.text}</p>
          </li>
        ))}
      </ol>

      <section className="flex flex-col gap-5 rounded-xl border border-line bg-surface p-6 sm:p-8" aria-label="Get started">
        <label className="flex max-w-sm flex-col gap-1.5 text-[13px] text-muted">
          What should Vial call you? (optional, used on summaries for your doctor)
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            maxLength={100}
            placeholder="Your name"
            className="min-h-11 rounded-lg border border-line bg-surface px-3 text-[15px] text-ink"
          />
        </label>
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => go("/import")}>Import your first report</Button>
          <Button variant="secondary" onClick={() => go("/reports")}>
            Enter one by hand
          </Button>
        </div>
      </section>

      <p className="m-0 text-xs leading-relaxed text-muted">
        Vial is a personal record-keeping tool, not a medical device. It doesn't give medical advice: talk to a
        healthcare professional about your results.
      </p>
    </div>
  );
}
