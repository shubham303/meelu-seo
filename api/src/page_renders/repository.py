from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.ids import uid
from src.page_renders.models.site_page_render import SitePageRender
from src.page_renders.schemas import PageRenderCreateRequest, PageRenderRecord


class SitePageRenderRepository:
    ID_PREFIX = "spr"

    def _fresh(self, stmt):
        return stmt.execution_options(populate_existing=True)

    async def upsert(
        self, db: AsyncSession, user_id: str, site_id: str, body: PageRenderCreateRequest
    ) -> PageRenderRecord:
        now = datetime.now(UTC)
        values: dict[str, Any] = {**body.values(), "rendered_at": now, "updated_at": now}
        stmt = (
            pg_insert(SitePageRender)
            .values(
                id=uid(self.ID_PREFIX),
                user_id=user_id,
                site_id=site_id,
                page_id=body.page_id,
                device=body.device,
                created_at=now,
                **values,
            )
            .on_conflict_do_update(
                index_elements=[SitePageRender.page_id, SitePageRender.device], set_=values
            )
            .returning(SitePageRender.id)
        )
        saved = (await db.execute(stmt)).scalar_one()
        await db.flush()
        return await self._by_id(db, saved)

    async def _by_id(self, db: AsyncSession, render_id: str) -> PageRenderRecord:
        result = await db.execute(
            self._fresh(select(SitePageRender).where(SitePageRender.id == render_id).limit(1))
        )
        return PageRenderRecord.model_validate(result.scalars().one())

    async def get(
        self, db: AsyncSession, site_id: str, page_id: str, device: str
    ) -> PageRenderRecord | None:
        result = await db.execute(
            select(SitePageRender)
            .where(
                SitePageRender.site_id == site_id,
                SitePageRender.page_id == page_id,
                SitePageRender.device == device,
            )
            .limit(1)
        )
        row = result.scalars().first()
        return None if row is None else PageRenderRecord.model_validate(row)

    async def delete(self, db: AsyncSession, site_id: str, page_id: str, device: str) -> bool:
        result = await db.execute(
            select(SitePageRender)
            .where(
                SitePageRender.site_id == site_id,
                SitePageRender.page_id == page_id,
                SitePageRender.device == device,
            )
            .limit(1)
        )
        row = result.scalars().first()
        if row is None:
            return False
        await db.delete(row)
        await db.flush()
        return True

    async def rendered_hashes_by_page_ids(
        self,
        db: AsyncSession,
        site_id: str,
        device: str,
        page_ids: list[str],
        ok_only: bool = False,
    ) -> dict[str, str | None]:
        if not page_ids:
            return {}
        conds: list[Any] = [
            SitePageRender.site_id == site_id,
            SitePageRender.device == device,
            SitePageRender.page_id.in_(set(page_ids)),
        ]
        if ok_only:
            conds.append(SitePageRender.render_error.is_(None))
        rows = await db.execute(
            select(SitePageRender.page_id, SitePageRender.rendered_from_hash).where(*conds)
        )
        return {r.page_id: r.rendered_from_hash for r in rows}

    async def rendered_summary(
        self, db: AsyncSession, site_id: str, device: str
    ) -> tuple[int, datetime | None]:
        rendered, last = (
            await db.execute(
                select(func.count(), func.max(SitePageRender.rendered_at)).where(
                    SitePageRender.site_id == site_id,
                    SitePageRender.device == device,
                    SitePageRender.render_error.is_(None),
                )
            )
        ).one()
        return int(rendered), last


site_page_renders = SitePageRenderRepository()
