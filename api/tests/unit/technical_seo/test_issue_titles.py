from src.technical_seo.constants import SITE_ISSUE_KINDS
from src.technical_seo.titles import ISSUE_TITLES, issue_title


def test_every_kind_has_a_title():
    assert [k for k in SITE_ISSUE_KINDS if k not in ISSUE_TITLES] == []
    assert [k for k in ISSUE_TITLES if k not in SITE_ISSUE_KINDS] == []


def test_titles_are_short():
    assert {k: t for k, t in ISSUE_TITLES.items() if len(t) > 60} == {}


def test_known_and_custom_titles():
    assert issue_title("llms-missing") == "No llms.txt file"
    assert issue_title("mobile-document-over-2mb") == "Page HTML is over 2 MB on phones"
    assert issue_title("pricing-page-has-no-faq") == "Pricing page has no faq"
