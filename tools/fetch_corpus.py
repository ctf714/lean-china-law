#!/usr/bin/env python3
"""
Fetch pinned Phase 1 corpora from `lexifina/china-law` using Git partial clone +
sparse-checkout, avoiding a full 173k-commit checkout while preserving exact
reproducibility (commit SHA pinned in `data/upstream/manifest.json`).

Phase 1 Scope:
- Cluster A: 《宪法》《立法法》《民法典》 + 最高人民法院全部司法解释 + 9 部民法典废止旧法存根
- Cluster B: 《劳动合同法》《劳动法》《劳动合同法实施条例》《劳务派遣暂行规定》 + 最高法劳动争议司法解释
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_DIR = REPO_ROOT / "data" / "upstream" / "china-law"
MANIFEST_PATH = REPO_ROOT / "data" / "upstream" / "manifest.json"
REPO_URL = "https://github.com/lexifina/china-law.git"

# Sparse-checkout paths for Phase 1 clusters
SPARSE_PATHS = [
    "COVERAGE.md",
    "corpus.json",
    "宪法",
    "法律/立法法",
    "法律/民法典",
    "法律/劳动合同法",
    "法律/劳动法",
    "法律/刑法",
    "法律/公司法",
    "法律/个人所得税法",
    "行政法规/劳动合同法实施条例",
    "行政法规/个人所得税法实施条例",
    "部门规章/人力资源和社会保障部/劳务派遣暂行规定",
    "司法解释/最高人民法院",
    "修改和废止",
]


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(f"[run] {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=cwd, check=check, text=True, encoding="utf-8", errors="replace")


def git_cmd(*args: str) -> list[str]:
    return ["git", "-c", "http.proxy=", "-c", "https.proxy=", *args]


def fetch_sparse() -> str:
    UPSTREAM_DIR.parent.mkdir(parents=True, exist_ok=True)
    if not (UPSTREAM_DIR / ".git").exists():
        run(git_cmd(
            "clone",
            "--depth=1",
            "--filter=blob:none",
            "--sparse",
            REPO_URL,
            str(UPSTREAM_DIR),
        ))
    else:
        print(f"[info] Reusing existing upstream clone at {UPSTREAM_DIR}")

    run(git_cmd("sparse-checkout", "init", "--no-cone"), cwd=UPSTREAM_DIR)
    # Write sparse-checkout patterns directly (UTF-8 safe on Windows)
    sparse_file = UPSTREAM_DIR / ".git" / "info" / "sparse-checkout"
    lines = ["/*\n", "!/*/\n"] + [f"/{p}/\n" if not p.endswith((".md", ".json")) else f"/{p}\n" for p in SPARSE_PATHS]
    sparse_file.write_text("".join(lines), encoding="utf-8")
    run(git_cmd("read-tree", "-mu", "HEAD"), cwd=UPSTREAM_DIR)

    res = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=UPSTREAM_DIR,
        check=True,
        capture_output=True,
        text=True,
    )
    commit = res.stdout.strip()

    date_res = subprocess.run(
        ["git", "show", "-s", "--format=%cs", "HEAD"],
        cwd=UPSTREAM_DIR,
        check=True,
        capture_output=True,
        text=True,
    )
    commit_date = date_res.stdout.strip()

    manifest = {
        "source": "lexifina/china-law",
        "url": "https://github.com/lexifina/china-law",
        "commit": commit,
        "commit_date": commit_date,
        "sparse_paths": SPARSE_PATHS,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] Pinned lexifina/china-law @ {commit} ({commit_date})")
    return commit


if __name__ == "__main__":
    fetch_sparse()
