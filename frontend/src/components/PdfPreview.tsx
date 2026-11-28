import * as pdfjs from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { useEffect, useRef, useState } from "react";
import type { Observation } from "../api";

pdfjs.GlobalWorkerOptions.workerSrc = workerUrl;

/**
 * The original report, one page at a time, with the selected result's source
 * position highlighted so it can be checked against what was parsed.
 */
export function PdfPreview({ url, selected }: { url: string; selected: Observation | null }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [doc, setDoc] = useState<pdfjs.PDFDocumentProxy | null>(null);
  const [page, setPage] = useState(0);
  const [scale, setScale] = useState(1);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const task = pdfjs.getDocument({ url });
    task.promise.then(setDoc, () => setError("The original report couldn't be displayed."));
    return () => {
      task.destroy();
    };
  }, [url]);

  useEffect(() => {
    if (selected?.page !== null && selected?.page !== undefined) setPage(selected.page);
  }, [selected]);

  useEffect(() => {
    if (!doc || !canvasRef.current) return;
    let cancelled = false;
    let render: { cancel: () => void } | null = null;
    doc.getPage(page + 1).then((p) => {
      if (cancelled || !canvasRef.current) return;
      const canvas = canvasRef.current;
      const width = canvas.parentElement?.clientWidth ?? 600;
      const base = p.getViewport({ scale: 1 });
      const s = width / base.width;
      const viewport = p.getViewport({ scale: s * window.devicePixelRatio });
      canvas.width = viewport.width;
      canvas.height = viewport.height;
      canvas.style.width = `${viewport.width / window.devicePixelRatio}px`;
      setScale(s);
      render = p.render({ canvas, viewport });
    });
    return () => {
      cancelled = true;
      render?.cancel();
    };
  }, [doc, page]);

  if (error) return <p className="p-6 text-sm text-muted">{error}</p>;
  const box = selected?.bbox && selected.page === page ? selected.bbox : null;
  const pages = doc?.numPages ?? 0;

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between gap-2 text-sm text-muted">
        <span>
          Original report{pages > 1 ? `, page ${page + 1} of ${pages}` : ""}
        </span>
        {pages > 1 && (
          <div className="flex gap-1">
            <button
              type="button"
              className="min-h-9 cursor-pointer rounded-full px-3 hover:bg-hover disabled:opacity-40"
              onClick={() => setPage((p) => p - 1)}
              disabled={page === 0}
            >
              Previous
            </button>
            <button
              type="button"
              className="min-h-9 cursor-pointer rounded-full px-3 hover:bg-hover disabled:opacity-40"
              onClick={() => setPage((p) => p + 1)}
              disabled={page >= pages - 1}
            >
              Next
            </button>
          </div>
        )}
      </div>
      <div className="relative overflow-hidden rounded-lg border border-line bg-white">
        <canvas ref={canvasRef} className="block" />
        {box && (
          <div
            className="pointer-events-none absolute rounded-sm ring-2 ring-clay"
            style={{
              left: box.x0 * scale - 4,
              top: box.top * scale - 3,
              width: (box.x1 - box.x0) * scale + 8,
              height: (box.bottom - box.top) * scale + 6,
              background: "color-mix(in srgb, var(--clay) 18%, transparent)",
            }}
          />
        )}
      </div>
    </div>
  );
}
