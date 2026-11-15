from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.admin.schemas import AdminRunFilters, AdminRunScope


async def _rows(db: AsyncSession, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(r) for r in (await db.execute(text(sql), params)).mappings()]


RUN_FROM = """
    from site_agent_runs r
    join site s on s.id = r.site_id
    join "user" u on u.id = r.user_id
    left join agent_definitions d on d.key = r.agent_key
"""

RUN_ROWS = f"""
    select r.*, u.email, s.domain, d.name as agent_name, d.desk
    {RUN_FROM}
"""


def _run_where(scope: AdminRunScope) -> tuple[list[str], dict[str, Any]]:
    where: list[str] = []
    params: dict[str, Any] = {}
    if scope.q and scope.q.strip():
        where.append("(u.email ilike :q or s.domain ilike :q)")
        params["q"] = f"%{scope.q.strip()}%"
    if scope.user_id:
        where.append("r.user_id = :user_id")
        params["user_id"] = scope.user_id
    if scope.site_id:
        where.append("r.site_id = :site_id")
        params["site_id"] = scope.site_id
    if scope.agent:
        where.append("r.agent_key = any(:agent)")
        params["agent"] = list(scope.agent)
    if scope.desk:
        where.append("d.desk = any(:desk)")
        params["desk"] = list(scope.desk)
    if scope.created_after is not None:
        where.append("r.created_at >= :created_after")
        params["created_after"] = scope.created_after
    if scope.created_before is not None:
        where.append("r.created_at < :created_before")
        params["created_before"] = scope.created_before
    return where, params


def _joined(where: list[str]) -> str:
    return f"where {' and '.join(where)}" if where else ""


USER_ROWS = """
    select u.id, u.email, u.name, u.is_active, u.created_at,
           (select count(*) from site s where s.user_id = u.id) as sites,
           (select count(*) from site_agent_runs r
             where r.user_id = u.id and r.created_at > :since) as recent_runs
    from "user" u
"""


