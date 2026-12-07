# TruthLens load / stress tests

Locust scenarios for the Django REST API. Tests run in **mock mode**
(`TRUTHLENS_MOCK_MODE=1`) against a **throwaway SQLite database**
(`backend/loadtest.sqlite3`, via `truthlens.settings.loadtest`), so no AI
provider is called, no API money is spent, and no real database is touched.

## What is (and is not) measured

- Measured: Django + DRF request handling, guest-token verification, input
  validation, quota checks, and usage-event database writes.
- **Not** measured: latency or rate limits of OpenAI / Gemini / Claude. In
  production, the speed of `/api/analyze/` is dominated by those providers
  (several seconds per request), so real throughput will be much lower.
- Throttles and quotas are raised for the test (`THROTTLE_AI_RATE`,
  `GUEST_DAILY_ANALYZE_LIMIT`, ...). With default settings the API intentionally
  returns HTTP 429 after 3 analyses per minute per client.

## How to run

```bash
# one-time: Python 3.12 venv with the tools
python3.12 -m venv .loadvenv
.loadvenv/bin/pip install -r backend/requirements.txt locust gunicorn

# terminal 1: start the server (mock mode, isolated DB, relaxed limits)
cd backend
export DJANGO_SETTINGS_MODULE=truthlens.settings.loadtest \
       DJANGO_SECRET_KEY=loadtest-secret-not-real TRUTHLENS_MOCK_MODE=1 \
       OPENAI_API_KEY=placeholder GEMINI_API_KEY=placeholder \
       ANTHROPIC_API_KEY=sk-ant-placeholder DATABASE_URL= \
       THROTTLE_AI_RATE=100000/minute THROTTLE_ANON_RATE=100000/minute \
       GUEST_DAILY_ANALYZE_LIMIT=1000000 IP_DAILY_ANALYZE_LIMIT=1000000
../.loadvenv/bin/python manage.py migrate
../.loadvenv/bin/gunicorn truthlens.wsgi:application --workers 2 --threads 4 --bind 127.0.0.1:8000

# terminal 2: load test (50 users) and stress test (600 users)
cd tests/load
../../.loadvenv/bin/locust -f locustfile.py --headless -u 50  -r 10 -t 60s \
  --host http://127.0.0.1:8000 --csv results/load_50users   --html results/load_50users.html
../../.loadvenv/bin/locust -f locustfile.py --headless -u 600 -r 30 -t 90s \
  --host http://127.0.0.1:8000 --csv results/stress_600users --html results/stress_600users.html
```

## Environment of the recorded run

Local Mac (macOS), Python 3.12, gunicorn with 2 workers x 4 threads, SQLite,
Locust running on the **same machine** as the server (so numbers are a
conservative lower bound). Each simulated user waits 0.5-1.5 s between
requests. Traffic mix: 6 analyze, 2 quota check, 1 invalid-input (expects 400),
plus one guest-session request per user at start.

## Results

| Scenario | Users | Duration | Requests | Failures | Throughput | Median | p95 | p99 | Max |
|---|---|---|---|---|---|---|---|---|---|
| Load | 50 | 60 s | 2,955 | 0 (0%) | ~49 req/s | 6 ms | 13 ms | 20 ms | 58 ms |
| Stress | 600 (ramp 30/s) | 90 s | 11,527 | 0 (0%) | ~120 req/s sustained at 600 users (peak 234 req/s during ramp) | 3.3 s | 6.6 s | 8.1 s | 9.2 s |

Per-endpoint numbers, percentiles and charts: `results/load_50users.html`,
`results/stress_600users.html` (open in a browser), plus the raw `*_stats.csv`.

### Interpretation

- Under normal load (50 concurrent users) the API stays fast: p95 of 13 ms
  and no errors.
- Under stress (600 concurrent users) the server saturates at roughly
  120 req/s sustained. Requests queue rather than fail (0 errors), but latency
  rises to several seconds (p95 6.6 s). The practical capacity of this
  single-machine setup is therefore on the order of 100-150 req/s of mock
  traffic.
- Limits found: single gunicorn instance with SQLite for usage-event writes,
  and a load generator sharing the same CPU. A real deployment would use
  PostgreSQL (the code already supports `DATABASE_URL`), more workers, and
  would be bounded by the AI providers' latency and rate limits.
