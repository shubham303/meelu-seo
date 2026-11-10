import asyncio
import json
import os
import random
import string
import time
import uuid
from datetime import date, timedelta
from typing import Any

from aiohttp import web

MIN_DELAY = float(os.environ.get("MOCK_MIN_DELAY", "1"))
MAX_DELAY = float(os.environ.get("MOCK_MAX_DELAY", "5"))
TOOL_USE_RATE = float(os.environ.get("MOCK_TOOL_USE_RATE", "0.6"))
MAX_TOOL_ROUNDS = int(os.environ.get("MOCK_MAX_TOOL_ROUNDS", "3"))

WORDS = (
    "search traffic page ranking keyword content audit crawl link internal title "
    "meta description impressions clicks position query growth drop signal pillar "
    "cluster intent backlink domain authority render mobile desktop schema canonical"
).split()

DOMAINS = [
    "example.com", "acme.io", "contoso.net", "northwind.co", "globex.dev",
    "initech.org", "umbrella.app", "hooli.tech", "stark.store", "wayne.blog",
]

SAFE_SQL = [
    "select count(*) as pages from site_pages",
    "select url, title, word_count from site_pages order by inlinks desc limit 20",
    "select query, sum(clicks) clicks, sum(impressions) impressions from site_search_daily "
    "group by query order by clicks desc limit 25",
    "select day, sum(clicks) clicks from site_search_daily group by day order by day desc limit 30",
    "select page, avg(position) pos from site_search_daily group by page order by pos limit 20",
    "select depth, count(*) from site_pages group by depth order by depth",
]

READ_HINTS = ("sql", "list", "get", "read", "search", "find", "overview", "summary", "stats", "guide")
SKIPPED_TOOLS = ("add_desk", "remove_desk", "Task", "Agent", "TodoWrite")

stats: dict[str, int] = {}


def count(name: str) -> None:
    stats[name] = stats.get(name, 0) + 1


async def pause() -> None:
    await asyncio.sleep(random.uniform(MIN_DELAY, MAX_DELAY))


def words(n: int) -> str:
    return " ".join(random.choice(WORDS) for _ in range(n))


def keyword() -> str:
    return words(random.randint(2, 4))


def rid(prefix: str = "") -> str:
    return prefix + "".join(random.choices(string.ascii_lowercase + string.digits, k=16))


def url(domain: str | None = None) -> str:
    return f"https://{domain or random.choice(DOMAINS)}/{'-'.join(keyword().split())}"


def monthly() -> list[dict]:
    today = date.today().replace(day=1)
    out = []
    for i in range(12):
        month = (today - timedelta(days=31 * i)).replace(day=1)
        out.append({"year": month.year, "month": month.month, "search_volume": random.randint(10, 9000)})
    return out


def keyword_info() -> dict:
    return {
        "search_volume": random.randint(10, 20000),
        "cpc": round(random.uniform(0.1, 12), 2),
        "competition": round(random.random(), 2),
        "competition_level": random.choice(["LOW", "MEDIUM", "HIGH"]),
        "monthly_searches": monthly(),
        "last_updated_time": "2026-11-01 00:00:00 +00:00",
    }


def keyword_item(kw: str | None = None) -> dict:
    kw = kw or keyword()
    return {
        "keyword": kw,
        "location_code": 2840,
        "language_code": "en",
        "keyword_info": keyword_info(),
        "clickstream_keyword_info": {"search_volume": random.randint(10, 9000)},
        "keyword_properties": {
            "keyword_difficulty": random.randint(0, 100),
            "core_keyword": None,
            "detected_language": "en",
        },
        "search_intent_info": {
            "main_intent": random.choice(["informational", "commercial", "transactional", "navigational"])
        },
        "avg_backlinks_info": {"backlinks": random.randint(0, 900), "referring_domains": random.randint(0, 200)},
    }


def organic(rank: int, domain: str | None = None) -> dict:
    domain = domain or random.choice(DOMAINS)
    return {
        "type": "organic",
        "rank_group": rank,
        "rank_absolute": rank,
        "domain": domain,
        "url": url(domain),
        "title": words(6).title(),
        "description": words(20),
        "breadcrumb": f"https://{domain} › {random.choice(WORDS)}",
        "website_name": domain.split(".")[0].title(),
        "is_featured_snippet": rank == 1 and random.random() < 0.2,
        "is_video": False,
        "etv": round(random.uniform(0, 400), 2),
        "main_domain_rank": random.randint(1, 1000),
        "highlighted": [random.choice(WORDS)],
    }


