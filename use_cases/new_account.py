from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from model.ledger import open_account
from use_cases.ports import AccountsPort, LedgerPort, TransactionsPort

Status = Literal["ok"] | Exception


class NewAccount:
    def __init__(
        self,
        accounts: AccountsPort,
        transactions: TransactionsPort,
        ledger: LedgerPort,
    ) -> None:
        self._accounts = accounts
        self._transactions = transactions
        self._ledger = ledger

    def run(self, now: datetime | None = None) -> tuple[UUID | None, Status]:
        try:
            account, tx, entries = open_account(now=now)
            self._accounts.add(account)
            self._transactions.add(tx)
            for entry in entries:
                self._ledger.add(entry)
            return account.id, "ok"
        except Exception as err:
            return None, err
