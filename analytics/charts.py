#!/usr/bin/env python3
import os
import psycopg2
import matplotlib.pyplot as plt

# CONFIG FROM ENV
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_NAME = os.getenv("DB_NAME", "github_analytics")
DB_USER = os.getenv("DB_USER", "github")
DB_PASS = os.getenv("DB_PASS", "secret")
DB_PORT = os.getenv("DB_PORT", "5432")

DB_URL = f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# CONNECT 
conn = psycopg2.connect(DB_URL)
cur  = conn.cursor()

def plot_bar(query, title, filename):
    cur.execute(query)
    rows = cur.fetchall()
    if not rows:
        print(f"No data for {title}")
        return
    labels = [str(l) if l is not None else 'Unknown' for l,_ in rows]
    values = [v if v is not None else 0 for _,v in rows]

    plt.figure()
    plt.bar(labels, values)
    plt.xticks(rotation=45, ha="right")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(filename)
    plt.close()
    print(f"Saved chart: {filename}")

if __name__ == "__main__":
    tasks = [
        ("SELECT language, COUNT(*) AS cnt FROM repos GROUP BY language ORDER BY cnt DESC LIMIT 10;",
         "Top 10 Languages by Repo Count",          "top_languages.png"),
        ("SELECT name, commits FROM repos ORDER BY commits DESC LIMIT 10;",
         "Top 10 Repos by Commit Count",             "top_repos_commits.png"),
        ("SELECT language, COUNT(*) AS cnt FROM repos WHERE has_tests GROUP BY language ORDER BY cnt DESC LIMIT 10;",
         "Top 10 Languages with Unit Tests",         "top_languages_with_tests.png"),
        ("SELECT language, COUNT(*) AS cnt FROM repos WHERE has_tests AND has_ci GROUP BY language ORDER BY cnt DESC LIMIT 10;",
         "Top 10 Languages with Tests and CI",       "top_languages_with_tests_ci.png"),
    ]

    for query, title, filename in tasks:
        plot_bar(query, title, filename)

    cur.close()
    conn.close()
