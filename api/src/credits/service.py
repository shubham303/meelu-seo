from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import get_logger
from src.core.pagination import PaginatedApiResponse, PaginationParams
from src.credits import billing, pricing
from src.credits.billing import account_billing_service
from src.credits.ledger import credit_ledger_service
from src.credits.repository import credit_accounts
from src.credits.schemas import (
    AccountBillingResponse,
    BalanceResponse,
    GrantRequest,
    LedgerEntryResponse,
)
from src.settings import settings
from src.sites.repository import sites

log = get_logger()


class InsufficientCreditsError(Exception):
    code = "insufficient_credits"

    def __init__(self, balance_micros: int, floor_micros: int):
        super().__init__(
            f"This workspace is below the ${floor_micros / 1_000_000:.2f} minimum needed to call "
            f"a paid vendor (balance ${balance_micros / 1_000_000:.4f}). Add credits, or set up "
            "your own LLM key in Connections."
        )
        self.balance_micros = balance_micros
        self.floor_micros = floor_micros


class SiteDisabledError(Exception):
    code = "site_disabled"

    def __init__(self, site_id: str):
        super().__init__(
            "Your websites are paused because the account ran out of credits. You can still "
            "read everything; crawls, syncs, the agent and paid calls are stopped. Add enough "
            "credits for a day and every website turns back on right away. Nothing is deleted "
            "while paused."
        )
        self.site_id = site_id


def to_micros(usd: float) -> int:
    return round(usd * 1_000_000)


class CreditService:
    async def balance(self, db: AsyncSession, user_id: str) -> BalanceResponse:
        micros = await credit_accounts.balance(db, user_id)
        return BalanceResponse(
            balance_micros=micros,
            balance_usd=micros / 1_000_000,
            billing_enabled=settings.billing_enabled,
        )

    async def require_balance(self, db: AsyncSession, user_id: str) -> int:
        micros = await credit_accounts.balance(db, user_id)
        floor = pricing.minimum_balance_micros()
        if settings.billing_enabled and micros < floor:
            raise InsufficientCreditsError(micros, floor)
        return micros

    def require_active_site(self, site_id: str, status: str) -> None:
        if status != billing.ACTIVE:
            raise SiteDisabledError(site_id)

    async def billing_state(self, db: AsyncSession, user_id: str) -> AccountBillingResponse:
        count = await sites.count(db, user_id)
        return AccountBillingResponse(
            status="paused" if await account_billing_service.paused(db, user_id) else "active",
            websites=count,
            daily_price_micros=await account_billing_service.day_price(db, user_id, count),
            next_charge_at=await credit_accounts.next_charge_at(db, user_id),
        )

    async def start_site_billing(
        self, db: AsyncSession, user_id: str, site_id: str, domain: str
    ) -> None:
        if settings.billing_enabled:
            await account_billing_service.start_site(db, user_id, site_id, domain)

    async def add_credits(
        self, db: AsyncSession, user_id: str, micros: int, kind: str, note: str | None
    ) -> LedgerEntryResponse:
        entry = await credit_ledger_service.apply(db, user_id, micros, kind, note)
        try:
            async with db.begin_nested():
                resumed = await account_billing_service.resume(db, user_id)
        except Exception as exc:
            log.error("credits.billing.account_resume_failed", user_id=user_id, error=str(exc))
            return entry
        if resumed:
            log.info("credits.billing.account_resumed", user_id=user_id)
        return entry

    async def grant(self, db: AsyncSession, user_id: str, body: GrantRequest) -> BalanceResponse:
        await self.add_credits(db, user_id, to_micros(body.amount_usd), "grant", body.note)
        return await self.balance(db, user_id)

    async def open_account(self, db: AsyncSession, user_id: str) -> None:
        await credit_accounts.ensure(db, user_id)

    async def charge_vendor_call(
        self,
        db: AsyncSession,
        user_id: str,
        domain: str,
        capability: str,
        vendor_cost_micros: int,
        provider_call_id: str | None,
    ) -> int:
        price = pricing.vendor_call_price(domain, capability, vendor_cost_micros)
        if price <= 0 or not settings.billing_enabled:
            return 0
        entry = await credit_ledger_service.apply(
            db, user_id, -price, "usage", f"{domain}/{capability}", provider_call_id
        )
        if entry.balance_after_micros < 0:
            disabled = await sites.set_status_for_user(
                db, user_id, billing.DISABLED, datetime.now(UTC)
            )
            log.warning(
                "credits.usage.overdrawn",
                user_id=user_id,
                balance_micros=entry.balance_after_micros,
                sites_disabled=disabled,
            )
        return price

    async def ledger(
        self, db: AsyncSession, user_id: str, paging: PaginationParams
    ) -> PaginatedApiResponse[LedgerEntryResponse]:
        return await credit_ledger_service.list(db, user_id, paging)


credit_service = CreditService()
