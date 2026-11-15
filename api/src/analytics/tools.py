from datetime import date
from typing import Annotated

from pydantic import Field

from src.agent.context import require_site
from src.agent.server import tool
from src.analytics.schemas.insights import (
    CHAT_AGENT_KEY,
    InsightArea,
    InsightCreateRequest,
    InsightFact,
    InsightKind,
    InsightSaved,
)
from src.analytics.service import analytics_insight_service
from src.core.database import unit_of_work
from src.core.schemas import TITLE_HINT

DESK = "analytics"

TITLE = Annotated[str, Field(description=f"{TITLE_HINT}; put details in body")]


@tool(writes=True, desk=DESK)
async def save_insight(
    kind: InsightKind,
    area: InsightArea,
    title: TITLE,
    body: str,
    how: str,
    confidence: str,
    metric: str,
    period: str,
    facts: list[InsightFact],
    event: str | None = None,
    event_date: date | None = None,
    agent_key: str = CHAT_AGENT_KEY,
    suggestion_ref: str | None = None,
) -> InsightSaved:
    """Save one finding about this website's data as an insight, in plain words: `body` says
    what happened and why it matters, `how` how it was measured. Confidence must be high or
    moderate. The same kind, area, metric, period and event is never saved twice."""
    ctx = require_site()
    request = InsightCreateRequest(
        agent_key=agent_key,
        kind=kind,
        area=area,
        title=title,
        body=body,
        how=how,
        confidence=confidence,
        metric=metric,
        period=period,
        facts=facts,
        event=event,
        event_date=event_date,
        suggestion_ref=suggestion_ref,
    )
    async with unit_of_work() as db:
        return await analytics_insight_service.save(db, ctx.user_id, ctx.site_id, request)
