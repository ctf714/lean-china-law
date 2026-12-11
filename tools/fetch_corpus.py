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

import hashlib
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
UPSTREAM_DIR = REPO_ROOT / "data" / "upstream" / "china-law"
FLK_INDEX_PATH = REPO_ROOT / "data" / "upstream" / "status_index" / "flk_list.json"
FLK_INDEX_URL = "https://raw.githubusercontent.com/whthomas/china-laws/main/new_list.json"
MANIFEST_PATH = REPO_ROOT / "data" / "upstream" / "manifest.json"
REPO_URL = "https://github.com/lexifina/china-law.git"

# Sparse-checkout paths for full central PRC legal corpus (Phase 2)
SPARSE_PATHS = [
    "COVERAGE.md",
    "corpus.json",
    "data",
    "宪法",
    "法律",
    "行政法规",
    "监察法规",
    "部门规章/人力资源和社会保障部/劳务派遣暂行规定",
    "司法解释",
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

    FLK_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not FLK_INDEX_PATH.exists():
        print(f"[fetch] Downloading official FLK status index from {FLK_INDEX_URL}")
        urllib.request.urlretrieve(FLK_INDEX_URL, FLK_INDEX_PATH)
    flk_sha256 = hashlib.sha256(FLK_INDEX_PATH.read_bytes()).hexdigest()

    manifest = {
        "source": "lexifina/china-law",
        "url": "https://github.com/lexifina/china-law",
        "commit": commit,
        "commit_date": commit_date,
        "flk_status_index": {
            "source": "whthomas/china-laws (flk.npc.gov.cn mirror)",
            "url": FLK_INDEX_URL,
            "sha256": flk_sha256,
        },
        "sparse_paths": SPARSE_PATHS,
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] Pinned lexifina/china-law @ {commit} ({commit_date}), flk_list sha256={flk_sha256[:12]}")
    return commit


if __name__ == "__main__":
    fetch_sparse()
