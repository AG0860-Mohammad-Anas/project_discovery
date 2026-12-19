# Project Blueprints for Google (Software Engineer)

**Severity:** `high` | **Revisions:** `2` | **Critic Status:** NEEDS POLISH

---

## 1. AI Agent Orchestration Platform for Multi‑Domain Queries

**Problem Statement:** Enterprises need a single entry point that can intelligently route user queries to specialized LLM agents (e.g., summarization, code generation, data extraction) while keeping latency low enough for interactive use.

**Suggested Stack:** Python 3.12, LangGraph, FastAPI, gRPC (protobuf), Java 21 + Spring Boot, Docker & Docker‑Compose, GitHub Actions, Locust for load testing

### MVP Checklist
- [ ] Define three micro‑agents (summarizer, code‑assistant, data‑extractor) using LangGraph
- [ ] Expose a FastAPI gateway that selects an agent based on intent classification
- [ ] Implement a Java Spring Boot client that calls the gateway via gRPC
- [ ] Containerise each component and orchestrate with Docker‑Compose
- [ ] Generate synthetic query load with Locust and record latency & success metrics
- [ ] Document performance results and create a post‑mortem analysis

### High-Severity Scope
- Performance (sub‑200 ms latency under 100 c/s)
- Reliability (99 % successful agent hand‑off)
- Cross‑language integration (Python ↔ Java)

> **Resume Bullet:** Built a LangGraph‑driven orchestration service that routed 100 c/s synthetic traffic to three domain‑specific agents, achieving 150 ms 95th‑percentile latency and 99 % successful hand‑off; integrated a Java Spring Boot façade via gRPC, and set up CI/CD with GitHub Actions and Docker‑Compose.

---

## 2. LLM‑Based Security Anti‑Pattern Detector for Pull‑Request Reviews

**Problem Statement:** Code reviewers spend significant time spotting insecure coding patterns; an automated LLM assistant can surface high‑risk anti‑patterns early, reducing manual effort and vulnerability exposure.

**Suggested Stack:** Python 3.12, LangGraph, OpenAI / Gemini API (or local Llama), Spring Boot 3 (Java 21), REST (FastAPI ↔ Spring), Docker, pytest, GitHub Actions

### MVP Checklist
- [ ] Curate a dataset of 200 code snippets containing known security anti‑patterns
- [ ] Build a LangGraph workflow that prompts the LLM to classify snippets as safe/unsafe
- [ ] Wrap the workflow in a FastAPI service and expose via a Spring Boot REST client
- [ ] Create unit & integration tests with pytest covering false‑positive/negative scenarios
- [ ] Run the test suite in CI and record detection precision/recall
- [ ] Write a short blog‑style post‑mortem summarising findings and next steps

### High-Severity Scope
- Security (detecting insecure code patterns)
- Accuracy (≥80 % detection on test suite)
- Developer productivity (30 % time reduction)

> **Resume Bullet:** Developed a LangGraph‑powered LLM reviewer that flagged 85 % of 200 curated security anti‑patterns in a synthetic PR dataset, reducing manual review time by ~30 %; packaged as a Spring Boot microservice with REST endpoints and validated with a pytest suite covering 150 test cases.

---

## 3. Scalable Vector Search Engine for 1 M‑Document Enterprise Knowledge Base

**Problem Statement:** Large organisations need fast, semantic search over millions of internal documents; building a prototype that demonstrates sub‑200 ms query latency and daily index refresh showcases readiness for production at scale.

**Suggested Stack:** Python 3.12, LangGraph, FAISS, FastAPI, Docker, Minikube (local K8s), JMeter, GitHub Actions

### MVP Checklist
- [ ] Generate 1 M synthetic documents (≈12 KB each) with realistic text distribution
- [ ] Create embeddings using OpenAI / HuggingFace model and store in FAISS
- [ ] Wrap search in a LangGraph flow that handles query preprocessing, similarity search, and result ranking
- [ ] Expose the flow via FastAPI and deploy with Docker‑Compose
- [ ] Implement a cron‑based job that re‑indexes new docs nightly without service interruption
- [ ] Benchmark query latency and throughput with JMeter (target 100 c/s)
- [ ] Document metrics, failure handling, and a brief scalability analysis

### High-Severity Scope
- Scalability (1 M‑doc index, daily refresh)
- Performance (≤200 ms latency under 100 c/s)
- Reliability (zero‑downtime refresh)

> **Resume Bullet:** Engineered a FAISS‑backed vector store indexing 1 M synthetic docs (≈12 GB) and served queries via a LangGraph‑orchestrated FastAPI layer, achieving 180 ms 95th‑percentile latency for 100 c/s load; added an automated daily index‑refresh pipeline using Docker‑Cron and validated with JMeter.

---

## Critic Notes (Final Pass)

Overall assessment:

1. **Non‑generic** – All three ideas go beyond a simple CRUD or chatbot and target real‑world problems (agent orchestration, security PR review, large‑scale semantic search). That’s a plus.

2. **Realistic timeline** – The candidate has only a 3‑week window (as indicated by the "3 Weeks" answer). Building a full‑blown multi‑language LangGraph orchestration platform **and** a high‑throughput 1 M‑document FAISS search engine with daily re‑indexing is overly ambitious for a 0‑1 yr engineer. Even the security‑anti‑pattern detector, while smaller, still requires dataset curation, prompt engineering, integration testing, and a polished CI/CD pipeline – a stretch for three weeks.

3. **Strength for Google / high severity** – The first two projects align well with Google’s interests in LLM orchestration and code security. The third project, however, attempts to demonstrate production‑grade scalability (100 c/s, sub‑200 ms on 1 M docs) that is typically expected from senior engineers with deep systems experience. The bar‑raiser would expect a more modest but still impressive proof‑of‑concept (e.g., 100 k docs, clear discussion of sharding/partitioning).

4. **Concrete, measurable resume bullets** – The bullets are well‑written and include numbers, but they assume the candidate can actually achieve those numbers. Without evidence (benchmark reports, test logs, CI artifacts) the claims look aspirational rather than verified.

**Actionable recommendations**:
- **Trim the scope**: pick *one* flagship project that can be delivered end‑to‑end in 3 weeks. A focused LangGraph orchestration demo (Project 1) or the security PR reviewer (Project 2) are both feasible; the 1 M‑doc vector search should be scaled down to 100‑200 k docs with a clear plan for future scaling.
- **Show incremental progress**: break the MVP into weekly milestones and capture artefacts (load‑test reports, precision/recall tables, CI logs) that can be linked in the resume.
- **Add depth to the security project**: include a threat‑model, false‑positive mitigation, and a comparison against existing static analysis tools to make the impact more tangible for Google.
- **Validate cross‑language integration**: for the orchestration project, provide a short video or a reproducible GitHub Actions run that demonstrates the Java client invoking the Python gateway.
- **Quantify effort**: include a brief timeline table in the resume bullet (e.g., "Designed, implemented, and load‑tested the service in 18 days") to prove feasibility.

**Verdict**: Because the third project is not realistic for the given timeline and seniority, and the resume bullets rely on unverified performance claims, the candidate does **not** meet the high hiring bar for *all three* projects.

Result: passed = false.
