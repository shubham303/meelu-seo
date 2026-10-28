import asyncio
from collections.abc import Coroutine
from datetime import UTC, date, datetime, timedelta
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.credits.service import credit_service
from src.local_seo.checks import CheckInput, run_checks
from src.local_seo.grid import estimated_cost_usd
from src.local_seo.labels import review_labeller
from src.local_seo.models.keyword import LocalKeyword
from src.local_seo.models.location import LocalLocation
from src.local_seo.models.scan import LocalScan
from src.local_seo.repositories.issues import local_issues
from src.local_seo.repositories.keywords import local_keywords
from src.local_seo.repositories.locations import local_locations
from src.local_seo.repositories.metrics import local_metrics
from src.local_seo.repositories.profile_changes import local_profile_changes
from src.local_seo.repositories.reviews import local_reviews
from src.local_seo.repositories.scan_results import local_scan_results
from src.local_seo.repositories.scans import local_scans
from src.local_seo.repositories.search_terms import local_search_terms
from src.local_seo.scan import scan_runner
from src.local_seo.schemas import (
    DEFAULT_ZOOM,
    GRID_SIZES,
    IMPORTANCE,
    ISSUE_STATES,
    MAX_KEYWORD_CHARS,
    MAX_KEYWORDS_PER_LOCATION,
    MAX_SPACING_M,
    MIN_SPACING_M,
    MISS_RANK,
    RUNNING_TIMEOUT_MINUTES,
    SCAN_CONCURRENCY,
    SCAN_TRIGGERS,
    SCHEDULE_DAYS,
    SCHEDULES,
    TOP_THREE,
    CompetitorResponse,
    IssueResponse,
    KeywordPatchRequest,
    KeywordResponse,
    KeywordUpsertItem,
    KeywordWithScanResponse,
    LocationPatchRequest,
    LocationResponse,
    LocationsSyncResponse,
    LocationSync,
    MetricDayResponse,
    MetricRow,
    ProfileChangeResponse,
    ReplyDraftItem,
    ReviewResponse,
    ReviewSync,
    ScanDetailResponse,
    ScanResponse,
    ScanResultResponse,
    ScanStartResponse,
    SearchTermResponse,
    SearchTermRow,
    SummaryResponse,
    SyncStateLocation,
    UpsertResponse,
)
from src.sites.repository import sites

TRACKED_FIELDS = (
    "title",
    "primary_category",
    "additional_categories",
    "address",
    "phone",
    "website_uri",
    "description",
    "hours",
    "special_hours",
    "services",
    "attributes",
)
SYNCED_FIELDS = (
    *TRACKED_FIELDS,
    "place_id",
    "cid",
    "lat",
    "lng",
    "is_service_area",
    "service_area",
    "profile_state",
)
TIMED_OUT = "The scan stopped reporting, most likely because the server restarted. Scan again."


def clean_text(raw: str | None) -> str:
    return " ".join(str(raw or "").split())


def same(a: Any, b: Any) -> bool:
    return (a or None) == (b or None)


