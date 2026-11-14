export interface LocalConnection {
  connectionId: string;
  status: string;
  label?: string | null;
}

export interface LocalAccount {
  desk: string;
  app: string;
  name: string;
  connections: LocalConnection[];
}

export interface AvailableLocation {
  accountName: string;
  locationName: string;
  title: string;
  addressText?: string;
  websiteUri?: string;
  locationId?: string;
}

export interface CategoryRef {
  name?: string;
  display_name?: string;
}

export interface TimeOfDay {
  hours?: number;
  minutes?: number;
}

export interface HoursPeriod {
  openDay: string;
  openTime?: TimeOfDay;
  closeDay: string;
  closeTime?: TimeOfDay;
}

export interface ServiceItem {
  freeFormServiceItem?: { category?: string; label?: { displayName?: string; description?: string; languageCode?: string } };
  structuredServiceItem?: { serviceTypeId?: string; description?: string };
  price?: unknown;
}

export interface PostalAddress {
  regionCode?: string;
  languageCode?: string;
  postalCode?: string;
  administrativeArea?: string;
  locality?: string;
  addressLines?: string[];
}

export interface LocalLocation {
  id: string;
  title: string;
  accountName: string;
  locationName: string;
  primaryCategory?: string;
  primaryCategoryId?: string;
  additionalCategories: CategoryRef[];
  phone?: string;
  additionalPhones: string[];
  websiteUri?: string;
  address: PostalAddress;
  addressText?: string;
  regionCode?: string;
  languageCode?: string;
  serviceArea: Record<string, unknown>;
  regularHours: { periods?: HoursPeriod[] };
  specialHours: Record<string, unknown>;
  description?: string;
  services: ServiceItem[];
  openStatus?: string;
  mapsUri?: string;
  reviewLink?: string;
  averageRating?: number;
  reviewCount?: number;
  syncedAt?: string;
  syncError?: string;
  reviewsSyncedAt?: string;
  metricsSyncedAt?: string;
}

export interface LocalReview {
  id: string;
  locationId: string;
  reviewName: string;
  rating?: number;
  text?: string;
  reviewer?: string;
  postedAt?: string;
  editedAt?: string;
  reply?: string;
  repliedAt?: string;
  replyDraft?: string;
}

export interface LocalPost {
  id: string;
  locationId: string;
  postName?: string;
  summary: string;
  actionType?: string;
  actionUrl?: string;
  state?: string;
  searchUrl?: string;
  postedAt: string;
}

export interface LocalSuggestion {
  id: string;
  locationId?: string;
  area: string;
  title: string;
  suggestion: string;
  evidence: string;
  urls: string[];
  keyword?: string;
  priority: string;
  state: string;
  rejectionReason?: string;
  createdAt: string;
}

export interface ProfileChange {
  id: string;
  field: string;
  before?: unknown;
  after?: unknown;
  source: "meelu" | "outside";
  changedAt: string;
}

export interface MetricsDay {
  day: string;
  impressionsDesktopMaps?: number;
  impressionsDesktopSearch?: number;
  impressionsMobileMaps?: number;
  impressionsMobileSearch?: number;
  calls?: number;
  directions?: number;
  websiteClicks?: number;
  conversations?: number;
  bookings?: number;
}

export interface SearchTerm {
  month: string;
  term: string;
  impressions?: number;
  belowThreshold?: number;
}

export interface Category {
  name: string;
  displayName: string;
}

export interface SyncResult {
  location: LocalLocation;
  reviews: number;
  metricDays: number;
  searchTerms: number;
  changes: number;
  errors: string[];
}
