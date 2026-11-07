import pytest

from src.seo.market import markets


def test_the_site_country_sets_the_market():
    assert markets(["GB"], "en") == [{"location_code": 2826, "language_code": "en"}]
    assert markets(["DE"], "de") == [{"location_code": 2276, "language_code": "de"}]


def test_one_location_code_narrows_to_that_market():
    assert markets(["GB"], "en", 2840) == [{"location_code": 2840, "language_code": "en"}]


def test_a_site_without_a_country_must_have_it_chosen():
    with pytest.raises(ValueError, match="website card"):
        markets([], "fr")
