# Project Blueprints for Process9 (AI/ML Engineer)

**Severity:** `medium` | **Revisions:** `2` | **Critic Status:** NEEDS POLISH

---

## 1. Scalable Real‑time Feature Store with Enrichment Pipelines

**Problem Statement:** Build an end‑to‑end feature pipeline that ingests clickstream events, enriches them with user profile data, and serves features to downstream models with 99.5 % uptime, demonstrating the ability to design reliable data‑centric pipelines at scale.

**Suggested Stack:** Python, Kafka, Faust, Feast (feature store), dbt, PostgreSQL, Docker, Kubernetes (GKE Autopilot), Prometheus, Grafana

### MVP Checklist
- [ ] Ingest synthetic click events into Kafka topics
- [ ] Implement a Faust stream processor that joins events with a user profile table
- [ ] Write enriched records to Feast feature store
- [ ] Expose a FastAPI endpoint that returns feature vectors for a given user_id
- [ ] Configure health‑check probes and a fallback cache to achieve ≥99.5 % uptime in a sandbox
- [ ] Instrument latency and error metrics; visualize them on a Grafana dashboard

### High-Severity Scope
- Benchmark pipeline with 1 M events per day
- Demonstrate zero‑downtime rollout using Kubernetes rolling updates
- Add automated regression tests for feature schema consistency

> **Resume Bullet:** Designed and deployed a real‑time feature store pipeline processing 1 M+ daily events, achieving 99.5 % uptime and sub‑30 ms feature‑lookup latency, with full Prometheus‑based observability.

---

## 2. Model‑as‑a‑Service with Health‑Check and Latency Monitoring

**Problem Statement:** Create a lightweight end‑to‑end workflow that trains a churn‑prediction model on synthetic data, registers it in MLflow, and serves predictions via a FastAPI service equipped with health‑checks, fallback caching, and Prometheus metrics to showcase 99.5 % uptime and sub‑40 ms inference latency.

**Suggested Stack:** Python, scikit‑learn, MLflow, FastAPI, Docker, Kubernetes (GKE), Redis, Prometheus, Grafana, GitHub Actions

### MVP Checklist
- [ ] Generate synthetic churn dataset and train a scikit‑learn model
- [ ] Log model artifacts and parameters to an MLflow tracking server
- [ ] Containerize a FastAPI inference service that loads the latest model from MLflow
- [ ] Add a /health endpoint and a Redis‑backed fallback cache for predictions during outages
- [ ] Expose latency, error‑rate, and uptime metrics to Prometheus
- [ ] Create a Grafana dashboard with SLO alerts for 99.5 % uptime
- [ ] Write unit tests for preprocessing and inference logic and set up CI with GitHub Actions

### High-Severity Scope
- Run a Locust load test simulating 10 k requests/min and verify average latency ≤ 40 ms
- Perform a zero‑downtime rolling update of the service while maintaining ≥99.5 % uptime

> **Resume Bullet:** Built an end‑to‑end model‑as‑a‑service pipeline that maintained 99.5 % uptime, delivered sub‑40 ms inference latency for 10 k RPS, and included full Prometheus‑based observability and automated health‑check rollouts.

---

## 3. Batch‑to‑Online Feature Engineering with Drift Dashboard

**Problem Statement:** Develop a concise batch‑to‑online feature workflow that generates daily CTR prediction features with dbt, stores them in PostgreSQL, serves them via FastAPI, and monitors data drift and service health to demonstrate reliable feature delivery at 99.5 % uptime.

**Suggested Stack:** Python, dbt, PostgreSQL, FastAPI, Docker, Kubernetes (GKE), Prometheus, Grafana, Evidently AI

### MVP Checklist
- [ ] Define dbt models that compute daily CTR features from synthetic interaction logs
- [ ] Schedule dbt runs to materialize features into a PostgreSQL table
- [ ] Implement a FastAPI endpoint that returns the latest feature vector for a given ad_id
- [ ] Instrument request latency and error metrics and push them to Prometheus
- [ ] Set up an Evidently AI job that compares today’s feature distribution to a baseline and raises alerts on drift
- [ ] Create a Grafana dashboard showing uptime, latency, and drift alerts
- [ ] Write integration tests that spin up the service and validate feature retrieval

### High-Severity Scope
- Populate PostgreSQL with 1 M synthetic feature rows and benchmark lookup latency < 30 ms
- Configure a drift threshold of 5 % and verify alerts fire when synthetic distribution is altered

> **Resume Bullet:** Implemented a batch‑to‑online feature pipeline with automated drift monitoring, achieving 99.5 % service uptime and 30 ms feature‑lookup latency across 1 M synthetic records.

---

## Critic Notes (Final Pass)

Project 1 is over‑engineered for a 4‑6 week window: spinning up Kafka, Faust, Feast, K8s, Prometheus and benchmarking 1 M events/day is a multi‑week effort for a junior. Trim it to a simpler batch‑or‑micro‑batch pipeline (e.g., use a single‑node Kafka or a mock queue, drop Feast, and target 100k events) while still demonstrating health‑checks and uptime. Project 2 is realistic and hits most high‑signal criteria, but add a canary/rollback step to hit the “nice‑to‑have” stretch. Project 3 is solid but ensure the drift job is fully automated (e.g., scheduled via Airflow or GitHub Actions) and that the 1 M‑row benchmark is reproducible on modest hardware. All three bullets are measurable, but because Project 1’s scope is not feasible within the stated timeline, the set does not meet the full hiring bar. Reduce scope or replace Project 1 with a more tractable feature‑store demo before claiming a pass.
