from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.constants import SITE_PROFILE
from src.agent_schedule.waiting.service import waiting_service
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.settings import settings
from src.sites.repository import sites
from src.sites.schemas import (
    SiteCreateRequest,
    SiteFilters,
    SiteRecord,
    SiteUpdateRequest,
)
from src.subscription.access import account_plan
from src.subscription.errors import SiteLimitError
from src.subscription.plans import TOP_PLAN


def site_limit_message(limit: int) -> str:
    if limit >= TOP_PLAN.max_sites:
        return f"Need more than {limit} websites? Contact us at {settings.plan_contact_email}."
    noun = "website" if limit == 1 else "websites"
    return f"Your plan allows {limit} {noun}. Upgrade for more."


class SiteService:
    async def list(
        self, db: AsyncSession, user_id: str, filters: SiteFilters, paging: PaginationParams
    ) -> PaginatedApiResponse[SiteRecord]:
        return await sites.list(db, user_id, filters, paging)

    async def get(self, db: AsyncSession, user_id: str, site_id: str) -> SiteRecord:
        site = await sites.get(db, user_id, site_id)
        if site is None:
            raise HTTPException(404, "Not found")
        return site

    async def create(self, db: AsyncSession, user_id: str, body: SiteCreateRequest) -> SiteRecord:
        clash = await sites.find_by_domain(db, user_id, body.domain)
        if clash:
            raise HTTPException(
                409,
                f"{clash.name} ({body.domain}) is already in this workspace — switch to it rather "
                f"than adding it twice.",
            )
        limit = (await account_plan(db, user_id)).max_sites
        if await sites.count(db, user_id) >= limit:
            raise SiteLimitError(site_limit_message(limit))
        return await sites.create(db, user_id, body.model_dump())

    async def update(
        self, db: AsyncSession, user_id: str, site_id: str, body: SiteUpdateRequest
    ) -> SiteRecord:
        return await self._apply(db, user_id, site_id, body.changes())

    async def update_as_agent(
        self, db: AsyncSession, user_id: str, site_id: str, body: SiteUpdateRequest
    ) -> SiteRecord:
        values = body.changes()
        if not values:
            raise HTTPException(400, "Nothing to save.")
        return await self._apply(db, user_id, site_id, values)

    async def delete(self, db: AsyncSession, user_id: str, site_id: str) -> SiteRecord:
        deleted = await sites.delete(db, user_id, site_id)
        if deleted is None:
            raise HTTPException(404, "Not found")
        return deleted

    async def _apply(
        self, db: AsyncSession, user_id: str, site_id: str, values: dict[str, Any]
    ) -> SiteRecord:
        if values.get("domain"):
            clash = await sites.find_by_domain(db, user_id, values["domain"])
            if clash and clash.id != site_id:
                raise HTTPException(
                    409, f"{clash.name} already uses {values['domain']} in this workspace."
                )
        merged = await sites.merge(db, user_id, site_id, values)
        if merged is None:
            raise HTTPException(404, "Not found")
        if values.get("summary"):
            await waiting_service.wake_waiting(db, user_id, site_id, [SITE_PROFILE])
        return merged


site_service = SiteService()
