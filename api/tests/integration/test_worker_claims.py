import uuid

from src.core.locks import skip_if_locked


async def test_a_held_lock_is_skipped_by_the_next_worker():
    key = f"test-lock:{uuid.uuid4().hex}"
    async with skip_if_locked(key) as first:
        async with skip_if_locked(key) as second:
            assert first is True
            assert second is False
    async with skip_if_locked(key) as again:
        assert again is True
