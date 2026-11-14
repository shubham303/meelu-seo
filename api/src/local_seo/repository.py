from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.core.pagination import PaginatedApiResponse, PaginationParams, PaginationService
from src.local_seo.models import (
    LocalLocation,
    LocalMetricsDaily,
    LocalPost,
    LocalProfileChange,
    LocalReview,
    LocalSearchTermsMonthly,
    LocalSuggestion,
)
from src.local_seo.schemas import (
    Location,
    MetricsDay,
    Post,
    ProfileChange,
    Review,
    ReviewFilters,
    SearchTerm,
    Suggestion,
    SuggestionFilters,
)


def _stamp() -> dict[str, datetime]:
    now = datetime.now(UTC)
    return {"created_at": now, "updated_at": now}


class LocationRepository:
    async def get(self, db: AsyncSession, site_id: str, location_id: str) -> Location | None:
        row = await db.scalar(
            select(LocalLocation).where(
                LocalLocation.site_id == site_id, LocalLocation.id == location_id
            )
        )
        return None if row is None else Location.model_validate(row)

    async def get_by_name(
        self, db: AsyncSession, site_id: str, location_name: str
    ) -> Location | None:
        row = await db.scalar(
            select(LocalLocation).where(
                LocalLocation.site_id == site_id, LocalLocation.location_name == location_name
            )
        )
        return None if row is None else Location.model_validate(row)

    async def list(self, db: AsyncSession, site_id: str) -> list[Location]:
        rows = await db.scalars(
            select(LocalLocation)
            .where(LocalLocation.site_id == site_id)
            .order_by(LocalLocation.seq)
        )
        return [Location.model_validate(r) for r in rows]

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> Location:
        row = LocalLocation(id=uid("loc"), user_id=user_id, site_id=site_id, **_stamp(), **values)
        db.add(row)
        await db.flush()
        return Location.model_validate(row)

    async def update(self, db: AsyncSession, location_id: str, values: dict[str, Any]) -> Location:
        row = (
            await db.execute(
                update(LocalLocation)
                .where(LocalLocation.id == location_id)
                .values(**values, updated_at=datetime.now(UTC))
                .returning(LocalLocation)
                .execution_options(populate_existing=True)
            )
        ).scalar_one()
        return Location.model_validate(row)

    async def delete(self, db: AsyncSession, location_id: str) -> None:
        await db.execute(delete(LocalLocation).where(LocalLocation.id == location_id))
        await db.flush()


class ReviewRepository:
    async def get(self, db: AsyncSession, site_id: str, review_id: str) -> Review | None:
        row = await db.scalar(
            select(LocalReview).where(LocalReview.site_id == site_id, LocalReview.id == review_id)
        )
        return None if row is None else Review.model_validate(row)

    async def page(
        self, db: AsyncSession, site_id: str, filters: ReviewFilters, paging: PaginationParams
    ) -> PaginatedApiResponse[Review]:
        query = select(LocalReview).where(LocalReview.site_id == site_id)
        if filters.location_id:
            query = query.where(LocalReview.location_id == filters.location_id)
        if filters.rating is not None:
            query = query.where(LocalReview.rating == filters.rating)
        if filters.replied is not None:
            query = query.where(
                LocalReview.reply.is_not(None) if filters.replied else LocalReview.reply.is_(None)
            )
        if filters.has_draft is not None:
            query = query.where(
                LocalReview.reply_draft.is_not(None)
                if filters.has_draft
                else LocalReview.reply_draft.is_(None)
            )
        if filters.search:
            like = f"%{filters.search.strip()}%"
            query = query.where(or_(LocalReview.text.ilike(like), LocalReview.reviewer.ilike(like)))
        return await PaginationService.paginate_query(
            db,
            query.order_by(LocalReview.posted_at.desc().nulls_last(), LocalReview.id),
            paging.page,
            paging.page_size,
            Review,
        )

    async def known(self, db: AsyncSession, location_id: str) -> dict[str, datetime | None]:
        rows = await db.execute(
            select(LocalReview.review_name, LocalReview.edited_at).where(
                LocalReview.location_id == location_id
            )
        )
        return {name: edited for name, edited in rows}

    async def upsert(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        reviews: list[dict[str, Any]],
    ) -> int:
        if not reviews:
            return 0
        stmt = insert(LocalReview).values(
            [
                {
                    "id": uid("rev"),
                    "user_id": user_id,
                    "site_id": site_id,
                    "location_id": location_id,
                    **_stamp(),
                    **r,
                }
                for r in reviews
            ]
        )
        synced = {
            k: stmt.excluded[k]
            for k in ("rating", "text", "reviewer", "posted_at", "edited_at", "reply", "replied_at")
        }
        await db.execute(
            stmt.on_conflict_do_update(
                constraint="local_reviews_location_review_key",
                set_={**synced, "updated_at": func.now()},
            )
        )
        return len(reviews)

    async def update(self, db: AsyncSession, review_id: str, values: dict[str, Any]) -> Review:
        row = (
            await db.execute(
                update(LocalReview)
                .where(LocalReview.id == review_id)
                .values(**values, updated_at=datetime.now(UTC))
                .returning(LocalReview)
                .execution_options(populate_existing=True)
            )
        ).scalar_one()
        return Review.model_validate(row)


