"""영업일 캘린더 관리 서비스."""

import logging
from datetime import datetime, timedelta
from typing import Any

from client.db_client import DatabaseClient

logger = logging.getLogger(__name__)


async def fetch_business_days(year: int) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        settings_row = await conn.fetchrow(
            """
            SELECT exclude_weekends
            FROM public.business_calendars
            WHERE year = $1::int
            """,
            year,
        )
        non_business_rows = await conn.fetch(
            """
            SELECT date::text AS date, reason
            FROM public.business_calendar_non_business_days
            WHERE calendar_year = $1::int
            ORDER BY date
            """,
            year,
        )
        holiday_rows = await conn.fetch(
            """
            SELECT date::text AS date, name
            FROM public.business_calendar_holidays
            WHERE calendar_year = $1::int
            ORDER BY date
            """,
            year,
        )

    return {
        "businessDays": [
            {"date": row["date"], "isBusinessDay": False, "reason": row["reason"] or ""}
            for row in non_business_rows
        ],
        "holidays": [{"date": row["date"], "name": row["name"] or ""} for row in holiday_rows],
        "settings": {"excludeWeekends": settings_row["exclude_weekends"] if settings_row else True},
    }


async def save_business_days(
    year: int,
    non_business_days: list[dict[str, Any]],
    holidays: list[dict[str, str]],
    settings: dict[str, Any],
) -> dict[str, Any]:
    exclude_weekends = bool(settings.get("excludeWeekends", True))

    async with DatabaseClient.connection() as conn:
        async with conn.transaction():
            await conn.execute(
                """
                INSERT INTO public.business_calendars (year, exclude_weekends)
                VALUES ($1::int, $2::boolean)
                ON CONFLICT (year)
                DO UPDATE SET exclude_weekends = EXCLUDED.exclude_weekends,
                              updated_at = timezone('utc', now())
                """,
                year,
                exclude_weekends,
            )
            await conn.execute(
                "DELETE FROM public.business_calendar_non_business_days WHERE calendar_year = $1::int",
                year,
            )
            await conn.execute(
                "DELETE FROM public.business_calendar_holidays WHERE calendar_year = $1::int",
                year,
            )

            if non_business_days:
                await conn.executemany(
                    """
                    INSERT INTO public.business_calendar_non_business_days (calendar_year, date, reason)
                    VALUES ($1::int, $2::date, $3::text)
                    ON CONFLICT (calendar_year, date)
                    DO UPDATE SET reason = EXCLUDED.reason
                    """,
                    [
                        (
                            year,
                            datetime.strptime(item["date"], "%Y-%m-%d").date(),
                            item.get("reason") or "수동 지정",
                        )
                        for item in non_business_days
                        if item.get("date")
                    ],
                )

            if holidays:
                await conn.executemany(
                    """
                    INSERT INTO public.business_calendar_holidays (calendar_year, date, name)
                    VALUES ($1::int, $2::date, $3::text)
                    ON CONFLICT (calendar_year, date)
                    DO UPDATE SET name = EXCLUDED.name
                    """,
                    [
                        (year, datetime.strptime(item["date"], "%Y-%m-%d").date(), item.get("name") or "")
                        for item in holidays
                        if item.get("date")
                    ],
                )

    logger.info(
        "[BusinessCalendar] 저장 완료 | year=%d | non_biz=%d | holidays=%d",
        year,
        len(non_business_days),
        len(holidays),
    )
    return {"success": True}


async def check_business_day(date_str: str) -> dict[str, Any]:
    year = int(date_str[:4])
    date_value = datetime.strptime(date_str, "%Y-%m-%d").date()

    async with DatabaseClient.connection() as conn:
        settings_row = await conn.fetchrow(
            """
            SELECT exclude_weekends
            FROM public.business_calendars
            WHERE year = $1::int
            """,
            year,
        )
        if settings_row is None:
            return {"date": date_str, "isBusinessDay": True}

        is_non_business_day = bool(
            await conn.fetchval(
                """
                SELECT 1
                FROM public.business_calendar_non_business_days
                WHERE calendar_year = $1::int
                  AND date = $2::date
                """,
                year,
                date_value,
            )
        )
        is_holiday = bool(
            await conn.fetchval(
                """
                SELECT 1
                FROM public.business_calendar_holidays
                WHERE calendar_year = $1::int
                  AND date = $2::date
                """,
                year,
                date_value,
            )
        )

    is_weekend = settings_row["exclude_weekends"] and date_value.weekday() >= 5
    return {"date": date_str, "isBusinessDay": not (is_non_business_day or is_holiday or is_weekend)}


async def delete_business_days(year: int) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        await conn.execute(
            """
            DELETE FROM public.business_calendars
            WHERE year = $1::int
            """,
            year,
        )
    logger.info("[BusinessCalendar] 삭제 완료 | year=%d", year)
    return {"success": True}


async def fetch_non_business_dates(start_date: str, end_date: str) -> dict[str, Any]:
    start_year = int(start_date[:4])
    end_year = int(end_date[:4])
    start_date_value = datetime.strptime(start_date, "%Y-%m-%d").date()
    end_date_value = datetime.strptime(end_date, "%Y-%m-%d").date()
    non_business_dates: set[str] = set()

    async with DatabaseClient.connection() as conn:
        rows = await conn.fetch(
            """
            SELECT date::text AS date
            FROM public.business_calendar_non_business_days
            WHERE date >= $1::date AND date <= $2::date
            UNION
            SELECT date::text AS date
            FROM public.business_calendar_holidays
            WHERE date >= $1::date AND date <= $2::date
            ORDER BY date
            """,
            start_date_value,
            end_date_value,
        )
        non_business_dates.update(row["date"] for row in rows)

        settings_rows = await conn.fetch(
            """
            SELECT year, exclude_weekends
            FROM public.business_calendars
            WHERE year BETWEEN $1::int AND $2::int
            ORDER BY year
            """,
            start_year,
            end_year,
        )

    year_settings = {row["year"]: row["exclude_weekends"] for row in settings_rows}
    for year in range(start_year, end_year + 1):
        if not year_settings.get(year, True):
            continue
        current = datetime.strptime(max(start_date, f"{year}-01-01"), "%Y-%m-%d")
        end = datetime.strptime(min(end_date, f"{year}-12-31"), "%Y-%m-%d")
        while current <= end:
            if current.weekday() >= 5:
                non_business_dates.add(current.strftime("%Y-%m-%d"))
            current += timedelta(days=1)

    return {"dates": sorted(non_business_dates)}
