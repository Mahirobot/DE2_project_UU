#!/usr/bin/env python3
import os
import time
import json
import requests
import datetime
from dateutil.relativedelta import relativedelta
from pulsar import Client

# Read configuration from environment
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
PULSAR_URL   = os.getenv("PULSAR_SERVICE_URL", "pulsar://localhost:6650")

BASE    = "https://api.github.com/search/repositories"
headers = {"Authorization": f"token {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}

def safe_get(url, headers=None, params=None, max_retries=3):
    """Perform GET with rate‐limit backoff and header checking."""
    backoff = 1
    for attempt in range(1, max_retries + 1):
        resp = requests.get(url, headers=headers, params=params)
        # On success, check if quota is exhausted
        if resp.status_code == 200:
            remaining = int(resp.headers.get("X-RateLimit-Remaining", 0))
            reset_ts  = int(resp.headers.get("X-RateLimit-Reset", time.time()))
            print(f"[DEBUG] Remaining: {remaining}, Resets at: {time.strftime('%H:%M:%S', time.localtime(reset_ts))}")
            if remaining < 1:
                sleep_for = reset_ts - time.time() + 1
                time.sleep(max(sleep_for, 0))
            return resp

        # If rate‐limited, sleep until reset and retry
        if resp.status_code == 429:
            reset_ts  = int(resp.headers.get("X-RateLimit-Reset", time.time() + backoff))
            sleep_for = reset_ts - time.time() + 1
            time.sleep(max(sleep_for, 0))
        else:
            # For other errors, exponential backoff
            time.sleep(backoff)
            backoff *= 2

    resp.raise_for_status()
    return resp  # in case last attempt succeeded with non‐200

def run_ingest():
    client   = Client(PULSAR_URL)
    producer = client.create_producer("persistent://public/default/main-topic")

    today = datetime.date.today()
    date  = today - relativedelta(years=1)
    delta = datetime.timedelta(days=1)

    while date < today:
        date_str = date.isoformat()
        print(f"[INFO] Starting ingest for date: {date_str}")
        page     = 1
        MAX_PAGES = 10  # GitHub only allows 1000 results → 10 pages if per_page=100
        
        while True:
            if page > MAX_PAGES:
                break
            params = {
                "q":        f"created:{date_str}..{date_str}",
                "per_page": 100,
                "page":     page
            }
            # use safe_get instead of requests.get
            resp = safe_get(BASE, headers=headers, params=params)

            items = resp.json().get("items", [])
            if not items:
                break

            for repo in items:
                payload = {
                    "id":          repo.get("id"),
                    "name":        repo.get("full_name"),
                    "language":    repo.get("language"),
                    "commits_url": repo.get("commits_url"),
                    "has_tests":   False,
                    "has_ci":      False
                }
                producer.send(json.dumps(payload).encode("utf-8"))
                #print(f"[PUBLISHED] {payload['name']}")

            page += 1
            time.sleep(1)

        date += delta

    producer.close()
    client.close()

if __name__ == "__main__":
    run_ingest()