class MetricsRepository:
    async def upsert(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        days: dict[date, dict[str, int | None]],
    ) -> int:
        if not days:
            return 0
        stmt = insert(LocalMetricsDaily).values(
            [
                {
                    "id": uid("lmd"),
                    "user_id": user_id,
                    "site_id": site_id,
                    "location_id": location_id,
                    "day": d,
                    **_stamp(),
                    **values,
                }
                for d, values in days.items()
            ]
        )
        columns = {k for values in days.values() for k in values}
        await db.execute(
            stmt.on_conflict_do_update(
                constraint="local_metrics_daily_location_day_key",
                set_={**{c: stmt.excluded[c] for c in columns}, "updated_at": func.now()},
            )
        )
        return len(days)

    async def last_day(self, db: AsyncSession, location_id: str) -> date | None:
        return await db.scalar(
            select(func.max(LocalMetricsDaily.day)).where(
                LocalMetricsDaily.location_id == location_id
            )
        )

    async def range(
        self, db: AsyncSession, location_id: str, start: date, end: date
    ) -> list[MetricsDay]:
        rows = await db.scalars(
            select(LocalMetricsDaily)
            .where(
                LocalMetricsDaily.location_id == location_id,
                LocalMetricsDaily.day >= start,
                LocalMetricsDaily.day <= end,
            )
            .order_by(LocalMetricsDaily.day)
        )
        return [MetricsDay.model_validate(r) for r in rows]


