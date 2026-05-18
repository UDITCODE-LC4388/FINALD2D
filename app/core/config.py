from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        os.environ.setdefault(key, value)


@dataclass(slots=True)
class Settings:
    project_root: Path = field(default_factory=lambda: Path(__file__).resolve().parents[2])
    data_dir: Path = field(init=False)
    clone_dir: Path = field(init=False)
    db_path: Path = field(init=False)
    env_path: Path = field(init=False)
    max_commits_per_sync: int = 500
    max_file_bytes: int = 512_000
    max_changed_files_per_commit: int = 250
    groq_api_key: str = field(init=False, default="")
    groq_model: str = field(init=False, default="llama-3.3-70b-versatile")
    groq_timeout_seconds: int = field(init=False, default=30)
    vendor_roots: tuple[str, ...] = (
        "node_modules",
        "vendor",
        ".git",
        "dist",
        "build",
        "coverage",
        ".next",
        ".venv",
        "venv",
        "__pycache__",
        "target",
    )
    text_extensions: tuple[str, ...] = (
        ".py",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".java",
        ".go",
        ".c",
        ".cc",
        ".cpp",
        ".cxx",
        ".h",
        ".hpp",
        ".hh",
        ".mjs",
        ".mts",
        ".cts",
        ".json",
        ".yml",
        ".yaml",
        ".toml",
        ".md",
        ".sql",
    )

    def __post_init__(self) -> None:
        self.data_dir = self.project_root / "data"
        self.clone_dir = self.data_dir / "clones"
        self.db_path = self.data_dir / "repository_health.db"
        self.env_path = self.project_root / ".env"
        _load_dotenv_file(self.env_path)
        self.groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_model = os.getenv("GROQ_MODEL", self.groq_model).strip() or self.groq_model
        try:
            self.groq_timeout_seconds = int(
                os.getenv("GROQ_TIMEOUT_SECONDS", str(self.groq_timeout_seconds))
            )
        except ValueError:
            self.groq_timeout_seconds = 30
        self.clone_dir.mkdir(parents=True, exist_ok=True)


settings = Settings()
