from src.settings import settings

FIXED_PRICES_MICROS: dict[tuple[str, str], int] = {}


def minimum_balance_micros() -> int:
    return round(settings.credits_minimum_balance_usd * 1_000_000)


def per_site_day_micros(sites: int) -> int:
    if sites <= 1:
        usd = settings.credits_site_daily_usd
    elif sites <= settings.credits_small_account_max_sites:
        usd = settings.credits_site_daily_small_account_usd
    else:
        usd = settings.credits_site_daily_large_account_usd
    return round(usd * 1_000_000)


def account_day_micros(sites: int, in_trial: bool) -> int:
    billed = sites - 1 if in_trial else sites
    if billed <= 0:
        return 0
    return per_site_day_micros(sites) * billed


def vendor_call_price(domain: str, capability: str, vendor_cost_micros: int) -> int:
    fixed = FIXED_PRICES_MICROS.get((domain, capability))
    return fixed if fixed is not None else max(vendor_cost_micros, 0)
