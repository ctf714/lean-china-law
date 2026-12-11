#!/usr/bin/env python3
"""
Zero-trust Lean 4 audit script (`tools/audit.py`):
1. Scans every `.lean` file in `CnLaw/` and `Logic/` and fails if any forbidden
   escape hatches appear (`sorry`, `admit`, `axiom `, `native_decide`, `unsafe `, `implemented_by`).
2. Runs `lean` on a temporary `#print axioms` probe covering core theorems to
   verify that ONLY Lean 4 standard axioms (`propext`, `Classical.choice`, `Quot.sound`)
   are used.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LEAN_DIRS = [REPO_ROOT / "CnLaw", REPO_ROOT / "Logic"]
LEAN_ROOT_FILES = [REPO_ROOT / "CnLaw.lean", REPO_ROOT / "Logic.lean"]

FORBIDDEN_PATTERNS = [
    ("sorry", re.compile(r"\bsorry\b")),
    ("admit", re.compile(r"\badmit\b")),
    ("axiom", re.compile(r"^\s*axiom\b", re.MULTILINE)),
    ("native_decide", re.compile(r"\bnative_decide\b")),
    ("unsafe", re.compile(r"^\s*unsafe\b", re.MULTILINE)),
    ("implemented_by", re.compile(r"@\[implemented_by")),
]

ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def strip_lean_comments(src: str) -> str:
    # Remove block comments /- ... -/ (non-nested approximation + docstrings) and line comments -- ...
    src = re.sub(r"/-.*?-/", "", src, flags=re.DOTALL)
    src = re.sub(r"--[^\n]*", "", src)
    return src


def scan_forbidden() -> list[str]:
    errors: list[str] = []
    files: list[Path] = [p for p in LEAN_ROOT_FILES if p.exists()]
    for d in LEAN_DIRS:
        if d.exists():
            files.extend(sorted(d.rglob("*.lean")))

    for path in files:
        raw = path.read_text(encoding="utf-8")
        cleaned = strip_lean_comments(raw)
        # Strip string literals to avoid false positives on quoted legal prose
        cleaned = re.sub(r'"(?:\\.|[^"\\])*"', '""', cleaned)
        for label, pat in FORBIDDEN_PATTERNS:
            if pat.search(cleaned):
                errors.append(f"Forbidden `{label}` found in {path.relative_to(REPO_ROOT)}")
    print(f"[audit] Scanned {len(files)} Lean files for forbidden constructs.")
    return errors


def check_axioms(theorems: list[str]) -> list[str]:
    errors: list[str] = []
    probe_lines = ["import CnLaw", "import Logic"]
    for thm in theorems:
        probe_lines.append(f"#print axioms {thm}")
    probe_code = "\n".join(probe_lines) + "\n"

    env = os.environ.copy()
    elan_bin = Path.home() / ".elan" / "bin"
    if elan_bin.exists():
        env["PATH"] = str(elan_bin) + os.pathsep + env.get("PATH", "")

    with tempfile.NamedTemporaryFile("w", suffix=".lean", encoding="utf-8", delete=False) as tf:
        tf.write(probe_code)
        probe_path = Path(tf.name)

    try:
        res = subprocess.run(
            ["lake", "env", "lean", str(probe_path)],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if res.returncode != 0:
            errors.append(f"Axiom probe failed:\n{res.stdout}\n{res.stderr}")
            return errors
        for line in res.stdout.splitlines():
            m = re.match(r"'([^']+)' depends on axioms: \[([^\]]*)\]", line.strip())
            if m:
                name = m.group(1)
                axs = {a.strip() for a in m.group(2).split(",") if a.strip()}
                extra = axs - ALLOWED_AXIOMS
                if extra:
                    errors.append(f"Theorem `{name}` depends on non-standard axioms: {sorted(extra)}")
                else:
                    print(f"[audit] OK {name}: {sorted(axs) if axs else 'no axioms'}")
            elif "does not depend on any axioms" in line:
                print(f"[audit] OK {line.strip()}")
    finally:
        probe_path.unlink(missing_ok=True)
    return errors


def main() -> int:
    errs = scan_forbidden()
    core_theorems = [
        "CnLaw.Article.liveSub_implies_hasSub",
        "CnLaw.FastArticle.liveSubAt_sound",
        "CnLaw.FastAct.checkLiveRef_sound",
        "CnLaw.Ref.allOk_sound",
        "CnLaw.allIndexedRefsOk_sound",
        "CnLaw.allFastCertsHold_sound",
        "CnLaw.allFaultCertsVerified_sound",
        "Logic.Body.sound_iff_no_fault",
        "Logic.repeal_preserves_consistency",
        "Logic.Hierarchy.strictlySuperior_irrefl",
        "Logic.Hierarchy.strictlySuperior_asymm",
        "Logic.Hierarchy.strictlySuperior_trans",
        "Logic.Hierarchy.strictlySuperior_not_total",
        "Logic.Hierarchy.resolveClash_superior_wins",
        "Logic.Hierarchy.resolveClash_art106_2_escalates",
        "Logic.Hierarchy.resolveClash_art105_escalates",
        "Logic.Hierarchy.resolveClash_symm",
        "Logic.Grid.gridConsistent_iff_no_findContradiction",
        "Logic.Grid.gridComplete_iff_no_findGap",
        "Logic.Controls.neg_dangling_article_rejected",
        "Logic.Controls.neg_dangling_paragraph_rejected",
        "Logic.Controls.neg_repealed_act_ref_rejected",
        "Logic.Controls.neg_numbering_gap_caught",
        "Logic.Controls.neg_duplicate_article_caught",
        "Logic.Controls.neg_contradictory_rules_caught",
        "Logic.Controls.neg_gap_in_rules_caught",
    ]
    # Add generated / domain theorems if modules exist
    if (REPO_ROOT / "CnLaw" / "Generated" / "Corpus.lean").exists():
        core_theorems.extend([
            "CnLaw.Generated.all_valid_refs_ok",
            "CnLaw.Generated.all_proved_faults_verified",
            "CnLaw.Generated.all_norms_grounded",
        ])
    if (REPO_ROOT / "Logic" / "Labor" / "Probation.lean").exists():
        core_theorems.extend([
            "Logic.Labor.Probation.art19_grid_sound",
            "Logic.Labor.Probation.art19_boundary_12m_is_2m_not_1m",
            "Logic.Labor.Severance.high_earner_cliff_exists",
            "Logic.Labor.Severance.capped_severance_monotonic_above_threshold",
        ])
    errs.extend(check_axioms(core_theorems))
    if errs:
        print("\n[AUDIT FAILED]")
        for e in errs:
            print("  -", e)
        return 1
    print("\n[AUDIT PASSED] Zero sorry, zero native_decide, standard axioms only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
