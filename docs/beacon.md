# TradeGuard Beacon synthetic demo

This branch uses a mock transaction provider. It does not connect to Investec or any bank. The provider interface is an internal seam for future work; it is not an implemented banking adapter.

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

For a Wokwi prototype, the status response maps to three LEDs and a button. GREEN, AMBER and RED use their matching LEDs. UNKNOWN is printed as an unavailable state with all three LEDs off. The API and device interaction have not been tested in Wokwi.
