from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent_schedule.admin.repository import admin_repository
from src.agent_schedule.admin.schemas import (
    AddCreditsRequest,
    AdminRun,
    AdminRunEventsPage,
    AdminRunFilters,
    AdminRunPage,
    AdminRunScope,
    AdminSite,
    AdminSitePage,
    AdminUser,
    AdminUserPage,
    AgentPatchRequest,
    AgentStats,
    ModelSpend,
    SiteSpend,
    SpendResponse,
    VendorSpend,
)
from src.agent_schedule.checks import CHECKS
from src.agent_schedule.constants import ACTIVE_STATUSES, WAITING
from src.agent_schedule.repository import agent_definitions, site_agent_run_events, site_desks
from src.agent_schedule.schemas import DefinitionChanges, OffsetPagination, RunSummary
from src.agent_schedule.service import agent_schedule_service
from src.profile.repository import users
from src.providers.errors import NoCreditsError
from src.settings import settings
from src.subscription.service import subscription_service

STATS_DAYS = 7
INSIGHTS_DESK = "analytics"


def admin_emails() -> frozenset[str]:
    return frozenset(e.strip().lower() for e in settings.meelu_admin_emails.split(",") if e.strip())


def page(total: int, limit: int, offset: int, shown: int) -> OffsetPagination:
    return OffsetPagination(
        total=total, limit=limit, offset=offset, has_next=offset + shown < total
    )


