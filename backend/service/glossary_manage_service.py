"""용어집 관리 서비스."""

import logging
from typing import Any, Optional

import asyncpg

from client.db_client import DatabaseClient
from util.errors import ResourceConflictError, ResourceNotFoundError


logger = logging.getLogger(__name__)


VALID_TERM_STATUSES = {"Draft", "Pending", "Approved", "Deprecated"}


def _normalize_unique_names(values: Optional[list[str]]) -> list[str]:
    if values is None or not isinstance(values, list):
        return []

    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            continue
        item = value.strip()
        if not item:
            continue
        key = item.casefold()
        if key in seen:
            continue
        seen.add(key)
        normalized.append(item)
    return normalized


def _normalize_unique_ids(values: Optional[list[str]]) -> list[str]:
    if values is None or not isinstance(values, list):
        return []

    normalized: list[str] = []
    seen: set[str] = set()
    for value in values:
        if not isinstance(value, str):
            continue
        item = value.strip()
        if not item or item in seen:
            continue
        seen.add(item)
        normalized.append(item)
    return normalized


def _normalize_status(value: Optional[str]) -> str:
    if isinstance(value, str) and value in VALID_TERM_STATUSES:
        return value
    return "Draft"


def _to_glossary_payload(row: asyncpg.Record) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"] or "",
        "type": row["type"] or "Business",
        "termCount": row["termcount"] or 0,
        "createdAt": row["createdat"],
        "updatedAt": row["updatedat"],
    }


async def _glossary_exists(conn: asyncpg.Connection, glossary_id: str) -> bool:
    exists = await conn.fetchval(
        "SELECT 1 FROM public.glossaries WHERE id = $1::uuid",
        glossary_id,
    )
    return bool(exists)


async def _ensure_metadata_rows(
    conn: asyncpg.Connection,
    table_name: str,
    names: list[str],
    *,
    description: str = "",
    color: str = "#3498db",
    role: str = "Owner",
) -> list[asyncpg.Record]:
    if not names:
        return []

    if table_name == "domains":
        await conn.execute(
            """
            INSERT INTO public.domains (name, description)
            SELECT item_name, $2::text
            FROM unnest($1::text[]) AS item_name
            ON CONFLICT (name) DO NOTHING
            """,
            names,
            description,
        )
        return await conn.fetch(
            """
            SELECT id::text AS id, name, description
            FROM public.domains
            WHERE name = ANY($1::text[])
            ORDER BY name
            """,
            names,
        )

    if table_name == "owners":
        await conn.execute(
            """
            INSERT INTO public.owners (name, email, role)
            SELECT item_name, '', $2::text
            FROM unnest($1::text[]) AS item_name
            ON CONFLICT (name) DO NOTHING
            """,
            names,
            role,
        )
        return await conn.fetch(
            """
            SELECT id::text AS id, name, email, role
            FROM public.owners
            WHERE name = ANY($1::text[])
            ORDER BY name
            """,
            names,
        )

    if table_name == "tags":
        await conn.execute(
            """
            INSERT INTO public.tags (name, color)
            SELECT item_name, $2::text
            FROM unnest($1::text[]) AS item_name
            ON CONFLICT (name) DO NOTHING
            """,
            names,
            color,
        )
        return await conn.fetch(
            """
            SELECT id::text AS id, name, color
            FROM public.tags
            WHERE name = ANY($1::text[])
            ORDER BY name
            """,
            names,
        )

    raise RuntimeError(f"지원하지 않는 메타데이터 테이블: {table_name}")


async def _replace_links(
    conn: asyncpg.Connection,
    link_table: str,
    term_id: str,
    id_column: str,
    item_ids: list[str],
) -> None:
    await conn.execute(f"DELETE FROM public.{link_table} WHERE term_id = $1::uuid", term_id)
    if not item_ids:
        return
    await conn.executemany(
        f"INSERT INTO public.{link_table} (term_id, {id_column}) VALUES ($1::uuid, $2::uuid) ON CONFLICT DO NOTHING",
        [(term_id, item_id) for item_id in item_ids],
    )


