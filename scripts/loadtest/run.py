import argparse
import asyncio
import hashlib
import json
import random
import statistics
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import httpx

AGENT_ACTIONS = ["ask-seo", "ask-analytics", "ask-overview", "ask-technical-seo", "ask-internal-links"]
QUESTIONS = [
    "Which pages lost the most clicks in the last 28 days?",
    "What are my top queries and where do they rank?",
    "Summarise how search traffic changed this month.",
    "Which pages have thin content?",
    "Which internal links should I add to my guides?",
]


@dataclass
class Sample:
    name: str
    status: int
    started: float
    seconds: float
    waited: float
    error: str | None = None


@dataclass
class Gate:
    limit: int
    inflight: int = 0
    peak: int = 0
    sem: asyncio.Semaphore = field(init=False)

    def __post_init__(self) -> None:
        self.sem = asyncio.Semaphore(self.limit)


class Run:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.gate = Gate(args.max_inflight)
        self.samples: list[Sample] = []
        self.timeline: list[dict] = []
        self.t0 = time.monotonic()
        self.deadline = self.t0 + args.ramp + args.duration
        self.stop_file = Path(args.stop_file) if args.stop_file else None
        self.active_users = 0

    def stopped(self) -> bool:
        return time.monotonic() >= self.deadline or bool(self.stop_file and self.stop_file.exists())

    async def call(self, client: httpx.AsyncClient, name: str, method: str, path: str, **kw) -> httpx.Response | None:
        queued = time.monotonic()
        async with self.gate.sem:
            self.gate.inflight += 1
            self.gate.peak = max(self.gate.peak, self.gate.inflight)
            started = time.monotonic()
            try:
                res = await client.request(method, path, **kw)
                self.samples.append(Sample(name, res.status_code, started - self.t0, time.monotonic() - started,
                                           started - queued, None if res.status_code < 400 else res.text[:200]))
                return res
            except httpx.HTTPError as exc:
                self.samples.append(Sample(name, 0, started - self.t0, time.monotonic() - started,
                                           started - queued, f"{type(exc).__name__}: {exc}"[:200]))
                return None
            finally:
                self.gate.inflight -= 1

    async def agent_turn(self, client: httpx.AsyncClient, user: "User") -> None:
        queued = time.monotonic()
        body = {"action": user.action, "siteId": user.site_id, "message": random.choice(QUESTIONS),
                "sessionId": user.session_id}
        async with self.gate.sem:
            self.gate.inflight += 1
            self.gate.peak = max(self.gate.peak, self.gate.inflight)
            started = time.monotonic()
            status, error, first = 0, None, None
            tools = 0
            try:
                async with client.stream("POST", "/api/v1/agent/runner/turns", json=body,
                                         timeout=httpx.Timeout(self.args.turn_timeout, connect=20)) as res:
                    status = res.status_code
                    if status >= 400:
                        error = (await res.aread()).decode(errors="replace")[:200]
                    else:
                        done = None
                        async for line in res.aiter_lines():
                            if not line.startswith("data:"):
                                continue
                            event = json.loads(line[5:])
                            kind = event.get("event")
                            if first is None and kind not in ("turn", "session"):
                                first = time.monotonic() - started
                            if kind == "session" and isinstance(event.get("data", {}).get("sessionId"), str):
                                user.session_id = event["data"]["sessionId"]
                            if kind == "tool":
                                tools += 1
                            if kind == "permission" and event.get("data", {}).get("requestId"):
                                asyncio.create_task(client.post(
                                    f"/api/v1/agent/runner/permissions/{event['data']['requestId']}",
                                    json={"decision": "deny"}))
                            if kind == "done":
                                done = event.get("data") or {}
                                break
                        if done is None:
                            error = "stream ended without done"
                        elif not done.get("ok"):
                            error = str(done.get("error"))[:200]
            except httpx.HTTPError as exc:
                error = f"{type(exc).__name__}: {exc}"[:200]
            finally:
                self.gate.inflight -= 1
            seconds = time.monotonic() - started
            self.samples.append(Sample("agent turn", status if not error or status >= 400 else 599,
                                       started - self.t0, seconds, started - queued, error))
            if first is not None:
                self.samples.append(Sample("agent first event", status, started - self.t0, first, 0.0))

    async def sample_timeline(self) -> None:
        while not self.stopped():
            await asyncio.sleep(10)
            now = time.monotonic() - self.t0
            window = [s for s in self.samples if now - 10 <= s.started < now]
            self.timeline.append({
                "t": round(now), "users": self.active_users, "inflight": self.gate.inflight,
                "requests": len(window), "errors": sum(1 for s in window if s.status == 0 or s.status >= 400),
                "p95_ms": round(pct([s.seconds for s in window if s.name != "agent turn"], 95) * 1000),
            })
            print(json.dumps(self.timeline[-1]), flush=True)


