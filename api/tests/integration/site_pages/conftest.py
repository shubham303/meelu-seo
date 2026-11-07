import pytest
from sqlalchemy import select

from tests.conftest import signup


@pytest.fixture(scope="session", autouse=True)
def mount_site_pages():
    from src.app import app
    from src.site_pages.endpoints import router

    mounted = any(getattr(r, "original_router", None) is router for r in app.routes)
    if not mounted:
        app.include_router(router, prefix="/api/v1")


@pytest.fixture
async def site(client, email):
    await signup(client, email)
    r = await client.post(
        "/api/v1/sites", json={"markets": ["US"], "domain": "example.com", "name": "Example"}
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def site_owner(db, site_id: str) -> str:
    from src.sites.models.site import Site

    return (await db.execute(select(Site.user_id).where(Site.id == site_id))).scalar_one()


async def save_page(site, **body):
    from src.core.database import unit_of_work
    from src.site_pages.schemas import SitePageBatchRequest, SitePageResponse
    from src.site_pages.service import site_page_service

    async with unit_of_work() as db:
        owner = await site_owner(db, site["id"])
        request = SitePageBatchRequest.model_validate({"pages": [body]})
        await site_page_service.save_many(db, owner, site["id"], request)
        saved = await site_page_service.get_by_url(db, site["id"], request.pages[0].url)
    return SitePageResponse.model_validate(saved).model_dump(mode="json", by_alias=True)


async def save_pages(site, items):
    from src.core.database import unit_of_work
    from src.site_pages.schemas import SitePageBatchRequest
    from src.site_pages.service import site_page_service

    pages = [{k: v for k, v in item.items() if k != "links"} for item in items]
    async with unit_of_work() as db:
        owner = await site_owner(db, site["id"])
        saved = await site_page_service.save_many(
            db, owner, site["id"], SitePageBatchRequest.model_validate({"pages": pages})
        )
    outlinks = [{"url": i["url"], "links": i["links"]} for i in items if "links" in i]
    if outlinks:
        await save_links(site, outlinks)
    return saved.model_dump(mode="json", by_alias=True)


async def save_links(site, pages):
    from src.core.database import unit_of_work
    from src.site_pages.schemas.links import SitePageOutlinksRequest
    from src.site_pages.service import site_page_service

    async with unit_of_work() as db:
        owner = await site_owner(db, site["id"])
        saved = await site_page_service.save_outlinks(
            db, owner, site["id"], SitePageOutlinksRequest.model_validate({"pages": pages})
        )
    return saved.model_dump(mode="json", by_alias=True)


async def rebuild_graph(site):
    from src.core.database import unit_of_work
    from src.site_pages.service import site_page_service

    async with unit_of_work() as db:
        await site_page_service.rebuild_graph(db, site["id"])


async def start_visit_sweep(site):
    from src.core.database import unit_of_work
    from src.site_pages.service import site_page_service

    async with unit_of_work() as db:
        swept = await site_page_service.start_visit_sweep(db, site["id"])
    return swept.model_dump(mode="json", by_alias=True)


async def prune(site):
    from src.core.database import unit_of_work
    from src.site_pages.service import site_page_service

    async with unit_of_work() as db:
        owner = await site_owner(db, site["id"])
        pruned = await site_page_service.prune(db, owner, site["id"])
    return pruned.model_dump(mode="json", by_alias=True)


async def save_extraction(client, page_id, page_type):
    r = await client.post(
        "/api/v1/site/page-llm-extractions",
        json={"pageId": page_id, "pageType": page_type},
    )
    assert r.status_code == 201, r.text
    return r.json()["data"]


async def list_pages(client, **params):
    r = await client.get("/api/v1/site/pages", params=params)
    assert r.status_code == 200, r.text
    return r.json()


async def urls(client, **params):
    body = await list_pages(client, **params)
    return [p["url"] for p in body["data"]]
