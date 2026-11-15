"use client";

import { useState } from "react";
import { Pencil, Plus, X } from "lucide-react";
import { Badge, Button, Card, Field, Input, Modal, Spinner, Textarea } from "@/components/ui";
import { api, usePagedApi } from "@/lib/use-api";
import { formatRelative } from "@/lib/utils";
import { BASE, errorText } from "./lib";
import type { Category, CategoryRef, HoursPeriod, LocalLocation, PostalAddress, ProfileChange, ServiceItem } from "./types";

const DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"] as const;
const DESCRIPTION_LIMIT = 750;

interface DayHours {
  open: boolean;
  from: string;
  to: string;
}

interface ServiceRow {
  name: string;
  description: string;
  item?: ServiceItem;
}

function clock(t?: { hours?: number; minutes?: number }): string {
  return `${String(t?.hours ?? 0).padStart(2, "0")}:${String(t?.minutes ?? 0).padStart(2, "0")}`;
}

function toTime(value: string): { hours: number; minutes: number } {
  const [h, m] = value.split(":").map((n) => Number(n) || 0);
  return { hours: h, minutes: m };
}

function weekFrom(periods: HoursPeriod[] = []): Record<string, DayHours> {
  return Object.fromEntries(
    DAYS.map((d) => {
      const p = periods.find((x) => x.openDay === d);
      return [d, p ? { open: true, from: clock(p.openTime), to: clock(p.closeTime) } : { open: false, from: "09:00", to: "17:00" }];
    }),
  );
}

function periodsFrom(week: Record<string, DayHours>): HoursPeriod[] {
  return DAYS.filter((d) => week[d].open).map((d) => ({
    openDay: d,
    openTime: toTime(week[d].from),
    closeDay: d,
    closeTime: toTime(week[d].to),
  }));
}

function serviceName(s: ServiceItem): string {
  return s.freeFormServiceItem?.label?.displayName ?? s.structuredServiceItem?.serviceTypeId?.replace(/^job_type_id:/, "").replaceAll("_", " ") ?? "Service";
}

function serviceDescription(s: ServiceItem): string {
  return s.freeFormServiceItem?.label?.description ?? s.structuredServiceItem?.description ?? "";
}

function show(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "string") return value;
  if (Array.isArray(value)) {
    return value
      .map((v) => (typeof v === "object" && v ? ((v as CategoryRef).display_name ?? JSON.stringify(v)) : String(v)))
      .join(", ") || "—";
  }
  return JSON.stringify(value);
}

const FIELD_LABELS: Record<string, string> = {
  title: "Business name",
  primary_category: "Primary category",
  additional_categories: "Other categories",
  phone: "Phone",
  additional_phones: "Other phones",
  website_uri: "Website",
  address_text: "Address",
  description: "Description",
  regular_hours: "Opening hours",
  special_hours: "Special hours",
  service_area: "Service area",
  services: "Services",
  open_status: "Open status",
};

export const PROFILE_FIELDS = 6;

export function profileGaps(location: LocalLocation): string[] {
  return [
    !location.phone && "phone number",
    !location.websiteUri && "website link",
    !location.description && "description",
    (location.regularHours?.periods ?? []).length === 0 && "opening hours",
    location.additionalCategories.length === 0 && "other categories",
    location.services.length === 0 && "services",
  ].filter(Boolean) as string[];
}

