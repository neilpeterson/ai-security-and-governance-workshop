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

## Test

The tests use a small SQLite database, so they need no Azure. Run `make test` at the root of the repo for every test, or only these:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -t . tests
```
