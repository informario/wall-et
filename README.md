# About

Wall-ET is a personal project intended to learn (and then) demonstrate knowledge about data intensive applications, distributed systems, argentinian finance concepts and AI-first software development.

## Architecture

This first implementation consists on a single replica of each service.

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

### DAG
Clients send reqs to gateway
Gateway forwards messages to each service, through service queues. There will be a queue per service.
Service forwards responses to gateway single queue
Gateway forwards responses to clients.

<implement diagram in .mmd, store in /docs>

## Messages
Messages are sent in JSON
### Client - Gateway
req_balance(my_account)
res_balance(balance:int)

req_transaction(my_account, his_account, amount, idempotency_key)
res_transaction(success:bool)

req_signup()
res_signup(new_account:uuid)

## Business logic
No security
All new accounts started with balance = 1000
For transaction, sender balance >= amount
Idempotency key based on both identities and timestamp

## Design pattern:
Hexagonal architecture.
Model folder, with business logic.
Use cases that instantiate model objects and call adapters.
Adapters folder, with interfaces to external systems.
Services will be listening from their queues, and for each message run a use case.
