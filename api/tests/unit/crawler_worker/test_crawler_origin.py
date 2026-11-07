import pytest

from src.crawler_worker import crawl
from src.crawler_worker.crawl import CrawlRun
from src.crawler_worker.fetching import PageFetch


class FlakyHttp:
    def __init__(self, failures: int, unanswered: bool = True) -> None:
        self.failures = failures
        self.unanswered = unanswered
        self.calls = 0

    async def fetch_page(self, url: str) -> PageFetch:
        self.calls += 1
        if self.calls <= self.failures:
            return PageFetch(
                url=url, error="[Errno -2] Name or service not known", unanswered=self.unanswered
            )
        return PageFetch(url=url, final_url=url, status=200)


def run_with(http: FlakyHttp) -> CrawlRun:
    run = object.__new__(CrawlRun)
    run.http = http
    run.declared_origin = "https://www.example.com"
    return run


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    async def instant(_seconds):
        return None

    monkeypatch.setattr(crawl.asyncio, "sleep", instant)


async def test_a_host_that_fails_once_is_tried_again():
    http = FlakyHttp(failures=1)
    origin, reached, why = await run_with(http).resolve_origin()
    assert (origin, reached, why) == ("https://www.example.com", True, "")
    assert http.calls == 2


async def test_a_host_that_never_answers_is_given_up_after_every_retry():
    http = FlakyHttp(failures=99)
    _, reached, why = await run_with(http).resolve_origin()
    assert not reached
    assert "Name or service not known" in why
    assert http.calls == len(crawl.ORIGIN_RETRY_SECONDS) + 1


async def test_a_refused_address_is_not_retried():
    http = FlakyHttp(failures=99, unanswered=False)
    _, reached, _ = await run_with(http).resolve_origin()
    assert not reached
    assert http.calls == 1