export function ProfileTab({ location, onChanged }: { location: LocalLocation; onChanged: () => void }) {
  const [editing, setEditing] = useState(false);
  const periods = location.regularHours?.periods ?? [];
  const week = weekFrom(periods);
  const missing = profileGaps(location);

  return (
    <section className="space-y-5">
      {missing.length > 0 && (
        <Card className="border-warn/40 p-4 text-sm">
          <span className="font-medium text-ink">Missing on the profile:</span> <span className="text-sub">{missing.join(", ")}.</span>
        </Card>
      )}
      <Card className="p-4">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-display text-lg text-ink">Profile on Google</h3>
          <Button size="sm" variant="outline" onClick={() => setEditing(true)}>
            <Pencil size={13} /> Edit profile
          </Button>
        </div>
        <dl className="grid gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
          <Row label="Business name" value={location.title} />
          <Row label="Phone" value={[location.phone, ...location.additionalPhones].filter(Boolean).join(", ")} />
          <Row label="Website" value={location.websiteUri} />
          <Row label="Address" value={location.addressText} />
          <Row label="Primary category" value={location.primaryCategory} />
          <Row label="Other categories" value={location.additionalCategories.map((c) => c.display_name ?? c.name).join(", ")} />
          <div className="sm:col-span-2">
            <dt className="text-xs uppercase tracking-wide text-sub">Description</dt>
            <dd className="mt-1 whitespace-pre-wrap text-ink">{location.description || <span className="text-faint">—</span>}</dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-wide text-sub">Opening hours</dt>
            <dd className="mt-1 space-y-0.5 text-ink">
              {DAYS.map((d) => (
                <div key={d} className="flex justify-between gap-4 text-xs">
                  <span className="capitalize text-sub">{d.toLowerCase()}</span>
                  <span>{week[d].open ? `${week[d].from} – ${week[d].to}` : "closed"}</span>
                </div>
              ))}
            </dd>
          </div>
          <div>
            <dt className="text-xs uppercase tracking-wide text-sub">Services</dt>
            <dd className="mt-1 flex flex-wrap gap-1.5">
              {location.services.length === 0 ? (
                <span className="text-faint">—</span>
              ) : (
                location.services.map((s, i) => <Badge key={i}>{serviceName(s)}</Badge>)
              )}
            </dd>
          </div>
        </dl>
      </Card>
      <History location={location} />
      {editing && (
        <EditProfile
          location={location}
          onClose={() => setEditing(false)}
          onSaved={() => {
            setEditing(false);
            onChanged();
          }}
        />
      )}
    </section>
  );
}

function Row({ label, value }: { label: string; value?: string | null }) {
  return (
    <div>
      <dt className="text-xs uppercase tracking-wide text-sub">{label}</dt>
      <dd className="mt-1 break-words text-ink">{value || <span className="text-faint">—</span>}</dd>
    </div>
  );
}

function History({ location }: { location: LocalLocation }) {
  const changes = usePagedApi<ProfileChange>(`${BASE}/locations/${location.id}/changes?page=1&page_size=20`);
  const rows = changes.data?.data ?? [];
  return (
    <Card className="p-4">
      <h3 className="mb-1 font-display text-lg text-ink">Change history</h3>
      <p className="mb-3 text-xs text-faint">This lists every change to the profile, both the ones you approved in Meelu and the ones you or Google made on Google.</p>
      {changes.loading && !changes.data ? (
        <Spinner className="py-6" />
      ) : rows.length === 0 ? (
        <p className="text-sm text-sub">Nothing changed since you added the profile.</p>
      ) : (
        <ul className="divide-y divide-edge text-sm">
          {rows.map((c) => (
            <li key={c.id} className="py-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium text-ink">{FIELD_LABELS[c.field] ?? c.field}</span>
                <span className="flex items-center gap-2 text-xs text-faint">
                  <Badge tone={c.source === "meelu" ? "accent" : "warn"}>{c.source === "meelu" ? "from Meelu" : "made on Google"}</Badge>
                  {formatRelative(c.changedAt)}
                </span>
              </div>
              <p className="mt-0.5 line-clamp-2 text-xs text-sub">
                {show(c.before)} → <span className="text-ink">{show(c.after)}</span>
              </p>
            </li>
          ))}
        </ul>
      )}
    </Card>
  );
}

