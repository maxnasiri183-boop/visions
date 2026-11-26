export type View =
  | "cameras"
  | "detections"
  | "identified"
  | "live"
  | "recordings"
  | "search"
  | "gallery"
  | "health";
export type Route = {
  view: View;
  source?: string;
  occ?: string;
  frame?: number;
  face?: string;
  appearance?: string;
  person?: string;
  q?: string;
  status?: string;
  after?: string;
  version?: string;
  term?: string;
  until?: string;
  visits?: string;
  originSource?: string;
  originOcc?: string;
  originFrame?: number;
  originFace?: string;
  originView?: "live" | "recordings";
};
export type Link = (patch: Route) => void;
export type Recording = {
  occurrence_id: string;
  source_id: string;
  asset_id: string;
  session_id: string;
  cycle: number;
  scheduled_at: number;
  started_at: number;
  finished_at: number | null;
  state: string;
  frame_count: number;
  duration_s: number;
  last_frame: number;
  synthetic: number;
};
export type Face = {
  identity_state?: string;
  identity_name?: string;
  detection_id: string;
  frame_index: number;
  confidence: number;
  box: number[];
  topic: string;
  partition_id: number;
  kafka_offset: number;
  latest_offset: number;
  sql_visible_at: number | null;
};
export type Frame = {
  frame_index: number;
  pts: number;
  time_base_num: number;
  time_base_den: number;
  media_pts_s: number;
  width: number;
  height: number;
  ingested_at: string;
  faces: Face[];
};
export const recognitionLabels: Record<string, string> = {
  matched: "هویت پیشنهادی",
  unknown: "ناشناخته",
  pending: "در انتظار پردازش",
  poor_quality: "کیفیت تصویر کافی نیست",
  error: "خطا در شناسایی",
};
export type Decision = {
  state: string;
  reason: string;
  person_id?: string;
  display_name?: string;
  score?: number;
  threshold?: number;
  version?: string;
  model?: string;
  preprocessing?: string;
  candidate_person_id?: string;
  reference_id?: string;
  portrait_url?: string;
  face_url?: string;
};
export type Reference = {
  reference_id: string;
  person_id: string;
  display_name: string;
  status: string;
  reason?: string;
  face_url?: string | null;
  session_id: string;
};
export type PersonCard = Pick<
  Reference,
  "person_id" | "display_name" | "status"
> & { reference_count: number; thumbnail_url: string | null };
export type PeoplePage = { people: PersonCard[]; next_cursor: string | null };
export type Version = {
  calibration?: { split_hashes?: Record<string, string> };
  version: string;
  created_at: number | string;
  threshold: number;
  model: string;
  preprocessing: string;
  reference_count: number;
  people_count: number;
};
export type Gallery = {
  active_version: string | null;
  person_version?: number | null;
  versions: Version[];
  references: Reference[];
};
export const fa = (v: number, d = 0) =>
  Number(v).toLocaleString("fa-IR", { maximumFractionDigits: d });
export function date(v: number | string | null) {
  if (!v) return "—";
  const t = new Date(typeof v === "number" ? v * 1000 : v);
  return Number.isNaN(+t)
    ? "—"
    : t.toLocaleString("fa-IR", {
        timeZone: "Asia/Tehran",
        dateStyle: "short",
        timeStyle: "medium",
      });
}
export const pts = (s: number) =>
  fa(Math.floor(s / 60)) +
  ":" +
  Math.floor(s % 60).toLocaleString("fa-IR", { minimumIntegerDigits: 2 }) +
  "٫" +
  fa(Math.floor(s * 10) % 10);
export class ApiError extends Error {
  constructor(readonly status: number) {
    const messages: Record<number, string> = {
      400: "درخواست نامعتبر است.",
      403: "اجازهٔ دسترسی به این مورد را ندارید.",
      404: "این مورد پیدا نشد.",
      409: "وضعیت این مورد تغییر کرده است.",
      410: "مدت نگهداری این مورد به پایان رسیده است.",
      413: "حجم تصویر بیشتر از حد مجاز است.",
      422: "این مورد قابل پردازش نیست.",
      503: "سرویس آماده نیست. دوباره تلاش کنید.",
    };
    super(
      messages[status] || "دریافت یا ثبت اطلاعات انجام نشد. دوباره تلاش کنید.",
    );
  }
}
export async function api<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...init,
    headers: { "X-Visions-Action": "operator", ...init?.headers },
    cache: "no-store",
  });
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}
export function post<T>(url: string, data: unknown, signal?: AbortSignal) {
  return api<T>(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
    signal,
  });
}
