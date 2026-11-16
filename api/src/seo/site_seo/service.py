from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import COMPETITORS
from src.agent_schedule.waiting.service import waiting_service
from src.providers.errors import NoCreditsError, ProviderError
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.providers.seo_data.shape import own_domain
from src.seo.site_seo.competitor_repository import site_competitors
from src.seo.site_seo.constants import COMPETITOR_NOT_FOUND, MAX_COMPETITORS, TOO_MANY_COMPETITORS
from src.seo.site_seo.schemas import (
    CompareRequest,
    CompetitorComparison,
    CompetitorRanking,
    CompetitorRecord,
    CompetitorsChange,
)


class SiteSeoService:
    async def list_competitors(self, db: AsyncSession, site_id: str) -> list[CompetitorRecord]:
        return await site_competitors.list(db, site_id)

    async def add_competitors(
        self,
        db: AsyncSession,
        caller: Caller,
        user_id: str,
        site_id: str,
        site_domain: str,
        domains: list[str],
    ) -> CompetitorsChange:
        own = own_domain(site_domain)
        saved = {c.domain for c in await site_competitors.list(db, site_id)}
        fresh = [d for d in domains if d not in saved and d != own]
        if len(saved) + len(fresh) > MAX_COMPETITORS:
            raise HTTPException(409, TOO_MANY_COMPETITORS)
        ranks: dict[str, int] = {}
        if fresh:
            await db.commit()
            ranks = await seo_data.domain_ranks(caller, fresh)
        added = await site_competitors.add_many(
            db, user_id, site_id, {d: ranks.get(d) for d in fresh}
        )
        if added:
            await waiting_service.wake_waiting(db, user_id, site_id, [COMPETITORS])
        return CompetitorsChange(
            added=added,
            unchanged=[d for d in domains if d not in added],
            competitors=[c.domain for c in await site_competitors.list(db, site_id)],
        )

    async def remove_competitors(
        self, db: AsyncSession, site_id: str, domains: list[str]
    ) -> CompetitorsChange:
        removed = await site_competitors.delete_domains(db, site_id, domains)
        return CompetitorsChange(
            removed=removed,
            unchanged=[d for d in domains if d not in removed],
            competitors=[c.domain for c in await site_competitors.list(db, site_id)],
        )

    async def compare(
        self, db: AsyncSession, caller: Caller, site_id: str, body: CompareRequest, market: dict
    ) -> CompetitorComparison:
        competitors = await site_competitors.list(db, site_id)
        await db.commit()
        rankings: dict[str, list[CompetitorRanking]] = {}
        failed: list[str] = []
        for competitor in competitors:
            try:
                rows = await seo_data.rankings_for(caller, competitor.domain, body.keywords, market)
            except NoCreditsError:
                raise
            except ProviderError:
                failed.append(competitor.domain)
                continue
            rankings[competitor.domain] = [
                CompetitorRanking(keyword=r["keyword"], position=r["rankGroup"], url=r["url"])
                for r in rows
                if r["rankGroup"]
            ]
        return CompetitorComparison(keywords=body.keywords, rankings=rankings, failed=failed)

    async def delete_competitor(self, db: AsyncSession, site_id: str, competitor_id: str) -> None:
        found = await site_competitors.get(db, site_id, competitor_id)
        if found is None:
            raise HTTPException(404, COMPETITOR_NOT_FOUND)
        await self.remove_competitors(db, site_id, [found.domain])


site_seo_service = SiteSeoService()
