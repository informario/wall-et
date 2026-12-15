import pytest

from model.ledger import (
    INITIAL_BALANCE,
    SYSTEM_ACCOUNT_ID,
    calculate_balance,
    open_account,
    transfer,
)


def test_open_account_starts_with_initial_balance():
    acc, tx, entries = open_account()
    assert calculate_balance(acc.id, entries) == INITIAL_BALANCE
    assert calculate_balance(SYSTEM_ACCOUNT_ID, entries) == -INITIAL_BALANCE
    assert sum(e.amount for e in entries) == 0
    assert all(e.transaction_id == tx.id for e in entries)


def test_transfer_debits_sender_and_credits_receiver():
    sender, _, entries = open_account()
    receiver, _, r_entries = open_account()
    entries.extend(r_entries)

    tx, tx_entries = transfer(
        sender.id,
        receiver.id,
        amount=400,
        sender_balance=calculate_balance(sender.id, entries),
        idempotency_key="tx-1",
    )
    entries.extend(tx_entries)

    assert tx.idempotency_key == "tx-1"
    assert calculate_balance(sender.id, entries) == 600
    assert calculate_balance(receiver.id, entries) == 1400
    assert sum(e.amount for e in entries) == 0


def test_transfer_allows_exact_balance():
    sender, _, s_entries = open_account()
    receiver, _, r_entries = open_account()
    _, tx_entries = transfer(sender.id, receiver.id, INITIAL_BALANCE, INITIAL_BALANCE, "tx-exact")
    all_entries = s_entries + r_entries + tx_entries
    assert calculate_balance(sender.id, all_entries) == 0
    assert calculate_balance(receiver.id, all_entries) == 2 * INITIAL_BALANCE


def test_transfer_rejects_insufficient_balance():
    sender, _, _ = open_account()
    receiver, _, _ = open_account()
    with pytest.raises(ValueError, match="insufficient balance"):
        transfer(sender.id, receiver.id, amount=1001, sender_balance=1000, idempotency_key="tx-2")


@pytest.mark.parametrize("amount", [0, -10])
def test_transfer_rejects_non_positive_amount(amount):
    sender, _, _ = open_account()
    receiver, _, _ = open_account()
    with pytest.raises(ValueError, match="positive"):
        transfer(sender.id, receiver.id, amount=amount, sender_balance=1000, idempotency_key="tx-3")


def test_transfer_rejects_same_account():
    acc, _, _ = open_account()
    with pytest.raises(ValueError, match="differ"):
        transfer(acc.id, acc.id, amount=10, sender_balance=1000, idempotency_key="tx-4")


@pytest.mark.parametrize("key", [None, "", "   "])
def test_transfer_rejects_missing_idempotency_key(key):
    sender, _, _ = open_account()
    receiver, _, _ = open_account()
    with pytest.raises(ValueError, match="idempotency_key"):
        transfer(sender.id, receiver.id, amount=10, sender_balance=1000, idempotency_key=key)


def test_transfer_is_idempotent():
    sender, _, entries = open_account()
    receiver, _, r_entries = open_account()
    entries.extend(r_entries)
    transactions = []

    tx_ids = []
    for _ in range(3):
        tx, tx_entries = transfer(
            sender.id,
            receiver.id,
            amount=700,
            sender_balance=calculate_balance(sender.id, entries),
            idempotency_key="tx-dup",
            existing_transactions=transactions,
        )
        tx_ids.append(tx.id)
        if tx_entries:
            transactions.append(tx)
            entries.extend(tx_entries)

    assert len(transactions) == 1
    assert len(set(tx_ids)) == 1
    assert calculate_balance(sender.id, entries) == 300
    assert calculate_balance(receiver.id, entries) == 1700
    assert sum(e.amount for e in entries) == 0