class LocalSeoService:
    def __init__(self) -> None:
        self._running: dict[str, asyncio.Task] = {}
        self._gates: dict[asyncio.AbstractEventLoop, asyncio.Semaphore] = {}

    def _gate(self) -> asyncio.Semaphore:
        loop = asyncio.get_running_loop()
        if loop not in self._gates:
            self._gates = {loop: asyncio.Semaphore(SCAN_CONCURRENCY)}
        return self._gates[loop]

    async def _gated(self, scan_id: str) -> None:
        async with self._gate():
            await scan_runner.run(scan_id)

    def _spawn(self, key: str, work: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(work)
        self._running[key] = task
        task.add_done_callback(lambda _: self._running.pop(key, None))

    async def _location(self, db: AsyncSession, site_id: str, location_id: str) -> LocalLocation:
        row = await local_locations.get(db, site_id, location_id)
        if row is None:
            raise HTTPException(404, f"No location {location_id} for this website.")
        return row

    async def _site_domain(self, db: AsyncSession, user_id: str, site_id: str) -> str:
        site = await sites.get(db, user_id, site_id)
        return site.domain if site is not None else ""

    async def list_locations(self, db: AsyncSession, site_id: str) -> list[LocationResponse]:
        return [
            LocationResponse.model_validate(r)
            for r in await local_locations.list_for_site(db, site_id)
        ]

    async def get_location(
        self, db: AsyncSession, site_id: str, location_id: str
    ) -> LocationResponse:
        return LocationResponse.model_validate(await self._location(db, site_id, location_id))

    async def patch_location(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        body: LocationPatchRequest,
    ) -> LocationResponse:
        row = await self._location(db, site_id, location_id)
        values = body.changes()
        if "scan_grid" in values and values["scan_grid"] not in GRID_SIZES:
            raise HTTPException(400, f"scanGrid must be one of {', '.join(map(str, GRID_SIZES))}.")
        if "scan_spacing_m" in values and not (
            MIN_SPACING_M <= (values["scan_spacing_m"] or 0) <= MAX_SPACING_M
        ):
            raise HTTPException(
                400, f"scanSpacingM must be between {MIN_SPACING_M} and {MAX_SPACING_M}."
            )
        if "scan_schedule" in values and values["scan_schedule"] not in SCHEDULES:
            raise HTTPException(400, f"scanSchedule must be one of {', '.join(SCHEDULES)}.")
        lat = values.get("scan_center_lat", row.scan_center_lat)
        lng = values.get("scan_center_lng", row.scan_center_lng)
        if (lat is None) != (lng is None):
            raise HTTPException(400, "Set both scanCenterLat and scanCenterLng, or clear both.")
        if lat is not None and not -90 <= lat <= 90:
            raise HTTPException(400, "scanCenterLat must be between -90 and 90.")
        if lng is not None and not -180 <= lng <= 180:
            raise HTTPException(400, "scanCenterLng must be between -180 and 180.")
        for key in ("scan_grid", "scan_spacing_m", "scan_schedule"):
            if key in values and values[key] is None:
                values.pop(key)
        row = await local_locations.update(db, row, values)
        await self.refresh_issues(db, row, include_reviews=False, include_changes=False)
        return LocationResponse.model_validate(row)

    async def delete_location(self, db: AsyncSession, site_id: str, location_id: str) -> str:
        row = await self._location(db, site_id, location_id)
        await local_locations.delete(db, row)
        return location_id

    async def sync_locations(
        self, db: AsyncSession, user_id: str, site_id: str, items: list[LocationSync]
    ) -> LocationsSyncResponse:
        changes = 0
        rows: list[LocalLocation] = []
        now = datetime.now(UTC)
        for item in items:
            if not clean_text(item.gbp_name) or not clean_text(item.title):
                raise HTTPException(400, "Each location needs gbpName and title.")
            values = {f: getattr(item, f) for f in SYNCED_FIELDS}
            values["title"] = clean_text(item.title)
            existing = await local_locations.get_by_gbp_name(db, site_id, item.gbp_name)
            if existing is None:
                row = await local_locations.create(
                    db, user_id, site_id, {"gbp_name": item.gbp_name, **values, "synced_at": now}
                )
            else:
                google = set(item.google_updated)
                diff = [
                    {
                        "field": f,
                        "before": getattr(existing, f),
                        "after": values[f],
                        "made_by": "google" if f in google else "owner",
                    }
                    for f in TRACKED_FIELDS
                    if not same(getattr(existing, f), values[f])
                ]
                if diff:
                    await local_profile_changes.add_many(db, user_id, site_id, existing.id, diff)
                    changes += len(diff)
                row = await local_locations.update(db, existing, {**values, "synced_at": now})
            rows.append(row)
        for row in rows:
            await self.refresh_issues(db, row, include_reviews=False, include_changes=True)
        return LocationsSyncResponse(
            locations=[LocationResponse.model_validate(r) for r in rows], changes=changes
        )

    async def sync_metrics(
        self, db: AsyncSession, user_id: str, site_id: str, location_id: str, rows: list[MetricRow]
    ) -> UpsertResponse:
        await self._location(db, site_id, location_id)
        count = await local_metrics.upsert_many(
            db, user_id, site_id, location_id, [r.model_dump() for r in rows]
        )
        return UpsertResponse(inserted=count, updated=0)

    async def sync_search_terms(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        month: date,
        rows: list[SearchTermRow],
    ) -> UpsertResponse:
        await self._location(db, site_id, location_id)
        cleaned: dict[str, dict] = {}
        for r in rows:
            term = clean_text(r.term)
            if term:
                cleaned[term] = {
                    "term": term,
                    "impressions": r.impressions,
                    "below_threshold": r.below_threshold,
                }
        count = await local_search_terms.upsert_many(
            db, user_id, site_id, location_id, month.replace(day=1), list(cleaned.values())
        )
        return UpsertResponse(inserted=count, updated=0)

    async def sync_reviews(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        reviews: list[ReviewSync],
    ) -> UpsertResponse:
        location = await self._location(db, site_id, location_id)
        count = await local_reviews.upsert_many(
            db, user_id, site_id, location_id, [r.model_dump() for r in reviews]
        )
        location = await local_locations.update(
            db, location, {"reviews_synced_at": datetime.now(UTC)}
        )
        await self.refresh_issues(db, location, include_reviews=True, include_changes=True)
        await db.commit()
        self._spawn(f"labels:{location_id}", review_labeller.run(user_id, site_id, location_id))
        return UpsertResponse(inserted=count, updated=0)

    async def sync_state(self, db: AsyncSession, site_id: str) -> list[SyncStateLocation]:
        out = []
        for row in await local_locations.list_for_site(db, site_id):
            out.append(
                SyncStateLocation(
                    id=row.id,
                    gbp_name=row.gbp_name,
                    last_metric_day=await local_metrics.last_day(db, row.id),
                    last_search_term_month=await local_search_terms.last_month(db, row.id),
                    last_review_at=await local_reviews.last_posted(db, row.id),
                )
            )
        return out

    async def refresh_issues(
        self,
        db: AsyncSession,
        location: LocalLocation,
        include_reviews: bool,
        include_changes: bool,
    ) -> None:
        domain = await self._site_domain(db, location.user_id, location.site_id)
        reviews = (
            await local_reviews.list_for_location(db, location.id)
            if include_reviews or location.reviews_synced_at is not None
            else None
        )
        unseen = (
            await local_profile_changes.unseen_google(db, location.id) if include_changes else None
        )
        findings, covered = run_checks(
            CheckInput(
                location=location,
                site_domain=domain,
                reviews=reviews,
                unseen_google_changes=unseen,
                today=datetime.now(UTC).date(),
            )
        )
        found = {f.kind: f for f in findings}
        now = datetime.now(UTC)
        existing = {i.kind: i for i in await local_issues.list_for_location(db, location.id)}
        for kind, finding in found.items():
            issue = existing.get(kind)
            values = {
                "severity": finding.severity,
                "detail": finding.detail,
                "evidence": finding.evidence,
            }
            if issue is None:
                await local_issues.create(
                    db,
                    location.user_id,
                    location.site_id,
                    {"location_id": location.id, "kind": kind, "state": "open", **values},
                )
            elif issue.state == "resolved":
                await local_issues.update(
                    db,
                    issue,
                    {**values, "state": "open", "first_seen_at": now, "resolved_at": None},
                )
            else:
                await local_issues.update(db, issue, values)
        for kind, issue in existing.items():
            if kind in covered and kind not in found and issue.state != "resolved":
                await local_issues.update(db, issue, {"state": "resolved", "resolved_at": now})

    async def list_issues(
        self, db: AsyncSession, site_id: str, location_id: str, state: str | None
    ) -> list[IssueResponse]:
        await self._location(db, site_id, location_id)
        if state is not None and state not in ISSUE_STATES:
            raise HTTPException(400, f"state must be one of {', '.join(ISSUE_STATES)}.")
        rows = await local_issues.list_for_location(
            db, location_id, (state,) if state else ("open", "dismissed")
        )
        order = {"high": 0, "medium": 1, "low": 2}
        rows.sort(key=lambda r: (order.get(r.severity, 3), r.seq))
        return [IssueResponse.model_validate(r) for r in rows]

    async def patch_issue(
        self, db: AsyncSession, site_id: str, issue_id: str, state: str
    ) -> IssueResponse:
        if state not in ("open", "dismissed"):
            raise HTTPException(400, "state must be open or dismissed.")
        row = await local_issues.get(db, site_id, issue_id)
        if row is None:
            raise HTTPException(404, f"No issue {issue_id} for this website.")
        if row.state == "resolved":
            raise HTTPException(409, "This issue is already resolved.")
        return IssueResponse.model_validate(await local_issues.update(db, row, {"state": state}))

    async def list_changes(
        self, db: AsyncSession, site_id: str, location_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ProfileChangeResponse]:
        await self._location(db, site_id, location_id)
        return await local_profile_changes.list_paged(db, location_id, paging)

    async def mark_changes_seen(self, db: AsyncSession, site_id: str, location_id: str) -> int:
        location = await self._location(db, site_id, location_id)
        count = await local_profile_changes.mark_seen(db, location_id)
        await self.refresh_issues(db, location, include_reviews=False, include_changes=True)
        return count

    async def list_metrics(
        self, db: AsyncSession, site_id: str, location_id: str, days: int
    ) -> list[MetricDayResponse]:
        await self._location(db, site_id, location_id)
        since = datetime.now(UTC).date() - timedelta(days=max(1, min(days, 3650)))
        return [
            MetricDayResponse.model_validate(r)
            for r in await local_metrics.list_since(db, location_id, since)
        ]

    async def list_search_terms(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str,
        month: date | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[SearchTermResponse]:
        await self._location(db, site_id, location_id)
        return await local_search_terms.list_paged(
            db, location_id, month.replace(day=1) if month else None, paging
        )

    async def list_reviews(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str,
        paging: PaginationParams,
        **filters: Any,
    ) -> PaginatedApiResponse[ReviewResponse]:
        await self._location(db, site_id, location_id)
        return await local_reviews.list_paged(db, location_id, paging, **filters)

    async def patch_review(
        self, db: AsyncSession, site_id: str, review_id: str, reply_draft: str | None
    ) -> ReviewResponse:
        row = await local_reviews.get(db, site_id, review_id)
        if row is None:
            raise HTTPException(404, f"No review {review_id} for this website.")
        draft = (reply_draft or "").strip() or None
        return ReviewResponse.model_validate(
            await local_reviews.update(db, row, {"reply_draft": draft})
        )

    async def save_reply_drafts(
        self, db: AsyncSession, site_id: str, drafts: list[ReplyDraftItem]
    ) -> list[str]:
        saved = []
        for item in drafts:
            row = await local_reviews.get(db, site_id, item.review_id)
            if row is None:
                raise HTTPException(404, f"No review {item.review_id} for this website.")
            text = item.draft.strip()
            if not text:
                raise HTTPException(400, "A reply draft must not be empty.")
            await local_reviews.update(db, row, {"reply_draft": text})
            saved.append(row.id)
        return saved

    async def list_keywords(
        self, db: AsyncSession, site_id: str, location_id: str
    ) -> list[KeywordWithScanResponse]:
        await self._close_timed_out(db)
        await self._location(db, site_id, location_id)
        latest = await local_scans.latest_by_keyword(db, location_id)
        rows = await local_keywords.list_for_location(db, location_id)
        return [self._keyword_response(r, latest.get(r.id)) for r in rows]

    def _keyword_response(
        self, row: LocalKeyword, latest: LocalScan | None
    ) -> KeywordWithScanResponse:
        return KeywordWithScanResponse(
            **KeywordResponse.model_validate(row).model_dump(),
            latest_scan=ScanResponse.model_validate(latest) if latest is not None else None,
        )

    def _keyword_values(self, item: KeywordUpsertItem | KeywordPatchRequest) -> dict[str, Any]:
        values = item.model_dump(exclude_unset=True)
        if values.get("importance") is not None and values["importance"] not in IMPORTANCE:
            raise HTTPException(400, f"importance must be one of {', '.join(IMPORTANCE)}.")
        if "importance_reason" in values:
            values["importance_reason"] = clean_text(values["importance_reason"]) or None
        if values.pop("probed", False):
            values["probed_at"] = datetime.now(UTC)
        if values.get("enabled") is None:
            values.pop("enabled", None)
        return values

    async def upsert_keywords(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        items: list[KeywordUpsertItem],
    ) -> UpsertResponse:
        await self._location(db, site_id, location_id)
        inserted = updated = 0
        planned: dict[str, KeywordUpsertItem] = {}
        for item in items:
            text = clean_text(item.text).lower()
            if not text:
                raise HTTPException(400, "A keyword must not be empty.")
            if len(text) > MAX_KEYWORD_CHARS:
                raise HTTPException(
                    400, f"A keyword must be at most {MAX_KEYWORD_CHARS} characters."
                )
            planned[text] = item
        count = await local_keywords.count(db, location_id)
        for text, item in planned.items():
            values = self._keyword_values(item)
            values.pop("text", None)
            existing = await local_keywords.get_by_text(db, location_id, text)
            if existing is None:
                if count >= MAX_KEYWORDS_PER_LOCATION:
                    raise HTTPException(
                        409,
                        f"A location can track at most {MAX_KEYWORDS_PER_LOCATION} keywords.",
                    )
                await local_keywords.create(
                    db, user_id, site_id, {"location_id": location_id, "text": text, **values}
                )
                count += 1
                inserted += 1
            else:
                await local_keywords.update(db, existing, values)
                updated += 1
        return UpsertResponse(inserted=inserted, updated=updated)

    async def patch_keyword(
        self, db: AsyncSession, site_id: str, keyword_id: str, body: KeywordPatchRequest
    ) -> KeywordResponse:
        row = await local_keywords.get(db, site_id, keyword_id)
        if row is None:
            raise HTTPException(404, f"No keyword {keyword_id} for this website.")
        return KeywordResponse.model_validate(
            await local_keywords.update(db, row, self._keyword_values(body))
        )

    async def delete_keywords(self, db: AsyncSession, site_id: str, ids: list[str]) -> list[str]:
        rows = await local_keywords.list_by_ids(db, site_id, ids)
        for row in rows:
            await local_keywords.delete(db, row)
        return [r.id for r in rows]

    def scan_center(self, location: LocalLocation) -> tuple[float, float] | None:
        if location.scan_center_lat is not None and location.scan_center_lng is not None:
            return location.scan_center_lat, location.scan_center_lng
        if location.lat is not None and location.lng is not None:
            return location.lat, location.lng
        return None

    async def _close_timed_out(self, db: AsyncSession) -> None:
        cutoff = datetime.now(UTC) - timedelta(minutes=RUNNING_TIMEOUT_MINUTES)
        await local_scans.fail_active_before(db, cutoff, TIMED_OUT)

    async def start_scan(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        keyword_id: str | None,
        keyword: str | None,
        skip_cache: bool,
        trigger: str,
    ) -> ScanStartResponse:
        if trigger not in SCAN_TRIGGERS:
            raise HTTPException(400, f"trigger must be one of {', '.join(SCAN_TRIGGERS)}.")
        location = await self._location(db, site_id, location_id)
        center = self.scan_center(location)
        if center is None:
            raise HTTPException(
                409,
                "This location has no centre point. Enter the scan centre's latitude and "
                "longitude in its scan settings first.",
            )
        tracked: LocalKeyword | None = None
        if keyword_id:
            tracked = await local_keywords.get(db, site_id, keyword_id)
            if tracked is None or tracked.location_id != location_id:
                raise HTTPException(404, f"No keyword {keyword_id} for this location.")
            text = tracked.text
        else:
            text = clean_text(keyword).lower()
            if not text:
                raise HTTPException(400, "Pass keywordId or keyword.")
            tracked = await local_keywords.get_by_text(db, location_id, text)
        await credit_service.require_balance(db, user_id)
        await self._close_timed_out(db)
        active = await local_scans.active(db, location_id, text)
        if active is not None:
            raise HTTPException(409, f"A scan for {text} is already running.")
        scan = await local_scans.create(
            db,
            user_id,
            site_id,
            {
                "location_id": location_id,
                "keyword_id": tracked.id if tracked else None,
                "keyword": text,
                "grid": location.scan_grid,
                "spacing_m": location.scan_spacing_m,
                "center_lat": center[0],
                "center_lng": center[1],
                "zoom": DEFAULT_ZOOM,
                "trigger": trigger,
                "skip_cache": skip_cache,
            },
        )
        await db.commit()
        self._spawn(scan.id, self._gated(scan.id))
        return ScanStartResponse(
            scan=ScanResponse.model_validate(scan),
            estimated_cost_usd=estimated_cost_usd(location.scan_grid),
            points=location.scan_grid * location.scan_grid,
        )

    async def get_scan(self, db: AsyncSession, site_id: str, scan_id: str) -> ScanDetailResponse:
        await self._close_timed_out(db)
        row = await local_scans.get(db, site_id, scan_id)
        if row is None:
            raise HTTPException(404, f"No scan {scan_id} for this website.")
        results = await local_scan_results.list_for_scan(db, scan_id)
        return ScanDetailResponse(
            **ScanResponse.model_validate(row).model_dump(),
            results=[ScanResultResponse.model_validate(r) for r in results],
        )

    async def list_scans(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str | None,
        keyword_id: str | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[ScanResponse]:
        await self._close_timed_out(db)
        return await local_scans.list_paged(db, site_id, location_id, keyword_id, paging)

    async def stop_scan(self, db: AsyncSession, site_id: str, scan_id: str) -> ScanResponse:
        row = await local_scans.get(db, site_id, scan_id)
        if row is None:
            raise HTTPException(404, f"No scan {scan_id} for this website.")
        if row.status not in ("queued", "running"):
            raise HTTPException(409, "This scan is not running.")
        await local_scans.stop(db, row)
        await db.commit()
        task = self._running.get(scan_id)
        if task is not None:
            task.cancel()
        return ScanResponse.model_validate(row)

    async def delete_scan(self, db: AsyncSession, site_id: str, scan_id: str) -> str:
        row = await local_scans.get(db, site_id, scan_id)
        if row is None:
            raise HTTPException(404, f"No scan {scan_id} for this website.")
        if row.status in ("queued", "running"):
            raise HTTPException(409, "This scan is still running.")
        await local_scans.delete(db, row)
        return scan_id

    async def competitors(
        self, db: AsyncSession, site_id: str, location_id: str
    ) -> list[CompetitorResponse]:
        await self._location(db, site_id, location_id)
        latest = await local_scans.latest_by_keyword(db, location_id, finished_only=True)
        scans = {s.id: s for s in latest.values()}
        results = await local_scan_results.list_for_scans(db, list(scans))
        own: dict[tuple[str, int, int], int] = {}
        for r in results:
            if r.is_own:
                own[(r.scan_id, r.row, r.col)] = r.rank
        total_points = sum(s.grid * s.grid for s in scans.values()) or 1
        agg: dict[str, dict[str, Any]] = {}
        for r in results:
            if r.is_own:
                continue
            key = r.place_id or r.cid or r.title
            entry = agg.setdefault(
                key,
                {
                    "place_id": r.place_id,
                    "cid": r.cid,
                    "title": r.title,
                    "category": r.category,
                    "rating": r.rating,
                    "votes": r.votes,
                    "domain": r.domain,
                    "ranks": [],
                    "above": 0,
                    "top": 0,
                    "keywords": set(),
                },
            )
            entry["ranks"].append(r.rank)
            entry["keywords"].add(scans[r.scan_id].keyword)
            if r.rank <= TOP_THREE:
                entry["top"] += 1
            if r.rank < own.get((r.scan_id, r.row, r.col), MISS_RANK):
                entry["above"] += 1
        out = [
            CompetitorResponse(
                place_id=e["place_id"],
                cid=e["cid"],
                title=e["title"],
                category=e["category"],
                rating=e["rating"],
                votes=e["votes"],
                domain=e["domain"],
                points_seen=len(e["ranks"]),
                points_above_you=e["above"],
                top_three_share=round(e["top"] / total_points, 4),
                average_rank=round(sum(e["ranks"]) / len(e["ranks"]), 2),
                keywords=sorted(e["keywords"]),
            )
            for e in agg.values()
        ]
        out.sort(key=lambda c: (-c.points_above_you, c.average_rank))
        return out

    async def summary(self, db: AsyncSession, site_id: str, location_id: str) -> SummaryResponse:
        location = await self._location(db, site_id, location_id)
        keywords = await local_keywords.list_for_location(db, location_id)
        latest = await local_scans.latest_by_keyword(db, location_id, finished_only=True)
        solvs = [s.solv for s in latest.values() if s.solv is not None]
        reviews = await local_reviews.list_for_location(db, location_id)
        rated = [r.rating for r in reviews if r.rating]
        waiting = [r for r in reviews if not r.reply]
        today = datetime.now(UTC).date()
        metrics = await local_metrics.list_since(db, location_id, today - timedelta(days=56))
        recent = [m for m in metrics if m.day > today - timedelta(days=28)]
        earlier = [m for m in metrics if m.day <= today - timedelta(days=28)]
        open_issues = await local_issues.list_for_location(db, location_id, ("open",))
        competitors = await self.competitors(db, site_id, location_id)
        return SummaryResponse(
            location_id=location.id,
            keywords=len(keywords),
            unscanned_keywords=sum(1 for k in keywords if k.id not in latest),
            solv=round(sum(solvs) / len(solvs), 4) if solvs else None,
            rating=round(sum(rated) / len(rated), 2) if rated else None,
            reviews=len(reviews),
            unanswered_reviews=len(waiting),
            negative_unanswered=sum(1 for r in waiting if (r.rating or 5) <= 2),
            calls_recent=sum(m.calls for m in recent) if recent else None,
            calls_previous=sum(m.calls for m in earlier) if earlier else None,
            open_issues=len(open_issues),
            google_changes_unseen=await local_profile_changes.count_unseen_google(db, location_id),
            last_scan_at=max(
                (s.finished_at for s in latest.values() if s.finished_at), default=None
            ),
            top_competitor=competitors[0] if competitors else None,
        )

    async def due_scans(self, db: AsyncSession) -> list[tuple[str, str, str, str]]:
        now = datetime.now(UTC)
        due = []
        for location in await local_locations.list_scheduled(db):
            days = SCHEDULE_DAYS.get(location.scan_schedule)
            if days is None or self.scan_center(location) is None:
                continue
            latest = await local_scans.latest_by_keyword(db, location.id)
            for kw in await local_keywords.list_for_location(db, location.id):
                if not kw.enabled or kw.importance != "high":
                    continue
                last = latest.get(kw.id)
                if last is not None and (
                    last.status in ("queued", "running")
                    or last.started_at > now - timedelta(days=days)
                ):
                    continue
                due.append((location.user_id, location.site_id, location.id, kw.id))
        return due


local_seo_service = LocalSeoService()
