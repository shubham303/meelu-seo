import { GBP_OAUTH_CLIENT } from "../../config.js";
import { connectorValues } from "../../connector-config.js";
import { apiFetch } from "../../net.js";

const TOKEN_URL = "https://oauth2.googleapis.com/token";
const ACCOUNTS = "https://mybusinessaccountmanagement.googleapis.com/v1";
const INFO = "https://mybusinessbusinessinformation.googleapis.com/v1";
const VERIFICATIONS = "https://mybusinessverifications.googleapis.com/v1";
const PERFORMANCE = "https://businessprofileperformance.googleapis.com/v1";
const REVIEWS = "https://mybusiness.googleapis.com/v4";

export const LOCATION_READ_MASK = [
  "name",
  "title",
  "phoneNumbers",
  "categories",
  "storefrontAddress",
  "websiteUri",
  "regularHours",
  "specialHours",
  "serviceArea",
  "latlng",
  "profile",
  "metadata",
  "serviceItems",
].join(",");

export const DAILY_METRICS = [
  "BUSINESS_IMPRESSIONS_DESKTOP_MAPS",
  "BUSINESS_IMPRESSIONS_DESKTOP_SEARCH",
  "BUSINESS_IMPRESSIONS_MOBILE_MAPS",
  "BUSINESS_IMPRESSIONS_MOBILE_SEARCH",
  "CALL_CLICKS",
  "BUSINESS_DIRECTION_REQUESTS",
  "WEBSITE_CLICKS",
  "BUSINESS_CONVERSATIONS",
  "BUSINESS_BOOKINGS",
];

export const NOT_APPROVED = "Google has not approved Business Profile API access for Meelu yet.";
const RATE_LIMITED =
  "Google is limiting Business Profile requests for Meelu right now. Try again in a few minutes.";

const REFRESH_MARGIN_MS = 10 * 60_000;
const MAX_ATTEMPTS = 5;
const BACKOFF_CAP_MS = 64_000;

let cached = null;
let deadRefreshToken = null;

export function gbpConnected() {
  const values = connectorValues("gbp");
  return !!values?.refreshToken;
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function backoffMs(attempt) {
  return Math.random() * Math.min(BACKOFF_CAP_MS, 1000 * 2 ** attempt);
}

async function accessToken() {
  const values = connectorValues("gbp");
  if (!values?.refreshToken) {
    throw new Error("Google Business Profile is not connected on this machine.");
  }
  if (values.refreshToken === deadRefreshToken) {
    throw new Error(
      "Google no longer accepts this Business Profile connection. Reconnect it from Settings.",
    );
  }
  if (cached && cached.expiresAt - REFRESH_MARGIN_MS > Date.now()) return cached.token;

  const res = await apiFetch(TOKEN_URL, {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      client_id: GBP_OAUTH_CLIENT.clientId,
      client_secret: GBP_OAUTH_CLIENT.clientSecret,
      refresh_token: values.refreshToken,
      grant_type: "refresh_token",
    }).toString(),
  });
  const payload = await res.json().catch(() => ({}));
  if (!res.ok || !payload.access_token) {
    if (payload.error === "invalid_grant") {
      deadRefreshToken = values.refreshToken;
      cached = null;
      throw new Error("Google revoked this Business Profile connection. Reconnect it from Settings.");
    }
    throw new Error(
      `Google refused the token refresh: ${payload.error_description ?? payload.error ?? res.status}`,
    );
  }
  cached = {
    token: payload.access_token,
    expiresAt: Date.now() + (payload.expires_in ?? 3600) * 1000,
  };
  return cached.token;
}

function errorDetails(payload) {
  return Array.isArray(payload.error?.details) ? payload.error.details : [];
}

function quotaLimitValue(payload) {
  for (const detail of errorDetails(payload)) {
    const value = detail?.metadata?.quota_limit_value;
    if (value !== undefined && value !== null) return String(value);
  }
  return null;
}

function notApproved(status, payload) {
  const message = String(payload.error?.message ?? "");
  const reasons = errorDetails(payload).map((d) => d?.reason).filter(Boolean);
  if ((status === 429 || status === 403) && quotaLimitValue(payload) === "0") return true;
  if (status !== 403) return false;
  return (
    reasons.includes("SERVICE_DISABLED") ||
    /quota/i.test(message) ||
    /has not been used in project|is disabled/i.test(message)
  );
}

function quotaError(message) {
  const err = new Error(message);
  err.quota = true;
  return err;
}