def serp(task: dict) -> dict:
    depth = min(int(task.get("depth") or 10), 100)
    items = [organic(i + 1) for i in range(depth)]
    if task.get("load_async_ai_overview") and random.random() < 0.6:
        items.insert(0, {
            "type": "ai_overview",
            "items": [{"type": "ai_overview_element", "markdown": words(40),
                       "references": [{"type": "ai_overview_reference", "url": url(), "title": words(5)}]}],
            "references": [{"url": url(), "title": words(5)} for _ in range(3)],
        })
    return {"keyword": task.get("keyword"), "type": "organic", "datetime": time.strftime("%Y-%m-%d %H:%M:%S +00:00"),
            "items_count": len(items), "items": items}


def ranked(task: dict) -> dict:
    target = task.get("target") or random.choice(DOMAINS)
    n = min(int(task.get("limit") or 100), 300)
    items = []
    for _ in range(n):
        kw = keyword_item()
        serp_item = organic(random.randint(1, 60), target)
        items.append({"keyword_data": kw, "ranked_serp_element": {"serp_item": serp_item}})
    return {"target": target, "total_count": n, "items_count": n, "items": items}


def trends(task: dict) -> dict:
    keywords = task.get("keywords") or [keyword()]
    data = []
    start = date.today() - timedelta(weeks=52)
    for w in range(52):
        day = start + timedelta(weeks=w)
        data.append({"date_from": day.isoformat(), "date_to": (day + timedelta(days=6)).isoformat(),
                     "values": [random.randint(0, 100) for _ in keywords]})
    return {"keywords": keywords, "items": [{"type": "google_trends_graph", "keywords": keywords, "data": data}]}


def backlink() -> dict:
    domain = random.choice(DOMAINS)
    return {
        "type": "backlink", "domain_from": domain, "url_from": url(domain), "url_to": url(),
        "anchor": words(3), "dofollow": random.random() < 0.7, "rank": random.randint(0, 1000),
        "domain_from_rank": random.randint(0, 1000), "page_from_rank": random.randint(0, 1000),
        "domain_from_country": "US", "domain_from_is_ip": False, "domain_from_platform_type": ["blogs"],
        "page_from_external_links": random.randint(1, 80), "page_from_language": "en",
        "page_from_status_code": 200, "page_from_title": words(6), "semantic_location": "article",
        "first_seen": "2025-06-01 00:00:00 +00:00", "last_seen": "2026-11-01 00:00:00 +00:00",
        "is_broken": False, "is_lost": False, "item_type": "anchor", "attributes": None,
        "backlink_spam_score": random.randint(0, 60), "group_count": 1,
    }


def lighthouse(task: dict) -> dict:
    cats = {c: {"id": c, "title": c.title(), "score": round(random.uniform(0.3, 1), 2)}
            for c in ["performance", "accessibility", "best-practices", "seo"]}
    audits = {
        name: {"id": name, "score": round(random.random(), 2), "numericValue": random.uniform(100, 6000),
               "displayValue": f"{random.uniform(0.5, 6):.1f} s"}
        for name in ["first-contentful-paint", "largest-contentful-paint", "total-blocking-time",
                     "cumulative-layout-shift", "speed-index", "interactive"]
    }
    return {"requestedUrl": task.get("url"), "finalUrl": task.get("url"), "categories": cats, "audits": audits}


def llm_answer(task: dict) -> dict:
    return {
        "model_name": task.get("model_name") or "mock-model",
        "items": [{"type": "message", "sections": [{
            "type": "text", "text": words(80),
            "annotations": [{"url": url(), "title": words(5)} for _ in range(random.randint(1, 5))],
        }]}],
    }


def llm_mentions(task: dict) -> dict:
    n = min(int(task.get("limit") or 50), 100)
    return {"items": [{
        "question": words(8) + "?", "ai_search_volume": random.randint(0, 5000),
        "sources": [{"url": url()} for _ in range(3)],
        "brand_entities": [{"title": random.choice(DOMAINS).split(".")[0].title()} for _ in range(2)],
        "first_response_at": "2026-08-01 00:00:00 +00:00", "last_response_at": "2026-11-01 00:00:00 +00:00",
    } for _ in range(n)]}