class AdminService:
    async def is_admin(self, db: AsyncSession, user_id: str) -> bool:
        user = await users.get(db, user_id)
        return user is not None and user.email.lower() in admin_emails()

    async def require_admin(self, db: AsyncSession, user_id: str) -> None:
        if not await self.is_admin(db, user_id):
            raise HTTPException(403, "This page is for Meelu admins only.")

    async def agents(self, db: AsyncSession) -> list[AgentStats]:
        since = datetime.now(UTC) - timedelta(days=STATS_DAYS)
        definitions = await agent_schedule_service.definitions(db)
        counts = await admin_repository.run_counts(db, since)
        desk_rates = await admin_repository.suggestion_rates(db, since)
        insight_rates = await admin_repository.insight_rates(db, since)
        sites_off = await site_desks.count_disabled_by_desk(db)
        active_sites = await admin_repository.active_site_count(db)
        out = []
        for d in definitions:
            c = counts.get(d.key, {})
            out.append(
                AgentStats(
                    **d.model_dump(),
                    runs=sum(c.values()),
                    model_runs=c.get("done", 0),
                    waiting=c.get(WAITING, 0),
                    skipped=c.get("skipped", 0),
                    failed=c.get("failed", 0),
                    approval_rate=insight_rates.get(d.key)
                    if d.desk == INSIGHTS_DESK
                    else desk_rates.get(d.desk),
                    sites_on=active_sites - sites_off.get(d.desk, 0),
                )
            )
        return out

    async def patch_agent(self, db: AsyncSession, key: str, body: AgentPatchRequest) -> AgentStats:
        current = await agent_schedule_service.definition(db, key)
        if body.check is not None and body.check not in CHECKS:
            raise HTTPException(
                400, f"Unknown check {body.check}. Checks: {', '.join(sorted(CHECKS))}."
            )
        prompt_changed = body.prompt is not None and body.prompt != current.prompt
        await agent_definitions.update(
            db,
            key,
            DefinitionChanges(
                enabled=body.enabled,
                every_days=body.every_days,
                prompt=body.prompt,
                check=body.check,
                version=current.version + 1 if prompt_changed else None,
            ),
        )
        return next(a for a in await self.agents(db) if a.key == key)

    async def runs(self, db: AsyncSession, filters: AdminRunFilters) -> AdminRunPage:
        found, total = await admin_repository.runs(db, filters)
        return AdminRunPage(
            data=[AdminRun.model_validate(r) for r in found],
            pagination=page(total, filters.limit, filters.offset, len(found)),
        )

    async def summarize_runs(self, db: AsyncSession, scope: AdminRunScope) -> RunSummary:
        counts = await admin_repository.run_status_counts(db, scope)
        return RunSummary(
            total=sum(counts.values()),
            done=counts.get("done", 0),
            waiting=counts.get(WAITING, 0),
            skipped=counts.get("skipped", 0),
            failed=counts.get("failed", 0),
            stopped=counts.get("stopped", 0),
            active=sum(counts.get(s, 0) for s in ACTIVE_STATUSES),
        )

    async def run(self, db: AsyncSession, run_id: str) -> AdminRun:
        found = await admin_repository.run(db, run_id)
        if found is None:
            raise HTTPException(404, f"No agent run {run_id}.")
        return AdminRun.model_validate(found)

    async def stop_run(self, db: AsyncSession, run_id: str) -> AdminRun:
        await agent_schedule_service.stop_run(db, None, run_id)
        return await self.run(db, run_id)

    async def run_events(
        self, db: AsyncSession, run_id: str, after_seq: int, limit: int
    ) -> AdminRunEventsPage:
        run = await self.run(db, run_id)
        events = await site_agent_run_events.after(db, run_id, after_seq, limit + 1)
        return AdminRunEventsPage(run=run, events=events[:limit], has_more=len(events) > limit)

    async def queue_run(self, db: AsyncSession, site_id: str, agent_key: str) -> AdminRun:
        owner = await admin_repository.site_owner(db, site_id)
        if owner is None:
            raise HTTPException(404, f"No website {site_id}.")
        try:
            queued = await agent_schedule_service.queue_run(db, owner, site_id, agent_key)
        except NoCreditsError as e:
            raise HTTPException(
                409,
                "The site owner has no credits left, so Meelu cannot run this agent on their site.",
            ) from e
        except HTTPException as e:
            if e.status_code != 402:
                raise
            raise HTTPException(
                409,
                "This agent is not part of the site owner's plan, so Meelu cannot run it on their site.",
            ) from e
        return await self.run(db, queued.id)

    async def users(self, db: AsyncSession, limit: int, offset: int) -> AdminUserPage:
        since = datetime.now(UTC) - timedelta(days=STATS_DAYS)
        found, total = await admin_repository.users(db, since, limit, offset)
        plans = await subscription_service.account_plans(db, [r["id"] for r in found])
        return AdminUserPage(
            data=[AdminUser.model_validate({**r, **plans[r["id"]]}) for r in found],
            pagination=page(total, limit, offset, len(found)),
        )

    async def add_credits(
        self, db: AsyncSession, user_id: str, body: AddCreditsRequest
    ) -> AdminUser:
        if await users.get(db, user_id) is None:
            raise HTTPException(404, f"No user {user_id}.")
        await subscription_service.add_credits(db, user_id, body.credits, body.note)
        found = await admin_repository.user(
            db, user_id, datetime.now(UTC) - timedelta(days=STATS_DAYS)
        )
        plans = await subscription_service.account_plans(db, [user_id])
        return AdminUser.model_validate({**found, **plans[user_id]})

    async def sites(
        self, db: AsyncSession, q: str | None, limit: int, offset: int
    ) -> AdminSitePage:
        since = datetime.now(UTC) - timedelta(days=STATS_DAYS)
        found, total = await admin_repository.sites(db, since, q, limit, offset)
        return AdminSitePage(
            data=[AdminSite.model_validate(r) for r in found],
            pagination=page(total, limit, offset, len(found)),
        )

    async def spend(self, db: AsyncSession, days: int) -> SpendResponse:
        since = datetime.now(UTC) - timedelta(days=days)
        vendors = [
            VendorSpend.model_validate(r) for r in await admin_repository.vendor_spend(db, since)
        ]
        models = [
            ModelSpend.model_validate(r) for r in await admin_repository.model_spend(db, since)
        ]
        return SpendResponse(
            days=days,
            vendor_micros=sum(v.vendor_cost_micros for v in vendors),
            model_micros=sum(m.cost_micros for m in models),
            vendors=vendors,
            models=models,
            sites=[
                SiteSpend.model_validate(r) for r in await admin_repository.site_spend(db, since)
            ],
        )


admin_service = AdminService()