@dataclass
class User:
    index: int
    key: str
    site_id: str
    agent: bool
    action: str
    session_id: str | None = None
    page_ids: list[str] = field(default_factory=list)


def pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round(p / 100 * (len(ordered) - 1))))
    return ordered[k]


async def home(run: Run, c: httpx.AsyncClient, u: User) -> None:
    await asyncio.gather(
        run.call(c, "GET /sites", "GET", "/api/v1/sites"),
        run.call(c, "GET /stats", "GET", "/api/v1/stats"),
        run.call(c, "GET /credits", "GET", "/api/v1/credits"),
        run.call(c, "GET /site", "GET", "/api/v1/site"),
    )


async def search(run: Run, c: httpx.AsyncClient, u: User) -> None:
    await asyncio.gather(
        run.call(c, "GET /site/search-data", "GET", "/api/v1/site/search-data"),
        run.call(c, "GET /site/search-data/queries", "GET", "/api/v1/site/search-data/queries"),
        run.call(c, "GET /site/search-data/series", "GET", "/api/v1/site/search-data/series"),
    )
    await run.call(c, "GET /site/search-data/changes", "GET", "/api/v1/site/search-data/changes")
    await run.call(c, "GET /site/search-data/pages", "GET", "/api/v1/site/search-data/pages")


async def pages(run: Run, c: httpx.AsyncClient, u: User) -> None:
    res = await run.call(c, "GET /site/pages", "GET", "/api/v1/site/pages", params={"limit": 50})
    if res is not None and res.status_code == 200:
        u.page_ids = [p["id"] for p in res.json().get("data", []) if isinstance(p, dict) and p.get("id")]
    await asyncio.gather(
        run.call(c, "GET /site/pages/stats", "GET", "/api/v1/site/pages/stats"),
        run.call(c, "POST /site/pages/search", "POST", "/api/v1/site/pages/search",
                 json={"text": random.choice(["guide", "search topic", "ranking"]), "limit": 20}),
    )
    if u.page_ids:
        await run.call(c, "GET /site/pages/{id}", "GET", f"/api/v1/site/pages/{random.choice(u.page_ids)}")


async def technical(run: Run, c: httpx.AsyncClient, u: User) -> None:
    await asyncio.gather(
        run.call(c, "GET /site/technical-seo/runs", "GET", "/api/v1/site/technical-seo/runs"),
        run.call(c, "GET /site/pages/discovery", "GET", "/api/v1/site/pages/discovery"),
    )


async def notes(run: Run, c: httpx.AsyncClient, u: User) -> None:
    await run.call(c, "GET /notes", "GET", "/api/v1/notes")
    if random.random() < 0.3:
        await run.call(c, "POST /notes", "POST", "/api/v1/notes", json={"note": f"load test note {time.time()}"})


async def tasks(run: Run, c: httpx.AsyncClient, u: User) -> None:
    await asyncio.gather(
        run.call(c, "GET /agent/tasks", "GET", "/api/v1/agent/tasks", params={"siteId": u.site_id}),
        run.call(c, "GET /llm/models", "GET", "/api/v1/llm/models"),
        run.call(c, "GET /llm/calls", "GET", "/api/v1/llm/calls"),
    )


async def seo(run: Run, c: httpx.AsyncClient, u: User) -> None:
    await asyncio.gather(
        run.call(c, "GET /site/seo/competitors", "GET", "/api/v1/site/seo/competitors"),
        run.call(c, "GET /site/seo/tracked", "GET", "/api/v1/site/seo/tracked"),
        run.call(c, "GET /providers/calls", "GET", "/api/v1/providers/calls"),
    )


SCENARIOS = [(home, 20), (search, 22), (pages, 14), (technical, 8), (notes, 8), (tasks, 6), (seo, 8)]