function EditProfile({ location, onClose, onSaved }: { location: LocalLocation; onClose: () => void; onSaved: () => void }) {
  const [title, setTitle] = useState(location.title);
  const [phone, setPhone] = useState(location.phone ?? "");
  const [website, setWebsite] = useState(location.websiteUri ?? "");
  const [description, setDescription] = useState(location.description ?? "");
  const [address, setAddress] = useState<PostalAddress>(location.address ?? {});
  const [week, setWeek] = useState(() => weekFrom(location.regularHours?.periods));
  const [primary, setPrimary] = useState<CategoryRef | null>(
    location.primaryCategoryId ? { name: location.primaryCategoryId, display_name: location.primaryCategory } : null,
  );
  const [extra, setExtra] = useState<CategoryRef[]>(location.additionalCategories);
  const [services, setServices] = useState<ServiceRow[]>(
    location.services.map((s) => ({ name: serviceName(s), description: serviceDescription(s), item: s })),
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function changes(): Record<string, unknown> {
    const body: Record<string, unknown> = {};
    if (title.trim() !== location.title) body.title = title.trim();
    if (phone.trim() !== (location.phone ?? "")) body.phone = phone.trim();
    if (website.trim() !== (location.websiteUri ?? "")) body.websiteUri = website.trim();
    if (description.trim() !== (location.description ?? "")) body.description = description.trim();
    if (JSON.stringify(address) !== JSON.stringify(location.address ?? {})) body.address = address;
    const periods = periodsFrom(week);
    if (JSON.stringify(periods) !== JSON.stringify(periodsFrom(weekFrom(location.regularHours?.periods)))) {
      body.regularHours = { periods };
    }
    if (primary?.name && primary.name !== location.primaryCategoryId) body.primaryCategoryId = primary.name;
    const extraIds = extra.map((c) => c.name).filter(Boolean);
    if (JSON.stringify(extraIds) !== JSON.stringify(location.additionalCategories.map((c) => c.name))) {
      body.additionalCategoryIds = extraIds;
      if (primary?.name) body.primaryCategoryId = primary.name;
    }
    const items: ServiceItem[] = services
      .filter((s) => s.name.trim())
      .map((s) =>
        s.item && serviceName(s.item) === s.name && serviceDescription(s.item) === s.description
          ? s.item
          : {
              freeFormServiceItem: {
                category: primary?.name ?? location.primaryCategoryId,
                label: { displayName: s.name.trim(), description: s.description.trim() || undefined, languageCode: location.languageCode ?? "en" },
              },
            },
      );
    if (JSON.stringify(items) !== JSON.stringify(location.services)) body.services = items;
    return body;
  }

  async function save() {
    const body = changes();
    if (Object.keys(body).length === 0) {
      onClose();
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api(`${BASE}/locations/${location.id}/profile`, { method: "PATCH", body });
      onSaved();
    } catch (e) {
      setError(errorText(e, "Google did not accept the change"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal open onClose={onClose} title="Edit the Google Business Profile">
      <div className="max-h-[70vh] space-y-4 overflow-y-auto pr-1">
        <Field label="Business name">
          <Input value={title} onChange={(e) => setTitle(e.target.value)} />
        </Field>
        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Phone">
            <Input value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+1 555 010 0100" />
          </Field>
          <Field label="Website">
            <Input value={website} onChange={(e) => setWebsite(e.target.value)} placeholder="https://" />
          </Field>
        </div>
        <Field label={`Description (${description.length} / ${DESCRIPTION_LIMIT})`}>
          <Textarea rows={4} maxLength={DESCRIPTION_LIMIT} value={description} onChange={(e) => setDescription(e.target.value)} />
        </Field>

        <fieldset className="space-y-2">
          <legend className="text-xs uppercase tracking-wide text-sub">Address</legend>
          <Input
            aria-label="Street"
            value={(address.addressLines ?? []).join(", ")}
            onChange={(e) => setAddress({ ...address, addressLines: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) })}
            placeholder="Street and number"
          />
          <div className="grid gap-2 sm:grid-cols-3">
            <Input aria-label="City" value={address.locality ?? ""} onChange={(e) => setAddress({ ...address, locality: e.target.value })} placeholder="City" />
            <Input aria-label="State or region" value={address.administrativeArea ?? ""} onChange={(e) => setAddress({ ...address, administrativeArea: e.target.value })} placeholder="State / region" />
            <Input aria-label="Postcode" value={address.postalCode ?? ""} onChange={(e) => setAddress({ ...address, postalCode: e.target.value })} placeholder="Postcode" />
          </div>
        </fieldset>

        <fieldset>
          <legend className="mb-1 text-xs uppercase tracking-wide text-sub">Opening hours</legend>
          <div className="space-y-1">
            {DAYS.map((d) => (
              <div key={d} className="flex items-center gap-2 text-sm">
                <label className="flex w-32 items-center gap-2 capitalize text-ink">
                  <input type="checkbox" checked={week[d].open} onChange={(e) => setWeek({ ...week, [d]: { ...week[d], open: e.target.checked } })} />
                  {d.toLowerCase()}
                </label>
                {week[d].open ? (
                  <>
                    <Input type="time" className="w-28" aria-label={`${d} opens`} value={week[d].from} onChange={(e) => setWeek({ ...week, [d]: { ...week[d], from: e.target.value } })} />
                    <span className="text-faint">–</span>
                    <Input type="time" className="w-28" aria-label={`${d} closes`} value={week[d].to} onChange={(e) => setWeek({ ...week, [d]: { ...week[d], to: e.target.value } })} />
                  </>
                ) : (
                  <span className="text-xs text-faint">closed</span>
                )}
              </div>
            ))}
          </div>
        </fieldset>

        <Categories location={location} primary={primary} extra={extra} onPrimary={setPrimary} onExtra={setExtra} />

        <fieldset className="space-y-2">
          <legend className="text-xs uppercase tracking-wide text-sub">Services</legend>
          {services.map((s, i) => (
            <div key={i} className="flex gap-2">
              <Input aria-label="Service" className="w-48" value={s.name} onChange={(e) => setServices(services.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))} placeholder="Service" />
              <Input aria-label="Service description" value={s.description} onChange={(e) => setServices(services.map((x, j) => (j === i ? { ...x, description: e.target.value } : x)))} placeholder="Short description (optional)" />
              <Button size="sm" variant="ghost" aria-label="Remove service" onClick={() => setServices(services.filter((_, j) => j !== i))}>
                <X size={13} />
              </Button>
            </div>
          ))}
          <Button size="sm" variant="ghost" onClick={() => setServices([...services, { name: "", description: "" }])}>
            <Plus size={13} /> Add a service
          </Button>
        </fieldset>
      </div>
      {error && <p className="mt-3 text-sm text-bad">{error}</p>}
      <div className="mt-4 flex items-center justify-end gap-2 border-t border-edge pt-3">
        <span className="mr-auto text-xs text-sub">Changes go live on Google, which may review them first.</span>
        <Button variant="ghost" onClick={onClose}>
          Cancel
        </Button>
        <Button disabled={busy} onClick={() => void save()}>
          {busy ? "Saving…" : "Save to Google"}
        </Button>
      </div>
    </Modal>
  );
}

function Categories({
  location,
  primary,
  extra,
  onPrimary,
  onExtra,
}: {
  location: LocalLocation;
  primary: CategoryRef | null;
  extra: CategoryRef[];
  onPrimary: (c: CategoryRef) => void;
  onExtra: (c: CategoryRef[]) => void;
}) {
  const [query, setQuery] = useState("");
  const [found, setFound] = useState<Category[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function search() {
    setBusy(true);
    setError(null);
    try {
      setFound(await api<Category[]>(`${BASE}/locations/${location.id}/categories?query=${encodeURIComponent(query.trim())}`));
    } catch (e) {
      setError(errorText(e, "Could not search categories"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <fieldset className="space-y-2">
      <legend className="text-xs uppercase tracking-wide text-sub">Categories</legend>
      <div className="flex flex-wrap items-center gap-1.5 text-sm">
        <Badge tone="accent">{primary?.display_name ?? primary?.name ?? "No primary category"}</Badge>
        {extra.map((c) => (
          <span key={c.name} className="inline-flex items-center gap-1 rounded-full border border-edge2 px-2 py-0.5 text-xs text-sub">
            {c.display_name ?? c.name}
            <button type="button" aria-label="Remove category" onClick={() => onExtra(extra.filter((x) => x.name !== c.name))}>
              <X size={11} />
            </button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <Input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Find a category, e.g. bakery" onKeyDown={(e) => e.key === "Enter" && query.trim().length > 1 && void search()} />
        <Button size="sm" variant="outline" disabled={busy || query.trim().length < 2} onClick={() => void search()}>
          {busy ? "Searching…" : "Search"}
        </Button>
      </div>
      {error && <p className="text-xs text-bad">{error}</p>}
      {found.length > 0 && (
        <ul className="max-h-40 overflow-y-auto rounded-md border border-edge text-sm">
          {found.map((c) => (
            <li key={c.name} className="flex items-center justify-between gap-2 border-b border-edge px-3 py-1.5 last:border-0">
              <span className="text-ink">{c.displayName}</span>
              <span className="flex gap-1">
                <Button size="sm" variant="ghost" onClick={() => onPrimary({ name: c.name, display_name: c.displayName })}>
                  Make primary
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={extra.some((x) => x.name === c.name) || primary?.name === c.name}
                  onClick={() => onExtra([...extra, { name: c.name, display_name: c.displayName }])}
                >
                  Add
                </Button>
              </span>
            </li>
          ))}
        </ul>
      )}
    </fieldset>
  );
}
