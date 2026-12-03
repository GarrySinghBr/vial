// Typed client for the local Vial API (see backend/src/vial_server/api.py).

export type Flag = "H" | "L" | "HH" | "LL" | "A" | null;

export interface Issue {
  code: string;
  message: string;
}

export interface Observation {
  id: number;
  position: number;
  analyte_id: string | null;
  loinc: string | null;
  display_name: string;
  value: number | null;
  value_text: string;
  comparator: string | null;
  unit: string | null;
  ref_low: number | null;
  ref_high: number | null;
  ref_text: string | null;
  flag: Flag;
  panel: string | null;
  group_name: string | null;
  notes: string | null;
  raw_name: string;
  raw_value: string;
  raw_unit: string | null;
  raw_range: string | null;
  raw_flag: string | null;
  page: number | null;
  bbox: { x0: number; top: number; x1: number; bottom: number } | null;
  confidence: number;
  issues: Issue[];
  edited: boolean;
  needs_review: boolean;
}

export interface ReportSummary {
  id: number;
  profile_id: number;
  status: "draft" | "confirmed";
  collected_on: string | null;
  reported_on: string | null;
  lab: string | null;
  document_id: number | null;
  filename: string | null;
  created_at: string;
  observation_count: number;
  needs_review_count: number;
  out_of_range_count: number;
}

export interface ReportDetail extends ReportSummary {
  requested_on: string | null;
  ordering_physician: string | null;
  locale: string | null;
  extractor: string | null;
  extractor_score: number | null;
  parser_version: string | null;
  confirmed_at: string | null;
  observations: Observation[];
}

export interface MarkerPoint {
  report_id: number;
  observation_id: number;
  collected_on: string;
  value: number | null;
  value_text: string;
  comparator: string | null;
  unit: string | null;
  ref_low: number | null;
  ref_high: number | null;
  flag: Flag;
  converted: boolean;
}

export interface MarkerSummary {
  key: string;
  analyte_id: string | null;
  name: string;
  panel: string | null;
  unit: string | null;
  latest: MarkerPoint;
  count: number;
  history: (number | null)[];
}

export interface MarkerDetail {
  key: string;
  analyte_id: string | null;
  loinc: string | null;
  name: string;
  unit: string | null;
  points: MarkerPoint[];
  unconvertible: number;
}

export type EventCategory = "diet" | "medication" | "supplement" | "illness" | "procedure" | "other";

export interface LifeEvent {
  id: number;
  started_on: string;
  ended_on: string | null;
  title: string;
  category: EventCategory;
  notes: string | null;
}

export type LifeEventInput = Omit<LifeEvent, "id">;

export interface Analyte {
  id: string;
  name: string;
  unit: string | null;
  note: string | null;
}

export interface ViewTemplate {
  id: string;
  name: string;
  description: string;
  markers: string[];
}

export interface MarkerView {
  id: number;
  name: string;
  template: string | null;
  markers: string[];
}

export interface Profile {
  id: number;
  name: string;
  sex: "M" | "F" | null;
  birth_year: number | null;
}

export interface ShareOptions {
  start: string;
  end: string;
  view: number | null;
  events: boolean;
  pdfs: boolean;
}

export interface Alert {
  key: string;
  name: string;
  panel: string | null;
  kind: "out_of_range" | "steady_change" | "near_limit" | "off_baseline";
  severity: "attention" | "watch";
  direction: "up" | "down" | null;
  message: string;
  since: string | null;
  latest_on: string;
  latest_observation_id: number;
}

export interface About {
  version: string;
  parser_version: string;
  data_dir: string;
  data_size: number;
  reports: number;
  documents: number;
}

export class ApiError extends Error {
  status: number;
  body: { detail?: unknown; report_id?: number | null };

  constructor(status: number, body: { detail?: unknown; report_id?: number | null }) {
    super(typeof body.detail === "string" ? body.detail : `Request failed (${status})`);
    this.status = status;
    this.body = body;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(res.status, body);
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

function json(method: string, body: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
}

export const api = {
  reports: () => request<ReportSummary[]>("/reports"),
  report: (id: number) => request<ReportDetail>(`/reports/${id}`),
  updateReport: (id: number, body: Partial<Pick<ReportDetail, "collected_on" | "lab">>) =>
    request<ReportDetail>(`/reports/${id}`, json("PATCH", body)),
  confirmReport: (id: number) => request<ReportDetail>(`/reports/${id}/confirm`, { method: "POST" }),
  deleteReport: (id: number) => request<void>(`/reports/${id}`, { method: "DELETE" }),
  importPdf: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<ReportDetail>("/imports", { method: "POST", body: form });
  },
  updateObservation: (
    id: number,
    body: Partial<{ name: string; value_text: string; unit: string; ref_text: string; flag: string }>,
  ) => request<Observation>(`/observations/${id}`, json("PATCH", body)),
  acceptObservation: (id: number) => request<Observation>(`/observations/${id}/accept`, { method: "POST" }),
  deleteObservation: (id: number) => request<void>(`/observations/${id}`, { method: "DELETE" }),
  markers: () => request<MarkerSummary[]>("/markers"),
  marker: (key: string) => request<MarkerDetail>(`/markers/${encodeURIComponent(key)}`),
  documentUrl: (id: number) => `/api/documents/${id}/file`,

  analytes: () => request<Analyte[]>("/analytes"),
  viewTemplates: () => request<ViewTemplate[]>("/view-templates"),
  views: () => request<MarkerView[]>("/views"),
  createView: (body: { name?: string; template?: string; markers?: string[] }) =>
    request<MarkerView>("/views", json("POST", body)),
  updateView: (id: number, body: { name?: string; markers?: string[] }) =>
    request<MarkerView>(`/views/${id}`, json("PATCH", body)),
  deleteView: (id: number) => request<void>(`/views/${id}`, { method: "DELETE" }),

  createReport: (body: { collected_on: string; lab?: string }) => request<ReportDetail>("/reports", json("POST", body)),
  addObservation: (
    reportId: number,
    body: { name: string; value_text: string; unit?: string; ref_text?: string },
  ) => request<Observation>(`/reports/${reportId}/observations`, json("POST", body)),

  profiles: () => request<Profile[]>("/profiles"),
  updateProfile: (id: number, body: Partial<Omit<Profile, "id">>) => request<Profile>(`/profiles/${id}`, json("PATCH", body)),
  shareUrl: (kind: "summary.html" | "summary.txt" | "bundle.zip" | "email.eml", o: ShareOptions) => {
    const q = new URLSearchParams();
    if (o.start) q.set("start", o.start);
    if (o.end) q.set("end", o.end);
    if (o.view) q.set("view", String(o.view));
    q.set("events", String(o.events));
    q.set("pdfs", String(o.pdfs));
    return `/api/share/${kind}?${q}`;
  },

  alerts: () => request<Alert[]>("/alerts"),
  dismissAlert: (a: Alert) =>
    request<void>("/alerts/dismiss", json("POST", { key: a.key, kind: a.kind, latest_observation_id: a.latest_observation_id })),

  about: () => request<About>("/about"),
  exportUrls: {
    results: "/api/export/results.csv",
    events: "/api/export/events.csv",
    backup: "/api/export/backup.zip",
  },

  events: () => request<LifeEvent[]>("/events"),
  createEvent: (body: LifeEventInput) => request<LifeEvent>("/events", json("POST", body)),
  updateEvent: (id: number, body: Partial<LifeEventInput>) => request<LifeEvent>(`/events/${id}`, json("PATCH", body)),
  deleteEvent: (id: number) => request<void>(`/events/${id}`, { method: "DELETE" }),
};