async def user_loop(run: Run, u: User, delay: float) -> None:
    await asyncio.sleep(delay)
    headers = {"x-api-key": u.key, "x-meelu-site": u.site_id, "user-agent": "meelu-loadtest/1"}
    limits = httpx.Limits(max_connections=6, max_keepalive_connections=6)
    async with httpx.AsyncClient(base_url=run.args.base, headers=headers, timeout=60, limits=limits, http2=False) as c:
        run.active_users += 1
        await home(run, c, u)
        while not run.stopped():
            if u.agent and random.random() < run.args.agent_rate:
                await run.agent_turn(c, u)
            else:
                fn = random.choices([s for s, _ in SCENARIOS], weights=[w for _, w in SCENARIOS])[0]
                await fn(run, c, u)
            await asyncio.sleep(random.uniform(run.args.think_min, run.args.think_max))
        run.active_users -= 1


def report(run: Run) -> dict:
    by = defaultdict(list)
    for s in run.samples:
        by[s.name].append(s)
    rows = []
    for name, group in sorted(by.items(), key=lambda kv: -len(kv[1])):
        secs = [s.seconds for s in group]
        errs = [s for s in group if s.status == 0 or s.status >= 400]
        rows.append({
            "endpoint": name, "count": len(group), "errors": len(errs),
            "p50_ms": round(pct(secs, 50) * 1000), "p95_ms": round(pct(secs, 95) * 1000),
            "p99_ms": round(pct(secs, 99) * 1000), "max_ms": round(max(secs) * 1000),
            "codes": dict(sorted(defaultdict(int, {str(k): sum(1 for s in group if s.status == k)
                                                   for k in {s.status for s in group}}).items())),
            "sample_errors": list(dict.fromkeys(e.error for e in errs if e.error))[:3],
        })
    real = [s for s in run.samples if s.name != "agent first event"]
    elapsed = max(time.monotonic() - run.t0, 1)
    waits = [s.waited for s in real]
    return {
        "base": run.args.base, "users": run.args.users, "max_inflight": run.args.max_inflight,
        "elapsed_s": round(elapsed), "requests": len(real),
        "errors": sum(1 for s in real if s.status == 0 or s.status >= 400),
        "rps": round(len(real) / elapsed, 2), "peak_inflight": run.gate.peak,
        "queue_wait_p95_ms": round(pct(waits, 95) * 1000),
        "api_p50_ms": round(pct([s.seconds for s in real if s.name != "agent turn"], 50) * 1000),
        "api_p95_ms": round(pct([s.seconds for s in real if s.name != "agent turn"], 95) * 1000),
        "endpoints": rows, "timeline": run.timeline,
    }


async def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--base", default="https://test-ui.meelu.tech")
    p.add_argument("--users", type=int, default=100)
    p.add_argument("--max-inflight", type=int, default=50)
    p.add_argument("--duration", type=float, default=600)
    p.add_argument("--ramp", type=float, default=60)
    p.add_argument("--think-min", type=float, default=0.5)
    p.add_argument("--think-max", type=float, default=4.0)
    p.add_argument("--agent-users", type=int, default=0)
    p.add_argument("--agent-rate", type=float, default=0.35)
    p.add_argument("--turn-timeout", type=float, default=300)
    p.add_argument("--salt", required=True)
    p.add_argument("--stop-file")
    p.add_argument("--out", required=True)
    args = p.parse_args()

    run = Run(args)
    users = []
    for i in range(1, args.users + 1):
        raw = "meelu_" + hashlib.sha256(f"loadtest-{i}-{args.salt}".encode()).hexdigest()
        users.append(User(i, raw, f"site_lt{i:06d}", i <= args.agent_users, random.choice(AGENT_ACTIONS)))
    ticker = asyncio.create_task(run.sample_timeline())
    await asyncio.gather(*(user_loop(run, u, args.ramp * (u.index - 1) / args.users) for u in users))
    ticker.cancel()
    result = report(run)
    Path(args.out).write_text(json.dumps(result, indent=2))
    print(json.dumps({k: v for k, v in result.items() if k not in ("endpoints", "timeline")}, indent=2))
    for row in result["endpoints"]:
        print(f'{row["endpoint"]:<36} n={row["count"]:<6} err={row["errors"]:<4} p50={row["p50_ms"]:<6} '
              f'p95={row["p95_ms"]:<6} p99={row["p99_ms"]:<6} max={row["max_ms"]:<6} {row["codes"]}')


if __name__ == "__main__":
    asyncio.run(main())
