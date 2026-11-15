import io
from datetime import UTC, date, datetime, timedelta
from typing import Any

import segno
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import BUSINESS_PROFILE
from src.agent_schedule.waiting.service import waiting_service
from src.core.database import unit_of_work
from src.core.fingerprint import fingerprint
from src.core.logging import get_logger
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.local_seo import gbp
from src.local_seo.repository import (
    changes,
    locations,
    metrics,
    posts,
    reviews,
    search_terms,
    suggestions,
)
from src.local_seo.schemas import (
    AvailableLocation,
    Category,
    Deleted,
    DraftItem,
    Location,
    LocationAdd,
    LocationUpdate,
    MetricsDay,
    Post,
    PostCreate,
    ProfileChange,
    ProfileUpdate,
    QrFormat,
    Review,
    ReviewFilters,
    SearchTerm,
    Suggestion,
    SuggestionCreate,
    SuggestionFilters,
    SuggestionUpdate,
    SyncResult,
)
from src.providers.errors import ProviderRequestError

log = get_logger()

SYNC_FRESH_FOR = timedelta(hours=6)
FIRST_METRICS_DAYS = 540
METRICS_OVERLAP_DAYS = 7
SEARCH_TERM_MONTHS = 6
MAX_REVIEW_PAGES = 25
LOCATION_NOT_FOUND = "No such business location on this website."
REVIEW_NOT_FOUND = "No such review on this website."
POST_NOT_FOUND = "No such profile post on this website."
SUGGESTION_NOT_FOUND = "No such Local SEO suggestion on this website."
DUPLICATE_SUGGESTION = (
    "This suggestion already exists (id {id}, state {state}): same kind, keyword or title "
    "and pages. It was not saved again."
)
NO_REVIEW_LINK = (
    "Google has not shared this profile's review link yet. Sync the profile; a profile that "
    "is not verified has no review link."
)
QR_SCALE = 12
QR_BORDER = 2
REASON_ONLY_WHEN_REJECTED = "A rejection reason only goes with the rejected state."

TRACKED = (
    "title",
    "primary_category",
    "additional_categories",
    "phone",
    "additional_phones",
    "website_uri",
    "address_text",
    "description",
    "regular_hours",
    "special_hours",
    "service_area",
    "services",
    "open_status",
)


def _month_start(d: date) -> date:
    return d.replace(day=1)


def _previous_month(d: date) -> date:
    return _month_start(_month_start(d) - timedelta(days=1))


def _empty_metrics() -> dict[str, int | None]:
    return {c: None for c in gbp.METRICS.values()}


def suggestion_fingerprint(kind: str, keyword: str | None, title: str, urls: list[str]) -> str:
    return fingerprint(kind, keyword or title, urls=urls)


