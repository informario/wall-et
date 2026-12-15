from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterable
from uuid import UUID, uuid4

INITIAL_BALANCE = 1000
SYSTEM_ACCOUNT_ID = UUID(int=0)


@dataclass(frozen=True)
class Account:
    id: UUID = field(default_factory=uuid4)


@dataclass(frozen=True)
class Transaction:
    id: UUID
    idempotency_key: str
    timestamp: datetime


@dataclass(frozen=True)
class LedgerEntry:
    id: UUID
    transaction_id: UUID
    account_id: UUID
    amount: int
    timestamp: datetime


def calculate_balance(account_id: UUID, entries: Iterable[LedgerEntry]) -> int:
    return sum(e.amount for e in entries if e.account_id == account_id)


def open_account(now: datetime | None = None) -> tuple[Account, Transaction, list[LedgerEntry]]:
    ts = now or datetime.now(timezone.utc)
    account = Account()
    tx = Transaction(uuid4(), f"signup:{account.id}", ts)
    entries = [
        LedgerEntry(uuid4(), tx.id, SYSTEM_ACCOUNT_ID, -INITIAL_BALANCE, ts),
        LedgerEntry(uuid4(), tx.id, account.id, INITIAL_BALANCE, ts),
    ]
    return account, tx, entries


def transfer(
    sender_id: UUID,
    receiver_id: UUID,
    amount: int,
    sender_balance: int,
    idempotency_key: str | None = None,
    existing_transactions: Iterable[Transaction] = (),
    now: datetime | None = None,
) -> tuple[Transaction, list[LedgerEntry]]:
    if not idempotency_key or not idempotency_key.strip():
        raise ValueError("idempotency_key is required")
    if amount <= 0:
        raise ValueError("amount must be positive")
    if sender_id == receiver_id:
        raise ValueError("sender and receiver must differ")

    for existing in existing_transactions:
        if existing.idempotency_key == idempotency_key:
            return existing, []

    if sender_balance < amount:
        raise ValueError("insufficient balance")

    ts = now or datetime.now(timezone.utc)
    tx = Transaction(uuid4(), idempotency_key, ts)
    entries = [
        LedgerEntry(uuid4(), tx.id, sender_id, -amount, ts),
        LedgerEntry(uuid4(), tx.id, receiver_id, amount, ts),
    ]
    return tx, entries
