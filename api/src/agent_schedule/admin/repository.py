from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def _rows(db: AsyncSession, sql: str, **params: Any) -> list[dict[str, Any]]:
    return [dict(r) for r in (await db.execute(text(sql), params)).mappings()]


class AdminRepository:
    async def active_site_count(self, db: AsyncSession) -> int:
        found = await _rows(db, "select count(*) as n from site where status = 'active'")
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
        self, db: AsyncSession, status: str | None, limit: int, offset: int
    ) -> tuple[list[dict[str, Any]], int]:
        where = "where r.status = :status" if status else ""
        total = (
            await _rows(db, f"select count(*) as n from site_agent_runs r {where}", status=status)
        )[0]["n"]
        found = await _rows(
            db,
            f"""
            select r.*, s.domain, d.name as agent_name
            from site_agent_runs r
            join site s on s.id = r.site_id
            left join agent_definitions d on d.key = r.agent_key
            {where}
            order by r.seq desc limit :limit offset :offset
            """,
            status=status,
            limit=limit,
            offset=offset,
        )
        return found, int(total)

    async def users(
        self, db: AsyncSession, since: datetime, limit: int, offset: int
    ) -> tuple[list[dict[str, Any]], int]:
        total = (await _rows(db, 'select count(*) as n from "user"'))[0]["n"]
        found = await _rows(
            db,
            """
            select u.id, u.email, u.name, u.is_active, u.created_at,
                   (select count(*) from site s where s.user_id = u.id) as sites,
                   coalesce((select balance_micros from credit_account a where a.user_id = u.id), 0)
                       as balance_micros,
                   (select count(*) from site_agent_runs r
                     where r.user_id = u.id and r.created_at > :since) as recent_runs
            from "user" u
            order by u.created_at desc
            limit :limit offset :offset
            """,
            since=since,
            limit=limit,
            offset=offset,
        )
        return found, int(total)

    async def sites(
        self, db: AsyncSession, since: datetime, limit: int, offset: int
    ) -> tuple[list[dict[str, Any]], int]:
        total = (await _rows(db, "select count(*) as n from site"))[0]["n"]
        found = await _rows(
            db,
            """
            select s.id, s.domain, s.name, s.status, u.email as owner_email, s.created_at,
                   s.last_crawled_at,
                   coalesce((select array_agg(d.desk order by d.desk) from site_desks d
                     where d.site_id = s.id and d.enabled), '{}') as desks,
                   (select count(*) from site_agent_runs r
                     where r.site_id = s.id and r.created_at > :since) as recent_runs,
                   (select max(coalesce(r.finished_at, r.created_at)) from site_agent_runs r
                     where r.site_id = s.id) as last_run_at
            from site s join "user" u on u.id = s.user_id
            order by s.created_at desc
            limit :limit offset :offset
            """,
            since=since,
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
                   coalesce(sum(vendor_cost_micros), 0) as vendor_cost_micros,
                   coalesce(sum(charged_micros), 0) as charged_micros
            from provider_call where created_at > :since
            group by domain, capability, provider
            order by charged_micros desc, calls desc
            """,
            since=since,
        )

    async def model_spend(self, db: AsyncSession, since: datetime) -> list[dict[str, Any]]:
        return await _rows(
            db,
            """
            select substr(note, 5) as model, count(*) as entries,
                   coalesce(-sum(delta_micros), 0) as charged_micros
            from credit_ledger
            where created_at > :since and kind = 'usage' and provider_call_id is null
              and note like 'llm/%'
            group by note
            order by charged_micros desc
            """,
            since=since,
        )

    async def site_spend(self, db: AsyncSession, since: datetime) -> list[dict[str, Any]]:
        return await _rows(
            db,
            """
            with v as (
                select site_id, sum(charged_micros) as micros from provider_call
                where created_at > :since and site_id is not null group by site_id
            ),
            m as (
                select site_id, sum(charged_micros) as micros from llm_call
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
