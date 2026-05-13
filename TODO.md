# TruthLens – Technical Debt & Roadmap

## Do Now

### 1. Analysis Result Caching ✅ DONE (2026-04-26)
**Goal:** Reduce LLM cost (the dominant runtime expense).
- **Issue:** Every request to `AnalyzeView`, `AnalyzeUrlView`, or `AnalyzeImageView` makes 3 live LLM calls regardless of whether the same text was analyzed seconds ago.
- **Fix:** Hash the input (SHA-256 of normalized text / URL) and cache the JSON result using Django's built-in cache framework. `LocMemCache` is enough for a single instance; `DatabaseCache` covers multiple workers.
- **Action items:**
  - Add a `@cache_analysis` decorator or helper in `analysis/services/orchestrator.py`.
  - Set a TTL of ~24 hours (credibility verdicts can change).
  - Wire the cache backend in `truthlens/settings/base.py` under `CACHES`.
- **Status:** `_cache_key()` helper added to `orchestrator.py`. Both `run_analysis` and `run_analysis_image` check cache before any LLM call; results stored with 24h TTL. `CACHES` wired in `base.py` using `LocMemCache`.
- **Note for next agent:** `LocMemCache` is in-process and wiped on every server restart — hit rate is low in practice. If the server restarts frequently or you move to multiple workers, upgrade to `DatabaseCache` (requires `python manage.py createcachetable`) or Redis. The cache logic in `orchestrator.py` is already backend-agnostic — only `CACHES` in `base.py` needs to change.

### 2. Add Tests ✅ DONE (2026-04-26)
**Goal:** Catch regressions without hitting real LLMs.
- **Issue:** `tests/` contains only `.gitkeep`. The orchestrator aggregation logic (`_aggregate` in `analysis/services/orchestrator.py`) and both serializers (`analysis/serializers.py`) are pure Python and trivially unit-testable.
- **Action items:**
  - Unit-test `_aggregate`: assert label thresholds, deduplication, and single-agent passthrough.
  - Unit-test `AnalyzeRequestSerializer` and `AnalyzeUrlRequestSerializer` edge cases (too-short text, bare URLs, invalid schemes).
  - Mock LLM calls in integration tests to avoid real API spend.
- **Status:** 27 tests added in `backend/analysis/tests/` (3 files: `test_aggregate.py`, `test_serializers.py`, `test_views.py`). All pass. No real LLM calls made. Run with: `cd backend && .venv/Scripts/python.exe manage.py test analysis`.
- **Note for next agent:** Tests use `unittest.mock.patch` to mock `run_analysis` and `fetch_page_text`. Throttle is patched via `AnalysisAnonRateThrottle.allow_request` in `setUpClass` — do not remove this or view tests will return 429. Also fixed a real serializer bug during this work: `ftp://` URLs were previously accepted (normalized to `https://ftp://...`); explicit scheme rejection was added to `validate_url` in `serializers.py`.

### 3. Fix Stale Documentation ✅ DONE (2026-04-26)
**Goal:** Avoid misleading new contributors.
- **Issue:** `docs/GETTING_STARTED.md` describes a FastAPI/uvicorn setup (`uvicorn main:app`) and references `chat-upload.html`, but the backend is Django and both of those are gone.
- **Fix:** Update `docs/GETTING_STARTED.md` to reflect the Django dev server (`python manage.py runserver`) and the current three-endpoint API.
- **Status:** `GETTING_STARTED.md` fully rewritten — Django architecture, correct run commands, env setup via `.env.example`, all three endpoints documented, FastAPI/uvicorn/`chat-upload.html` references removed.

### 4. Add `.env.example` ✅ DONE (2026-04-26)
**Goal:** Zero-friction onboarding.
- **Issue:** `base.py` reads six env variables (`DJANGO_SECRET_KEY`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, plus optional throttle overrides). New contributors must discover them by trial and error.
- **Fix:** Add a `backend/.env.example` listing every key with a placeholder value and a one-line description.
- **Status:** `backend/.env.example` already existed with all keys. Added per-key one-line descriptions and source URLs (e.g. where to generate `DJANGO_SECRET_KEY`, where to get each API key).

### 5. Verify `truthlens/exceptions.py` Exists ✅ DONE (2026-04-26)
**Goal:** Prevent a silent startup crash.
- **Issue:** `base.py` sets `EXCEPTION_HANDLER = 'truthlens.exceptions.throttle_exception_handler'` but the file wasn't found during review. If it's missing, any 429 response will raise an `ImportError`.
- **Fix:** Confirm the file exists. If it doesn't, create it with a minimal handler that returns `{"error": "Too many requests. Try again later.", "retry_after": ...}`.
- **Status:** File exists at `backend/truthlens/exceptions.py`. Handler returns structured JSON with `error`, `message`, and `retry_after_seconds` fields on 429. No changes needed.

---

## Do Soon

### 6. LLM Spend Protection
**Goal:** Prevent runaway API bills.
- **Issue:** The current `AnonRateThrottle` caps at 3 requests/minute per IP, but a single IP rotating requests over hours — or many IPs — can still generate significant LLM spend. There is no daily budget cap.
- **Note:** Embedding a static API key in the React bundle or checking `Referer` headers does not help — both are trivially bypassed by any non-browser client.
- **Action items:**
  - Add a per-IP daily request counter in Django's cache (e.g., 20 AI calls/day per IP).
  - Add a server-side daily spend circuit breaker: track estimated token cost per day and 503 when it exceeds a configured threshold (`MAX_DAILY_LLM_SPEND` env var).
  - Configure Cloudflare or equivalent WAF in front of the API for bot detection.

### 7. Structured Logging
**Goal:** Make server-side errors debuggable in production.
- **Issue:** `views.py` uses `logger.exception(...)` but `base.py` has no `LOGGING` config, so Django's default formatter is used — noisy in dev, potentially silent for warnings in production.
- **Fix:** Add a `LOGGING` block to `base.py` with a JSON formatter for production and a human-readable formatter for local dev. Log agent name, latency, and response label on each successful analysis.

---

## Defer (Do When Justified)

### 8. Asynchronous Task Queue (Celery + Redis)
**Trigger:** Adopt when P95 analysis latency exceeds acceptable UX thresholds under real load, or when you need to support analyses longer than ~60 seconds.
- **Current state:** Agents already run in parallel via `ThreadPoolExecutor` in `orchestrator.py`. The HTTP connection stays open for the slowest agent, but with a 3 req/min throttle, concurrency is not the bottleneck.
- **When you add it:** Return a `task_id` from `AnalyzeView`, poll via `GET /api/task/<id>/status/`, and wire Celery with Redis as the broker.

### 9. PostgreSQL
**Trigger:** Adopt when you add the first persisted model (e.g., `AnalysisResult` for history, user accounts).
- **Current state:** The database has zero writes. SQLite is fine. `models.py` is intentionally empty for MVP.
- **When you add it:** Update `DATABASES` in `base.py` and migrate. Pair this with the first feature that requires persistence.

### 10. Containerization (Docker)
**Trigger:** Adopt when you are ready for a shared staging environment or CI-based deployment.
- **When you add it:** A single `Dockerfile` for Django + a `docker-compose.yml` with Postgres + Redis (if Celery is also in) is sufficient. No need to do this before you have a deployment target.
