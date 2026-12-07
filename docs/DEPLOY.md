# Deploy TruthLens

Do this after the app is ready to show. The site is two pieces: the React app on Vercel, and the Django API on Render. Saved conversations live in the Supabase Postgres database that already handles login.

Do not commit API keys, `DATABASE_URL`, or `backend/.env`. Set secrets in each host's dashboard.

The repo does not have a `Dockerfile` or `gunicorn` yet. Finish the code changes in step 2 before creating the Render service.

## 1. Accounts

1. Sign in to [Vercel](https://vercel.com) with GitHub. This hosts the React site.
2. Sign in to [Render](https://render.com) with GitHub. This hosts the Django API. Use an instance with at least 2 GB of RAM so video transcription is not killed. Free instances sleep and usually cut off a request before a video finishes.
3. In the Supabase project used for login, open **Project Settings → Database** and copy the connection string (URI). Keep it outside the repo. It contains the database password. Prefer the direct or session connection (port 5432).

Do not deploy yet.

## 2. Code the API still needs

Add these before the first Render deploy.

- Add `gunicorn` to `backend/requirements.txt`.
- In `backend/truthlens/settings/production.py`, behind Render's proxy, set:

  ```python
  SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
  ```

  `SECURE_SSL_REDIRECT` is already on. Without the proxy header, every request redirects forever.

- Add a `Dockerfile` at the repo root that installs Python, `ffmpeg`, and `ffprobe`, installs `backend/requirements.txt`, and starts:

  ```text
  gunicorn truthlens.wsgi:application --bind 0.0.0.0:$PORT --timeout 300 --workers 1
  ```

  Working directory is `backend`. One worker is enough: analysis already uses threads, and Whisper loads a model per process. The 300 second timeout covers a video download plus local transcription.

Commit and push that to `main`.

## 3. Create the API on Render

New **Web Service**, repo `JeffreyC-23/TruthLens`, environment **Docker**.

Set these in the Render dashboard. Use the new keys if the old ones were rotated.

| Name | Value |
| :--- | :--- |
| `DJANGO_SETTINGS_MODULE` | `truthlens.settings.production` |
| `DJANGO_SECRET_KEY` | a long random string, not the local `.env` value if that file may have been exposed |
| `ALLOWED_HOSTS` | the Render hostname, for example `truthlens-api.onrender.com` |
| `CORS_ALLOWED_ORIGINS` | the Vercel origin from step 5, including `https://` |
| `OPENAI_API_KEY` | OpenAI key |
| `GEMINI_API_KEY` | Gemini key for the billed project |
| `GEMINI_MODEL` | `gemini-3.8-flash` |
| `ANTHROPIC_API_KEY` | Anthropic key |
| `SUPABASE_URL` | the project URL, `https://<ref>.supabase.co` |
| `DATABASE_URL` | the URI from step 1 |
| `ADMIN_EMAILS` | comma-separated admin emails for the usage dashboard |
| `WHISPER_MODEL` | `base` |

`CORS_ALLOWED_ORIGINS` can be a placeholder until Vercel assigns a URL. Update it and redeploy the API after step 5.

`wsgi.py` already defaults to `truthlens.settings.production`.

## 4. Create the tables

From `backend/`, with `DATABASE_URL` pointing at Supabase:

```bash
python manage.py migrate
```

That creates `conversations`, `messages`, `analysis_results`, and `usage_events`.

Then, in the Supabase SQL editor, turn on row level security for those four tables and add no policies for `anon` or `authenticated`. Django connects as the database owner and can still use them. The public Supabase key must not be able to read conversations through the Data API.

## 5. Create the site on Vercel

Import `JeffreyC-23/TruthLens`. Set the root directory to `frontend`. Build command is `npm run build`. Output directory is `dist`.

Set these before the build. Vite bakes them in, so changing one means deploying again.

| Name | Value |
| :--- | :--- |
| `VITE_API_URL` | `https://<render-host>/api` |
| `VITE_SUPABASE_URL` | the same project URL as `SUPABASE_URL` |
| `VITE_SUPABASE_ANON_KEY` | the anon key, not the service role key |

After Vercel prints the site URL:

- Put that exact origin in Render's `CORS_ALLOWED_ORIGINS` and redeploy the API.
- In Supabase Auth, set the site URL to the Vercel URL and add `<vercel-url>/**` as a redirect URL.

## 6. Check the live site

1. Open the Vercel URL and sign in.
2. Run one text analysis, one link, one photo, and one short video.
3. Refresh the page and confirm the thread is still in the sidebar.
4. Open the admin usage page with an email listed in `ADMIN_EMAILS`.

Text, link, and photo checks should finish in well under a minute. A video with no captions is the slow path: download, `ffmpeg`, then Whisper on CPU.
