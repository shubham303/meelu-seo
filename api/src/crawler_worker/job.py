from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.crawl_jobs.schemas import CrawlJobUpdateRequest, CrawlPlanResponse
from src.crawler_worker.crawl import CrawlOutcome, CrawlRun
from src.crawler_worker.fetching import crawl_headers
from src.crawler_worker.render import render_sample
from src.crawler_worker.settings import crawler_settings
from src.crawler_worker.sink import CrawlSink
from src.sites.repository import sites
from src.subscription.access import account_plan

log = get_logger()


def well_known_fields(out: CrawlOutcome) -> dict:
    return {k: v for k, v in out.well_known.items()}


async def run_job(plan: CrawlPlanResponse) -> CrawlOutcome | None:
    settings = crawler_settings()
    job = plan.job
    sink = CrawlSink(
        job.user_id, job.site_id, job.id, plan.batch_size, settings.meelu_crawl_heartbeat_seconds
    )
    async with unit_of_work() as db:
        site = await sites.get(db, job.user_id, job.site_id)
        current = await account_plan(db, job.user_id)
    pages_per_site = current.pages_per_site
    run = CrawlRun(
        plan,
        sink,
        site.crawl_token if site else None,
        pages_per_site=pages_per_site,
    )
    log.info(
        "crawler.job.started",
        job_id=job.id,
        site_id=job.site_id,
        domain=plan.target.domain,
        pages_per_site=pages_per_site,
    )

    try:
        swept = await sink.start_sweep(run.skip_cutoff)
        out = await run.run()
    except Exception as e:
        log.error("crawler.job.failed", job_id=job.id, error=str(e))
        if sink.linked:
            await sink.settle_graph()
        await sink.settle(
            CrawlJobUpdateRequest(
                status="failed", error=str(e) or type(e).__name__, pages_stored=sink.stored
            )
        )
        return None

    if out.unreachable_host or out.needs_sitemap:
        await sink.settle(
            CrawlJobUpdateRequest.model_validate(
                {
                    "status": "failed",
                    "error": out.notes[0],
                    "pages_stored": 0,
                    **({"sitemap_url_count": 0} if out.needs_sitemap else {}),
                    **well_known_fields(out),
                }
            )
        )
        log.info("crawler.job.halted", job_id=job.id, reason=out.notes[0][:120])
        return out

    if sink.save_failed:
        out.notes.append(
            "Some pages could not be saved, so pages that have gone were left on record rather than "
            "risk removing live ones. The next complete crawl will prune them."
        )
    if out.complete and not out.stopped and not out.unresponsive and swept and not sink.save_failed:
        try:
            deleted = await sink.prune()
            if deleted > 0:
                out.notes.append(
                    f"{deleted} page(s) on record were not reachable from the sitemap or any link "
                    f"on the site, so their entries were removed."
                )
        except Exception as e:
            out.notes.append(f"Pages that have gone could not be removed ({e}).")

    frontier, graph_notes = await sink.settle_graph()
    out.notes.extend(graph_notes)

    await sink.settle(
        CrawlJobUpdateRequest.model_validate(
            {
                "status": "failed"
                if out.unresponsive
                else "cancelled"
                if out.stopped
                else "completed",
                **({"error": out.unresponsive} if out.unresponsive else {}),
                "discovered": out.seen,
                "fetched": out.fetched,
                "queued": out.queued,
                "new_pages": out.counts["new"],
                "changed": out.counts["changed"],
                "unchanged": out.counts["unchanged"],
                "failed": out.counts["error"],
                "pages_stored": sink.stored,
                "complete": out.complete,
                "sitemap_complete": out.sitemap_complete,
                "frontier": frontier,
                "notes": out.notes,
                "sitemap_urls": out.sitemap_urls,
                "sitemaps_used": out.sitemaps_used,
                "sitemap_at_root": out.sitemap_at_root,
                "sitemaps_listing_sitemaps": out.sitemaps_listing,
                "sitemap_url_count": len(out.sitemap_urls),
                "crawler_access": out.crawler_access,
                "host_variants": out.host_variants,
                **well_known_fields(out),
            }
        )
    )
    renders = await sink.save_crawl_renders(run.renders)
    if settings.meelu_crawl_browser == "1" and not out.stopped and not out.unresponsive:
        try:
            renders += await render_sample(
                sink,
                run.robots,
                crawl_headers(run.crawl_token),
                run.guard,
                settings.meelu_render_sample,
            )
        except Exception as e:
            log.error("crawler.render_sample_failed", job_id=job.id, error=str(e))
    log.info(
        "crawler.job.settled",
        renders=renders,
        job_id=job.id,
        fetched=out.fetched,
        skipped=out.skipped,
        stored=sink.stored,
        versions=sink.versions,
        complete=out.complete,
    )
    return out