async def sync_term_relationships(
    conn: asyncpg.Connection,
    glossary_id: str,
    term_id: str,
    *,
    domains: Optional[list[str]] = None,
    owners: Optional[list[str]] = None,
    reviewers: Optional[list[str]] = None,
    tags: Optional[list[str]] = None,
    related_terms: Optional[list[str]] = None,
) -> None:
    if domains is not None:
        domain_rows = await _ensure_metadata_rows(conn, "domains", _normalize_unique_names(domains))
        await _replace_links(conn, "term_domains", term_id, "domain_id", [row["id"] for row in domain_rows])

    if owners is not None:
        owner_rows = await _ensure_metadata_rows(conn, "owners", _normalize_unique_names(owners), role="Owner")
        await _replace_links(conn, "term_owners", term_id, "owner_id", [row["id"] for row in owner_rows])

    if reviewers is not None:
        reviewer_rows = await _ensure_metadata_rows(conn, "owners", _normalize_unique_names(reviewers), role="Reviewer")
        await _replace_links(conn, "term_reviewers", term_id, "owner_id", [row["id"] for row in reviewer_rows])

    if tags is not None:
        tag_rows = await _ensure_metadata_rows(conn, "tags", _normalize_unique_names(tags))
        await _replace_links(conn, "term_tags", term_id, "tag_id", [row["id"] for row in tag_rows])

    if related_terms is not None:
        requested_ids = _normalize_unique_ids(related_terms)
        requested_ids = [item_id for item_id in requested_ids if item_id != term_id]
        await conn.execute(
            """
            DELETE FROM public.term_related_terms
            WHERE term_id = $1::uuid OR related_term_id = $1::uuid
            """,
            term_id,
        )
        if requested_ids:
            rows = await conn.fetch(
                """
                SELECT id::text AS id
                FROM public.terms
                WHERE glossary_id = $1::uuid
                  AND id::text = ANY($2::text[])
                """,
                glossary_id,
                requested_ids,
            )
            pairs: list[tuple[str, str]] = []
            for row in rows:
                left_id, right_id = sorted([term_id, row["id"]])
                pairs.append((left_id, right_id))
            if pairs:
                await conn.executemany(
                    """
                    INSERT INTO public.term_related_terms (term_id, related_term_id)
                    VALUES ($1::uuid, $2::uuid)
                    ON CONFLICT DO NOTHING
                    """,
                    pairs,
                )


async def insert_term_record(conn: asyncpg.Connection, glossary_id: str, term_data: dict[str, Any]) -> dict[str, Any]:
    if not await _glossary_exists(conn, glossary_id):
        raise ResourceNotFoundError("용어집을 찾을 수 없습니다.")

    name = (term_data.get("name") or "").strip()
    if not name:
        raise RuntimeError("용어 이름을 입력해주세요.")

    try:
        row = await conn.fetchrow(
            """
            INSERT INTO public.terms (
                glossary_id,
                name,
                description,
                status,
                synonyms,
                batch_id
            )
            VALUES (
                $1::uuid,
                $2::text,
                $3::text,
                $4::text,
                $5::text[],
                NULLIF($6::text, '')::uuid
            )
            RETURNING id::text AS id, name
            """,
            glossary_id,
            name,
            term_data.get("description") or "",
            _normalize_status(term_data.get("status")),
            _normalize_unique_names(term_data.get("synonyms")),
            term_data.get("batch_id") or "",
        )
    except asyncpg.UniqueViolationError as exc:
        raise ResourceConflictError("동일한 이름의 용어가 이미 존재합니다.") from exc

    await sync_term_relationships(
        conn,
        glossary_id,
        row["id"],
        domains=term_data.get("domains", []),
        owners=term_data.get("owners", []),
        reviewers=term_data.get("reviewers", []),
        tags=term_data.get("tags", []),
        related_terms=term_data.get("relatedTerms", []),
    )
    return {"id": row["id"], "name": row["name"], "message": "용어가 생성되었습니다."}


