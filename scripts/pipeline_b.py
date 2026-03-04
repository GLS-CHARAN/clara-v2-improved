"""
pipeline_b.py
-------------
Pipeline B: Onboarding Call/Form → Updated Agent Spec v2 + Changelog
Loads existing v1, applies onboarding updates, saves v2 with full changelog.
Usage:
  python pipeline_b.py <onboarding.txt> <account_id>
  python pipeline_b.py --batch <transcripts_dir>
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from extractor import extract_account_memo
from prompt_generator import generate_agent_spec
from merger import merge
from versioning import diff_memos
from storage import save_v2, load_v1, log_task


def run(onboarding_path: str, account_id: str) -> dict | None:
    path = Path(onboarding_path)
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        return None

    print(f"\n{'='*60}")
    print(f"Pipeline B | {account_id} | {path.name}")
    print(f"{'='*60}")

    # Load v1
    v1_memo = load_v1(account_id)
    if not v1_memo:
        print(f"[ERROR] No v1 memo found for {account_id}. Run Pipeline A first.")
        return None
    print(f"[1/5] Loaded v1 memo: {v1_memo.get('company_name', '?')}")

    # Extract onboarding updates
    content = path.read_text(encoding="utf-8")
    source = "onboarding_form" if path.suffix == ".json" else "onboarding_call"
    print(f"[2/5] Extracting onboarding updates ({source})...")

    if source == "onboarding_form":
        try:
            updates = json.loads(content)
        except json.JSONDecodeError:
            print("[WARN] Could not parse as JSON. Treating as transcript.")
            updates = extract_account_memo(content, account_id, source="onboarding_call")
    else:
        updates = extract_account_memo(content, account_id, source="onboarding_call")

    if not updates:
        print("[ERROR] Failed to extract onboarding updates.")
        return None
    print(f"[2/5] Updates extracted: {len([k for k,v in updates.items() if v])} fields populated")

    # Merge v1 + updates → v2
    v2_memo = merge(v1_memo, updates)
    # Guarantee company name is always inherited from v1 (rule-based extractor can misfire)
    # Always use v1 company name — rule-based extractor can pick up "Clara" from transcript
    if v1_memo.get("company_name"):
        v2_memo["company_name"] = v1_memo["company_name"]
    print(f"[3/5] Merged v1 + onboarding → v2")
    if v2_memo.get("resolved_in_onboarding"):
        print(f"      Resolved: {v2_memo['resolved_in_onboarding']}")
    if v2_memo.get("questions_or_unknowns"):
        print(f"      Still open: {v2_memo['questions_or_unknowns']}")

    # Generate v2 agent spec
    spec = generate_agent_spec(v2_memo, version="v2")
    print(f"[4/5] Generated v2 agent spec: {spec['agent_name']}")

    # Changelog
    changelog = diff_memos(v1_memo, v2_memo, account_id)
    print(f"[4/5] Changelog: {len(changelog['changes'])} changes detected")

    # Save
    save_v2(account_id, v2_memo, spec, changelog)
    log_task(account_id, v2_memo.get("company_name", "Unknown"), "v2")
    print(f"[5/5] Saved to outputs/accounts/{account_id}/v2/")
    print(f"{'='*60}\n")

    return {"account_id": account_id, "v2_memo": v2_memo, "spec": spec, "changelog": changelog}


def batch(directory: str):
    d = Path(directory)
    files = sorted(
        list(d.glob("onboarding_*.txt")) +
        list(d.glob("onboarding_*.md")) +
        list(d.glob("onboarding_*.json"))
    )
    if not files:
        print(f"[WARN] No onboarding_* files found in {d}")
        return []
    results = []
    for i, f in enumerate(files, 1):
        r = run(str(f), f"ACC-{str(i).zfill(3)}")
        if r:
            results.append(r)
    print(f"\n[BATCH B DONE] {len(results)}/{len(files)} processed.\n")
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python pipeline_b.py <onboarding.txt> <account_id>")
        print("  python pipeline_b.py --batch <directory>")
        sys.exit(1)
    if sys.argv[1] == "--batch":
        batch(sys.argv[2] if len(sys.argv) > 2 else "data/transcripts")
    else:
        if len(sys.argv) < 3:
            print("[ERROR] account_id required.")
            sys.exit(1)
        run(sys.argv[1], sys.argv[2])