class AdminRepository:
    async def active_site_count(self, db: AsyncSession) -> int:
        found = await _rows(db, "select count(*) as n from site")
        return int(found[0]["n"])

    async def run_counts(self, db: AsyncSession, since: datetime) -> dict[str, dict[str, int]]:
        counts: dict[str, dict[str, int]] = {}
        for r in await _rows(
            db,
            """
            select agent_key, status, count(*) as n from site_agent_runs
            where created_at > :since group by agent_key, status
            """,
            since=since,
        ):
            counts.setdefault(r["agent_key"], {})[r["status"]] = int(r["n"])
        return counts

    async def suggestion_rates(self, db: AsyncSession, since: datetime) -> dict[str, float]:
        found = await _rows(
            db,
            """
            select 'seo' as desk,
                   count(*) filter (where state in ('approved', 'done')) as yes,
                   count(*) filter (where state in ('approved', 'done', 'rejected')) as decided
            from seo_suggestions where created_at > :since
            union all
            select 'local-seo',
                   count(*) filter (where state in ('approved', 'done')),
                   count(*) filter (where state in ('approved', 'done', 'rejected'))
            from local_suggestions where created_at > :since
            union all
            select 'internal-links',
                   count(*) filter (where state = 'review_approved'),
                   count(*) filter (where state in ('review_approved', 'user_rejected'))
            from link_suggestions where created_at > :since
            union all
            select 'backlinks', count(*) filter (where not dismissed), count(*)
            from site_backlink_prospects where created_at > :since
            """,
            since=since,
        )
        rates = {r["desk"]: r["yes"] / r["decided"] for r in found if r["decided"]}
        if "seo" in rates:
            rates["geo"] = rates["seo"]
        return rates

    async def insight_rates(self, db: AsyncSession, since: datetime) -> dict[str, float]:
        found = await _rows(
            db,
            """
            select agent_key,
                   count(*) filter (where state = 'useful') as yes,
                   count(*) filter (where state in ('useful', 'not_useful')) as decided
            from analytics_insights where created_at > :since
            group by agent_key
            """,
            since=since,
        )
        return {r["agent_key"]: r["yes"] / r["decided"] for r in found if r["decided"]}

    async def runs(
        self, db: AsyncSession, filters: AdminRunFilters
    ) -> tuple[list[dict[str, Any]], int]:
        where, params = _run_where(filters)
        if filters.status:
            where.append("r.status = any(:status)")
            params["status"] = list(filters.status)
        clause = _joined(where)
        total = (await _rows(db, f"select count(*) as n {RUN_FROM} {clause}", **params))[0]["n"]
        found = await _rows(
            db,
            f"{RUN_ROWS} {clause} order by r.seq desc limit :limit offset :offset",
            **params,
            limit=filters.limit,
            offset=filters.offset,
        )
        return found, int(total)

    async def run_status_counts(self, db: AsyncSession, scope: AdminRunScope) -> dict[str, int]:
        where, params = _run_where(scope)
        found = await _rows(
            db,
            f"select r.status, count(*) as n {RUN_FROM} {_joined(where)} group by r.status",
            **params,
        )
        return {r["status"]: int(r["n"]) for r in found}

    async def run(self, db: AsyncSession, run_id: str) -> dict[str, Any] | None:
        found = await _rows(db, f"{RUN_ROWS} where r.id = :run_id", run_id=run_id)
        return found[0] if found else None

    async def site_owner(self, db: AsyncSession, site_id: str) -> str | None:
        found = await _rows(db, "select user_id from site where id = :site_id", site_id=site_id)
        return found[0]["user_id"] if found else None

    async def users(
        self, db: AsyncSession, since: datetime, limit: int, offset: int
    ) -> tuple[list[dict[str, Any]], int]:
        total = (await _rows(db, 'select count(*) as n from "user"'))[0]["n"]
        found = await _rows(
            db,
            USER_ROWS + " order by u.created_at desc limit :limit offset :offset",
            since=since,
            limit=limit,
            offset=offset,
        )
        return found, int(total)

    async def user(self, db: AsyncSession, user_id: str, since: datetime) -> dict[str, Any]:
        return (
            await _rows(db, USER_ROWS + " where u.id = :user_id", since=since, user_id=user_id)
        )[0]

    async def sites(
        self, db: AsyncSession, since: datetime, q: str | None, limit: int, offset: int
    ) -> tuple[list[dict[str, Any]], int]:
        search = q.strip() if q else ""
        where = "where s.domain ilike :q or u.email ilike :q" if search else ""
        total = (
            await _rows(
                db,
                f'select count(*) as n from site s join "user" u on u.id = s.user_id {where}',
                q=f"%{search}%",
            )
        )[0]["n"]
        found = await _rows(
            db,
            f"""
            select s.id, s.domain, s.name, u.email as owner_email, s.created_at,
                   s.last_crawled_at,
                   coalesce((select array_agg(d.desk order by d.desk) from site_desks d
                     where d.site_id = s.id and d.enabled), '{{}}') as desks,
                   (select count(*) from site_agent_runs r
                     where r.site_id = s.id and r.created_at > :since) as recent_runs,
                   (select max(coalesce(r.finished_at, r.created_at)) from site_agent_runs r
                     where r.site_id = s.id) as last_run_at
            from site s join "user" u on u.id = s.user_id
            {where}
            order by s.created_at desc
            limit :limit offset :offset
            """,
            since=since,
            q=f"%{search}%",
            limit=limit,
            offset=offset,
        )
        return found, int(total)

    async def vendor_spend(self, db: AsyncSession, since: datetime) -> list[dict[str, Any]]:
        return await _rows(
            db,
            """
            select domain, capability, provider, count(*) as calls,
                   count(*) filter (where cache_hit) as cache_hits,
                   coalesce(sum(vendor_cost_micros), 0) as vendor_cost_micros
            from provider_call where created_at > :since
            group by domain, capability, provider
            order by vendor_cost_micros desc, calls desc
            """,
            since=since,
        )

    async def model_spend(self, db: AsyncSession, since: datetime) -> list[dict[str, Any]]:
        return await _rows(
            db,
            """
            select model, count(*) as calls, coalesce(sum(cost_micros), 0) as cost_micros
            from llm_call
            where created_at > :since
            group by model
            order by cost_micros desc
            """,
            since=since,
        )

    async def site_spend(self, db: AsyncSession, since: datetime) -> list[dict[str, Any]]:
        return await _rows(
            db,
            """
            with v as (
                select site_id, sum(vendor_cost_micros) as micros from provider_call
                where created_at > :since and site_id is not null group by site_id
            ),
            m as (
                select site_id, sum(cost_micros) as micros from llm_call
                where created_at > :since and site_id is not null group by site_id
            )
            select s.id as site_id, s.domain,
                   coalesce(v.micros, 0) as vendor_micros, coalesce(m.micros, 0) as model_micros
            from site s
            left join v on v.site_id = s.id
            left join m on m.site_id = s.id
            where v.micros is not null or m.micros is not null
            order by coalesce(v.micros, 0) + coalesce(m.micros, 0) desc
            """,
            since=since,
        )


admin_repository = AdminRepository()
