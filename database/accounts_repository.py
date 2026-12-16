from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator
from uuid import UUID

import psycopg2
from psycopg2.extensions import cursor as PgCursor

from model.ledger import Account


def _to_uuid(value: UUID | str) -> UUID:
    return value if isinstance(value, UUID) else UUID(value)


class AccountsRepository:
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

    def add(self, account: Account) -> Account:
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO accounts (id) VALUES (%s) RETURNING id",
                (str(account.id),),
            )
            row = cur.fetchone()
        return Account(id=_to_uuid(row[0]))

    def search(self, account_id: UUID) -> Account | None:
        with self._cursor() as cur:
            cur.execute(
                "SELECT id FROM accounts WHERE id = %s",
                (str(account_id),),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return Account(id=_to_uuid(row[0]))

    def delete(self, account_id: UUID) -> bool:
        with self._cursor() as cur:
            cur.execute(
                "DELETE FROM accounts WHERE id = %s",
                (str(account_id),),
            )
            return cur.rowcount > 0

    def list(self) -> list[Account]:
        with self._cursor() as cur:
            cur.execute("SELECT id FROM accounts ORDER BY id")
            rows = cur.fetchall()
        return [Account(id=_to_uuid(row[0])) for row in rows]

    def update(self, account: Account) -> Account | None:
        with self._cursor() as cur:
            cur.execute(
                "UPDATE accounts SET id = %s WHERE id = %s RETURNING id",
                (str(account.id), str(account.id)),
            )
            row = cur.fetchone()
        if row is None:
            return None
        return Account(id=_to_uuid(row[0]))