async def _fetch_term_related_payloads(
    conn: asyncpg.Connection,
    term_ids: list[str],
) -> dict[str, dict[str, list[dict[str, Any]]]]:
    payloads = {
        term_id: {
            "domains": [],
            "owners": [],
            "reviewers": [],
            "tags": [],
            "relatedTerms": [],
        }
        for term_id in term_ids
    }
    if not term_ids:
        return payloads

    domain_rows = await conn.fetch(
        """
        SELECT td.term_id::text AS term_id, d.id::text AS id, d.name
        FROM public.term_domains td
        JOIN public.domains d ON d.id = td.domain_id
        WHERE td.term_id::text = ANY($1::text[])
        ORDER BY d.name
        """,
        term_ids,
    )
    for row in domain_rows:
        payloads[row["term_id"]]["domains"].append({"id": row["id"], "name": row["name"]})

    owner_rows = await conn.fetch(
        """
        SELECT tr.term_id::text AS term_id, o.id::text AS id, o.name, o.email
        FROM public.term_owners tr
        JOIN public.owners o ON o.id = tr.owner_id
        WHERE tr.term_id::text = ANY($1::text[])
        ORDER BY o.name
        """,
        term_ids,
    )
    for row in owner_rows:
        payloads[row["term_id"]]["owners"].append({"id": row["id"], "name": row["name"], "email": row["email"] or ""})

    reviewer_rows = await conn.fetch(
        """
        SELECT tr.term_id::text AS term_id, o.id::text AS id, o.name, o.email
        FROM public.term_reviewers tr
        JOIN public.owners o ON o.id = tr.owner_id
        WHERE tr.term_id::text = ANY($1::text[])
        ORDER BY o.name
        """,
        term_ids,
    )
    for row in reviewer_rows:
        payloads[row["term_id"]]["reviewers"].append({"id": row["id"], "name": row["name"], "email": row["email"] or ""})

    tag_rows = await conn.fetch(
        """
        SELECT tt.term_id::text AS term_id, t.id::text AS id, t.name, t.color
        FROM public.term_tags tt
        JOIN public.tags t ON t.id = tt.tag_id
        WHERE tt.term_id::text = ANY($1::text[])
        ORDER BY t.name
        """,
        term_ids,
    )
    for row in tag_rows:
        payloads[row["term_id"]]["tags"].append({"id": row["id"], "name": row["name"], "color": row["color"] or "#3498db"})

    related_rows = await conn.fetch(
        """
        SELECT
            tr.term_id::text AS left_id,
            left_term.name AS left_name,
            tr.related_term_id::text AS right_id,
            right_term.name AS right_name
        FROM public.term_related_terms tr
        JOIN public.terms left_term ON left_term.id = tr.term_id
        JOIN public.terms right_term ON right_term.id = tr.related_term_id
        WHERE tr.term_id::text = ANY($1::text[])
           OR tr.related_term_id::text = ANY($1::text[])
        ORDER BY left_term.name, right_term.name
        """,
        term_ids,
    )
    for row in related_rows:
        left_id = row["left_id"]
        right_id = row["right_id"]
        if left_id in payloads:
            payloads[left_id]["relatedTerms"].append({"id": right_id, "name": row["right_name"]})
        if right_id in payloads:
            payloads[right_id]["relatedTerms"].append({"id": left_id, "name": row["left_name"]})

    return payloads


