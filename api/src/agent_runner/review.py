import asyncio
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from src.agent_runner.api_client import meelu_api
from src.agent_runner.llm import BillingBlockedError, Judge

REVIEW_SERVER = "review"
CONCURRENCY = 4


@dataclass(frozen=True)
class Pipeline:
    description: str
    inputs: str
    verdicts: str
    fields: tuple[str, ...]


PIPELINES: dict[str, Pipeline] = {
    "review_link_suggestions": Pipeline(
        description=(
            "Read every screening_approved link suggestion of a job one by one against your prompt "
            "and settle each: review_approved (writing the title and the plain explanation the "
            "user reads) shows it to the user, review_rejected hides it. Run it after screening and "
            "before ranking. It returns counts, never the suggestions."
        ),
        inputs="/site/structure/link-suggestions/review-inputs",
        verdicts="/site/structure/link-suggestions/verdicts",
        fields=("title", "suggestion"),
    ),
    "review_pillar_suggestions": Pipeline(
        description=(
            "Read every screening_approved pillar suggestion of a job one by one against your prompt "
            "and settle each: review_approved (writing the page title and the brief the user acts on) "
            "shows it to the user, review_rejected hides it. Run it after screening and before "
            "ranking. It returns counts, never the suggestions."
        ),
        inputs="/site/structure/pillar-suggestions/review-inputs",
        verdicts="/site/structure/pillar-suggestions/verdicts",
        fields=("title", "suggestion"),
    ),
}

INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "job_id": {"type": "string", "description": "Job whose drafts to review"},
        "prompt": {
            "type": "string",
            "description": "The strategy the run is following, as the user wrote it",
        },
        "ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Only these suggestion ids",
        },
        "limit": {"type": "integer", "minimum": 1, "description": "Most rows to read"},
    },
    "required": ["job_id", "prompt"],
}

Progress = Callable[[dict[str, Any]], None]


@dataclass
class ReviewContext:
    api_key: str
    site_id: str | None
    judge: Judge
    progress: Progress


def parse_verdict(text: str) -> dict[str, Any] | None:
    body = text
    if "```" in text:
        inner = text.split("```", 2)
        if len(inner) >= 2:
            body = inner[1].removeprefix("json")
    start, end = body.find("{"), body.rfind("}")
    if start == -1 or end <= start:
        return None
    try:
        parsed = json.loads(body[start : end + 1])
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


async def judge_one(
    instructions: str, schema: Any, item: dict[str, Any], judge: Judge
) -> dict[str, Any] | None:
    prompt = "\n".join(
        [
            instructions,
            "",
            "The item to judge, as JSON:",
            json.dumps(item.get("state")),
            "",
            f"Answer with one JSON object and nothing else, matching this schema: {json.dumps(schema)}",
        ]
    )
    return parse_verdict(await judge(prompt) or "")


def summarise(name: str, judged: int, result: Any, reasons: list[str], error: str | None) -> str:
    lines = [f"{name}: {json.dumps(result)}", f"{judged} judged."]
    if error:
        lines.append(f"The model call failed at least once: {error}")
    if reasons:
        lines.append("Sample reasons:")
        lines.extend(f"- {r}" for r in reasons[:3])
    return "\n".join(lines)


async def run_pipeline(
    name: str, pipeline: Pipeline, args: dict[str, Any], ctx: ReviewContext
) -> str:
    batch = await meelu_api(
        pipeline.inputs,
        ctx.api_key,
        site_id=ctx.site_id,
        method="POST",
        body={
            "prompt": args.get("prompt", ""),
            "jobId": args.get("job_id"),
            "ids": args.get("ids"),
            **({"limit": args["limit"]} if args.get("limit") else {}),
        },
    )
    items: list[dict[str, Any]] = batch.get("items") or []
    if not items:
        return summarise(name, 0, {"reviewed": 0}, [], None)
    total = len(items)
    ctx.progress({"tool": name, "done": 0, "total": total})
    gate = asyncio.Semaphore(CONCURRENCY)
    settled = 0

    async def run(item: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any] | None, str | None]:
        nonlocal settled
        async with gate:
            try:
                answer = await judge_one(batch["instructions"], batch["schema"], item, ctx.judge)
                error = None
            except BillingBlockedError:
                raise
            except Exception as exc:
                answer, error = None, str(exc)
        settled += 1
        ctx.progress({"tool": name, "done": settled, "total": total})
        return item, answer, error

    answers = await asyncio.gather(*(run(item) for item in items))
    verdicts: list[dict[str, Any]] = []
    reasons: list[str] = []
    for item, answer, _ in answers:
        if not answer or not answer.get("verdict"):
            continue
        verdict = {"id": item["id"], "verdict": str(answer["verdict"])}
        for key in pipeline.fields:
            if isinstance(answer.get(key), str):
                verdict[key] = answer[key]
        verdicts.append(verdict)
        if isinstance(answer.get("reason"), str):
            reasons.append(answer["reason"])
    result = await meelu_api(
        pipeline.verdicts,
        ctx.api_key,
        site_id=ctx.site_id,
        method="POST",
        body={"verdicts": verdicts},
    )
    unanswered = total - len(verdicts)
    if unanswered > 0 and isinstance(result, dict):
        result["failed"] = (result.get("failed") or 0) + unanswered
    error = next((e for _, _, e in answers if e), None)
    return summarise(name, total, result, reasons, error)


def review_server(names: list[str], ctx: ReviewContext) -> tuple[Any, set[str]] | None:
    wanted = [n for n in names if n in PIPELINES]
    if not wanted:
        return None

    def make(name: str) -> Any:
        async def handler(args: dict[str, Any]) -> dict[str, Any]:
            text = await run_pipeline(name, PIPELINES[name], args, ctx)
            return {"content": [{"type": "text", "text": text}]}

        return tool(name, PIPELINES[name].description, INPUT_SCHEMA)(handler)

    server = create_sdk_mcp_server(REVIEW_SERVER, tools=[make(n) for n in wanted])
    return server, set(wanted)