class SearchTermRepository:
    async def replace_month(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        month: date,
        terms: list[dict[str, Any]],
    ) -> int:
        await db.execute(
            delete(LocalSearchTermsMonthly).where(
                LocalSearchTermsMonthly.location_id == location_id,
                LocalSearchTermsMonthly.month == month,
            )
        )
        unique = {t["term"]: t for t in terms}
        if unique:
            await db.execute(
                insert(LocalSearchTermsMonthly).values(
                    [
                        {
                            "id": uid("lst"),
                            "user_id": user_id,
                            "site_id": site_id,
                            "location_id": location_id,
                            "month": month,
                            **_stamp(),
                            **t,
                        }
                        for t in unique.values()
                    ]
                )
            )
        return len(unique)

    async def months(self, db: AsyncSession, location_id: str) -> list[date]:
        rows = await db.scalars(
            select(LocalSearchTermsMonthly.month)
            .where(LocalSearchTermsMonthly.location_id == location_id)
            .distinct()
        )
        return sorted(rows)

    async def page(
        self,
        db: AsyncSession,
        location_id: str,
        month: date | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[SearchTerm]:
        query = select(LocalSearchTermsMonthly).where(
            LocalSearchTermsMonthly.location_id == location_id
        )
        if month is not None:
            query = query.where(LocalSearchTermsMonthly.month == month)
        return await PaginationService.paginate_query(
            db,
            query.order_by(
                LocalSearchTermsMonthly.month.desc(),
                LocalSearchTermsMonthly.impressions.desc().nulls_last(),
                LocalSearchTermsMonthly.below_threshold.desc().nulls_last(),
                LocalSearchTermsMonthly.term,
            ),
            paging.page,
            paging.page_size,
            SearchTerm,
        )


class PostRepository:
    async def get(self, db: AsyncSession, site_id: str, post_id: str) -> Post | None:
        row = await db.scalar(
            select(LocalPost).where(LocalPost.site_id == site_id, LocalPost.id == post_id)
        )
        return None if row is None else Post.model_validate(row)

    async def page(
        self,
        db: AsyncSession,
        site_id: str,
        location_id: str | None,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[Post]:
        query = select(LocalPost).where(LocalPost.site_id == site_id)
        if location_id:
            query = query.where(LocalPost.location_id == location_id)
        return await PaginationService.paginate_query(
            db,
            query.order_by(LocalPost.posted_at.desc(), LocalPost.id),
            paging.page,
            paging.page_size,
            Post,
        )

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> Post:
        row = LocalPost(id=uid("lpost"), user_id=user_id, site_id=site_id, **_stamp(), **values)
        db.add(row)
        await db.flush()
        return Post.model_validate(row)

    async def delete(self, db: AsyncSession, post_id: str) -> None:
        await db.execute(delete(LocalPost).where(LocalPost.id == post_id))
        await db.flush()


class ChangeRepository:
    async def add(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        location_id: str,
        source: str,
        changes: list[tuple[str, Any, Any]],
    ) -> int:
        now = datetime.now(UTC)
        for field, before, after in changes:
            db.add(
                LocalProfileChange(
                    id=uid("lpc"),
                    user_id=user_id,
                    site_id=site_id,
                    location_id=location_id,
                    field=field,
                    before=before,
                    after=after,
                    source=source,
                    changed_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )
        await db.flush()
        return len(changes)

    async def page(
        self, db: AsyncSession, location_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[ProfileChange]:
        return await PaginationService.paginate_query(
            db,
            select(LocalProfileChange)
            .where(LocalProfileChange.location_id == location_id)
            .order_by(LocalProfileChange.changed_at.desc(), LocalProfileChange.seq.desc()),
            paging.page,
            paging.page_size,
            ProfileChange,
        )


class SuggestionRepository:
    async def get(self, db: AsyncSession, site_id: str, suggestion_id: str) -> Suggestion | None:
        row = await db.scalar(
            select(LocalSuggestion).where(
                LocalSuggestion.site_id == site_id, LocalSuggestion.id == suggestion_id
            )
        )
        return None if row is None else Suggestion.model_validate(row)

    async def get_by_fingerprint(
        self, db: AsyncSession, site_id: str, fingerprint: str
    ) -> Suggestion | None:
        row = await db.scalar(
            select(LocalSuggestion).where(
                LocalSuggestion.site_id == site_id, LocalSuggestion.fingerprint == fingerprint
            )
        )
        return None if row is None else Suggestion.model_validate(row)

    async def page(
        self,
        db: AsyncSession,
        site_id: str,
        filters: SuggestionFilters,
        paging: PaginationParams,
    ) -> PaginatedApiResponse[Suggestion]:
        query = select(LocalSuggestion).where(LocalSuggestion.site_id == site_id)
        if filters.state:
            query = query.where(LocalSuggestion.state == filters.state)
        if filters.kind:
            query = query.where(LocalSuggestion.kind == filters.kind)
        if filters.area:
            query = query.where(LocalSuggestion.area == filters.area)
        if filters.location_id:
            query = query.where(LocalSuggestion.location_id == filters.location_id)
        if filters.search:
            like = f"%{filters.search.strip()}%"
            query = query.where(
                or_(
                    LocalSuggestion.title.ilike(like),
                    LocalSuggestion.suggestion.ilike(like),
                    LocalSuggestion.keyword.ilike(like),
                )
            )
        return await PaginationService.paginate_query(
            db,
            query.order_by(LocalSuggestion.priority, LocalSuggestion.seq.desc()),
            paging.page,
            paging.page_size,
            Suggestion,
        )

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> Suggestion:
        row = LocalSuggestion(id=uid("lsg"), user_id=user_id, site_id=site_id, **_stamp(), **values)
        db.add(row)
        await db.flush()
        return Suggestion.model_validate(row)

    async def update(
        self, db: AsyncSession, site_id: str, suggestion_id: str, values: dict[str, Any]
    ) -> Suggestion:
        row = await db.scalar(
            update(LocalSuggestion)
            .where(LocalSuggestion.site_id == site_id, LocalSuggestion.id == suggestion_id)
            .values(**values, updated_at=datetime.now(UTC))
            .returning(LocalSuggestion)
            .execution_options(populate_existing=True)
        )
        return Suggestion.model_validate(row)

    async def delete(self, db: AsyncSession, site_id: str, suggestion_id: str) -> bool:
        result = await db.execute(
            delete(LocalSuggestion).where(
                LocalSuggestion.site_id == site_id, LocalSuggestion.id == suggestion_id
            )
        )
        return bool(result.rowcount)


locations = LocationRepository()
reviews = ReviewRepository()
metrics = MetricsRepository()
search_terms = SearchTermRepository()
posts = PostRepository()
changes = ChangeRepository()
suggestions = SuggestionRepository()