def dataforseo_result(path: str, task: dict) -> list[dict]:
    if path.endswith("/keyword_overview/live"):
        return [{"items": [keyword_item(k) for k in task.get("keywords") or []]}]
    if path.endswith(("/keyword_ideas/live", "/keyword_suggestions/live")):
        n = min(int(task.get("limit") or 50), 300)
        return [{"items": [keyword_item() for _ in range(n)]}]
    if path.endswith("/related_keywords/live"):
        n = min(int(task.get("limit") or 50), 300)
        return [{"items": [{"depth": 1, "keyword_data": keyword_item()} for _ in range(n)]}]
    if path.endswith("/ranked_keywords/live"):
        return [ranked(task)]
    if path.endswith("/organic/live/advanced"):
        return [serp(task)]
    if path.endswith("/autocomplete/live/advanced"):
        seed = task.get("keyword") or keyword()
        return [{"keyword": seed, "items": [{"type": "autocomplete", "suggestion": f"{seed} {random.choice(WORDS)}"}
                                            for _ in range(10)]}]
    if path.endswith("/google_trends/explore/live"):
        return [trends(task)]
    if path.endswith("/bulk_pages_summary/live"):
        return [{"items": [{"url": t, "backlinks": random.randint(0, 500), "referring_domains": random.randint(0, 80),
                            "rank": random.randint(0, 1000)} for t in task.get("targets") or []]}]
    if path.endswith("/backlinks/backlinks/live"):
        n = min(int(task.get("limit") or 100), 300)
        return [{"target": task.get("target"), "total_count": n, "items": [backlink() for _ in range(n)]}]
    if path.endswith("/bulk_ranks/live"):
        return [{"items": [{"target": t, "rank": random.randint(0, 1000)} for t in task.get("targets") or []]}]
    if path.endswith("/bulk_spam_score/live"):
        return [{"items": [{"target": t, "spam_score": random.randint(0, 60)} for t in task.get("targets") or []]}]
    if path.endswith("/historical_serps/live"):
        snaps = []
        for m in range(6):
            day = date.today() - timedelta(days=30 * m)
            snaps.append({"datetime": f"{day.isoformat()} 00:00:00 +00:00",
                          "items": [organic(i + 1) for i in range(20)]})
        return [{"items": snaps}]
    if path.endswith("/relevant_pages/live"):
        n = min(int(task.get("limit") or 50), 200)
        target = task.get("target") or random.choice(DOMAINS)
        return [{"items": [{"page_address": url(target), "metrics": {"organic": {
            "etv": round(random.uniform(0, 900), 2), "count": random.randint(1, 400),
            "pos_1": random.randint(0, 5), "pos_2_3": random.randint(0, 10)}}} for _ in range(n)]}]
    if path.endswith("/lighthouse/live/json"):
        return [lighthouse(task)]
    if path.endswith("/llm_mentions/search/live"):
        return [llm_mentions(task)]
    if path.endswith("/llm_responses/live"):
        return [llm_answer(task)]
    return [{"items": []}]


async def dataforseo_post(request: web.Request) -> web.Response:
    count("dataforseo")
    path = "/" + request.match_info["path"]
    tasks = await request.json()
    await pause()
    cost = round(random.uniform(0.001, 0.02), 4)
    envelope = {
        "version": "0.1.mock", "status_code": 20000, "status_message": "Ok.", "time": "0.1 sec.",
        "cost": cost, "tasks_count": len(tasks), "tasks_error": 0,
        "tasks": [{
            "id": str(uuid.uuid4()), "status_code": 20000, "status_message": "Ok.", "cost": cost / max(len(tasks), 1),
            "result_count": 1, "path": path.strip("/").split("/"), "data": task,
            "result": dataforseo_result(path, task),
        } for task in tasks],
    }
    return web.json_response(envelope)


async def dataforseo_get(request: web.Request) -> web.Response:
    count("dataforseo")
    path = request.match_info["path"]
    if path.endswith("llm_responses/models"):
        platform = path.split("/")[-3]
        names = ["gpt-6-luna"] if platform == "chat_gpt" else ["claude-haiku-5-5"]
        return web.json_response({"status_code": 20000, "tasks": [{"status_code": 20000, "result": [
            {"model_name": n, "web_search_supported": True} for n in names]}]})
    return web.json_response({"status_code": 20000, "tasks": [{"status_code": 20000, "result": []}]})


MODELS = [
    ("anthropic/claude-haiku-5.5", "Anthropic: Claude Haiku 5.5", 0.000001, 0.000005),
    ("anthropic/claude-sonnet-5.5", "Anthropic: Claude Sonnet 5.5", 0.000003, 0.000015),
    ("deepseek/deepseek-v4-flash", "DeepSeek: V4 Flash", 0.0000002, 0.0000008),
    ("deepseek/deepseek-v4.1-flash", "DeepSeek: V4.1 Flash", 0.0000002, 0.0000008),
    ("openai/gpt-6-luna", "OpenAI: GPT-6 Luna", 0.000001, 0.000004),
]


