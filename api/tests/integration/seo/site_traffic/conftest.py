from src.app import app
from src.seo.site_traffic.endpoints import router

if not any(getattr(r, "path", "") == "/api/v1/site/traffic" for r in app.routes):
    app.include_router(router, prefix="/api/v1")


async def current_owner_and_site(client):
    user_id = (await client.get("/api/auth/me")).json()["data"]["id"]
    site_id = (await client.get("/api/v1/site")).json()["data"]["id"]
    return user_id, site_id


async def ingest_rows(client, body):
    from src.core.database import unit_of_work
    from src.seo.site_traffic.schemas import TrafficRowsIngestRequest
    from src.seo.site_traffic.service import site_traffic_service

    user_id, site_id = await current_owner_and_site(client)
    async with unit_of_work() as db:
        out = await site_traffic_service.ingest_rows(
            db, user_id, site_id, TrafficRowsIngestRequest.model_validate(body)
        )
    return out.model_dump(mode="json", by_alias=True, exclude_none=True)


async def post_rows(client, report, rows):
    return await ingest_rows(client, {"report": report, "rows": rows})


async def claim_sync(client, sync_id):
    from src.core.database import unit_of_work
    from src.seo.site_traffic.service import site_traffic_service

    user_id, site_id = await current_owner_and_site(client)
    async with unit_of_work() as db:
        plan = await site_traffic_service.claim_sync(db, user_id, site_id, sync_id)
    return plan.model_dump(mode="json", by_alias=True, exclude_none=True)


async def patch_sync(client, sync_id, **fields):
    from src.core.database import unit_of_work
    from src.seo.site_traffic.schemas import TrafficSyncResponse, TrafficSyncUpdateRequest
    from src.seo.site_traffic.service import site_traffic_service

    user_id, site_id = await current_owner_and_site(client)
    async with unit_of_work() as db:
        record = await site_traffic_service.patch_sync(
            db, user_id, site_id, sync_id, TrafficSyncUpdateRequest.model_validate(fields)
        )
    return TrafficSyncResponse.model_validate(record).model_dump(
        mode="json", by_alias=True, exclude_none=True
    )
