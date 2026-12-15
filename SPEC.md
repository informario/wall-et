# Transaction core

Single replica services

## Services

### Gateway
Handles 3 calls:
1. Sign up
2. Balance
3. Transfer

### Message broker
RabbitMQ. Middleware wrapper should be implemented to uncouple the main services from RabbitMQ

Messages between gateway and main services implemented in Protobuf

### Balance
Given an user, calculates balance from ledger_entries

### Transfer
Given a sender, a receiver and an amount, it verifies that sender has enough balance and creates two entries in the ledger: one debiting sender and one crediting receiver.

### Database
3 Tables:
1. accounts: id
2. ledger_entries: id, transaction_id, account_id, amount, timestamp
3. transactions: id, idempotency_key, timestamp