async def openrouter_models(request: web.Request) -> web.Response:
    count("openrouter.models")
    return web.json_response({"data": [{
        "id": mid, "name": name, "context_length": 200000,
        "pricing": {"prompt": str(inp), "completion": str(out)},
        "supported_parameters": ["tools", "tool_choice", "response_format", "structured_outputs"],
    } for mid, name, inp, out in MODELS]})


async def openrouter_generation(request: web.Request) -> web.Response:
    return web.json_response({"data": {"id": request.query.get("id"), "total_cost": 0.0002}})


def fake_value(schema: Any, depth: int = 0) -> Any:
    if not isinstance(schema, dict):
        return None
    if "enum" in schema and schema["enum"]:
        return random.choice(schema["enum"])
    if "const" in schema:
        return schema["const"]
    for key in ("anyOf", "oneOf"):
        if schema.get(key):
            options = [o for o in schema[key] if (o or {}).get("type") != "null"] or schema[key]
            return fake_value(random.choice(options), depth)
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((k for k in kind if k != "null"), "string")
    if kind == "object" or "properties" in schema:
        props = schema.get("properties") or {}
        required = schema.get("required") or list(props)
        return {k: fake_value(props[k], depth + 1) for k in props if k in required or random.random() < 0.3}
    if kind == "array":
        if depth > 3:
            return []
        return [fake_value(schema.get("items") or {"type": "string"}, depth + 1) for _ in range(random.randint(1, 3))]
    if kind == "integer":
        lo = schema.get("minimum", 1)
        hi = schema.get("maximum", max(lo, 1) + 20)
        return random.randint(int(lo), int(hi))
    if kind == "number":
        lo = schema.get("minimum", 0)
        hi = schema.get("maximum", 1)
        return round(random.uniform(lo, hi), 3)
    if kind == "boolean":
        return random.random() < 0.5
    return words(random.randint(3, 10))


async def openrouter_chat(request: web.Request) -> web.Response:
    count("openrouter.chat")
    body = await request.json()
    await pause()
    schema = (((body.get("response_format") or {}).get("json_schema") or {}).get("schema")) or {"type": "object"}
    content = json.dumps(fake_value(schema))
    return web.json_response({
        "id": rid("gen-"), "model": body.get("model"), "object": "chat.completion",
        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": content}}],
        "usage": {"prompt_tokens": 800, "completion_tokens": 120, "total_tokens": 920, "cost": 0.0003},
    })


def tool_rounds(messages: list[dict]) -> int:
    rounds = 0
    for message in messages:
        content = message.get("content")
        if isinstance(content, list) and any((b or {}).get("type") == "tool_result" for b in content):
            rounds += 1
    return rounds


def pick_tool(tools: list[dict]) -> dict | None:
    usable = [t for t in tools if t.get("name") and not any(s in t["name"] for s in SKIPPED_TOOLS)]
    sql = [t for t in usable if t["name"].endswith("run_sql")]
    reads = [t for t in usable if any(h in t["name"].lower() for h in READ_HINTS) and t not in sql]
    if sql and random.random() < 0.6:
        return sql[0]
    if reads:
        return random.choice(reads)
    return random.choice(usable) if usable else None


def tool_input(tool: dict) -> dict:
    if tool["name"].endswith("run_sql"):
        return {"query": random.choice(SAFE_SQL), "limit": 50}
    value = fake_value(tool.get("input_schema") or {"type": "object"})
    return value if isinstance(value, dict) else {}


def plan_reply(body: dict) -> list[dict]:
    tools = body.get("tools") or []
    messages = body.get("messages") or []
    if tools and tool_rounds(messages) < MAX_TOOL_ROUNDS and random.random() < TOOL_USE_RATE:
        tool = pick_tool(tools)
        if tool:
            return [
                {"type": "text", "text": f"Let me look at the data first. {words(8)}."},
                {"type": "tool_use", "id": rid("toolu_"), "name": tool["name"], "input": tool_input(tool)},
            ]
    paragraphs = [words(random.randint(25, 60)).capitalize() + "." for _ in range(random.randint(1, 4))]
    return [{"type": "text", "text": "\n\n".join(paragraphs)}]


