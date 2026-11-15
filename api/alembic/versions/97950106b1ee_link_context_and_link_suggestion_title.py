"""link context, link suggestion title, and page text without structured data

Revision ID: 97950106b1ee
Revises: 3325ee7d0009
Create Date: 2026-11-15 18:29:15.537633

"""

import hashlib

import sqlalchemy as sa

from alembic import op

revision = "97950106b1ee"
down_revision = "3325ee7d0009"
branch_labels = None
depends_on = None

BATCH = 200


def sha(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def split_schema_tail(body: str | None, content_hash: str | None) -> tuple[str, str] | None:
    if not body or not content_hash or sha(body) == content_hash:
        return None
    lines = body.split("\n")
    for keep in range(len(lines) - 1, -1, -1):
        clean = "\n".join(lines[:keep])
        if sha(clean) == content_hash:
            return clean, "\n".join(lines[keep:])
    return None


def without_tail(text: str | None, tail: str) -> str | None:
    if text is None:
        return None
    if text == tail:
        return ""
    if text.endswith("\n" + tail):
        return text[: -len(tail) - 1]
    return text


def strip_table(table: str, extra_set: str) -> None:
    conn = op.get_bind()
    after = ""
    while True:
        rows = conn.execute(
            sa.text(
                f"select id, content_hash, body_text, static_body_text from {table}"
                " where id > :after and body_text is not null order by id limit :n"
            ),
            {"after": after, "n": BATCH},
        ).all()
        if not rows:
            return
        after = rows[-1].id
        for row in rows:
            found = split_schema_tail(row.body_text, row.content_hash)
            if found is None:
                continue
            clean, tail = found
            conn.execute(
                sa.text(
                    f"update {table} set body_text = :body, static_body_text = :static,"
                    f" word_count = :words{extra_set} where id = :id"
                ),
                {
                    "id": row.id,
                    "body": clean,
                    "static": without_tail(row.static_body_text, tail),
                    "words": len(clean.split()),
                },
            )


KEEP_REJECTIONS = """
update link_suggestions ls set from_chunk_id = null
where ls.state = 'user_rejected' and ls.from_chunk_id is not null
  and ls.from_page_id in (
      select id from site_pages where site_id = ls.site_id and chunked_from_hash is null
  )
  and ls.id = (
      select min(o.id) from link_suggestions o
      where o.site_id = ls.site_id and o.from_page_id = ls.from_page_id
        and o.to_page_id = ls.to_page_id and o.action = ls.action and o.state = 'user_rejected'
  )
  and not exists (
      select 1 from link_suggestions o
      where o.site_id = ls.site_id and o.from_page_id = ls.from_page_id
        and o.to_page_id = ls.to_page_id and o.action = ls.action and o.from_chunk_id is null
  )
"""


def upgrade() -> None:
    op.add_column("link_suggestions", sa.Column("title", sa.Text(), nullable=True))
    op.add_column("site_page_links", sa.Column("context", sa.Text(), nullable=True))
    strip_table("site_pages", ", chunked_from_hash = null")
    op.execute(KEEP_REJECTIONS)
    strip_table("site_page_versions", "")


def downgrade() -> None:
    op.drop_column("site_page_links", "context")
    op.drop_column("link_suggestions", "title")