async def _term_payloads_from_rows(
    conn: asyncpg.Connection,
    rows: list[asyncpg.Record],
) -> list[dict[str, Any]]:
    term_ids = [row["id"] for row in rows]
    related_payloads = await _fetch_term_related_payloads(conn, term_ids)
    payloads: list[dict[str, Any]] = []
    for row in rows:
        related = related_payloads.get(row["id"], {})
        payloads.append(
            {
                "id": row["id"],
                "name": row["name"],
                "description": row["description"] or "",
                "status": row["status"] or "Draft",
                "synonyms": row["synonyms"] or [],
                "domains": related.get("domains", []),
                "owners": related.get("owners", []),
                "reviewers": related.get("reviewers", []),
                "tags": related.get("tags", []),
                "relatedTerms": related.get("relatedTerms", []),
                "glossaryId": row["glossaryid"],
                "glossaryName": row["glossaryname"],
                "createdAt": row["createdat"],
                "updatedAt": row["updatedat"],
            }
        )
    return payloads


async def fetch_all_glossaries() -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        rows = await conn.fetch(
            """
            SELECT
                g.id::text AS id,
                g.name,
                g.description,
                g.type,
                g.created_at AS createdAt,
                g.updated_at AS updatedAt,
                COUNT(t.id)::int AS termCount
            FROM public.glossaries g
            LEFT JOIN public.terms t ON t.glossary_id = g.id
            GROUP BY g.id
            ORDER BY g.name
            """
        )
    return {"glossaries": [_to_glossary_payload(row) for row in rows]}


