# TruthLens browser extension

Analyze **highlighted text** on any site via the same Django API as the web app (`POST /api/analyze/`).

## Install (Chrome, Edge, Brave)

1. Start the backend: `python manage.py runserver` (from `backend/`).
2. Open `chrome://extensions` (or `edge://extensions`).
3. Turn on **Developer mode**.
4. Click **Load unpacked** and choose this folder: `browser-extension/`.
5. Optional: pin the TruthLens icon to the toolbar.

## Use

1. On any webpage, select **at least 50 characters** (same rule as the web app).
2. **Right-click** the selection.
3. Click **Analyze selection with TruthLens**.
4. A popup window shows the verdict; use **Options** if your API is not `http://127.0.0.1:8000/api`.

## Options

Set **API base URL** to match your backend (e.g. `https://your-host.com/api`). The first time you use a non-localhost URL, the browser will ask permission to access that host.

## Notes

- This extension only sends **text you selected** to your server; it does not read whole pages.
- URL-based or image analysis are not included here (only text selection).
