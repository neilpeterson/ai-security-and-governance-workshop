# Mock ticketing API

A small FastAPI service holding Northwind's invoice exceptions. The OpenAPI spec is at `/openapi.json` and the interactive docs are at `/docs`.

| Method | Path | Does |
|--------|------|------|
| GET | `/tickets` | List tickets; filter by status, queue, vendor, PO or invoice |
| GET | `/tickets/{ticket_id}` | One ticket with its comments |
| POST | `/tickets/{ticket_id}/comments` | Add a comment |
| PUT | `/tickets/{ticket_id}/status` | Change status |

Resolving a ticket needs a cause, resolution, reason, `recommended_by` and `approved_by`, and the two names must differ. A resolved ticket cannot be changed.

**The API does not authenticate callers.** Names in requests are taken on trust, and the IP allow list is the only control until the API goes behind API Management in module 3.3.

## Run locally

Needs Python 3.11 or later. First generate a local database with `python3 generate.py --sqlite out/tickets.db` in `seed-data`, then:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
```

```bash
TICKETS_SQLITE=../seed-data/out/tickets.db .venv/bin/uvicorn app.main:app --port 8080
```

## Test

```bash
.venv/bin/python -m unittest discover -t . tests
```
