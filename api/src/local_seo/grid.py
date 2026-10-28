import math
from dataclasses import dataclass

from src.local_seo.schemas import MISS_RANK, POINT_PRICE_USD, TOP_THREE

METERS_PER_DEGREE = 111_320.0


@dataclass(frozen=True)
class GridPoint:
    row: int
    col: int
    lat: float
    lng: float


def grid_points(center_lat: float, center_lng: float, size: int, spacing_m: int) -> list[GridPoint]:
    middle = (size - 1) / 2
    lng_meters = METERS_PER_DEGREE * max(math.cos(math.radians(center_lat)), 1e-6)
    points = []
    for row in range(size):
        for col in range(size):
            north = (middle - row) * spacing_m
            east = (col - middle) * spacing_m
            points.append(
                GridPoint(
                    row=row,
                    col=col,
                    lat=round(center_lat + north / METERS_PER_DEGREE, 6),
                    lng=round(center_lng + east / lng_meters, 6),
                )
            )
    return points


def estimated_cost_usd(size: int) -> float:
    return round(size * size * POINT_PRICE_USD, 4)


@dataclass(frozen=True)
class GridScore:
    arp: float | None
    atrp: float
    solv: float
    found_points: int


def score(own_ranks: list[int | None]) -> GridScore:
    found = [r for r in own_ranks if r is not None]
    total = len(own_ranks) or 1
    return GridScore(
        arp=round(sum(found) / len(found), 2) if found else None,
        atrp=round(sum(r if r is not None else MISS_RANK for r in own_ranks) / total, 2),
        solv=round(sum(1 for r in found if r <= TOP_THREE) / total, 4),
        found_points=len(found),
    )
