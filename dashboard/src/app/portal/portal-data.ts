export interface PortalMe {
  email: string;
  name: string;
  website: string | null;
}

export interface ClientReport {
  id: string;
  title: string;
  kind: string;
  fileName: string;
  byteSize: number;
  sharedByName?: string;
  createdAt: string;
}

export interface ClientFile {
  id: string;
  fileName: string;
  contentType: string;
  byteSize: number;
  note: string | null;
  status: "received" | "seen" | "used";
  createdAt: string;
}

export const MAX_UPLOAD_BYTES = 25 * 1024 * 1024;

export const REPORT_KINDS: Record<string, string> = {
  monthly: "Monthly report",
  audit: "Audit",
  update: "Update",
};

export const FILE_STATUS: Record<ClientFile["status"], { label: string; className: string }> = {
  received: { label: "Received", className: "bg-panel2 text-sub" },
  seen: { label: "Seen", className: "bg-accent-soft text-accent-hi" },
  used: { label: "Used by your team", className: "bg-emerald-50 text-good" },
};

export function fileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function shortDate(iso: string): string {
  const d = new Date(iso);
  const sameYear = d.getFullYear() === new Date().getFullYear();
  return d.toLocaleDateString("en-US", { month: "short", day: "numeric", ...(sameYear ? {} : { year: "numeric" }) });
}

export async function uploadForm<T>(path: string, form: FormData): Promise<T> {
  const res = await fetch(path, { method: "POST", body: form });
  const payload = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(payload?.error?.message ?? `Upload failed (${res.status})`);
  return payload.data as T;
}
