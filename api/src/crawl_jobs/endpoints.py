from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.auth import AuthContext, require_site
from src.core.database import get_db
from src.core.pagination import PaginationParams
from src.core.pagination.utils import get_pagination_params
from src.crawl_jobs.schemas import (
    CRAWL_JOB_STATUSES,
    CrawlJobCreateRequest,
    CrawlJobDeleteResponse,
    CrawlJobFilters,
    CrawlJobListItemResponse,
    CrawlJobListResponse,
    CrawlJobResponse,
    CrawlJobSort,
    CrawlJobStartResponse,
    CrawlJobStopRequest,
)
from src.crawl_jobs.service import crawl_job_service

router = APIRouter()


@router.get("/site/crawl-jobs")
async def list_crawl_jobs(
    status: list[str] | None = Query(None),
    trigger: str | None = Query(None),
    active: bool | None = Query(None),
    complete: bool | None = Query(None),
    failed: bool | None = Query(None),
    started_after: datetime | None = Query(None, alias="startedAfter"),
    started_before: datetime | None = Query(None, alias="startedBefore"),
    finished_after: datetime | None = Query(None, alias="finishedAfter"),
    finished_before: datetime | None = Query(None, alias="finishedBefore"),
    created_after: datetime | None = Query(None, alias="createdAfter"),
    created_before: datetime | None = Query(None, alias="createdBefore"),
    sort: CrawlJobSort | None = Query(None),
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
    paging: PaginationParams = Depends(get_pagination_params),
) -> CrawlJobListResponse:
    statuses = [s for s in status if s in CRAWL_JOB_STATUSES] if status else None
    filters = CrawlJobFilters(
        statuses=statuses or None,
        trigger=trigger,
        active=active,
        complete=complete,
        failed=failed,
        started_after=started_after,
        started_before=started_before,
        finished_after=finished_after,
        finished_before=finished_before,
        created_after=created_after,
        created_before=created_before,
        sort=sort,
    )
    page = await crawl_job_service.list_crawls(db, ctx.site_id, filters, paging)
    return CrawlJobListResponse(
        data=[CrawlJobListItemResponse.model_validate(j) for j in page.data],
        pagination=page.pagination,
        status=await crawl_job_service.status(db, ctx.user_id, ctx.site_id),
    )


@router.post("/site/crawl-jobs")
async def open_crawl_job(
    body: CrawlJobCreateRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CrawlJobStartResponse:
    started = await crawl_job_service.start(db, ctx.user_id, ctx.site_id, body)
    if not started.started:
        return JSONResponse(
            {
                "error": {"message": started.reason},
                "data": started.model_dump(mode="json", by_alias=True),
            },
            status_code=409,
        )
    response.status_code = 202
    return started


@router.get("/site/crawl-jobs/{job_id}")
async def get_crawl_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CrawlJobResponse:
    return CrawlJobResponse.model_validate(await crawl_job_service.get(db, ctx.site_id, job_id))


@router.patch("/site/crawl-jobs/{job_id}")
async def patch_crawl_job(
    job_id: str,
    body: CrawlJobStopRequest,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CrawlJobResponse:
    if body.status != "cancelling":
        raise HTTPException(
            400,
            f'Unknown status "{body.status or ""}". A crawl is asked to stop with "cancelling".',
        )
    stopped = await crawl_job_service.stop(
        db,
        ctx.user_id,
        ctx.site_id,
        job_id=job_id,
        reason=body.reason or "stopped by the user",
    )
    return CrawlJobResponse.model_validate(stopped)


@router.delete("/site/crawl-jobs/{job_id}")
async def delete_crawl_job(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    ctx: AuthContext = Depends(require_site),
) -> CrawlJobDeleteResponse:
    return await crawl_job_service.delete(db, ctx.user_id, ctx.site_id, job_id)
