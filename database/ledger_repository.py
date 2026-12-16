from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator
from uuid import UUID

import psycopg2
from psycopg2.extensions import cursor as PgCursor

from model.ledger import LedgerEntry


def _to_uuid(value: UUID | str) -> UUID:
    return value if isinstance(value, UUID) else UUID(value)


def _row_to_ledger_entry(row: tuple) -> LedgerEntry:
    return LedgerEntry(
        id=_to_uuid(row[0]),
        transaction_id=_to_uuid(row[1]),
        account_id=_to_uuid(row[2]),
        amount=row[3],
        timestamp=row[4],
    )


class LedgerRepository:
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

    def add(self, entry: LedgerEntry) -> LedgerEntry:
        with self._cursor() as cur:
            cur.execute(
                """
                INSERT INTO ledger_entries (id, transaction_id, account_id, amount, timestamp)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id, transaction_id, account_id, amount, timestamp
                """,
                (
                    str(entry.id),
                    str(entry.transaction_id),
                    str(entry.account_id),
                    entry.amount,
                    entry.timestamp,
                ),
            )
            row = cur.fetchone()
        return _row_to_ledger_entry(row)

    def search(self, entry_id: UUID) -> LedgerEntry | None:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, transaction_id, account_id, amount, timestamp
                FROM ledger_entries
                WHERE id = %s
                """,
                (str(entry_id),),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return _row_to_ledger_entry(row)

    def list_by_account(self, account_id: UUID) -> list[LedgerEntry]:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, transaction_id, account_id, amount, timestamp
                FROM ledger_entries
                WHERE account_id = %s
                ORDER BY timestamp, id
                """,
                (str(account_id),),
            )
            rows = cur.fetchall()
        return [_row_to_ledger_entry(row) for row in rows]

    def list_by_transaction(self, transaction_id: UUID) -> list[LedgerEntry]:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, transaction_id, account_id, amount, timestamp
                FROM ledger_entries
                WHERE transaction_id = %s
                ORDER BY timestamp, id
                """,
                (str(transaction_id),),
            )
            rows = cur.fetchall()
        return [_row_to_ledger_entry(row) for row in rows]

    def delete(self, entry_id: UUID) -> bool:
        with self._cursor() as cur:
            cur.execute(
                "DELETE FROM ledger_entries WHERE id = %s",
                (str(entry_id),),
            )
            return cur.rowcount > 0

    def list(self) -> list[LedgerEntry]:
        with self._cursor() as cur:
            cur.execute(
                """
                SELECT id, transaction_id, account_id, amount, timestamp
                FROM ledger_entries
                ORDER BY timestamp, id
                """
            )
            rows = cur.fetchall()
        return [_row_to_ledger_entry(row) for row in rows]

    def update(self, entry: LedgerEntry) -> LedgerEntry | None:
        with self._cursor() as cur:
            cur.execute(
                """
                UPDATE ledger_entries
                SET transaction_id = %s, account_id = %s, amount = %s, timestamp = %s
                WHERE id = %s
                RETURNING id, transaction_id, account_id, amount, timestamp
                """,
                (
                    str(entry.transaction_id),
                    str(entry.account_id),
                    entry.amount,
                    entry.timestamp,
                    str(entry.id),
                ),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return _row_to_ledger_entry(row)
