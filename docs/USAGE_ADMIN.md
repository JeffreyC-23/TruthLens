# Guest quotas and admin usage

## Guest identity

1. Frontend calls `POST /api/guest/session/` once and stores `guest_token` in `localStorage` (`tl_guest_token`).
2. Analyze requests send `X-Guest-Token` when the user is not signed in.
3. Signed-in users send `Authorization: Bearer <supabase jwt>` instead; guest quota does not apply.

## Limits (UTC day)

| Identity | Default daily analyze limit | Env var |
|----------|----------------------------|---------|
| Guest | 2 | `GUEST_DAILY_ANALYZE_LIMIT` |
| Signed-in user | 50 | `USER_DAILY_ANALYZE_LIMIT` |
| Per IP (hash) | 20 | `IP_DAILY_ANALYZE_LIMIT` |

Billable endpoints: `/api/analyze/`, `/api/analyze-url/`, `/api/analyze-image/`, `/api/analyze-video/`.

Over-quota responses are `429` with `{ error, limit, used, resets_at, hint }`.

## Admin access

Either:

- Supabase Dashboard → Auth → user → **App metadata**: `{ "role": "admin" }`, or
- `ADMIN_EMAILS=you@sjsu.edu` and/or `ADMIN_USER_IDS=<uuid>` in `backend/.env`.

Then open the web app, sign in, and visit **Usage** in the top bar (`/admin/usage`).

APIs (admin JWT required):

- `GET /api/admin/me/`
- `GET /api/admin/usage/summary/?from=&to=`
- `GET /api/admin/usage/events/?user_id=&guest_id=&page=`
