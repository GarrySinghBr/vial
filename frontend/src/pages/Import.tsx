import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "@tanstack/react-router";
import { useRef, useState, type DragEvent } from "react";
import { ApiError, api } from "../api";
import { Button, Card, PageHeader } from "../components/ui";

export function Import() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const upload = useMutation({
    mutationFn: api.importPdf,
    onSuccess: (report) => {
      queryClient.invalidateQueries({ queryKey: ["reports"] });
      navigate({ to: "/reports/$reportId", params: { reportId: String(report.id) } });
    },
  });

  function pick(files: FileList | null) {
    const file = files?.[0];
    if (file) upload.mutate(file);
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    pick(e.dataTransfer.files);
  }

  const error = upload.error instanceof ApiError ? upload.error : null;

  return (
    <>
      <PageHeader
        title="Import a report"
        subtitle="Add the PDF your lab or doctor gave you. It's read on this computer and never uploaded anywhere."
      />
      <Card className="p-2">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={onDrop}
          className={`flex flex-col items-center justify-center gap-4 rounded-lg border-2 border-dashed px-6 py-16 text-center transition ${
            dragging ? "border-clay bg-hover" : "border-line"
          }`}
        >
          <p className="m-0 font-serif text-2xl">{upload.isPending ? "Reading your report…" : "Drop a PDF here"}</p>
          <p className="m-0 max-w-md text-sm text-muted">
            Text PDFs work best. Scanned reports and photos aren't supported yet.
          </p>
          <input
            ref={input}
            id="report-file"
            type="file"
            accept="application/pdf,.pdf"
            className="sr-only"
            onChange={(e) => pick(e.target.files)}
          />
          <Button onClick={() => input.current?.click()} disabled={upload.isPending}>
            Choose a file
          </Button>
        </div>
      </Card>

      {upload.isError && (
        <div role="alert" className="rounded-xl border border-line bg-warn-bg px-5 py-4 text-[15px]">
          {error?.status === 409 ? (
            <>
              You've already imported this report.{" "}
              {error.body.report_id && (
                <Link to="/reports/$reportId" params={{ reportId: String(error.body.report_id) }}>
                  Open it
                </Link>
              )}
            </>
          ) : error?.status === 422 ? (
            <>Vial couldn't find results in this PDF: {error.message}</>
          ) : (
            <>{upload.error.message}</>
          )}
        </div>
      )}
    </>
  );
}
