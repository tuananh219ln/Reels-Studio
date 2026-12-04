# 2026-12-05 — `opentelemetry-api` is capped below 1.46

On 2026-12-04 every CI run of `api` and `e2e` started to fail: `fastapi/telemetry/_asgi.py` calls
`_logs.get_logger("fastapi", __version__, provider, schema_url=...)` and `opentelemetry-api` 1.46.0, a fresh release that
`anthropic` pulls in, takes one positional argument, so every request raised `TypeError`. It is the same for fastapi
0.163.0 to 0.165.1; with `opentelemetry-api` 1.45.0 or 1.44.0 a request works.

## Decision

- `api/pyproject.toml` caps `opentelemetry-api` at `<1.46` (it stays inside anthropic's `<2,>=1.1.0`).
- `tests/test_asgi_telemetry.py` serves one plain request through a bare FastAPI app, so the breakage shows in a test of
  its own and not only in every test at once.
- **Lift the cap** when a fastapi release works with 1.46 or later: install them together and run that test.

## Not done

- `fastapi>=0.115` is still not pinned; this was a transitive release, not a fastapi one.
