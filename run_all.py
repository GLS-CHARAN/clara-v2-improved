"""
run_all.py
----------
Single command to run Pipeline A (all demo files) then Pipeline B (all onboarding files).
Produces all outputs for all 10 accounts end-to-end.

Usage:
  python run_all.py                      # uses data/transcripts/
  python run_all.py data/transcripts     # explicit path
"""

import sys
import json
import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from pipeline_a import run as run_a
from pipeline_b import run as run_b


def main(directory: str = "data/transcripts"):
    d = Path(directory)
    banner("CLARA AI — FULL PIPELINE BATCH RUN")

    if not d.exists():
        print(f"[ERROR] Directory not found: {d}")
        print(f"        Create it and add transcript files named:")
        print(f"        demo_001.txt ... demo_005.txt")
        print(f"        onboarding_001.txt ... onboarding_005.txt")
        sys.exit(1)

    demo_files = sorted(list(d.glob("demo_*.txt")) + list(d.glob("demo_*.md")))
    onb_files  = sorted(
        list(d.glob("onboarding_*.txt")) +
        list(d.glob("onboarding_*.md")) +
        list(d.glob("onboarding_*.json"))
    )

    print(f"  Demo transcripts found:       {len(demo_files)}")
    print(f"  Onboarding transcripts found: {len(onb_files)}")

    if not demo_files:
        print("[ERROR] No demo_*.txt files found. Cannot proceed.")
        sys.exit(1)

    # ── Phase 1: Pipeline A ───────────────────────────────────────────────────
    print(f"\n{'─'*60}")
    print("  PHASE 1 — Demo Calls → Agent v1")
    print(f"{'─'*60}")

    a_results = {}
    for i, f in enumerate(demo_files, 1):
        acct = f"ACC-{str(i).zfill(3)}"
        r = run_a(str(f), acct)
        if r:
            a_results[acct] = r

    # ── Phase 2: Pipeline B ───────────────────────────────────────────────────
    if onb_files:
        print(f"\n{'─'*60}")
        print("  PHASE 2 — Onboarding → Agent v2 + Changelog")
        print(f"{'─'*60}")

        b_results = {}
        for i, f in enumerate(onb_files, 1):
            acct = f"ACC-{str(i).zfill(3)}"
            if acct in a_results:
                r = run_b(str(f), acct)
                if r:
                    b_results[acct] = r
            else:
                print(f"[SKIP] {acct} — no v1 found, skipping onboarding.")
    else:
        b_results = {}
        print("\n[INFO] No onboarding files found. Skipping Phase 2.")

    # ── Summary ───────────────────────────────────────────────────────────────
    summary = {
        "run_at": datetime.datetime.utcnow().isoformat() + "Z",
        "demo_files_processed": len(a_results),
        "onboarding_files_processed": len(b_results),
        "accounts": {}
    }
    for acct, r in a_results.items():
        summary["accounts"][acct] = {
            "company": r["memo"].get("company_name"),
            "v1": True,
            "v2": acct in b_results,
            "v1_unknowns": len(r["memo"].get("questions_or_unknowns", [])),
            "v2_changes": len(b_results[acct]["changelog"]["changes"]) if acct in b_results else None
        }

    Path("outputs").mkdir(exist_ok=True)
    Path("outputs/batch_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    banner("BATCH COMPLETE")
    print(f"  Phase 1 (v1): {len(a_results)} accounts processed")
    print(f"  Phase 2 (v2): {len(b_results)} accounts updated")
    print(f"  Outputs:      outputs/accounts/<account_id>/v1/ and v2/")
    print(f"  Task log:     outputs/tasks.json")
    print(f"  Summary:      outputs/batch_summary.json")
    print()
    for acct, info in summary["accounts"].items():
        v2_str = f"v2 ({info['v2_changes']} changes)" if info["v2"] else "v2 pending"
        print(f"  {acct}  {info['company']:<35}  v1 ✓  {v2_str}")
    print()


def banner(text: str):
    w = 60
    print(f"\n{'='*w}")
    print(f"  {text}")
    print(f"{'='*w}")


if __name__ == "__main__":
    directory = sys.argv[1] if len(sys.argv) > 1 else "data/transcripts"
    main(directory)
