from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib import error, request

from app.core.config import Settings


@dataclass(slots=True)
class NarrativeResult:
    deterministic_summary: str
    ai_summary: str | None
    used_llm: bool
    ai_model: str | None


class AISummaryError(RuntimeError):
    pass


class AISummaryService:
    GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def build_repository_narrative(
        self,
        *,
        repository: dict[str, Any],
        health: dict[str, Any] | None,
        architecture: dict[str, Any] | None,
        top_hotspots: list[dict[str, Any]],
        riskiest_commits: list[dict[str, Any]],
        top_contributors: list[dict[str, Any]],
        include_ai: bool,
    ) -> NarrativeResult:
        deterministic_summary = self._deterministic_summary(
            repository=repository,
            health=health,
            architecture=architecture,
            top_hotspots=top_hotspots,
            riskiest_commits=riskiest_commits,
            top_contributors=top_contributors,
        )
        if not include_ai:
            return NarrativeResult(
                deterministic_summary=deterministic_summary,
                ai_summary=None,
                used_llm=False,
                ai_model=None,
            )

        if not self.settings.groq_api_key:
            return NarrativeResult(
                deterministic_summary=deterministic_summary,
                ai_summary=None,
                used_llm=False,
                ai_model=None,
            )

        try:
            ai_summary = self._generate_ai_summary(
                repository=repository,
                health=health,
                architecture=architecture,
                top_hotspots=top_hotspots,
                riskiest_commits=riskiest_commits,
                top_contributors=top_contributors,
            )
        except AISummaryError:
            ai_summary = None

        return NarrativeResult(
            deterministic_summary=deterministic_summary,
            ai_summary=ai_summary,
            used_llm=ai_summary is not None,
            ai_model=self.settings.groq_model if ai_summary is not None else None,
        )

    def _deterministic_summary(
        self,
        *,
        repository: dict[str, Any],
        health: dict[str, Any] | None,
        architecture: dict[str, Any] | None,
        top_hotspots: list[dict[str, Any]],
        riskiest_commits: list[dict[str, Any]],
        top_contributors: list[dict[str, Any]],
    ) -> str:
        if not health:
            return (
                f"Repository {repository['display_name']} has been registered, but no analysis results are available yet. "
                "Run a sync to compute commit history, hotspots, dependency edges, and repository health metrics."
            )

        top_hotspot = top_hotspots[0]["path"] if top_hotspots else "no dominant hotspot"
        top_contributor = top_contributors[0]["author_name"] if top_contributors else "unknown contributor"
        risk_score = riskiest_commits[0]["risk_score"] if riskiest_commits else 0.0
        cycles = architecture["cyclic_dependencies"] if architecture else 0
        return (
            f"Repository {repository['display_name']} currently scores {health['health_index']:.1f}/100 overall, "
            f"with code health at {health['code_health']:.1f} and architecture health at {health['architecture_health']:.1f}. "
            f"The hottest file is {top_hotspot}, the highest recent commit risk is {risk_score:.1f}, and "
            f"{top_contributor} is the most active contributor in the analyzed window. "
            f"The current dependency graph reports {cycles} cyclic dependency groups."
        )

    def _generate_ai_summary(
        self,
        *,
        repository: dict[str, Any],
        health: dict[str, Any] | None,
        architecture: dict[str, Any] | None,
        top_hotspots: list[dict[str, Any]],
        riskiest_commits: list[dict[str, Any]],
        top_contributors: list[dict[str, Any]],
    ) -> str:
        payload = {
            "repository": repository["display_name"],
            "health": health,
            "architecture": architecture,
            "top_hotspots": top_hotspots[:3],
            "riskiest_commits": riskiest_commits[:3],
            "top_contributors": top_contributors[:3],
        }
        prompt = (
            "Explain this repository health snapshot in 3 short engineering sentences. "
            "Focus on health score, hotspots, contributor concentration, and architectural risk. "
            "Use only the provided facts and avoid speculation.\n\n"
            f"{json.dumps(payload, separators=(',', ':'), ensure_ascii=True)}"
        )

        body = json.dumps(
            {
                "model": self.settings.groq_model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.2,
            }
        ).encode("utf-8")
        req = request.Request(
            self.GROQ_API_URL,
            data=body,
            headers={
                "Authorization": f"Bearer {self.settings.groq_api_key}",
                "Content-Type": "application/json",
                "User-Agent": "D2D-Analyzer/1.0",
            },
            method="POST",
        )
        try:
            with request.urlopen(req, timeout=self.settings.groq_timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise AISummaryError(detail or str(exc)) from exc
        except error.URLError as exc:
            raise AISummaryError(str(exc)) from exc
        except TimeoutError as exc:
            raise AISummaryError("AI summary request timed out") from exc

        try:
            return payload["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise AISummaryError("Unexpected AI summary response format") from exc
