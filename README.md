# Repository Health Intelligence Backend

Unified backend for repository ingestion, commit mining, hotspot analysis, ownership tracking, dependency graph extraction, collaboration graph generation, and optional AI health narration.

## Unified runtime

This repository now has one backend entrypoint and one API surface:

- Main service: `app.main:app`
- CLI analysis runner: `run_analysis.py`
- Validation script: `validate_backend.py`

The older duplicate `backend/` implementation has been retired and its unique features were folded into the main app:

- optional AI summary generation
- contributor-to-commit collaboration graph
- public remote repository support remains available through `POST /v1/repositories`

## What is implemented

- FastAPI service for repository registration, sync, status, executive summary, commits, hotspots, dependency edges, collaboration graph, and health summary
- Git ingestion using bare mirrors and commit traversal through the Git CLI
- Commit-level mining of:
  - changed files
  - churn
  - complexity deltas
  - ownership entropy
  - hotspot exposure
  - heuristic risk scoring
- Multi-language static analysis for:
  - Python
  - JavaScript / TypeScript
  - Java
  - Go
  - C / C++
- Current dependency graph extraction from repository HEAD
- Contributor collaboration graph derived from commit history
- Optional AI narrative for executive summaries using Groq when `GROQ_API_KEY` is configured
- SQLite-backed persistence for repositories, jobs, commits, commit files, file snapshots, hotspots, dependency edges, and metric timelines
- Direct CLI for local demo analysis and validation

## Project layout

```text
repository-health-intelligence/
  app/
    api/
    analyzers/
    core/
    services/
    storage/
  data/
    clones/
  .env.example
  run_analysis.py
  validate_backend.py
  requirements.txt
```

## Quick start

```bash
cd "/Users/uditsinghi/Documents/New project/repository-health-intelligence"
python3 -m uvicorn app.main:app --reload
```

API base: `http://127.0.0.1:8000`

## Useful endpoints

- `POST /v1/repositories`
- `POST /v1/repositories/{repo_id}/sync`
- `GET /v1/repositories`
- `GET /v1/repositories/{repo_id}`
- `GET /v1/repositories/{repo_id}/summary`
- `GET /v1/repositories/{repo_id}/summary?include_ai=true`
- `GET /v1/repositories/{repo_id}/health`
- `GET /v1/repositories/{repo_id}/commits`
- `GET /v1/repositories/{repo_id}/commits/{sha}`
- `GET /v1/repositories/{repo_id}/hotspots`
- `GET /v1/repositories/{repo_id}/dependencies`
- `GET /v1/repositories/{repo_id}/collaboration-graph`
- `GET /v1/repositories/{repo_id}/metrics/{metric_key}`

## Example: register a repo

```bash
curl -X POST http://127.0.0.1:8000/v1/repositories \
  -H "content-type: application/json" \
  -d '{
    "repo_url": "/absolute/path/to/repo",
    "display_name": "demo-repo",
    "max_commits": 300
  }'
```

## Example: run analysis without the API

```bash
python3 run_analysis.py "/absolute/path/to/repo" --max-commits 200
```

## Example: validate the unified backend

```bash
python3 validate_backend.py REPOSITORY_UUID
```

## Optional AI summaries

1. Copy `.env.example` to `.env`
2. Set `GROQ_API_KEY`
3. Restart the FastAPI server
4. Call:

```bash
curl "http://127.0.0.1:8000/v1/repositories/REPO_ID/summary?include_ai=true"
```

## Current architecture notes

- Persistence is intentionally lightweight tonight: SQLite now, schema designed so PostgreSQL migration is straightforward.
- Git operations are deterministic and content-driven, with analysis derived from commit replay rather than any LLM dependency.
- Dependency resolution is strongest for Python and JS/TS relative imports; Java/Go/C-family handling is intentionally heuristic in this MVP.
- AI usage is optional and off by default; when enabled it only narrates already-computed metrics rather than driving core analysis.
- The background worker uses in-process asyncio tasks for speed of implementation. A production next step would be to swap this for Redis/Kafka + Temporal or Celery.

## Recommended next steps after the hackathon

1. Replace SQLite with PostgreSQL and move large analysis artifacts to object storage.
2. Add parser-backed semantic analyzers such as Tree-sitter or language-native compilers.
3. Add true incremental sync by storing lineage checkpoints instead of full-window recompute.
4. Add graph persistence in Neo4j or Memgraph for architecture-drift queries.
5. Add pre-merge risk scoring with a trained tabular model.
