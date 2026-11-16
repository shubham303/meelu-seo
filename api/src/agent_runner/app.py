import contextlib

from fastapi import FastAPI
from starlette.responses import JSONResponse

from src.agent_runner import cron as runner_cron
from src.agent_runner.live_endpoints import router as live_router
from src.agent_runner.session import registry
from src.agent_schedule.service import agent_schedule_service
from src.core import scheduler
from src.core.csrf import CsrfMiddleware
from src.core.database import unit_of_work
from src.core.envelope import install_envelope
from src.core.logging import (
    RequestLoggingMiddleware,
    configure_error_reporting,
    configure_logging,
    get_logger,
)
from src.providers.errors import NoCreditsError
from src.settings import settings

configure_logging()
configure_error_reporting()
log = get_logger()


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    settings.agent_runner_data_dir.mkdir(parents=True, exist_ok=True)
    async with unit_of_work() as db:
        await agent_schedule_service.ensure_seeded(db)
        requeued = await agent_schedule_service.requeue_interrupted(db)
    if requeued:
        log.info("agent_schedule.requeued_after_restart", runs=requeued)
    runner_cron.register(scheduler.scheduler)
    async with scheduler.running():
        try:
            yield
        finally:
            await registry.close_all()


app = FastAPI(
    title="meelu-agent-runner",
    lifespan=lifespan,
    docs_url="/docs" if settings.api_docs_enabled else None,
    redoc_url=None,
    openapi_url="/openapi.json" if settings.api_docs_enabled else None,
)

install_envelope(app)
app.add_middleware(CsrfMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.include_router(live_router, prefix="/api/v1")


@app.exception_handler(NoCreditsError)
async def _no_credits(request, exc: NoCreditsError):
    return JSONResponse({"error": exc.payload()}, status_code=exc.http_status)


@app.get("/health")
async def health() -> dict[str, bool]:
    return {"ok": True}
