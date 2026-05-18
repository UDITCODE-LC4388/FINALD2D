from __future__ import annotations

import argparse
import json
from pathlib import Path

from app.api.routes import _build_health_summary
from app.core.config import settings
from app.services.ai_summary import AISummaryService
from app.storage.database import Database


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate the unified Repository Health Intelligence backend against an analyzed repository."
    )
    parser.add_argument("repo_id", help="Repository UUID stored in the local SQLite database")
    return parser.parse_args()


def build_collaboration_graph(database: Database, repo_id: str) -> dict:
    _, commits = database.list_commits(repo_id, limit=100, offset=0)
    authors = {commit["author_email"]: commit["author_name"] for commit in commits}
    nodes = [
        {"id": f"author:{email}", "label": name, "type": "contributor"}
        for email, name in authors.items()
    ]
    nodes.extend(
        {"id": f"commit:{commit['sha']}", "label": commit["sha"][:8], "type": "commit"}
        for commit in commits
    )
    edges = [
        {
            "source": f"author:{commit['author_email']}",
            "target": f"commit:{commit['sha']}",
            "type": "authored",
        }
        for commit in commits
    ]
    return {"nodes": nodes, "edges": edges}


def main() -> int:
    args = parse_args()
    database = Database(settings.db_path)
    database.initialize()
    repository = database.get_repository(args.repo_id)
    if repository is None:
        raise SystemExit(f"Repository {args.repo_id} not found in {settings.db_path}")

    health = _build_health_summary(database, args.repo_id)
    if health is None:
        raise SystemExit("Repository has no health summary. Run analysis first.")

    hotspots = database.list_hotspots(args.repo_id, limit=5)
    commits = database.list_riskiest_commits(args.repo_id, limit=5)
    contributors = database.list_top_contributors(args.repo_id, limit=5)
    graph = build_collaboration_graph(database, args.repo_id)
    metrics = database.get_repo_metrics(args.repo_id)
    ai_service = AISummaryService(settings)
    narrative = ai_service.build_repository_narrative(
        repository=repository,
        health=health.model_dump(),
        architecture={
            "dependency_edges": int(metrics.get("dependency_edges", {}).get("value", 0.0)),
            "cyclic_dependencies": int(metrics.get("cyclic_dependencies", {}).get("value", 0.0)),
            "coupling_score": float(metrics.get("coupling_score", {}).get("value", 0.0)),
            "instability_score": float(metrics.get("instability_score", {}).get("value", 0.0)),
        },
        top_hotspots=hotspots,
        riskiest_commits=commits,
        top_contributors=contributors,
        include_ai=bool(settings.groq_api_key),
    )

    assert health.total_commits > 0
    assert graph["nodes"]
    assert graph["edges"]
    assert narrative.deterministic_summary

    print(
        json.dumps(
            {
                "repo_id": repository["id"],
                "display_name": repository["display_name"],
                "health_index": health.health_index,
                "top_hotspots": hotspots,
                "riskiest_commits": commits,
                "top_contributors": contributors,
                "graph_node_count": len(graph["nodes"]),
                "graph_edge_count": len(graph["edges"]),
                "deterministic_summary": narrative.deterministic_summary,
                "ai_summary": narrative.ai_summary,
                "used_llm": narrative.used_llm,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

