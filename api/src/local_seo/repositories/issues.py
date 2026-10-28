from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.local_seo.models.issue import LocalIssue


class LocalIssueRepository:
    ID_PREFIX = "lci"

    async def get(self, db: AsyncSession, site_id: str, issue_id: str) -> LocalIssue | None:
        result = await db.execute(
            select(LocalIssue)
            .where(LocalIssue.site_id == site_id, LocalIssue.id == issue_id)
            .limit(1)
        )
        return result.scalars().first()

    async def list_for_location(
        self, db: AsyncSession, location_id: str, states: tuple[str, ...] | None = None
    ) -> list[LocalIssue]:
        query = select(LocalIssue).where(LocalIssue.location_id == location_id)
        if states:
            query = query.where(LocalIssue.state.in_(states))
        result = await db.execute(query.order_by(LocalIssue.seq.asc()))
        return list(result.scalars().all())

    async def create(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> LocalIssue:
        now = datetime.now(UTC)
        row = LocalIssue(
            id=uid(self.ID_PREFIX),
            user_id=user_id,
            site_id=site_id,
            first_seen_at=now,
            created_at=now,
            updated_at=now,
            **values,
        )
        db.add(row)
        await db.flush()
        return row

    async def update(self, db: AsyncSession, row: LocalIssue, values: dict[str, Any]) -> LocalIssue:
        for key, value in values.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(UTC)
        await db.flush()
        return row


local_issues = LocalIssueRepository()
