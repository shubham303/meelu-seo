import { ENV_DEFAULTS, meeluAuthHeaders } from "../../config.js";
import { apiFetch } from "../../net.js";
import {
  dailyMetrics,
  gbpConnected,
  googleUpdatedFields,
  listAccounts,
  listLocations,
  listReviews,
  locationAttributes,
  monthlySearchKeywords,
  voiceOfMerchantState,
} from "./client.js";

const running = new Set();

const FIRST_SYNC_DAYS = 540;
const REFETCH_DAYS = 10;
const METRIC_CHUNK_DAYS = 180;
const FIRST_SYNC_MONTHS = 12;
const REVIEW_BATCH = 200;

const METRIC_FIELDS = {
  BUSINESS_IMPRESSIONS_DESKTOP_MAPS: "impressionsDesktopMaps",
  BUSINESS_IMPRESSIONS_DESKTOP_SEARCH: "impressionsDesktopSearch",
  BUSINESS_IMPRESSIONS_MOBILE_MAPS: "impressionsMobileMaps",
  BUSINESS_IMPRESSIONS_MOBILE_SEARCH: "impressionsMobileSearch",
  CALL_CLICKS: "calls",
  BUSINESS_DIRECTION_REQUESTS: "directions",
  WEBSITE_CLICKS: "websiteClicks",
  BUSINESS_CONVERSATIONS: "messages",
  BUSINESS_BOOKINGS: "bookings",
};

const GOOGLE_FIELDS = {
  title: ["title"],
  categories: ["primary_category", "additional_categories"],
  "categories.primaryCategory": ["primary_category"],
  "categories.additionalCategories": ["additional_categories"],
  storefrontAddress: ["address"],
  phoneNumbers: ["phone"],
  websiteUri: ["website_uri"],
  profile: ["description"],
  "profile.description": ["description"],
  regularHours: ["hours"],
  specialHours: ["special_hours"],
  serviceItems: ["services"],
  attributes: ["attributes"],
};

const STARS = { ONE: 1, TWO: 2, THREE: 3, FOUR: 4, FIVE: 5 };

function api(path, { method = "GET", body, siteId, cookieHeader, allow = [] } = {}) {
  const headers = {
    ...meeluAuthHeaders(cookieHeader),
    ...(body ? { "content-type": "application/json" } : {}),
    ...(siteId ? { "x-meelu-site": siteId } : {}),
  };
  return apiFetch(`${ENV_DEFAULTS.meeluBaseUrl}/api/v1${path}`, {
    method,
    headers,
    ...(body ? { body: JSON.stringify(body) } : {}),
  }).then(async (res) => {
    const json = await res.json().catch(() => ({}));
    if (!res.ok && !allow.includes(res.status)) {
      throw new Error(json?.error?.message ?? `${method} ${path} failed (${res.status})`);
    }
    return json?.data ?? json;
  });
}

