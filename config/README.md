# 📈🩺 Data Pipeline Health: Observability & Alerting Agent

A containerized Data Observability service that monitors data pipelines for silent failures. It acts as an external agent, profiling Postgres tables, detecting anomalies in freshness/volume, and alerting via Slack.

- Configure via `config.yaml`.

## Notes
- **Observer:** Python (SQLAlchemy + Pandas) profiles the target database.
- **Brain:** Anomaly detection (Z-Score & Thresholds).
- **Memory:** SQLite stores historical metadata for trend analysis.
- **Interface:** FastAPI (Backend) & Streamlit (Dashboard).
- **Deployment:** Docker & Docker Compose.

## Tech
**Language:** Python 3.10+
**Containerization:** Docker, Docker Compose
**Backend:** FastAPI, Uvicorn
**Scheduling:** APScheduler
**Database:** SQLite, PostgreSQL (Monitored Target)
**Visualization:** Streamlit, Plotly
**Alerting:** Slack Webhooks
**Libraries:** pandas, sqlalchemy, pyyaml, requests

## Visuals
### 1. Real-time Alerting (Slack)
*Instant notifications when data is stale or volume drops.*
![Slack Alert](images/slack_alert.png)

### 3. Automated Execution (Docker Logs)
*The scheduler running checks in the background.*
![Terminal Logs](images/terminal_logs.png)


## ⚙️ How to Run

### 1. Prerequisites
- Docker & Docker Compose
- A Postgres Database
- A Slack Webhook URL

### 2. Configuration
1. Clone the repository.

2. Create a `.env` file in the root:
   ```ini
   DB_HOST=host.docker.internal
   DB_PORT=5432
   DB_NAME=your_db
   DB_USER=your_user
   DB_PASSWORD=your_password
   SLACK_WEBHOOK_URL=https://hooks.slack.com/...