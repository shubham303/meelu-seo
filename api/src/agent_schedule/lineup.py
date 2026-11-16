from src.agent_schedule.checks import CHECKS as BASE_CHECKS
from src.agent_schedule.checks import Check
from src.agent_schedule.definitions import SEED as BASE_SEED
from src.agent_schedule.definitions import SeedDefinition
from src.agent_schedule.new_agents import (
    content_plan_ideas,
    content_plan_searches,
    link_reclamation,
    map_pack_watch,
    not_in_google,
    page_speed,
    something_broke,
    trust_check,
)

NEW_AGENTS = (
    not_in_google,
    something_broke,
    page_speed,
    trust_check,
    link_reclamation,
    map_pack_watch,
    content_plan_searches,
    content_plan_ideas,
)

SEED: tuple[SeedDefinition, ...] = BASE_SEED + tuple(m.SEED for m in NEW_AGENTS)
CHECKS: dict[str, Check] = {**BASE_CHECKS, **{m.SEED.check: m.check for m in NEW_AGENTS}}