function bareHost(raw) {
  return String(raw ?? "")
    .trim()
    .replace(/^[a-z]+:\/\//i, "")
    .replace(/[/?#].*$/, "")
    .replace(/:\d+$/, "")
    .replace(/^www\./i, "")
    .toLowerCase();
}

function onSite(websiteUri, domain) {
  const host = bareHost(websiteUri);
  const site = bareHost(domain);
  return !!host && !!site && (host === site || host.endsWith(`.${site}`));
}

function oneLineAddress(address) {
  if (!address) return null;
  const region = [address.administrativeArea, address.postalCode].filter(Boolean).join(" ");
  const parts = [
    ...(address.addressLines ?? []),
    address.sublocality,
    address.locality,
    region,
    address.regionCode,
  ]
    .map((p) => String(p ?? "").trim())
    .filter(Boolean);
  return parts.length > 0 ? parts.join(", ") : null;
}

function mapsCid(mapsUri) {
  if (!mapsUri) return null;
  try {
    return new URL(mapsUri).searchParams.get("cid") || null;
  } catch {
    return null;
  }
}

function serviceTypeNames(categories) {
  const names = new Map();
  for (const category of [categories?.primaryCategory, ...(categories?.additionalCategories ?? [])]) {
    for (const type of category?.serviceTypes ?? []) {
      if (type?.serviceTypeId && type.displayName) names.set(type.serviceTypeId, type.displayName);
    }
  }
  return names;
}

function serviceNames(location) {
  const typeNames = serviceTypeNames(location.categories);
  return (location.serviceItems ?? [])
    .map((item) => {
      const free = item.freeFormServiceItem?.label?.displayName;
      if (free) return free;
      const id = item.structuredServiceItem?.serviceTypeId;
      if (!id) return null;
      return typeNames.get(id) ?? id.replace(/^job_type_id:/, "").replace(/_/g, " ");
    })
    .filter(Boolean);
}

function attributeEntries(attributes) {
  return attributes.map((a) => ({
    name: String(a.name ?? "").replace(/^.*attributes\//, ""),
    valueType: a.valueType ?? null,
    values: a.values ?? a.repeatedEnumValue ?? (a.uriValues ?? []).map((u) => u.uri),
  }));
}

function googleUpdatedNames(diffMask) {
  const out = new Set();
  for (const mask of diffMask) {
    const fields = GOOGLE_FIELDS[mask] ?? GOOGLE_FIELDS[mask.split(".")[0]] ?? [];
    for (const field of fields) out.add(field);
  }
  return [...out];
}

function profileState(metadata, voice) {
  const reason = voice?.complyWithGuidelines?.recommendationReason ?? "";
  return {
    verified: voice ? voice.hasVoiceOfMerchant === true : metadata?.hasVoiceOfMerchant !== false,
    duplicate: !!metadata?.duplicateLocation,
    ...(voice
      ? {
          suspended: reason === "BUSINESS_LOCATION_SUSPENDED",
          disabled: reason === "BUSINESS_LOCATION_DISABLED",
        }
      : {}),
  };
}

function locationSync(location, { attributes, diffMask, voice }) {
  const metadata = location.metadata ?? {};
  const address = oneLineAddress(location.storefrontAddress);
  const serviceArea = location.serviceArea ?? null;
  return {
    gbpName: location.name,
    title: location.title ?? "",
    placeId: metadata.placeId ?? null,
    cid: mapsCid(metadata.mapsUri),
    primaryCategory: location.categories?.primaryCategory?.displayName ?? null,
    additionalCategories: (location.categories?.additionalCategories ?? [])
      .map((c) => c.displayName)
      .filter(Boolean),
    address,
    lat: location.latlng?.latitude ?? null,
    lng: location.latlng?.longitude ?? null,
    isServiceArea: !address || serviceArea?.businessType === "CUSTOMER_LOCATION_ONLY",
    serviceArea: (serviceArea?.places?.placeInfos ?? []).map((p) => p.placeName).filter(Boolean),
    phone: location.phoneNumbers?.primaryPhone ?? null,
    websiteUri: location.websiteUri ?? null,
    description: location.profile?.description ?? null,
    hours: location.regularHours?.periods ?? [],
    specialHours: location.specialHours?.specialHourPeriods ?? [],
    attributes: attributeEntries(attributes),
    services: serviceNames(location),
    profileState: profileState(metadata, voice),
    googleUpdated: googleUpdatedNames(diffMask),
  };
}

async function collectLocation(account, location) {
  const metadata = location.metadata ?? {};
  const [attributes, diffMask, voice] = await Promise.all([
    locationAttributes(location.name),
    metadata.hasGoogleUpdated ? googleUpdatedFields(location.name) : Promise.resolve([]),
    voiceOfMerchantState(location.name).catch((e) => {
      if (e?.quota) throw e;
      return null;
    }),
  ]);
  return { account, location, sync: locationSync(location, { attributes, diffMask, voice }) };
}

function isoDay(date) {
  return date.toISOString().slice(0, 10);
}

function addDays(day, count) {
  const d = new Date(`${day}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + count);
  return isoDay(d);
}

function addMonths(month, count) {
  const d = new Date(`${month.slice(0, 7)}-01T00:00:00Z`);
  d.setUTCMonth(d.getUTCMonth() + count);
  return isoDay(d);
}

function partsDay(date) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${date.year}-${pad(date.month)}-${pad(date.day)}`;
}

function metricsStart(lastMetricDay, yesterday) {
  const first = addDays(yesterday, -(FIRST_SYNC_DAYS - 1));
  if (!lastMetricDay) return first;
  const overlap = addDays(String(lastMetricDay).slice(0, 10), -REFETCH_DAYS);
  return overlap < first ? first : overlap;
}

async function syncMetrics(gbpName, locationId, lastMetricDay, post) {
  const yesterday = addDays(isoDay(new Date()), -1);
  const start = metricsStart(lastMetricDay, yesterday);
  let stored = 0;
  for (let from = start; from <= yesterday; from = addDays(from, METRIC_CHUNK_DAYS)) {
    const last = addDays(from, METRIC_CHUNK_DAYS - 1);
    const to = last > yesterday ? yesterday : last;
    const days = new Map();
    for (const { metric, values } of await dailyMetrics(gbpName, from, to)) {
      const field = METRIC_FIELDS[metric];
      if (!field) continue;
      for (const { date, value } of values) {
        if (!date?.year) continue;
        const day = partsDay(date);
        const row = days.get(day) ?? { day };
        row[field] = value;
        days.set(day, row);
      }
    }
    if (days.size === 0) continue;
    const rows = [...days.values()].sort((a, b) => a.day.localeCompare(b.day));
    await post(`/local/locations/${locationId}/sync/metrics`, { rows });
    stored += rows.length;
  }
  return stored;
}

async function syncSearchTerms(gbpName, locationId, lastSearchTermMonth, post) {
  const lastComplete = addMonths(isoDay(new Date()), -1);
  const first = addMonths(lastComplete, -(FIRST_SYNC_MONTHS - 1));
  const resume = lastSearchTermMonth ? `${String(lastSearchTermMonth).slice(0, 7)}-01` : first;
  const start = resume < first ? first : resume;
  let months = 0;
  for (let month = start; month <= lastComplete; month = addMonths(month, 1)) {
    const counts = await monthlySearchKeywords(gbpName, month);
    const rows = counts
      .filter((c) => c.searchKeyword)
      .map((c) => ({
        term: c.searchKeyword,
        impressions: c.insightsValue?.value !== undefined ? Number(c.insightsValue.value) : null,
        belowThreshold:
          c.insightsValue?.threshold !== undefined ? Number(c.insightsValue.threshold) : null,
      }));
    if (rows.length === 0) continue;
    await post(`/local/locations/${locationId}/sync/search-terms`, { month, rows });
    months += 1;
  }
  return months;
}

function reviewSync(review) {
  return {
    gbpReviewId: review.reviewId ?? String(review.name ?? "").split("/").pop(),
    rating: STARS[review.starRating] ?? null,
    text: review.comment ?? null,
    reviewer: review.reviewer?.displayName ?? null,
    postedAt: review.createTime ?? null,
    reply: review.reviewReply?.comment ?? null,
    repliedAt: review.reviewReply?.updateTime ?? null,
  };
}

async function syncReviews(account, gbpName, locationId, post) {
  const reviews = (await listReviews(account, gbpName)).map(reviewSync).filter((r) => r.gbpReviewId);
  for (let i = 0; i < reviews.length; i += REVIEW_BATCH) {
    await post(`/local/locations/${locationId}/sync/reviews`, {
      reviews: reviews.slice(i, i + REVIEW_BATCH),
    });
  }
  return reviews.length;
}

export async function runLocalSync(params, broadcast, options = {}) {
  const { siteId } = params ?? {};
  const cookieHeader = options.cookieHeader ?? "";
  if (!siteId) throw new Error("A Business Profile sync needs a website — no siteId was passed.");
  if (!gbpConnected()) {
    throw new Error(
      "Google Business Profile is not connected on this machine. Connect it from Settings first.",
    );
  }
  if (running.has(siteId)) {
    throw new Error("A Business Profile sync is already running for this website.");
  }

  running.add(siteId);
  const emit = (event, data) => broadcast(event, { siteId, ...data });
  try {
    const result = await drive(siteId, cookieHeader, emit);
    emit("local:done", { ok: true, ...result });
    return result;
  } catch (e) {
    const message = readable(e);
    emit("local:done", { ok: false, error: message });
    throw new Error(message);
  } finally {
    running.delete(siteId);
  }
}

async function drive(siteId, cookieHeader, emit) {
  const post = (path, body) => api(path, { method: "POST", siteId, cookieHeader, body });
  const site = await api("/site", { siteId, cookieHeader });

  emit("local:started", {});
  const found = [];
  for (const account of await listAccounts()) {
    for (const location of await listLocations(account.name)) {
      if (location.name) found.push({ account: account.name, location });
    }
  }
  if (found.length === 0) {
    throw new Error("This Google account manages no Business Profile locations.");
  }

  const matching = found.filter((f) => onSite(f.location.websiteUri, site?.domain));
  const chosen = matching.length > 0 ? matching : found;
  emit("local:progress", { stage: "profiles", locationsTotal: chosen.length });

  const collected = [];
  for (const { account, location } of chosen) {
    collected.push(await collectLocation(account, location));
  }

  const synced = await post("/local/sync/locations", {
    locations: collected.map((c) => c.sync),
  });
  const state = await api("/local/sync/state", { siteId, cookieHeader });
  const stateByName = new Map((state ?? []).map((s) => [s.gbpName, s]));
  const idByName = new Map((synced?.locations ?? []).map((l) => [l.gbpName, l.id]));

  const warnings = [];
  let done = 0;
  for (const { account, location } of collected) {
    const locationId = idByName.get(location.name);
    if (!locationId) continue;
    const last = stateByName.get(location.name) ?? {};
    const title = location.title ?? location.name;
    const stages = [
      ["metrics", () => syncMetrics(location.name, locationId, last.lastMetricDay, post)],
      [
        "searchTerms",
        () => syncSearchTerms(location.name, locationId, last.lastSearchTermMonth, post),
      ],
      ["reviews", () => syncReviews(account, location.name, locationId, post)],
    ];
    for (const [stage, run] of stages) {
      emit("local:progress", {
        stage,
        location: title,
        locationsDone: done,
        locationsTotal: collected.length,
      });
      try {
        await run();
      } catch (e) {
        if (e?.quota) throw e;
        warnings.push(`${title}: ${stage} — ${readable(e)}`);
      }
    }
    done += 1;
    emit("local:progress", {
      stage: "location",
      location: title,
      locationsDone: done,
      locationsTotal: collected.length,
    });
  }

  return {
    locations: collected.length,
    changes: synced?.changes ?? 0,
    ...(warnings.length > 0 ? { warnings } : {}),
  };
}

function readable(e) {
  return e instanceof Error ? e.message : String(e);
}
