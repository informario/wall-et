from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator
from uuid import UUID

import psycopg2
from psycopg2.extensions import cursor as PgCursor

from model.ledger import Transaction


def _to_uuid(value: UUID | str) -> UUID:
    return value if isinstance(value, UUID) else UUID(value)


def _row_to_transaction(row: tuple) -> Transaction:
    return Transaction(
        id=_to_uuid(row[0]),
        idempotency_key=row[1],
        timestamp=row[2],
    )


class TransactionsRepository:
    def __init__(self, dsn: str | None = None) -> None:
        self._dsn = dsn if dsn is not None else os.getenv("DATABASE_URL")

    @contextmanager
    def _cursor(self) -> Iterator[PgCursor]:
        conn = psycopg2.connect(self._dsn) if self._dsn else psycopg2.connect()
        try:
            with conn:
                with conn.cursor() as cur:
                    yield cur
        finally:
            conn.close()

    def add(self, transaction: Transaction) -> Transaction:
        with self._cursor() as cur:
            cur.execute(
                """
                INSERT INTO transactions (id, idempotency_key, timestamp)
                VALUES (%s, %s, %s)
                RETURNING id, idempotency_key, timestamp
                """,
                (str(transaction.id), transaction.idempotency_key, transaction.timestamp),
            )
            row = cur.fetchone()
        return _row_to_transaction(row)

    def search(self, transaction_id: UUID) -> Transaction | None:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, idempotency_key, timestamp
                FROM transactions
                WHERE id = %s
                """,
                (str(transaction_id),),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return _row_to_transaction(row)

    def search_by_idempotency_key(self, idempotency_key: str) -> Transaction | None:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, idempotency_key, timestamp
                FROM transactions
                WHERE idempotency_key = %s
                """,
                (idempotency_key,),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return _row_to_transaction(row)

    def delete(self, transaction_id: UUID) -> bool:
        with self._cursor() as cur:
            cur.execute(
                "DELETE FROM transactions WHERE id = %s",
                (str(transaction_id),),
            )
            return cur.rowcount > 0

    def list(self) -> list[Transaction]:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, idempotency_key, timestamp
                FROM transactions
                ORDER BY timestamp, id
                """
            )
            rows = cur.fetchall()
        return [_row_to_transaction(row) for row in rows]

    def update(self, transaction: Transaction) -> Transaction | None:
        with self._cursor() as cur:
            cur.execute(
                """
                UPDATE transactions
                SET idempotency_key = %s, timestamp = %s
                WHERE id = %s
                RETURNING id, idempotency_key, timestamp
                """,
                (transaction.idempotency_key, transaction.timestamp, str(transaction.id)),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return _row_to_transaction(row)
