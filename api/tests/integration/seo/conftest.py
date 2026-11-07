from sqlalchemy import select

from src.core.database import unit_of_work
from src.seo.site_search.schemas import (
    SearchInspectionsIngestRequest,
    SearchInspectionTargetsResponse,
    SearchRowsIngestRequest,
    SearchRowsIngestResponse,
    SearchSyncClaimResult,
    SearchSyncRecord,
    SearchSyncUpdateRequest,
)
from src.seo.site_search.service import site_search_service
from src.sites.models.site import Site


async def site_owner(db, site_id: str) -> str:
    return (await db.execute(select(Site.user_id).where(Site.id == site_id))).scalar_one()


async def ingest_search_rows(site_id: str, payload: dict) -> SearchRowsIngestResponse:
    body = SearchRowsIngestRequest.model_validate(payload)
    async with unit_of_work() as db:
        owner = await site_owner(db, site_id)
        return await site_search_service.ingest_days(db, owner, site_id, body)


async def ingest_search_inspections(site_id: str, payload: dict) -> int:
    body = SearchInspectionsIngestRequest.model_validate(payload)
    async with unit_of_work() as db:
        owner = await site_owner(db, site_id)
        return (await site_search_service.ingest_inspections(db, owner, site_id, body)).applied


async def search_inspection_targets(
    site_id: str, limit: int | None = None
) -> SearchInspectionTargetsResponse:
    async with unit_of_work() as db:
        owner = await site_owner(db, site_id)
        return await site_search_service.inspection_targets(db, owner, site_id, limit)


async def claim_search_sync(site_id: str, sync_id: str) -> SearchSyncClaimResult:
    async with unit_of_work() as db:
        owner = await site_owner(db, site_id)
        return await site_search_service.claim_sync(db, owner, site_id, sync_id)


async def patch_search_sync(site_id: str, sync_id: str, **fields) -> SearchSyncRecord:
    async with unit_of_work() as db:
        owner = await site_owner(db, site_id)
        return await site_search_service.patch_sync(
            db, owner, site_id, sync_id, SearchSyncUpdateRequest(**fields)
        )
