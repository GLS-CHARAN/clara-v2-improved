"""
pipeline_a.py
-------------
Pipeline A: Demo Call Transcript → Account Memo v1 + Retell Agent Spec v1
Usage:
  python pipeline_a.py <transcript.txt> <account_id>
  python pipeline_a.py --batch <transcripts_dir>
"""

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from extractor import extract_account_memo
from prompt_generator import generate_agent_spec
from storage import save_v1, log_task


def run(transcript_path: str, account_id: str = None) -> dict | None:
    path = Path(transcript_path)
    if not path.exists():
        print(f"[ERROR] File not found: {path}")
        return None

    if not account_id:
        account_id = f"ACC-{str(uuid.uuid4())[:8].upper()}"

    print(f"\n{'='*60}")
    print(f"Pipeline A | {account_id} | {path.name}")
    print(f"{'='*60}")

    transcript = path.read_text(encoding="utf-8")
    print(f"[1/4] Loaded transcript ({len(transcript)} chars)")

    memo = extract_account_memo(transcript, account_id, source="demo")
    memo["account_id"] = account_id
    print(f"[2/4] Extracted memo: {memo.get('company_name', '?')}")
    if memo.get("questions_or_unknowns"):
        print(f"      Unknowns: {memo['questions_or_unknowns']}")

    spec = generate_agent_spec(memo, version="v1")
    print(f"[3/4] Generated agent spec: {spec['agent_name']}")

    save_v1(account_id, memo, spec)
    log_task(account_id, memo.get("company_name", "Unknown"), "v1")
    print(f"[4/4] Saved to outputs/accounts/{account_id}/v1/")
    print(f"{'='*60}\n")

    return {"account_id": account_id, "memo": memo, "spec": spec}


def batch(directory: str):
    d = Path(directory)
    files = sorted(d.glob("demo_*.txt")) + sorted(d.glob("demo_*.md"))
    if not files:
        print(f"[WARN] No demo_*.txt files found in {d}")
        return []
    results = []
    for i, f in enumerate(files, 1):
        r = run(str(f), f"ACC-{str(i).zfill(3)}")
        if r:
            results.append(r)
    print(f"\n[BATCH A DONE] {len(results)}/{len(files)} processed.\n")
    return results


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python pipeline_a.py <transcript.txt> [account_id]")
        print("  python pipeline_a.py --batch <directory>")
        sys.exit(1)
    if sys.argv[1] == "--batch":
        batch(sys.argv[2] if len(sys.argv) > 2 else "data/transcripts")
    else:
        run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
