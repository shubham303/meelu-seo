from datetime import UTC, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.credits import pricing
from src.credits.ledger import credit_ledger_service
from src.credits.repository import credit_accounts, site_billings
from src.credits.schemas import SweepResult
from src.profile.repository import users
from src.settings import settings
from src.sites.repository import sites

log = get_logger()

ACTIVE = "active"
DISABLED = "disabled"
BATCH = 500
MAX_BATCHES = 20


def period() -> timedelta:
    return timedelta(hours=settings.credits_billing_period_hours)


def plural(count: int) -> str:
    return f"{count} website" if count == 1 else f"{count} websites"


class AccountBillingService:
    async def in_trial(self, db: AsyncSession, user_id: str) -> bool:
        user = await users.get(db, user_id)
        trial = timedelta(days=settings.credits_trial_days)
        return user is not None and datetime.now(UTC) - user.created_at < trial

    async def day_price(self, db: AsyncSession, user_id: str, count: int) -> int:
        return pricing.account_day_micros(count, await self.in_trial(db, user_id))

    async def paused(self, db: AsyncSession, user_id: str) -> bool:
        return bool(await sites.list_refs(db, status=DISABLED, user_id=user_id))

    async def charge_account(self, db: AsyncSession, user_id: str) -> bool:
        refs = await sites.list_refs(db, user_id=user_id)
        if not refs:
            await credit_accounts.set_next_charge(db, user_id, None)
            return True
        now = datetime.now(UTC)
        total = await self.day_price(db, user_id, len(refs))
        if total > 0:
            if await credit_accounts.balance(db, user_id) < total:
                await sites.set_status_for_user(db, user_id, DISABLED, now)
                await credit_accounts.set_next_charge(db, user_id, None)
                return False
            await credit_ledger_service.apply(
                db, user_id, -total, "site_day", f"{plural(len(refs))} · one day"
            )
        for ref in refs:
            await site_billings.ensure(db, user_id, ref.id, ref.domain)
        await site_billings.mark_charged(
            db, user_id, [ref.domain for ref in refs], total // len(refs)
        )
        await credit_accounts.set_next_charge(db, user_id, now + period())
        await sites.set_status_for_user(db, user_id, ACTIVE, None)
        return True

    async def start_site(self, db: AsyncSession, user_id: str, site_id: str, domain: str) -> None:
        await site_billings.ensure(db, user_id, site_id, domain)
        next_charge = await credit_accounts.next_charge_at(db, user_id)
        if next_charge is None or next_charge <= datetime.now(UTC):
            if not await self.charge_account(db, user_id):
                await self._refuse(db, user_id, domain, None)
            return
        paid = await site_billings.get(db, user_id, domain)
        if not (paid and paid.last_charged_at and paid.last_charged_at > next_charge - period()):
            count = await sites.count(db, user_id)
            extra = await self.day_price(db, user_id, count) - await self.day_price(
                db, user_id, count - 1
            )
            if extra > 0:
                if await credit_accounts.balance(db, user_id) < extra:
                    await self._refuse(db, user_id, domain, extra)
                await credit_ledger_service.apply(
                    db, user_id, -extra, "site_day", f"{domain} · added for the rest of today"
                )
                await site_billings.mark_charged(db, user_id, [domain], extra)
        if await self.paused(db, user_id):
            await sites.set_status(db, site_id, DISABLED, datetime.now(UTC))

    async def _refuse(self, db: AsyncSession, user_id: str, domain: str, extra: int | None) -> None:
        balance = await credit_accounts.balance(db, user_id)
        cost = (
            extra
            if extra is not None
            else await self.day_price(db, user_id, await sites.count(db, user_id))
        )
        raise HTTPException(
            402,
            f"Adding {domain} costs ${cost / 1_000_000:.2f} today and the balance is "
            f"${balance / 1_000_000:.2f}. Add credits, then add the website.",
        )

    async def resume(self, db: AsyncSession, user_id: str) -> bool:
        if not await self.paused(db, user_id):
            return False
        next_charge = await credit_accounts.next_charge_at(db, user_id)
        if next_charge is None or next_charge <= datetime.now(UTC):
            return await self.charge_account(db, user_id)
        if await credit_accounts.balance(db, user_id) < 0:
            return False
        await sites.set_status_for_user(db, user_id, ACTIVE, None)
        return True

    async def sweep(self, limit: int = BATCH) -> SweepResult:
        result = SweepResult()
        if not settings.billing_enabled:
            return result
        seen: set[str] = set()
        for _ in range(MAX_BATCHES):
            at = datetime.now(UTC)
            async with unit_of_work() as db:
                due = [u for u in await credit_accounts.list_due(db, at, limit) if u not in seen]
            if not due:
                break
            result.considered += len(due)
            for user_id in due:
                seen.add(user_id)
                try:
                    async with unit_of_work() as db:
                        if not await credit_accounts.lock_due(db, user_id, at):
                            continue
                        was_paused = await self.paused(db, user_id)
                        charged = await self.charge_account(db, user_id)
                except Exception as exc:
                    result.failed += 1
                    log.error(
                        "credits.billing.account_charge_failed", user_id=user_id, error=str(exc)
                    )
                    continue
                if charged:
                    result.charged += 1
                    if was_paused:
                        result.reactivated += 1
                elif not was_paused:
                    result.disabled += 1
            if len(due) < limit:
                break
        return result


account_billing_service = AccountBillingService()