def usage_of(blocks: list[dict]) -> dict:
    out = sum(len(json.dumps(b)) // 4 for b in blocks) + 5
    return {"input_tokens": random.randint(2000, 9000), "output_tokens": out,
            "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0, "cost": 0.0005}


def sse(event: str, data: dict) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n".encode()


async def anthropic_messages(request: web.Request) -> web.StreamResponse:
    body = await request.json()
    count("openrouter.messages")
    blocks = plan_reply(body)
    stop = "tool_use" if any(b["type"] == "tool_use" for b in blocks) else "end_turn"
    print(json.dumps({"messages": len(body.get("messages") or []), "tools": len(body.get("tools") or []),
                      "stream": bool(body.get("stream")), "stop": stop,
                      "tool": next((b["name"] for b in blocks if b["type"] == "tool_use"), None)}), flush=True)
    usage = usage_of(blocks)
    message_id = rid("msg_")
    model = body.get("model") or "anthropic/claude-haiku-5.5"
    await pause()
    if not body.get("stream"):
        return web.json_response({
            "id": message_id, "type": "message", "role": "assistant", "model": model,
            "content": blocks, "stop_reason": stop, "stop_sequence": None, "usage": usage,
        })
    response = web.StreamResponse(headers={"content-type": "text/event-stream", "cache-control": "no-cache"})
    await response.prepare(request)
    await response.write(sse("message_start", {"type": "message_start", "message": {
        "id": message_id, "type": "message", "role": "assistant", "model": model, "content": [],
        "stop_reason": None, "stop_sequence": None,
        "usage": {"input_tokens": usage["input_tokens"], "output_tokens": 1,
                  "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}))
    for index, block in enumerate(blocks):
        if block["type"] == "text":
            await response.write(sse("content_block_start", {"type": "content_block_start", "index": index,
                                                             "content_block": {"type": "text", "text": ""}}))
            text = block["text"]
            for i in range(0, len(text), 40):
                await response.write(sse("content_block_delta", {"type": "content_block_delta", "index": index,
                                                                 "delta": {"type": "text_delta", "text": text[i:i + 40]}}))
                await asyncio.sleep(0.02)
        else:
            await response.write(sse("content_block_start", {"type": "content_block_start", "index": index,
                                                             "content_block": {"type": "tool_use", "id": block["id"],
                                                                               "name": block["name"], "input": {}}}))
            await response.write(sse("content_block_delta", {"type": "content_block_delta", "index": index,
                                                             "delta": {"type": "input_json_delta",
                                                                       "partial_json": json.dumps(block["input"])}}))
        await response.write(sse("content_block_stop", {"type": "content_block_stop", "index": index}))
    await response.write(sse("message_delta", {"type": "message_delta",
                                               "delta": {"stop_reason": stop, "stop_sequence": None},
                                               "usage": {"output_tokens": usage["output_tokens"], "cost": usage["cost"]}}))
    await response.write(sse("message_stop", {"type": "message_stop"}))
    await response.write_eof()
    return response


async def count_tokens(request: web.Request) -> web.Response:
    return web.json_response({"input_tokens": random.randint(2000, 9000)})


async def parallel_search(request: web.Request) -> web.Response:
    count("parallel")
    body = await request.json()
    await pause()
    return web.json_response({
        "search_id": rid("search_"),
        "results": [{"url": url(), "title": words(6).title(), "excerpts": [words(40)],
                     "publish_date": "2026-10-01"} for _ in range(int(body.get("max_results") or 8))],
        "usage": [{"name": "sku_search", "count": 1}],
    })


async def health(request: web.Request) -> web.Response:
    return web.json_response({"ok": True, "calls": stats})


def build() -> web.Application:
    app = web.Application(client_max_size=64 * 1024**2)
    app.router.add_get("/health", health)
    app.router.add_post("/dataforseo/{path:.*}", dataforseo_post)
    app.router.add_get("/dataforseo/{path:.*}", dataforseo_get)
    app.router.add_get("/openrouter/v1/models", openrouter_models)
    app.router.add_get("/openrouter/v1/generation", openrouter_generation)
    app.router.add_post("/openrouter/v1/chat/completions", openrouter_chat)
    app.router.add_post("/openrouter/v1/messages", anthropic_messages)
    app.router.add_post("/openrouter/v1/messages/count_tokens", count_tokens)
    app.router.add_post("/parallel/{path:.*}", parallel_search)
    return app


if __name__ == "__main__":
    web.run_app(build(), host="0.0.0.0", port=int(os.environ.get("PORT", "8099")))
