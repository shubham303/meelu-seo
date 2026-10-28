from datetime import UTC, datetime

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.credits.service import InsufficientCreditsError
from src.local_seo.grid import grid_points, score
from src.local_seo.repositories.locations import local_locations
from src.local_seo.repositories.scan_results import local_scan_results
from src.local_seo.repositories.scans import local_scans
from src.providers.errors import ProviderError
from src.providers.registry import Caller, SpendMeter
from src.providers.seo_data.service import seo_data
from src.sites.repository import sites

log = get_logger()


def is_own(item: dict, place_id: str | None, cid: str | None) -> bool:
    return bool((place_id and item.get("place_id") == place_id) or (cid and item.get("cid") == cid))


class ScanRunner:
    async def run(self, scan_id: str) -> None:
        try:
            await self._run(scan_id)
        except (ProviderError, InsufficientCreditsError) as exc:
            await self._fail(scan_id, str(exc))
        except Exception as exc:
            log.error("local_seo.scan.failed", scan_id=scan_id, error=str(exc))
            await self._fail(scan_id, "The scan failed. Try again in a few minutes.")

    async def _fail(self, scan_id: str, error: str) -> None:
        async with unit_of_work() as db:
            row = await local_scans.get_by_id(db, scan_id)
            if row is not None and row.status in ("queued", "running"):
                await local_scans.update(
                    db, row, {"status": "error", "error": error, "finished_at": datetime.now(UTC)}
                )

    async def _run(self, scan_id: str) -> None:
        async with unit_of_work() as db:
            scan = await local_scans.get_by_id(db, scan_id)
            if scan is None or scan.status != "queued":
                return
            location = await local_locations.get(db, scan.site_id, scan.location_id)
            site = await sites.get(db, scan.user_id, scan.site_id) if location is not None else None
            if location is None:
                await local_scans.update(
                    db, scan, {"status": "error", "error": "The location is gone."}
                )
                return
            points = grid_points(scan.center_lat, scan.center_lng, scan.grid, scan.spacing_m)
            await local_scans.update(
                db, scan, {"status": "running", "progress": {"points": len(points), "done": 0}}
            )
            snapshot = {
                "user_id": scan.user_id,
                "site_id": scan.site_id,
                "keyword": scan.keyword,
                "zoom": scan.zoom,
                "skip_cache": scan.skip_cache,
                "place_id": location.place_id,
                "cid": location.cid,
                "language": (getattr(site, "language", None) or "en").split("-")[0],
            }
        spend = SpendMeter()
        caller = Caller(user_id=snapshot["user_id"], site_id=snapshot["site_id"], spend=spend)
        per_point, cached = await seo_data.maps_grid(
            caller,
            snapshot["keyword"],
            [(p.lat, p.lng) for p in points],
            snapshot["zoom"],
            snapshot["language"],
            refresh=snapshot["skip_cache"],
        )
        rows = []
        own_ranks: list[int | None] = []
        for point, items in zip(points, per_point, strict=False):
            own = None
            for item in items:
                mine = is_own(item, snapshot["place_id"], snapshot["cid"])
                if mine and own is None:
                    own = int(item["rank"])
                rows.append(
                    {
                        "row": point.row,
                        "col": point.col,
                        "lat": point.lat,
                        "lng": point.lng,
                        "rank": int(item["rank"]),
                        "place_id": item.get("place_id"),
                        "cid": item.get("cid"),
                        "title": item.get("title") or "",
                        "category": item.get("category"),
                        "rating": item.get("rating"),
                        "votes": item.get("votes"),
                        "domain": item.get("domain"),
                        "is_own": mine,
                    }
                )
            own_ranks.append(own)
        grid_score = score(own_ranks)
        async with unit_of_work() as db:
            scan = await local_scans.get_by_id(db, scan_id)
            if scan is None or scan.status != "running":
                return
            await local_scan_results.add_many(
                db, snapshot["user_id"], snapshot["site_id"], scan_id, rows
            )
            await local_scans.update(
                db,
                scan,
                {
                    "status": "done",
                    "progress": {"points": len(points), "done": len(points)},
                    "from_cache": cached,
                    "cost_micros": spend.micros,
                    "arp": grid_score.arp,
                    "atrp": grid_score.atrp,
                    "solv": grid_score.solv,
                    "found_points": grid_score.found_points,
                    "own_ranks": own_ranks,
                    "finished_at": datetime.now(UTC),
                },
            )


scan_runner = ScanRunner()