class LocalSeoService:
    def __init__(self) -> None:
        self._syncing: set[str] = set()

    async def available(
        self, db: AsyncSession, user_id: str, site_id: str, connection_id: str | None
    ) -> list[AvailableLocation]:
        connection = await gbp.account(db, user_id, site_id, connection_id)
        added = {loc.location_name: loc.id for loc in await locations.list(db, site_id)}
        found: list[AvailableLocation] = []
        for account_name in await gbp.accounts(db, user_id, site_id, connection.id):
            for raw in await gbp.locations(db, user_id, site_id, account_name, connection.id):
                address = gbp.pick(raw, "storefrontAddress") or {}
                found.append(
                    AvailableLocation(
                        account_name=account_name,
                        location_name=raw["name"],
                        title=str(raw.get("title")),
                        address_text=gbp.address_text(address),
                        website_uri=gbp.pick(raw, "websiteUri"),
                        location_id=added.get(raw["name"]),
                    )
                )
        return list({a.location_name: a for a in found}.values())

    async def add(
        self, db: AsyncSession, user_id: str, site_id: str, body: LocationAdd
    ) -> Location:
        if await locations.get_by_name(db, site_id, body.location_name):
            raise HTTPException(409, "This business location is already on this website.")
        connection = await gbp.account(db, user_id, site_id, body.connection_id)
        raw = await gbp.location(db, user_id, site_id, body.location_name, connection.id)
        location = await locations.create(
            db,
            user_id,
            site_id,
            {
                "connection_id": connection.id,
                "account_name": body.account_name,
                "location_name": body.location_name,
                **gbp.columns(raw),
                "synced_at": datetime.now(UTC),
            },
        )
        await waiting_service.wake_waiting(db, user_id, site_id, [BUSINESS_PROFILE])
        await db.commit()
        log.info("local_seo.location_added", site_id=site_id, location_id=location.id)
        return location

    async def list_locations(self, db: AsyncSession, site_id: str) -> list[Location]:
        return await locations.list(db, site_id)

    async def get(self, db: AsyncSession, site_id: str, location_id: str) -> Location:
        location = await locations.get(db, site_id, location_id)
        if location is None:
            raise HTTPException(404, LOCATION_NOT_FOUND)
        return location

    async def update_location(
        self, db: AsyncSession, site_id: str, location_id: str, body: LocationUpdate
    ) -> Location:
        location = await self.get(db, site_id, location_id)
        values = body.changes()
        if not values:
            return location
        return await locations.update(db, location_id, values)

    async def remove(self, db: AsyncSession, site_id: str, location_id: str) -> Deleted:
        await self.get(db, site_id, location_id)
        await locations.delete(db, location_id)
        return Deleted(id=location_id)

    def is_stale(self, location: Location) -> bool:
        return location.synced_at is None or datetime.now(UTC) - location.synced_at > SYNC_FRESH_FOR

    async def sync(
        self, db: AsyncSession, user_id: str, site_id: str, location_id: str
    ) -> SyncResult:
        location = await self.get(db, site_id, location_id)
        errors: list[str] = []
        changed = review_count = metric_days = term_count = 0
        try:
            changed = await self._sync_profile(db, user_id, site_id, location)
        except (ValueError, ProviderRequestError) as exc:
            errors.append(f"profile: {exc}")
        try:
            review_count = await self._sync_reviews(db, user_id, site_id, location)
        except (ValueError, ProviderRequestError) as exc:
            errors.append(f"reviews: {exc}")
        try:
            metric_days = await self._sync_metrics(db, user_id, site_id, location)
        except (ValueError, ProviderRequestError) as exc:
            errors.append(f"performance: {exc}")
        try:
            term_count = await self._sync_search_terms(db, user_id, site_id, location)
        except (ValueError, ProviderRequestError) as exc:
            errors.append(f"search terms: {exc}")
        updated = await locations.update(
            db,
            location.id,
            {"synced_at": datetime.now(UTC), "sync_error": "; ".join(errors) or None},
        )
        await db.commit()
        log.info(
            "local_seo.synced",
            site_id=site_id,
            location_id=location.id,
            reviews=review_count,
            metric_days=metric_days,
            search_terms=term_count,
            changes=changed,
            errors=len(errors),
        )
        return SyncResult(
            location=updated,
            reviews=review_count,
            metric_days=metric_days,
            search_terms=term_count,
            changes=changed,
            errors=errors,
        )

    async def sync_in_background(self, user_id: str, site_id: str, location_id: str) -> None:
        if location_id in self._syncing:
            return
        self._syncing.add(location_id)
        try:
            async with unit_of_work() as db:
                await self.sync(db, user_id, site_id, location_id)
        except Exception as exc:
            log.warning("local_seo.background_sync_failed", location_id=location_id, error=str(exc))
        finally:
            self._syncing.discard(location_id)

    async def _sync_profile(
        self, db: AsyncSession, user_id: str, site_id: str, location: Location
    ) -> int:
        raw = await gbp.location(
            db, user_id, site_id, location.location_name, location.connection_id
        )
        fresh = gbp.columns(raw)
        moved = [
            (field, getattr(location, field), fresh[field])
            for field in TRACKED
            if self._comparable(getattr(location, field)) != self._comparable(fresh[field])
        ]
        if moved:
            await changes.add(db, user_id, site_id, location.id, "outside", moved)
        await locations.update(db, location.id, fresh)
        return len(moved)

    def _comparable(self, value: Any) -> Any:
        return None if value in (None, "", [], {}) else value

    async def _sync_reviews(
        self, db: AsyncSession, user_id: str, site_id: str, location: Location
    ) -> int:
        known = await reviews.known(db, location.id)
        v4_name = gbp.v4_location(location.account_name, location.location_name)
        page: str | None = None
        fresh: list[dict[str, Any]] = []
        average = total = None
        for _ in range(MAX_REVIEW_PAGES):
            rows, page_average, page_total, page = await gbp.reviews_page(
                db, user_id, site_id, v4_name, page, location.connection_id
            )
            average = average if average is not None else page_average
            total = total if total is not None else page_total
            new = [
                r
                for r in rows
                if r["review_name"] not in known or known[r["review_name"]] != r["edited_at"]
            ]
            fresh += new
            if not page or (rows and not new):
                break
        saved = await reviews.upsert(db, user_id, site_id, location.id, fresh)
        await locations.update(
            db,
            location.id,
            {
                "reviews_synced_at": datetime.now(UTC),
                "average_rating": average,
                "review_count": total,
            },
        )
        return saved

    async def _sync_metrics(
        self, db: AsyncSession, user_id: str, site_id: str, location: Location
    ) -> int:
        end = datetime.now(UTC).date() - timedelta(days=1)
        last = await metrics.last_day(db, location.id)
        start = (
            end - timedelta(days=FIRST_METRICS_DAYS)
            if last is None
            else last - timedelta(days=METRICS_OVERLAP_DAYS)
        )
        if start > end:
            return 0
        days = await gbp.daily_metrics(
            db, user_id, site_id, location.location_name, start, end, location.connection_id
        )
        rows = {d: {**_empty_metrics(), **values} for d, values in days.items()}
        saved = await metrics.upsert(db, user_id, site_id, location.id, rows)
        await locations.update(db, location.id, {"metrics_synced_at": datetime.now(UTC)})
        return saved

    async def _sync_search_terms(
        self, db: AsyncSession, user_id: str, site_id: str, location: Location
    ) -> int:
        stored = set(await search_terms.months(db, location.id))
        month = _previous_month(datetime.now(UTC).date())
        wanted: list[date] = []
        for i in range(SEARCH_TERM_MONTHS):
            if i == 0 or month not in stored:
                wanted.append(month)
            month = _previous_month(month)
        saved = 0
        for m in wanted:
            terms = await gbp.search_keywords(
                db, user_id, site_id, location.location_name, m, location.connection_id
            )
            saved += await search_terms.replace_month(db, user_id, site_id, location.id, m, terms)
        return saved

    async def update_profile(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        body: ProfileUpdate,
    ) -> Location:
        location = await self.get(db, site_id, location_id)
        patch, mask = self._patch(location, body)
        await gbp.update_location(
            db, user_id, site_id, location.location_name, patch, mask, location.connection_id
        )
        before = location.model_dump()
        raw = await gbp.location(
            db, user_id, site_id, location.location_name, location.connection_id
        )
        fresh = gbp.columns(raw)
        moved = [
            (field, before.get(field), fresh[field])
            for field in TRACKED
            if self._comparable(before.get(field)) != self._comparable(fresh[field])
        ]
        if not moved:
            moved = [(field, None, value) for field, value in body.changes().items()]
        await changes.add(db, user_id, site_id, location.id, "meelu", moved)
        updated = await locations.update(
            db, location.id, {**fresh, "synced_at": datetime.now(UTC), "sync_error": None}
        )
        await db.commit()
        log.info("local_seo.profile_updated", site_id=site_id, location_id=location.id, fields=mask)
        return updated

    def _patch(self, location: Location, body: ProfileUpdate) -> tuple[dict[str, Any], list[str]]:
        given = body.changes()
        patch: dict[str, Any] = {}
        mask: list[str] = []
        if "title" in given:
            patch["title"] = given["title"]
            mask.append("title")
        if "phone" in given or "additional_phones" in given:
            patch["phoneNumbers"] = {
                "primaryPhone": given.get("phone", location.phone) or "",
                "additionalPhones": given.get("additional_phones", location.additional_phones),
            }
            mask.append("phoneNumbers")
        if "website_uri" in given:
            patch["websiteUri"] = given["website_uri"]
            mask.append("websiteUri")
        if "description" in given:
            patch["profile"] = {"description": given["description"]}
            mask.append("profile.description")
        for field, google, path in (
            ("address", "storefrontAddress", "storefrontAddress"),
            ("regular_hours", "regularHours", "regularHours"),
            ("special_hours", "specialHours", "specialHours"),
            ("service_area", "serviceArea", "serviceArea"),
            ("services", "serviceItems", "serviceItems"),
        ):
            if field in given:
                patch[google] = given[field]
                mask.append(path)
        if "primary_category_id" in given or "additional_category_ids" in given:
            primary = given.get("primary_category_id", location.primary_category_id)
            if not primary:
                raise ValueError("Set a primary category before additional ones.")
            additional = given.get(
                "additional_category_ids",
                [c["name"] for c in location.additional_categories if c.get("name")],
            )
            patch["categories"] = {
                "primaryCategory": {"name": primary},
                "additionalCategories": [{"name": c} for c in additional if c != primary],
            }
            mask.append("categories")
        return patch, mask

    async def review_qr(
        self, db: AsyncSession, site_id: str, location_id: str, kind: QrFormat
    ) -> bytes:
        location = await self.get(db, site_id, location_id)
        if not location.review_link:
            raise HTTPException(409, NO_REVIEW_LINK)
        out = io.BytesIO()
        segno.make(location.review_link, error="m").save(
            out, kind=kind, scale=QR_SCALE, border=QR_BORDER
        )
        return out.getvalue()

    async def profile_changes(
        self, db: AsyncSession, site_id: str, location_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ProfileChange]:
        await self.get(db, site_id, location_id)
        return await changes.page(db, location_id, paging)

    async def categories(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        query: str,
    ) -> list[Category]:
        location = await self.get(db, site_id, location_id)
        found = await gbp.categories(
            db,
            user_id,
            site_id,
            query.strip(),
            location.region_code or "US",
            location.language_code or "en",
            location.connection_id,
        )
        return [Category(**c) for c in found]

    async def list_reviews(
        self, db: AsyncSession, site_id: str, filters: ReviewFilters, paging: PaginationParams
    ) -> PaginatedApiResponse[Review]:
        return await reviews.page(db, site_id, filters, paging)

    async def get_review(self, db: AsyncSession, site_id: str, review_id: str) -> Review:
        review = await reviews.get(db, site_id, review_id)
        if review is None:
            raise HTTPException(404, REVIEW_NOT_FOUND)
        return review

    async def save_draft(
        self, db: AsyncSession, site_id: str, review_id: str, text: str | None
    ) -> Review:
        await self.get_review(db, site_id, review_id)
        return await reviews.update(db, review_id, {"reply_draft": text})

    async def save_drafts(
        self, db: AsyncSession, site_id: str, drafts: list[DraftItem]
    ) -> list[Review]:
        return [await self.save_draft(db, site_id, d.review_id, d.text.strip()) for d in drafts]

    async def reply(
        self, db: AsyncSession, user_id: str, site_id: str, review_id: str, text: str
    ) -> Review:
        review = await self.get_review(db, site_id, review_id)
        location = await self.get(db, site_id, review.location_id)
        await gbp.reply(db, user_id, site_id, review.review_name, text, location.connection_id)
        updated = await reviews.update(
            db,
            review.id,
            {"reply": text, "replied_at": datetime.now(UTC), "reply_draft": None},
        )
        await db.commit()
        log.info("local_seo.review_replied", site_id=site_id, review_id=review.id)
        return updated

    async def delete_reply(
        self, db: AsyncSession, user_id: str, site_id: str, review_id: str
    ) -> Review:
        review = await self.get_review(db, site_id, review_id)
        location = await self.get(db, site_id, review.location_id)
        await gbp.delete_reply(db, user_id, site_id, review.review_name, location.connection_id)
        updated = await reviews.update(db, review.id, {"reply": None, "replied_at": None})
        await db.commit()
        return updated

    async def metrics(
        self, db: AsyncSession, site_id: str, location_id: str, start: date, end: date
    ) -> list[MetricsDay]:
        await self.get(db, site_id, location_id)
        if start > end:
            raise HTTPException(400, "The start date is after the end date.")
        return await metrics.range(db, location_id, start, end)

    async def search_terms(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str,
        month: date | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[SearchTerm]:
        await self.get(db, site_id, location_id)
        return await search_terms.page(db, location_id, month, paging)

    async def publish_post(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        body: PostCreate,
    ) -> Post:
        location = await self.get(db, site_id, location_id)
        published = await gbp.create_post(
            db,
            user_id,
            site_id,
            gbp.v4_location(location.account_name, location.location_name),
            location.language_code or "en",
            body.summary,
            body.action_type,
            body.action_url,
            location.connection_id,
        )
        post = await posts.create(
            db,
            user_id,
            site_id,
            {
                "location_id": location.id,
                "summary": body.summary,
                "action_type": body.action_type,
                "action_url": body.action_url,
                "posted_at": datetime.now(UTC),
                **published,
            },
        )
        await db.commit()
        log.info("local_seo.post_published", site_id=site_id, post_id=post.id)
        return post

    async def list_posts(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[Post]:
        return await posts.page(db, site_id, location_id, paging)

    async def get_post(self, db: AsyncSession, site_id: str, post_id: str) -> Post:
        post = await posts.get(db, site_id, post_id)
        if post is None:
            raise HTTPException(404, POST_NOT_FOUND)
        return post

    async def delete_post(
        self, db: AsyncSession, user_id: str, site_id: str, post_id: str
    ) -> Deleted:
        post = await self.get_post(db, site_id, post_id)
        location = await self.get(db, site_id, post.location_id)
        if post.post_name:
            await gbp.delete_post(db, user_id, site_id, post.post_name, location.connection_id)
        await posts.delete(db, post.id)
        await db.commit()
        return Deleted(id=post.id)

    async def list_suggestions(
        self,
        db: AsyncSession,
        site_id: str,
        filters: SuggestionFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[Suggestion]:
        return await suggestions.page(db, site_id, filters, paging)

    async def get_suggestion(
        self, db: AsyncSession, site_id: str, suggestion_id: str
    ) -> Suggestion:
        found = await suggestions.get(db, site_id, suggestion_id)
        if found is None:
            raise HTTPException(404, SUGGESTION_NOT_FOUND)
        return found

    async def create_suggestion(
        self, db: AsyncSession, user_id: str, site_id: str, body: SuggestionCreate
    ) -> Suggestion:
        if body.location_id:
            await self.get(db, site_id, body.location_id)
        key = suggestion_fingerprint(body.kind, body.keyword, body.title, body.urls)
        await self._refuse_duplicate_suggestion(db, site_id, key, None)
        return await suggestions.create(
            db, user_id, site_id, {**body.model_dump(), "fingerprint": key}
        )

    async def update_suggestion(
        self, db: AsyncSession, site_id: str, suggestion_id: str, body: SuggestionUpdate
    ) -> Suggestion:
        current = await self.get_suggestion(db, site_id, suggestion_id)
        values = body.changes()
        if values.get("state", current.state) != "rejected":
            if values.get("rejection_reason"):
                raise HTTPException(400, REASON_ONLY_WHEN_REJECTED)
            values["rejection_reason"] = None
        key = suggestion_fingerprint(
            values.get("kind", current.kind),
            values.get("keyword", current.keyword),
            values.get("title", current.title),
            values.get("urls", current.urls),
        )
        if key != current.fingerprint:
            await self._refuse_duplicate_suggestion(db, site_id, key, suggestion_id)
            values["fingerprint"] = key
        return await suggestions.update(db, site_id, suggestion_id, values)

    async def delete_suggestion(
        self, db: AsyncSession, site_id: str, suggestion_id: str
    ) -> Deleted:
        if not await suggestions.delete(db, site_id, suggestion_id):
            raise HTTPException(404, SUGGESTION_NOT_FOUND)
        return Deleted(id=suggestion_id)

    async def _refuse_duplicate_suggestion(
        self, db: AsyncSession, site_id: str, key: str, own_id: str | None
    ) -> None:
        existing = await suggestions.get_by_fingerprint(db, site_id, key)
        if existing is not None and existing.id != own_id:
            raise HTTPException(
                409, DUPLICATE_SUGGESTION.format(id=existing.id, state=existing.state)
            )


local_seo_service = LocalSeoService()
