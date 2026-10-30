from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.backlinks.constants import BACKLINKS_PER_DOMAIN
from src.backlinks.models.site_backlink import is_genuine
from src.backlinks.repository import site_backlinks
from src.backlinks.schemas import (
    BacklinkDomainRemoved,
    BacklinkDraft,
    BacklinkOpportunity,
    BacklinksFetched,
    BacklinksOfDomain,
    BacklinkSummary,
    BacklinkTarget,
    OpportunitiesDismissed,
    OwnBacklink,
)
from src.core.pagination import PaginatedApiResponse, PaginationMeta, PaginationParams
from src.providers.registry import Caller
from src.providers.seo_data.service import seo_data
from src.providers.seo_data.shape import own_domain, pick


def whole(value: Any) -> int | None:
    number = pick(value)
    return None if number is None else round(number)


def when(value: Any) -> datetime | None:
    try:
        return datetime.strptime(str(value), "%Y-%m-%d %H:%M:%S %z") if value else None
    except ValueError:
        return None


def strings(value: Any) -> list[str]:
    return [str(v) for v in value or [] if isinstance(v, str) and v]


def backlink_draft(
    item: dict, site_domain: str, spam: dict[str, int], dismissed: set[str]
) -> BacklinkDraft | None:
    backlinking_url = item.get("url_from")
    backlink_url = item.get("url_to")
    backlinking_domain = own_domain(item.get("domain_from") or backlinking_url)
    if not backlinking_url or not backlink_url or not backlinking_domain:
        return None
    draft = BacklinkDraft(
        site_domain=site_domain,
        backlink_url=str(backlink_url),
        backlinking_domain=backlinking_domain,
        backlinking_url=str(backlinking_url),
        anchor=item.get("anchor") or None,
        item_type=item.get("item_type"),
        dofollow=item.get("dofollow"),
        link_attributes=strings(item.get("attributes")),
        semantic_location=item.get("semantic_location"),
        links_from_domain=whole(item.get("group_count")),
        is_lost=item.get("is_lost"),
        is_broken=item.get("is_broken"),
        first_seen=when(item.get("first_seen")),
        last_seen=when(item.get("last_seen")),
        backlink_spam_score=whole(item.get("backlink_spam_score")),
        domain_spam_score=spam.get(backlinking_domain),
        domain_rank=whole(item.get("domain_from_rank")),
        page_rank=whole(item.get("page_from_rank")),
        is_ip=item.get("domain_from_is_ip"),
        platform_type=strings(item.get("domain_from_platform_type")),
        country=item.get("domain_from_country"),
        page_title=item.get("page_from_title"),
        page_language=item.get("page_from_language"),
        page_status_code=whole(item.get("page_from_status_code")),
        page_external_links=whole(item.get("page_from_external_links")),
        dismissed=backlinking_domain in dismissed,
    )
    return draft if is_genuine(draft.model_dump()) else None


def page_of(items: list[Any], total: int, page: int, page_size: int) -> PaginatedApiResponse[Any]:
    total_pages = (total + page_size - 1) // page_size
    return PaginatedApiResponse(
        data=items,
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total=total,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1,
        ),
    )


class BacklinkService:
    async def fetch(
        self,
        db: AsyncSession,
        caller: Caller,
        user_id: str,
        site_id: str,
        site_domain: str,
        domains: list[str],
    ) -> BacklinksFetched:
        own = own_domain(site_domain)
        wanted = [d for d in domains if d != own]
        stored = {t["domain"] for t in await site_backlinks.targets(db, site_id)}
        targets = [*wanted, *([own] if own not in stored or own in domains else [])]
        dismissed = await site_backlinks.dismissed_domains(db, site_id)
        await db.commit()
        items_of = {
            target: await seo_data.backlinks(caller, target, BACKLINKS_PER_DOMAIN)
            for target in targets
        }
        spam = await seo_data.domain_spam_scores(
            caller,
            [own_domain(i.get("domain_from")) for items in items_of.values() for i in items],
        )
        fetched: list[BacklinksOfDomain] = []
        for target, items in items_of.items():
            drafts = [
                d
                for d in (backlink_draft(i, target, spam, dismissed) for i in items)
                if d is not None
            ]
            await site_backlinks.replace_for_domain(db, user_id, site_id, target, drafts)
            await db.commit()
            fetched.append(BacklinksOfDomain(domain=target, backlinks=len(drafts)))
        return BacklinksFetched(fetched=fetched)

    async def targets(self, db: AsyncSession, site_id: str) -> list[BacklinkTarget]:
        return [BacklinkTarget.model_validate(t) for t in await site_backlinks.targets(db, site_id)]

    async def opportunities(
        self, db: AsyncSession, site_id: str, site_domain: str, paging: PaginationParams
    ) -> PaginatedApiResponse[BacklinkOpportunity]:
        params = paging.validate()
        rows, total = await site_backlinks.opportunities(
            db, site_id, own_domain(site_domain), params.offset, params.page_size
        )
        return page_of(
            [BacklinkOpportunity.model_validate(r) for r in rows],
            total,
            params.page,
            params.page_size,
        )

    async def own(
        self, db: AsyncSession, site_id: str, site_domain: str, paging: PaginationParams
    ) -> PaginatedApiResponse[OwnBacklink]:
        params = paging.validate()
        rows, total = await site_backlinks.list_for_domain(
            db, site_id, own_domain(site_domain), params.offset, params.page_size
        )
        return page_of(
            [OwnBacklink.model_validate(r, from_attributes=True) for r in rows],
            total,
            params.page,
            params.page_size,
        )

    async def summary(self, db: AsyncSession, site_id: str, site_domain: str) -> BacklinkSummary:
        own = own_domain(site_domain)
        row = await site_backlinks.summary_for_domain(db, site_id, own)
        median = row["median_domain_rank"]
        return BacklinkSummary(
            domain=own,
            linking_sites=row["linking_sites"],
            dofollow_sites=row["dofollow_sites"],
            median_domain_rank=None if median is None else round(median),
            pages_linked=row["pages_linked"],
            fetched_at=row["fetched_at"],
        )

    async def remove_domain(
        self, db: AsyncSession, site_id: str, domain: str
    ) -> BacklinkDomainRemoved:
        removed = await site_backlinks.delete_domain(db, site_id, domain)
        return BacklinkDomainRemoved(domain=domain, backlinks_removed=removed)

    async def dismiss_opportunities(
        self, db: AsyncSession, site_id: str, domains: list[str]
    ) -> OpportunitiesDismissed:
        dismissed = await site_backlinks.dismiss(db, site_id, domains)
        return OpportunitiesDismissed(
            dismissed=dismissed, not_found=[d for d in domains if d not in dismissed]
        )


backlink_service = BacklinkService()