async function call(url) {
  let refreshedOn401 = false;
  let attempt = 0;
  for (;;) {
    const token = await accessToken();
    const res = await apiFetch(url, { headers: { authorization: `Bearer ${token}` } });
    const payload = await res.json().catch(() => ({}));
    if (res.ok) return payload;

    if (res.status === 401 && !refreshedOn401) {
      refreshedOn401 = true;
      cached = null;
      continue;
    }
    if (notApproved(res.status, payload)) throw quotaError(NOT_APPROVED);
    const reason = payload.error?.status ?? "";
    const retryable =
      res.status === 429 ||
      res.status === 500 ||
      res.status === 503 ||
      (res.status === 403 && reason === "RESOURCE_EXHAUSTED");
    if (retryable && attempt < MAX_ATTEMPTS - 1) {
      await sleep(backoffMs(attempt));
      attempt += 1;
      continue;
    }
    if (res.status === 429 || reason === "RESOURCE_EXHAUSTED") {
      const unknownLimit = quotaLimitValue(payload) === null;
      const saysQuota = /quota/i.test(payload.error?.message ?? "");
      throw quotaError(unknownLimit && saysQuota ? NOT_APPROVED : RATE_LIMITED);
    }
    const err = new Error(payload.error?.message ?? `Google returned ${res.status}`);
    err.status = res.status;
    err.reason = reason;
    throw err;
  }
}

async function paged(url, params, key) {
  const items = [];
  let pageToken = "";
  for (;;) {
    const query = new URLSearchParams(params);
    if (pageToken) query.set("pageToken", pageToken);
    const data = await call(`${url}?${query}`);
    items.push(...(data[key] ?? []));
    pageToken = data.nextPageToken ?? "";
    if (!pageToken) return items;
  }
}

export function listAccounts() {
  return paged(`${ACCOUNTS}/accounts`, [["pageSize", "20"]], "accounts");
}

export function listLocations(account) {
  return paged(
    `${INFO}/${account}/locations`,
    [
      ["readMask", LOCATION_READ_MASK],
      ["pageSize", "100"],
    ],
    "locations",
  );
}

export async function locationAttributes(location) {
  const data = await call(`${INFO}/${location}/attributes`);
  return data.attributes ?? [];
}

export async function googleUpdatedFields(location) {
  const query = new URLSearchParams({ readMask: LOCATION_READ_MASK });
  const data = await call(`${INFO}/${location}:getGoogleUpdated?${query}`);
  return String(data.diffMask ?? "")
    .split(",")
    .map((f) => f.trim())
    .filter(Boolean);
}

export function voiceOfMerchantState(location) {
  return call(`${VERIFICATIONS}/${location}/VoiceOfMerchantState`);
}

function dateParams(prefix, { year, month, day }) {
  return [
    [`${prefix}.year`, String(year)],
    [`${prefix}.month`, String(month)],
    ...(day ? [[`${prefix}.day`, String(day)]] : []),
  ];
}

function dateParts(isoDay) {
  const [year, month, day] = isoDay.split("-").map(Number);
  return { year, month, day };
}

export async function dailyMetrics(location, startDay, endDay) {
  const query = new URLSearchParams([
    ...DAILY_METRICS.map((m) => ["dailyMetrics", m]),
    ...dateParams("dailyRange.startDate", dateParts(startDay)),
    ...dateParams("dailyRange.endDate", dateParts(endDay)),
  ]);
  const data = await call(`${PERFORMANCE}/${location}:fetchMultiDailyMetricsTimeSeries?${query}`);
  const series = [];
  for (const group of data.multiDailyMetricTimeSeries ?? []) {
    for (const entry of group.dailyMetricTimeSeries ?? []) {
      series.push({
        metric: entry.dailyMetric,
        values: (entry.timeSeries?.datedValues ?? []).map((v) => ({
          date: v.date,
          value: Number(v.value ?? 0) || 0,
        })),
      });
    }
  }
  return series;
}

export function monthlySearchKeywords(location, isoMonth) {
  const { year, month } = dateParts(isoMonth);
  return paged(
    `${PERFORMANCE}/${location}/searchkeywords/impressions/monthly`,
    [
      ...dateParams("monthlyRange.startMonth", { year, month }),
      ...dateParams("monthlyRange.endMonth", { year, month }),
      ["pageSize", "100"],
    ],
    "searchKeywordsCounts",
  );
}

export function listReviews(account, location) {
  return paged(`${REVIEWS}/${account}/${location}/reviews`, [["pageSize", "50"]], "reviews");
}
