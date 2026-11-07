from typing import TypeVar

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import PaginatedApiResponse, PaginationMeta
from .params import PaginationParams

T = TypeVar("T", bound=BaseModel)


class PaginationService:
    @staticmethod
    async def paginate_query(
        db: AsyncSession,
        query,
        page: int = 1,
        page_size: int = 10,
        response_model: type[T] | None = None,
    ) -> PaginatedApiResponse[T]:
        params = PaginationParams(page=page, page_size=page_size).validate()

        count_query = select(func.count()).select_from(query.order_by(None).subquery())
        total = (await db.execute(count_query)).scalar_one()

        total_pages = (total + params.page_size - 1) // params.page_size

        paginated_query = query.offset(params.offset).limit(params.page_size)
        result = await db.execute(paginated_query)
        items = result.scalars().all()

        data = []
        if response_model:
            for item in items:
                data.append(response_model.model_validate(item))
        else:
            data = items

        pagination = PaginationMeta(
            page=params.page,
            page_size=params.page_size,
            total=total,
            total_pages=total_pages,
            has_next=params.page < total_pages,
            has_prev=params.page > 1,
        )

        return PaginatedApiResponse(data=data, pagination=pagination)

    @staticmethod
    def build_pagination_meta(
        total: int,
        page: int,
        page_size: int,
    ) -> PaginationMeta:
        params = PaginationParams(page=page, page_size=page_size).validate()
        total_pages = (total + params.page_size - 1) // params.page_size

        return PaginationMeta(
            page=params.page,
            page_size=params.page_size,
            total=total,
            total_pages=total_pages,
            has_next=params.page < total_pages,
            has_prev=params.page > 1,
        )
