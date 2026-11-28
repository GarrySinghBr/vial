import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { Card, PageHeader, Spinner } from "../components/ui";

function formatBytes(n: number): string {
  if (n < 1024) return `${n} bytes`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(0)} KB`;
  return `${(n / 1024 ** 2).toFixed(1)} MB`;
}

const download = "inline-flex min-h-11 items-center rounded-full border border-ink px-5 text-sm font-medium text-ink no-underline hover:bg-hover";

export function YourData() {
  const about = useQuery({ queryKey: ["about"], queryFn: api.about });

  return (
    <>
      <PageHeader
        title="Your data"
        subtitle="Everything Vial knows is stored in one folder on this computer. Nothing is sent anywhere."
      />

      <Card className="flex flex-col gap-4 p-6" aria-label="Storage">
        <h2 className="m-0 font-serif text-[22px] font-medium">Where it's stored</h2>
        {about.isPending ? (
          <Spinner />
        ) : about.isError ? (
          <p className="m-0 text-high">Couldn't reach the Vial server.</p>
        ) : (
          <dl className="m-0 grid gap-x-8 gap-y-3 [grid-template-columns:max-content_minmax(0,1fr)]">
            <dt className="text-sm text-muted">Folder</dt>
            <dd className="m-0 font-mono text-sm break-all">{about.data.data_dir}</dd>
            <dt className="text-sm text-muted">Size</dt>
            <dd className="m-0 text-sm">
              {formatBytes(about.data.data_size)} · {about.data.reports} {about.data.reports === 1 ? "report" : "reports"},{" "}
              {about.data.documents} stored {about.data.documents === 1 ? "PDF" : "PDFs"}
            </dd>
            <dt className="text-sm text-muted">Version</dt>
            <dd className="m-0 text-sm">
              Vial {about.data.version} · parser {about.data.parser_version}
            </dd>
          </dl>
        )}
      </Card>

      <div className="flex flex-wrap gap-6">
        <Card className="flex min-w-0 flex-[1_1_320px] flex-col gap-3 p-6" aria-label="Export">
          <h2 className="m-0 font-serif text-[22px] font-medium">Export</h2>
          <p className="m-0 text-sm leading-relaxed text-muted">
            Spreadsheets of every result (with the text exactly as printed on each report) and every life event.
            They open in Excel, Numbers or Google Sheets.
          </p>
          <div className="mt-1 flex flex-wrap gap-3">
            <a href={api.exportUrls.results} download className={download}>
              Results (CSV)
            </a>
            <a href={api.exportUrls.events} download className={download}>
              Life events (CSV)
            </a>
          </div>
        </Card>

        <Card className="flex min-w-0 flex-[1_1_320px] flex-col gap-3 p-6" aria-label="Backup">
          <h2 className="m-0 font-serif text-[22px] font-medium">Backup</h2>
          <p className="m-0 text-sm leading-relaxed text-muted">
            One file with your database and every imported PDF. Keep it somewhere safe: it contains your health
            records. To restore, stop Vial and copy its contents into the folder above.
          </p>
          <div className="mt-1">
            <a href={api.exportUrls.backup} download className={download}>
              Download backup (.zip)
            </a>
          </div>
        </Card>
      </div>
    </>
  );
}
