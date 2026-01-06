
# DE2 Streaming Pipeline

An end-to-end **GitHub → Pulsar → PostgreSQL → Visualization** streaming pipeline managed via Docker Compose. Ingest GitHub repository metadata, enrich it, store it in Postgres, and generate analysis charts with a few simple commands.

## Prerequisites

* **Docker** & **Docker Compose** (plugin or standalone)
* A **GitHub Personal Access Token (PAT)** with `repo` scope
* **Git CLI** (for cloning via SSH or HTTPS)

## Good to know
* `sudo` command might need to be used before all commands if terminal says **Permission denied**

## 1. Clone the Repository

**SSH** (if you have an SSH key registered with GitHub):

```bash
git clone git@github.com:Mahirobot/DE2_project_UU.git
```
Since the SSH will not work for you (Teachers), follow the step below!

**HTTPS + PAT**:
Here is the Token you will have to use: ADD TOKEN HERE
```bash
git clone https://<USERNAME>:<YOUR_TOKEN>@github.com/Mahirobot/DE2_project_UU.git
```

```bash
cd DE2_project_UU.git
```

## 2. Configure Access

Environment variables (such as GitHub token, database settings) are already hardcoded in docker-compose.yml

Before building the analytics container, you must ensure that the wait-for-postgres.sh script has execute permissions. Without this, the container build may fail or the script may not run correctly during container startup. This is what you need to do:
```bash
chmod +x analytics/wait-for-postgres.sh
```
This ensures the script is executable inside the container and avoids permission errors during runtime.


## 3. Start the Pipeline

Build and start all services in detached mode:

```bash
docker-compose up --build -d
```
# Note:
If the command docker-compose does not work, then updating to the newer version and using:
```bash
docker compose up --build -d
```
Without the dash line, should make it work. 

The following services will be launched:

* **pulsar**   – Apache Pulsar standalone broker (ports `6650`, `8080`)
* **postgres** – PostgreSQL 15 with `repos` table initialized (port `5432`)
* **ingest**   – Python service producing GitHub metadata → Pulsar
* **analytics**– Python service consuming Pulsar → enriching → Postgres

## 4. Monitor Progress

Since data flows through multiple components, open two terminals to follow logs:
*It can take some time for it to start*

* **Ingest logs**:

  ```bash
  docker-compose logs -f ingest
  ```
* **Analytics logs**:

  ```bash
  docker-compose logs -f analytics
  ```

## 5. Verify Pulsar Health

Check that the Pulsar HTTP admin API is responding:

```bash
curl http://localhost:8080/admin/v2/clusters
# Expected output: ["standalone"]
```

## 6. Inspect the Database

After a few minutes of streaming, verify that rows are being inserted:

```bash
docker-compose exec postgres \
  psql -U github -d github_analytics \
  -c "SELECT COUNT(*) AS total_repos FROM repos;"
```

View the `repos` table schema:

```bash
docker-compose exec postgres \
  psql -U github -d github_analytics \
  -c "\d repos"
```

## 7. Generate Analysis Charts

Run the chart generation script inside the analytics container. Might wanna create a new terminal:

```bash
docker-compose exec analytics python charts.py
```

The charts will be saved in the analytics/ folder.
* `top_languages.png`
* `top_repos_commits.png`
* `top_languages_with_tests.png`
* `top_languages_with_tests_ci.png`

## 8. Stop & Tear Down

Stop all containers and remove the Postgres data volume:

```bash
docker-compose down
```

To rebuild and restart:

```bash
docker-compose up --build -d
```
## NOTES:
If port 5432 is already in use on your machine, Postgres may fail to start. Stop any conflicting services or change the host port in docker-compose.yml.

This project includes a helper script called `wait-for-postgres.sh`, used by the `analytics` service to ensure that PostgreSQL is fully up and accepting connections before the consumer starts.

Without this, the analytics container may crash due to trying to connect too early.

**How it works:**

- It uses `pg_isready` (from `postgresql-client`) to check database readiness.
- Once Postgres responds, the script automatically launches `github_consumer.py`.

This script is defined as the default command in the `analytics` Dockerfile:

```Dockerfile
CMD ["./wait-for-postgres.sh"]
```

It can be found in:
```bash
DE2-FinalProject/analytics/wait-for-postgres.sh
```

No manual action is needed, it's run automatically when the analytics container starts.