async def create_new_glossary(name: str, description: str, type_: str) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO public.glossaries (name, description, type)
                VALUES ($1::text, $2::text, $3::text)
                RETURNING id::text AS id, name
                """,
                name.strip(),
                description or "",
                type_ or "Business",
            )
        except asyncpg.UniqueViolationError as exc:
            raise ResourceConflictError("동일한 이름의 용어집이 이미 존재합니다.") from exc
    if row is None:
        raise RuntimeError("용어집 생성 실패")
    return {"id": row["id"], "name": row["name"], "message": "용어집이 생성되었습니다."}


async def fetch_glossary_by_id(glossary_id: str) -> Optional[dict[str, Any]]:
    async with DatabaseClient.connection() as conn:
        row = await conn.fetchrow(
            """
            SELECT
                g.id::text AS id,
                g.name,
                g.description,
                g.type,
                g.created_at AS createdAt,
                g.updated_at AS updatedAt,
                COUNT(t.id)::int AS termCount
            FROM public.glossaries g
            LEFT JOIN public.terms t ON t.glossary_id = g.id
            WHERE g.id = $1::uuid
            GROUP BY g.id
            """,
            glossary_id,
        )
    return _to_glossary_payload(row) if row else None


async def update_glossary_info(
    glossary_id: str,
    name: Optional[str] = None,
    description: Optional[str] = None,
    type_: Optional[str] = None,
) -> dict[str, Any]:
    set_clauses = ["updated_at = timezone('utc', now())"]
    params: list[Any] = [glossary_id]

    if name is not None:
        params.append(name.strip())
        set_clauses.append(f"name = ${len(params)}::text")
    if description is not None:
        params.append(description)
        set_clauses.append(f"description = ${len(params)}::text")
    if type_ is not None:
        params.append(type_)
        set_clauses.append(f"type = ${len(params)}::text")

    async with DatabaseClient.connection() as conn:
        try:
            row = await conn.fetchrow(
                f"""
                UPDATE public.glossaries
                SET {", ".join(set_clauses)}
                WHERE id = $1::uuid
                RETURNING id::text AS id
                """,
                *params,
            )
        except asyncpg.UniqueViolationError as exc:
            raise ResourceConflictError("동일한 이름의 용어집이 이미 존재합니다.") from exc

    if row is None:
        return {"message": "용어집을 찾을 수 없습니다.", "updated": False}
    return {"message": "용어집이 수정되었습니다.", "updated": True}


async def delete_glossary_by_id(glossary_id: str) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        row = await conn.fetchrow(
            """
            DELETE FROM public.glossaries
            WHERE id = $1::uuid
            RETURNING id::text AS id
            """,
            glossary_id,
        )
    return {"message": "용어집이 삭제되었습니다.", "deleted": row is not None}


async def fetch_glossary_terms(
    glossary_id: str,
    search: Optional[str] = None,
    limit: int = 100,
    status: Optional[str] = None,
) -> dict[str, Any]:
    where_clauses = ["t.glossary_id = $1::uuid"]
    params: list[Any] = [glossary_id]

    if search:
        params.append(f"%{search.strip().lower()}%")
        where_clauses.append(f"LOWER(t.name) LIKE ${len(params)}::text")

    if status:
        params.append(status)
        where_clauses.append(f"t.status = ${len(params)}::text")

    params.append(limit)
    async with DatabaseClient.connection() as conn:
        rows = await conn.fetch(
            f"""
            SELECT
                t.id::text AS id,
                t.name,
                t.description,
                t.status,
                t.synonyms,
                t.created_at AS createdAt,
                t.updated_at AS updatedAt,
                g.id::text AS glossaryId,
                g.name AS glossaryName
            FROM public.terms t
            JOIN public.glossaries g ON g.id = t.glossary_id
            WHERE {" AND ".join(where_clauses)}
            ORDER BY t.name
            LIMIT ${len(params)}::int
            """,
            *params,
        )
        payloads = await _term_payloads_from_rows(conn, rows)
    return {"terms": payloads}


async def create_new_term(glossary_id: str, term_data: dict[str, Any]) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        async with conn.transaction():
            return await insert_term_record(conn, glossary_id, term_data)


async def fetch_term_by_id(glossary_id: str, term_id: str) -> Optional[dict[str, Any]]:
    async with DatabaseClient.connection() as conn:
        row = await conn.fetchrow(
            """
            SELECT
                t.id::text AS id,
                t.name,
                t.description,
                t.status,
                t.synonyms,
                t.created_at AS createdAt,
                t.updated_at AS updatedAt,
                g.id::text AS glossaryId,
                g.name AS glossaryName
            FROM public.terms t
            JOIN public.glossaries g ON g.id = t.glossary_id
            WHERE t.glossary_id = $1::uuid
              AND t.id = $2::uuid
            """,
            glossary_id,
            term_id,
        )
        if row is None:
            return None
        payloads = await _term_payloads_from_rows(conn, [row])
    return payloads[0] if payloads else None


async def update_term_info(glossary_id: str, term_id: str, term_data: dict[str, Any]) -> dict[str, Any]:
    set_clauses = ["updated_at = timezone('utc', now())"]
    params: list[Any] = [glossary_id, term_id]

    if term_data.get("name") is not None:
        params.append((term_data.get("name") or "").strip())
        set_clauses.append(f"name = ${len(params)}::text")
    if term_data.get("description") is not None:
        params.append(term_data.get("description") or "")
        set_clauses.append(f"description = ${len(params)}::text")
    if term_data.get("status") is not None:
        params.append(_normalize_status(term_data.get("status")))
        set_clauses.append(f"status = ${len(params)}::text")
    if term_data.get("synonyms") is not None:
        params.append(_normalize_unique_names(term_data.get("synonyms")))
        set_clauses.append(f"synonyms = ${len(params)}::text[]")

    async with DatabaseClient.connection() as conn:
        async with conn.transaction():
            try:
                row = await conn.fetchrow(
                    f"""
                    UPDATE public.terms
                    SET {", ".join(set_clauses)}
                    WHERE glossary_id = $1::uuid
                      AND id = $2::uuid
                    RETURNING id::text AS id
                    """,
                    *params,
                )
            except asyncpg.UniqueViolationError as exc:
                raise ResourceConflictError("동일한 이름의 용어가 이미 존재합니다.") from exc

            if row is None:
                return {"message": "용어를 찾을 수 없습니다.", "updated": False}

            await sync_term_relationships(
                conn,
                glossary_id,
                term_id,
                domains=term_data.get("domains"),
                owners=term_data.get("owners"),
                reviewers=term_data.get("reviewers"),
                tags=term_data.get("tags"),
                related_terms=term_data.get("relatedTerms"),
            )
    return {"message": "용어가 수정되었습니다.", "updated": True}


async def delete_term_by_id(glossary_id: str, term_id: str) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        row = await conn.fetchrow(
            """
            DELETE FROM public.terms
            WHERE glossary_id = $1::uuid
              AND id = $2::uuid
            RETURNING id::text AS id
            """,
            glossary_id,
            term_id,
        )
    return {"message": "용어가 삭제되었습니다.", "deleted": row is not None}


async def fetch_all_domains() -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        rows = await conn.fetch(
            """
            SELECT d.id::text AS id, d.name, d.description, COUNT(td.term_id)::int AS termCount
            FROM public.domains d
            LEFT JOIN public.term_domains td ON td.domain_id = d.id
            GROUP BY d.id
            ORDER BY d.name
            """
        )
    return {
        "domains": [
            {"id": row["id"], "name": row["name"], "description": row["description"] or "", "termCount": row["termcount"] or 0}
            for row in rows
        ]
    }


async def fetch_all_owners() -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        rows = await conn.fetch(
            """
            SELECT id::text AS id, name, email, role
            FROM public.owners
            ORDER BY name
            """
        )
    return {
        "owners": [
            {"id": row["id"], "name": row["name"], "email": row["email"] or "", "role": row["role"] or "Owner"}
            for row in rows
        ]
    }


async def fetch_all_tags() -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        rows = await conn.fetch(
            """
            SELECT t.id::text AS id, t.name, t.color, COUNT(tt.term_id)::int AS termCount
            FROM public.tags t
            LEFT JOIN public.term_tags tt ON tt.tag_id = t.id
            GROUP BY t.id
            ORDER BY t.name
            """
        )
    return {
        "tags": [
            {"id": row["id"], "name": row["name"], "color": row["color"] or "#3498db", "termCount": row["termcount"] or 0}
            for row in rows
        ]
    }


async def create_new_domain(name: str, description: str = "") -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO public.domains (name, description)
                VALUES ($1::text, $2::text)
                RETURNING id::text AS id, name
                """,
                name.strip(),
                description or "",
            )
        except asyncpg.UniqueViolationError as exc:
            raise ResourceConflictError("동일한 이름의 도메인이 이미 존재합니다.") from exc
    if row is None:
        raise RuntimeError("도메인 생성 실패")
    return {"id": row["id"], "name": row["name"], "message": "도메인이 생성되었습니다."}


async def create_new_owner(name: str, email: str, role: str) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO public.owners (name, email, role)
                VALUES ($1::text, $2::text, $3::text)
                RETURNING id::text AS id, name
                """,
                name.strip(),
                email or "",
                role or "Owner",
            )
        except asyncpg.UniqueViolationError as exc:
            raise ResourceConflictError("동일한 이름의 소유자가 이미 존재합니다.") from exc
    if row is None:
        raise RuntimeError("소유자 생성 실패")
    return {"id": row["id"], "name": row["name"], "message": "소유자가 생성되었습니다."}


async def create_new_tag(name: str, color: str) -> dict[str, Any]:
    async with DatabaseClient.connection() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO public.tags (name, color)
                VALUES ($1::text, $2::text)
                RETURNING id::text AS id, name, color
                """,
                name.strip(),
                color or "#3498db",
            )
        except asyncpg.UniqueViolationError as exc:
            raise ResourceConflictError("동일한 이름의 태그가 이미 존재합니다.") from exc
    if row is None:
        raise RuntimeError("태그 생성 실패")
    return {"id": row["id"], "name": row["name"], "color": row["color"] or "#3498db", "message": "태그가 생성되었습니다."}

