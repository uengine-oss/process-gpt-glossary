"""Supabase/Postgres 비동기 클라이언트."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional

import asyncpg

from config.settings import settings


class DatabaseClient:
    """asyncpg 풀을 재사용하는 경량 DB 클라이언트."""

    _pool: Optional[asyncpg.Pool] = None
    _lock = asyncio.Lock()

    @classmethod
    async def get_pool(cls) -> asyncpg.Pool:
        if cls._pool is None:
            async with cls._lock:
                if cls._pool is None:
                    cls._pool = await asyncpg.create_pool(
                        dsn=settings.database.dsn,
                        min_size=settings.database.pool_min_size,
                        max_size=settings.database.pool_max_size,
                        command_timeout=settings.database.command_timeout_seconds,
                    )
        return cls._pool

    @classmethod
    @asynccontextmanager
    async def connection(cls) -> AsyncIterator[asyncpg.Connection]:
        pool = await cls.get_pool()
        async with pool.acquire() as conn:
            yield conn

    @classmethod
    async def close_pool(cls) -> None:
        if cls._pool is not None:
            await cls._pool.close()
            cls._pool = None
