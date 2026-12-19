# TradeGuard Demo

This is a synthetic, single-workspace demonstration. Start the API and migrate PostgreSQL using the commands in the [README](../README.md). Open `http://localhost:8000/docs` for the interactive API. No payment is initiated.

## Example requests

Create a trade with a fictional South Africa–Libya shipment.

```bash
curl -X POST http://localhost:8000/demo/trades \
  -H 'Content-Type: application/json' \
  -d '{"buyer":"Example Mediterranean Foods","supplier":"Example Cape Grain Co","origin_country":"ZA","destination_country":"LY","product":"Milled maize","hs_code":"110220","amount":"12500.00","currency":"USD","beneficiary_reference":"DEMO-BENEFICIARY-01"}'
```

The response includes an `id`, `version` of `1`, `trade` and `created_at`. Substitute the returned ID for `TRADE_ID` below.

```bash
curl http://localhost:8000/demo/trades/TRADE_ID
curl -X POST http://localhost:8000/demo/trades/TRADE_ID/preflights
```

A passing preflight returns an ID, `eligible: true`, the trade version and individual check results. For example, a check has `{"name":"international_route","passed":true,"explanation":"Origin and destination must differ for this demo."}`. Use the returned preflight ID in the decision request.

```bash
curl -X POST http://localhost:8000/demo/trades/TRADE_ID/approvals \
  -H 'Content-Type: application/json' \
  -d '{"preflight_id":"PREFLIGHT_ID","decision":"approved"}'
curl http://localhost:8000/demo/trades/TRADE_ID/history
```

To update, `PUT /demo/trades/TRADE_ID` with `{"expected_version":1,"trade":{...}}`, using the complete trade payload. A successful update creates version 2. The earlier preflight can no longer be used for a decision. `GET /demo/trades/TRADE_ID/versions` returns the version history.

## Demonstration rules and limits

Country and currency values use ISO alpha-2 and alpha-3 codes from `pycountry`. The sample preflight requires different origin and destination countries, a six-digit HS code and a demonstration beneficiary reference. These rules are illustrative and do not establish regulatory compliance. An approval records a review decision only. The history endpoint assembles existing records and provides no independent audit assurance.

The demo lacks authentication, tenant separation, restricted database roles and a protected audit ledger. Do not enter real customer information or expose this instance publicly. Independent assessment and additional engineering remain necessary before any public deployment.
