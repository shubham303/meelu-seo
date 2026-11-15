import asyncio
import re
from typing import Any

import httpx

from src.agent_runner.hub import hub
from src.agent_runner.llm import BillingBlockedError, json_of_text, messages_judge, resolve_llm
from src.agent_runner.page_facts import PageFacts, extract
from src.agent_runner.service import runner_key_service
from src.agent_runner.web_page import PrivateAddressError, fetch_public
from src.core.database import unit_of_work
from src.core.logging import get_logger
from src.providers.errors import NoCreditsError
from src.sites.repository import sites
from src.sites.schemas import SiteRecord, SiteUpdateRequest
from src.sites.service import site_service
from src.subscription.access import plans_by_user

log = get_logger()

PAGE_CHARS = 6000
MAX_OUTPUT_TOKENS = 4096

SYSTEM = """You write the one-paragraph description of a website that every later task reads to know what the business is, and you name the language it is written in.
Reply with ONLY a JSON object — no prose, no code fences — of this exact shape:
{"summary":"...","language":"en"}

- 2 to 4 plain sentences: what the business offers, who it is for, and what sets it apart if the page says so.
- Use only what the page states. Never invent products, prices, locations or claims.
- Write in the third person, naming the business. No marketing adjectives the page does not use.
- If the page says too little to tell what the business does, return "summary":"".
- "language": the two-letter code of the language the page is written in, such as en or de."""

_in_flight: set[str] = set()
_attempted: set[str] = set()


def described(site: SiteRecord) -> bool:
    return bool(site.summary) and bool(site.language)


def page_brief(site: SiteRecord, facts: PageFacts) -> str:
    head = [
        f"Business name: {site.name}",
        f"Website: {site.domain}",
        f"Title: {facts.title}" if facts.title else "",
        f"Meta description: {facts.meta_description}" if facts.meta_description else "",
        f"Share description: {facts.social_description}" if facts.social_description else "",
        f"H1: {' | '.join(facts.h1)}" if facts.h1 else "",
    ]
    return "\n".join(
        [*(line for line in head if line), "", "Homepage text:", facts.body_text[:PAGE_CHARS]]
    )


def record_changes(site: SiteRecord, answer: dict[str, Any]) -> dict[str, Any]:
    changes: dict[str, Any] = {}
    summary = answer.get("summary").strip() if isinstance(answer.get("summary"), str) else ""
    if not site.summary and summary:
        changes["summary"] = summary
    language = (
        answer.get("language").strip().lower() if isinstance(answer.get("language"), str) else ""
    )
    if not site.language and re.fullmatch(r"[a-z]{2}", language):
        changes["language"] = language
    return changes


async def read_homepage(domain: str) -> PageFacts:
    url = f"https://{domain}/"
    try:
        page = await fetch_public(url)
    except PrivateAddressError:
        raise RuntimeError(
            f"{domain} is a private or local address; Meelu only reads public sites."
        )
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Could not reach {url}: {exc}")
    if page.status >= 400 or not page.text:
        raise RuntimeError(f"{url} answered {page.status}.")
    return extract(page.text, page.final_url)


async def describe_site(user_id: str, site_id: str) -> dict[str, Any]:
    if not site_id or site_id in _in_flight:
        return {"started": False}
    _in_flight.add(site_id)
    _attempted.add(site_id)
    hub.publish(user_id, "summary:start", {"siteId": site_id})
    try:
        async with unit_of_work() as db:
            site = await sites.get(db, user_id, site_id)
            if site is None:
                raise RuntimeError(f"No website {site_id} in this workspace.")
            if described(site):
                hub.publish(
                    user_id, "summary:done", {"siteId": site_id, "ok": True, "skipped": True}
                )
                return {"started": False, "skipped": True}
            api_key = await runner_key_service.workspace_key(db, user_id)
            llm = await resolve_llm(db, user_id, api_key, None, "site_summary", site_id)
        facts = await read_homepage(site.domain)
        text = await messages_judge(llm, SYSTEM, MAX_OUTPUT_TOKENS)(page_brief(site, facts))
        changes = record_changes(site, json_of_text(text))
        if not site.summary and "summary" not in changes:
            raise RuntimeError(
                f"The homepage of {site.domain} says too little to describe the site."
            )
        if changes:
            async with unit_of_work() as db:
                await site_service.update(db, user_id, site_id, SiteUpdateRequest(**changes))
        summary = changes.get("summary", site.summary)
        hub.publish(user_id, "summary:done", {"siteId": site_id, "ok": True, "summary": summary})
        return {"started": True, "summary": summary}
    except Exception as exc:
        error = str(exc)
        if isinstance(exc, (BillingBlockedError, NoCreditsError)):
            hub.publish(user_id, "billing:blocked", {"message": error})
        log.warning("agent_runner.summary_failed", site_id=site_id, error=error)
        hub.publish(user_id, "summary:done", {"siteId": site_id, "ok": False, "error": error})
        return {"started": True, "error": error}
    finally:
        _in_flight.discard(site_id)


def start_describe(user_id: str, site_id: str) -> bool:
    if site_id in _in_flight:
        return False
    asyncio.create_task(describe_site(user_id, site_id))
    return True


async def sweep() -> None:
    async with unit_of_work() as db:
        refs = await sites.list_refs(db)
        owners = await plans_by_user(db, list({ref.user_id for ref in refs}))
        pending = []
        for ref in refs:
            if ref.id in _attempted or not owners[ref.user_id].background_ai:
                continue
            site = await sites.get(db, ref.user_id, ref.id)
            if site is not None and not described(site):
                pending.append(ref)
    for ref in pending:
        await describe_site(ref.user_id, ref.id)
