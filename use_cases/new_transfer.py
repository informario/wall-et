from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from model.ledger import calculate_balance, transfer
from use_cases.ports import LedgerPort, TransactionsPort

Status = Literal["ok"] | Exception


class NewTransfer:
    def __init__(
        self,
        transactions: TransactionsPort,
        ledger: LedgerPort,
    ) -> None:
        self._transactions = transactions
        self._ledger = ledger

    def run(
        self,
        sender_id: UUID,
        receiver_id: UUID,
        amount: int,
        idempotency_key: str,
        now: datetime | None = None,
    ) -> tuple[str, Status]:
        try:
            existing = (
                self._transactions.search_by_idempotency_key(idempotency_key)
                if idempotency_key and idempotency_key.strip()
                else None
            )
            sender_balance = (
                0
                if existing is not None
                else calculate_balance(sender_id, self._ledger.list_by_account(sender_id))
            )

            tx, entries = transfer(
                sender_id=sender_id,
                receiver_id=receiver_id,
                amount=amount,
                sender_balance=sender_balance,
                idempotency_key=idempotency_key,
                existing_transactions=(existing,) if existing is not None else (),
                now=now,
            )

            if entries:
                self._transactions.add(tx)
                for entry in entries:
                    self._ledger.add(entry)

            return tx.idempotency_key, "ok"
        except Exception as e:
            return idempotency_key, e
