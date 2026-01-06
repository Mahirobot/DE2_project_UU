#!/usr/bin/env python3
"""
Analytics consumer: reads JSON from Pulsar, enriches via GitHub API,
then writes into Postgres.
"""
import os
import re
import json
import datetime
import requests
import psycopg2
from pulsar import Client

# ─── CONFIG FROM ENV ────────────────────────────────────────────────────────
PULSAR_URL = os.getenv("PULSAR_SERVICE_URL", "pulsar://localhost:6650")

DB_HOST  = os.getenv("DB_HOST",  "localhost")
DB_NAME  = os.getenv("DB_NAME",  "github_analytics")
DB_USER  = os.getenv("DB_USER",  "github")
DB_PASS  = os.getenv("DB_PASS",  "secret")
DB_PORT  = os.getenv("DB_PORT",  "5432")
DB_URL   = os.getenv("DB_URL") or (
    f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")
GH_HEADERS   = {"Authorization": f"token {GITHUB_TOKEN}"} if GITHUB_TOKEN else {}

TOPIC        = "persistent://public/default/main-topic"
SUBSCRIPTION = "analytics-sub"

# ─── CONNECT ────────────────────────────────────────────────────────────────
conn     = psycopg2.connect(DB_URL)
cur      = conn.cursor()
client   = Client(PULSAR_URL)
consumer = client.subscribe(TOPIC, subscription_name=SUBSCRIPTION)

print(f"[{datetime.datetime.now()}] Consumer started on {TOPIC}")

# ─── LOOP ──────────────────────────────────────────────────────────────────
while True:
    msg  = consumer.receive()
    data = json.loads(msg.data())

    # 1) Commit count via GitHub API pagination
    commits = 0
    try:
        r    = requests.get(data["commits_url"], headers=GH_HEADERS, params={"per_page": 1})
        link = r.headers.get("Link", "")
        m    = re.search(r"&page=(\d+)>; rel=\"last\"", link)
        commits = int(m.group(1)) if m else len(r.json())
    except Exception:
        pass

    # 2) Detect unit test directories
    has_tests = False
    try:
        owner_repo = data["name"]
        r = requests.get(f"https://api.github.com/repos/{owner_repo}/contents",
                         headers=GH_HEADERS)
        if r.status_code == 200:
            items = r.json()
            has_tests = any(
                item.get("type") == "dir" and "test" in item.get("name","").lower()
                for item in items
            )
    except Exception:
        pass

    # 3) Detect GitHub Actions workflows
    has_ci = False
    try:
        r = requests.get(
            f"https://api.github.com/repos/{owner_repo}/contents/.github/workflows",
            headers=GH_HEADERS
        )
        has_ci = (r.status_code == 200 and isinstance(r.json(), list) and len(r.json())>0)
    except Exception:
        pass

    # Debug log
    print(
        f"[{datetime.datetime.now()}] RECEIVED "
        f"id={data['id']} name={data['name']} "
        f"commits={commits} tests={has_tests} ci={has_ci}"
    )

    # Insert into Postgres
    cur.execute(
        """
        INSERT INTO repos (id, name, language, commits, has_tests, has_ci)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON CONFLICT (id) DO NOTHING
        """,
        (
            data.get("id"),
            data.get("name"),
            data.get("language"),
            commits,
            has_tests,
            has_ci
        )
    )
    conn.commit()
    consumer.acknowledge(msg)

# Never reached
client.close()
cur.close()
conn.close()
