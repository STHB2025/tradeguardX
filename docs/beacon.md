# TradeGuard Beacon synthetic demo and future provider contract

This branch uses synthetic transaction fixtures shaped like the documented Investec Private Banking responses. It does not connect to Investec or any bank. No OAuth, credentials, token handling, HTTP calls or banking access are implemented.

## Start locally

Start PostgreSQL, migrate and start the API using the [README](../README.md). Open `http://localhost:8000/docs`.

## Try the Beacon states

Refresh loads a repeatable synthetic fixture. Pick a scenario using the query string:

```bash
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=green'
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=amber'
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=red'
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=empty'
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=stale'
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=unavailable'
curl -X POST 'http://localhost:8000/v1/beacon/refresh?scenario=duplicate'
curl http://localhost:8000/v1/beacon/status
curl http://localhost:8000/v1/beacon/events
```

The current demo thresholds use unconverted USD fixture values: below 1,000 is GREEN, 1,000 through 9,999.99 is AMBER, and 10,000 or more is RED for debit transactions. A missing, stale or unavailable feed produces UNKNOWN. These are only Beacon demonstration rules, not financial or regulatory assessment.

AMBER and RED events require acknowledgement. Send the current `event_id` to the acknowledgement endpoint:

```bash
curl -X POST http://localhost:8000/v1/beacon/acknowledge \
  -H 'Content-Type: application/json' \
  -d '{"event_id":"EVENT_ID_FROM_STATUS"}'
```

Acknowledgement records that the alert was seen. It does not change the Beacon state, create a TradeGuard approval, approve a payment or release funds. Repeating acknowledgement returns the existing record.

## What is simulated

Transaction fixtures, provider availability and provider timestamps are synthetic. Event normalization, duplicate suppression, history, state selection, and acknowledgement persistence use the PostgreSQL database. There is no Investec client, account access, transaction polling, webhook, or live banking response in this branch.

## Investec provider contract

`InvestecProviderContract` in `app/beacon/providers.py` defines the future data boundary:

- `list_accounts()` returns the documented account collection shape.
- `get_account_balance(account_id)` returns current balance, available balance and currency.
- `get_account_transactions(account_id, from_date, to_date)` returns normalized typed transaction rows.

The typed records follow Investec's published Private Banking examples: `accountId`, `accountNumber`, `accountName`, `referenceName`, `productName`, `kycCompliant` and `profileId` for accounts; `currentBalance`, `availableBalance` and `currency` for balances; and `type`, `transactionType`, `status`, `description`, `postedOrder`, `postingDate`, `valueDate`, `actionDate`, `transactionDate`, `amount` and `runningBalance` for transactions. Only the documented response fields needed by the contract are modelled. The API reference is dynamically rendered, so these are example-based typed contracts, not a generated or exhaustive OpenAPI client.

The published Private Banking routes are `GET /za/pb/v1/accounts`, `GET /za/pb/v1/accounts/{accountId}/balance`, and `GET /za/pb/v1/accounts/{accountId}/transactions` with optional `fromDate` and `toDate` query dates. The official community quick start shows the response envelopes and example field names: [account, balance and transaction guide](https://investec.gitbook.io/programmable-banking-community-wiki/get-started/api-quick-start-guide/how-to-get-your-transaction-history). The [Investec API Reference](https://developer.investec.com/api-reference) is the source of record for the API; its Private Bank reference is dynamically rendered.

`MockInvestecProvider` implements both the typed data contract and the existing `TransactionProvider` boundary. Its fixtures use clearly synthetic account IDs, masked-looking synthetic card text, ZAR amounts and `source_environment="synthetic"`. On normalization, the event reference is derived from account ID, `postedOrder` and posting date because the published example does not show a separate transaction identifier. The database provider name is `investec_synthetic`; these events remain distinguishable from any future `source_environment="sandbox"` data.

`INVESTEC_SANDBOX_ADAPTER_ENABLED` is `false` by default in `.env.example`. When set to `true`, current provider selection returns an inactive placeholder and Beacon status becomes UNKNOWN. It does not switch on network access. The future authorised adapter can replace that placeholder only after it implements the typed contract and supplies sandbox-origin events.

The authorised adapter integration points are:

1. Implement `InvestecProviderContract` in a separate adapter module using the documented routes and response models.
2. Convert each `InvestecTransaction` into `ProviderTransaction`, preserving `source_environment="sandbox"` and a stable event reference.
3. Expose the adapter through `select_beacon_provider` only after a separate implementation and test review.
4. Keep `refresh_beacon` as the existing persistence, deduplication and status boundary. No public Beacon route contract needs to change for that provider swap.

The current fixture provider is the only selected source while the flag is false. No real Investec connection is available or implied by this contract.

For a Wokwi prototype, the status response maps to three LEDs and a button. GREEN, AMBER and RED use their matching LEDs. UNKNOWN is printed as an unavailable state with all three LEDs off. The API and device interaction have not been tested in Wokwi.
