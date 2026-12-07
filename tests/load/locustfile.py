"""Locust load/stress test for the TruthLens API (run against mock mode).

Each simulated user behaves like a guest in the React app:
  1. POST /api/guest/session/   -> get a guest token (once, on start)
  2. POST /api/analyze/         -> analyze article text        (most common)
  3. GET  /api/guest/quota/     -> check remaining quota
  4. POST /api/analyze/ (bad)   -> too-short text, expects HTTP 400

See tests/load/README.md for how to start the server and run this file.
"""

import random

from locust import HttpUser, between, task

SAMPLE_TEXTS = [
    "Scientists announced today that drinking eight glasses of lemon water "
    "every morning completely cures all known diseases, according to a study "
    "nobody has been able to find.",
    "The city council voted 7-2 on Tuesday to approve the new transit budget, "
    "which includes funding for three additional bus routes starting next year.",
    "BREAKING: Anonymous sources confirm that a major bank will collapse "
    "tomorrow. Withdraw all your money immediately before it is too late!",
    "A local bakery reported record sales this weekend after introducing a "
    "seasonal pumpkin loaf, according to the owner interviewed by the paper.",
]


class TruthLensGuest(HttpUser):
    # Short think time so a modest number of users generates real pressure.
    wait_time = between(0.5, 1.5)

    def on_start(self):
        with self.client.post(
            "/api/guest/session/", name="POST /api/guest/session/", catch_response=True
        ) as resp:
            if resp.status_code == 201:
                self.token = resp.json()["guest_token"]
                resp.success()
            else:
                self.token = ""
                resp.failure(f"guest session failed: {resp.status_code}")

    @property
    def headers(self):
        return {"X-Guest-Token": self.token}

    @task(6)
    def analyze_text(self):
        self.client.post(
            "/api/analyze/",
            json={"text": random.choice(SAMPLE_TEXTS)},
            headers=self.headers,
            name="POST /api/analyze/",
        )

    @task(2)
    def check_quota(self):
        self.client.get(
            "/api/guest/quota/", headers=self.headers, name="GET /api/guest/quota/"
        )

    @task(1)
    def invalid_input(self):
        # Validation errors are the *expected* result, so count 400 as success.
        with self.client.post(
            "/api/analyze/",
            json={"text": "too short"},
            headers=self.headers,
            name="POST /api/analyze/ (invalid, expect 400)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 400:
                resp.success()
            else:
                resp.failure(f"expected 400, got {resp.status_code}")
