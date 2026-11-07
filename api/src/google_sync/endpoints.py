from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.connected_apps.catalog import ANALYTICS, SEARCH_CONSOLE, SOURCES
from src.connected_apps.composio import ComposioNotConfiguredError
from src.connected_apps.schemas import ConnectLink
from src.connected_apps.service import ConnectionNotFoundError, connected_app_service
from src.core.database import get_db
from src.core.schemas import EntityModel
from src.google_sync import analytics, search_console
from src.google_sync.first_sync import start_first_syncs
from src.google_sync.google import GoogleApiError
from src.providers.errors import ProviderRequestError
from src.seo.site_search.schemas import SearchInspectionsIngestRequest
from src.seo.site_search.service import site_search_service
from src.sites.service import site_service

router = APIRouter()

SOURCE_TOOLKITS = {"search-console": SEARCH_CONSOLE, "analytics": ANALYTICS}


class GoogleSourceStatus(EntityModel):
    source: str
    name: str
    connected: bool
    status: str | None = None
    connection_id: str | None = None
    label: str | None = None
    property: str | None = None


class GoogleSourcesResponse(EntityModel):
    sources: list[GoogleSourceStatus]


class SearchConsolePropertiesResponse(EntityModel):
    properties: list[dict[str, Any]]
    matching: list[dict[str, Any]]


class AnalyticsPropertiesResponse(EntityModel):
    accounts: list[dict[str, Any]]


class InspectUrlRequest(EntityModel):
    url: str


class InspectUrlResponse(EntityModel):
    inspection: dict[str, Any]


def toolkit_of(source: str) -> str:
    toolkit = SOURCE_TOOLKITS.get(source)
    if toolkit is None:
        raise HTTPException(404, f"No Google source {source!r}. Use search-console or analytics.")
    return toolkit


async def account_for(db: AsyncSession, ctx: AuthContext, toolkit: str) -> str:
    try:
        row = await connected_app_service.source_account(db, ctx.user_id, ctx.site_id, toolkit)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return row.account_id


def google_error(exc: Exception) -> HTTPException:
    return HTTPException(502, f"Google answered with an error: {exc}")


@router.get("/site/google")
async def google_sources(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> GoogleSourcesResponse:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    try:
        rows = await connected_app_service.sources(db, ctx.user_id, ctx.site_id)
    except ComposioNotConfiguredError as exc:
        raise HTTPException(503, str(exc)) from exc
    await start_first_syncs(
        db, ctx.user_id, ctx.site_id, {r.toolkit for r in rows if r.status == "ACTIVE"}
    )
    properties = {SEARCH_CONSOLE: site.gsc_property, ANALYTICS: site.ga_property}
    out = []
    for source, toolkit in SOURCE_TOOLKITS.items():
        app = SOURCES.app(toolkit)
        mine = [r for r in rows if r.toolkit == toolkit]
        active = next((r for r in mine if r.status == "ACTIVE"), None)
        shown = active or (mine[-1] if mine else None)
        out.append(
            GoogleSourceStatus(
                source=source,
                name=app.name if app else toolkit,
                connected=active is not None,
                status=shown.status if shown else None,
                connection_id=shown.id if shown else None,
                label=shown.label if shown else None,
                property=properties[toolkit],
            )
        )
    return GoogleSourcesResponse(sources=out)


@router.post("/site/google/{source}/connect", status_code=201)
async def connect_google_source(
    source: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> ConnectLink:
    toolkit = toolkit_of(source)
    try:
        return await connected_app_service.connect(
            db, ctx.user_id, ctx.site_id, SOURCES.name, toolkit
        )
    except ComposioNotConfiguredError as exc:
        raise HTTPException(503, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.delete("/site/google/{source}")
async def disconnect_google_source(
    source: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> GoogleSourcesResponse:
    toolkit = toolkit_of(source)
    rows = [
        r
        for r in await connected_app_service.sources(db, ctx.user_id, ctx.site_id)
        if r.toolkit == toolkit
    ]
    if not rows:
        raise HTTPException(404, f"No {source} connection on this website.")
    for row in rows:
        try:
            await connected_app_service.disconnect(
                db, ctx.user_id, ctx.site_id, SOURCES.name, row.id
            )
        except ConnectionNotFoundError:
            continue
    return await google_sources(db, ctx)


@router.get("/site/google/search-console/properties")
async def search_console_properties(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> SearchConsolePropertiesResponse:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    account_id = await account_for(db, ctx, SEARCH_CONSOLE)
    try:
        properties = await search_console.list_properties(account_id)
    except (GoogleApiError, ProviderRequestError) as exc:
        raise google_error(exc) from exc
    return SearchConsolePropertiesResponse(
        properties=properties,
        matching=search_console.matching_properties(site.domain, properties),
    )


@router.get("/site/google/analytics/properties")
async def analytics_properties(
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> AnalyticsPropertiesResponse:
    account_id = await account_for(db, ctx, ANALYTICS)
    try:
        accounts = await analytics.list_properties(account_id)
    except (GoogleApiError, ProviderRequestError) as exc:
        raise google_error(exc) from exc
    return AnalyticsPropertiesResponse(accounts=accounts)


@router.post("/site/google/search-console/inspect")
async def inspect_url(
    body: InspectUrlRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> InspectUrlResponse:
    site = await site_service.get(db, ctx.user_id, ctx.site_id)
    if not site.gsc_property:
        raise HTTPException(
            409,
            "No Search Console property is chosen for this website yet. Pick one, or run the "
            "search-data sync once so it can match one.",
        )
    account_id = await account_for(db, ctx, SEARCH_CONSOLE)
    try:
        inspection = await search_console.inspect(account_id, site.gsc_property, body.url)
    except (GoogleApiError, ProviderRequestError) as exc:
        raise google_error(exc) from exc
    await site_search_service.ingest_inspections(
        db,
        ctx.user_id,
        ctx.site_id,
        SearchInspectionsIngestRequest.model_validate({"inspections": [inspection]}),
    )
    return InspectUrlResponse(inspection=inspection)
