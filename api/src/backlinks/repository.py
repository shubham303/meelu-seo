from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import ARRAY, Text, cast, delete, exists, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import aggregate_order_by, array, insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from src.backlinks.constants import BACKLINK_ID_PREFIX
from src.backlinks.models.site_backlink import SiteBacklink
from src.backlinks.models.site_backlink_prospect import SiteBacklinkProspect
from src.backlinks.schemas import BacklinkDraft
from src.core.ids import uid

INSERT_BATCH = 500


class BacklinkRepository:
    async def replace_for_domain(
        self,
        db: AsyncSession,
        user_id: str,
        site_id: str,
        site_domain: str,
        drafts: list[BacklinkDraft],
    ) -> None:
        await db.execute(
            delete(SiteBacklink).where(
                SiteBacklink.site_id == site_id, SiteBacklink.site_domain == site_domain
            )
        )
        now = datetime.now(UTC)
        rows = [
            {
                **d.model_dump(),
                "id": uid(BACKLINK_ID_PREFIX),
                "user_id": user_id,
                "site_id": site_id,
                "created_at": now,
                "updated_at": now,
            }
            for d in drafts
        ]
        for start in range(0, len(rows), INSERT_BATCH):
            await db.execute(
                insert(SiteBacklink)
                .values(rows[start : start + INSERT_BATCH])
                .on_conflict_do_nothing(constraint="site_backlinks_key")
            )

    async def delete_domain(self, db: AsyncSession, site_id: str, domain: str) -> int:
        result = await db.execute(
            delete(SiteBacklink).where(
                SiteBacklink.site_id == site_id,
                or_(SiteBacklink.backlinking_domain == domain, SiteBacklink.site_domain == domain),
            )
        )
        return result.rowcount or 0

    async def dismissed_domains(self, db: AsyncSession, site_id: str) -> set[str]:
        rows = await db.scalars(
            select(SiteBacklink.backlinking_domain)
            .where(SiteBacklink.site_id == site_id, SiteBacklink.dismissed)
            .distinct()
        )
        return set(rows)

    async def targets(self, db: AsyncSession, site_id: str) -> list[dict[str, Any]]:
        rows = await db.execute(
            select(
                SiteBacklink.site_domain.label("domain"),
                func.count().label("backlinks"),
                func.max(SiteBacklink.created_at).label("fetched_at"),
            )
            .where(SiteBacklink.site_id == site_id)
            .group_by(SiteBacklink.site_domain)
            .order_by(SiteBacklink.site_domain)
        )
        return [dict(r) for r in rows.mappings()]

    async def list_for_domain(
        self, db: AsyncSession, site_id: str, site_domain: str, offset: int, limit: int
    ) -> tuple[list[SiteBacklink], int]:
        where = (SiteBacklink.site_id == site_id, SiteBacklink.site_domain == site_domain)
        total = await db.scalar(select(func.count()).select_from(SiteBacklink).where(*where))
        rows = await db.scalars(
            select(SiteBacklink)
            .where(*where)
            .order_by(SiteBacklink.domain_rank.desc().nulls_last(), SiteBacklink.backlinking_domain)
            .offset(offset)
            .limit(limit)
        )
        return list(rows), int(total or 0)

    async def summary_for_domain(
        self, db: AsyncSession, site_id: str, site_domain: str
    ) -> dict[str, Any]:
        per_site = (
            select(
                SiteBacklink.backlinking_domain,
                func.bool_or(func.coalesce(SiteBacklink.dofollow, False)).label("dofollow"),
                func.max(SiteBacklink.domain_rank).label("domain_rank"),
            )
            .where(SiteBacklink.site_id == site_id, SiteBacklink.site_domain == site_domain)
            .group_by(SiteBacklink.backlinking_domain)
            .subquery()
        )
        sites = await db.execute(
            select(
                func.count().label("linking_sites"),
                func.count().filter(per_site.c.dofollow).label("dofollow_sites"),
                func.percentile_cont(0.5)
                .within_group(per_site.c.domain_rank)
                .label("median_domain_rank"),
            ).select_from(per_site)
        )
        pages = await db.execute(
            select(
                func.count(SiteBacklink.backlink_url.distinct()).label("pages_linked"),
                func.max(SiteBacklink.created_at).label("fetched_at"),
            ).where(SiteBacklink.site_id == site_id, SiteBacklink.site_domain == site_domain)
        )
        return {**sites.mappings().one(), **pages.mappings().one()}

    async def dismiss(self, db: AsyncSession, site_id: str, domains: list[str]) -> list[str]:
        if not domains:
            return []
        rows = await db.scalars(
            update(SiteBacklink)
            .where(SiteBacklink.site_id == site_id, SiteBacklink.backlinking_domain.in_(domains))
            .values(dismissed=True, updated_at=datetime.now(UTC))
            .returning(SiteBacklink.backlinking_domain)
        )
        return sorted(set(rows))

    async def opportunities(
        self,
        db: AsyncSession,
        site_id: str,
        own_domain: str,
        offset: int,
        limit: int,
        links_to: str | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        theirs = SiteBacklink
        ours = aliased(SiteBacklink)
        target = aliased(SiteBacklink)
        best = func.array_agg(
            aggregate_order_by(theirs.backlinking_url, theirs.page_rank.desc().nulls_last())
        )
        best_anchor = func.array_agg(
            aggregate_order_by(theirs.anchor, theirs.page_rank.desc().nulls_last())
        )
        computed = (
            select(
                theirs.backlinking_domain.label("domain"),
                func.array_agg(
                    aggregate_order_by(theirs.site_domain.distinct(), theirs.site_domain)
                ).label("links_to"),
                func.count(theirs.site_domain.distinct()).label("linked"),
                func.max(theirs.domain_rank).label("domain_rank"),
                func.max(theirs.domain_spam_score).label("domain_spam_score"),
                func.min(theirs.backlink_spam_score).label("backlink_spam_score"),
                func.bool_or(func.coalesce(theirs.dofollow, False)).label("dofollow"),
                best[1].label("example_url"),
                best_anchor[1].label("example_anchor"),
            )
            .where(
                theirs.site_id == site_id,
                theirs.site_domain != own_domain,
                ~theirs.dismissed,
                theirs.backlinking_domain != own_domain,
                ~exists().where(
                    ours.site_id == site_id,
                    ours.site_domain == own_domain,
                    ours.backlinking_domain == theirs.backlinking_domain,
                ),
                ~exists().where(
                    target.site_id == site_id,
                    target.site_domain == theirs.backlinking_domain,
                ),
            )
            .group_by(theirs.backlinking_domain)
            .subquery()
        )
        prospect = SiteBacklinkProspect
        added = (
            select(prospect.domain, prospect.page_url, prospect.note, prospect.created_at)
            .where(
                prospect.site_id == site_id,
                ~prospect.dismissed,
                prospect.domain != own_domain,
                ~exists().where(
                    ours.site_id == site_id,
                    ours.site_domain == own_domain,
                    ours.backlinking_domain == prospect.domain,
                ),
            )
            .subquery()
        )
        query = select(
            func.coalesce(computed.c.domain, added.c.domain).label("domain"),
            func.coalesce(computed.c.links_to, cast(array([]), ARRAY(Text))).label("links_to"),
            computed.c.domain_rank,
            computed.c.domain_spam_score,
            computed.c.backlink_spam_score,
            func.coalesce(computed.c.dofollow, False).label("dofollow"),
            func.coalesce(
                computed.c.example_url, added.c.page_url, literal("https://") + added.c.domain
            ).label("example_url"),
            computed.c.example_anchor,
            added.c.domain.is_not(None).label("added"),
            added.c.note,
        ).select_from(computed.join(added, computed.c.domain == added.c.domain, full=True))
        if links_to is not None:
            linking = aliased(SiteBacklink)
            query = query.where(
                computed.c.domain.in_(
                    select(linking.backlinking_domain).where(
                        linking.site_id == site_id, linking.site_domain == links_to
                    )
                )
            )
        total = await db.scalar(select(func.count()).select_from(query.subquery()))
        rows = await db.execute(
            query.order_by(
                added.c.domain.is_(None),
                added.c.created_at.desc().nulls_last(),
                computed.c.linked.desc().nulls_last(),
                computed.c.domain_rank.desc().nulls_last(),
                func.coalesce(computed.c.domain, added.c.domain),
            )
            .offset(offset)
            .limit(limit)
        )
        return [dict(r) for r in rows.mappings()], int(total or 0)


site_backlinks = BacklinkRepository()
