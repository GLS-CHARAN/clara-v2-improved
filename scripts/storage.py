"""
storage.py
----------
Saves and loads account memos, agent specs, changelogs.
Primary storage: local JSON files (zero cost, zero dependencies).
Optional: Supabase sync when SUPABASE_URL + SUPABASE_KEY are set.
Idempotent: re-running overwrites cleanly without creating duplicates.
"""

import json
import os
import datetime
from pathlib import Path

# All outputs go under /outputs/accounts/<account_id>/<version>/
BASE = Path(__file__).parent.parent / "outputs" / "accounts"


def _dir(account_id: str, version: str) -> Path:
    d = BASE / account_id / version
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_v1(account_id: str, memo: dict, spec: dict):
    d = _dir(account_id, "v1")
    _write(d / "account_memo_v1.json", memo)
    _write(d / "agent_spec_v1.json", spec)
    (d / "system_prompt_v1.txt").write_text(
        spec.get("system_prompt", ""), encoding="utf-8"
    )
    print(f"  [SAVED] {d}/")
    _supabase_upsert(account_id, "v1", memo, spec, None)


def save_v2(account_id: str, memo: dict, spec: dict, changelog: dict):
    d = _dir(account_id, "v2")
    _write(d / "account_memo_v2.json", memo)
    _write(d / "agent_spec_v2.json", spec)
    _write(d / "changelog.json", changelog)
    (d / "system_prompt_v2.txt").write_text(
        spec.get("system_prompt", ""), encoding="utf-8"
    )
    from versioning import render_changelog_md
    (d / "changelog.md").write_text(
        render_changelog_md(changelog), encoding="utf-8"
    )
    print(f"  [SAVED] {d}/")
    _supabase_upsert(account_id, "v2", memo, spec, changelog)


def load_v1(account_id: str) -> dict | None:
    p = BASE / account_id / "v1" / "account_memo_v1.json"
    if not p.exists():
        return None
    with open(p, "r", encoding="utf-8") as f:
        return json.load(f)


def log_task(account_id: str, company: str, version: str, status: str = None):
    """Append to outputs/tasks.json. Idempotent."""
    tasks_path = Path(__file__).parent.parent / "outputs" / "tasks.json"
    tasks_path.parent.mkdir(parents=True, exist_ok=True)
    tasks = []
    if tasks_path.exists():
        try:
            tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
        except Exception:
            tasks = []

    # Derive status from version if not provided
    if status is None:
        status = "v1_complete_pending_onboarding" if version == "v1" else "v2_complete_ready_for_review"

    entry = {
        "account_id": account_id,
        "company_name": company,
        "version": version,
        "status": status,
        "created_at": datetime.datetime.utcnow().isoformat() + "Z"
    }
    idx = next((i for i, t in enumerate(tasks)
                if t["account_id"] == account_id and t["version"] == version), None)
    if idx is not None:
        tasks[idx] = entry
    else:
        tasks.append(entry)

    tasks_path.write_text(json.dumps(tasks, indent=2), encoding="utf-8")
    print(f"  [TASK]  Logged {account_id} {version} → {status}")


def _write(path: Path, data: dict):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


# ── Optional Supabase sync ────────────────────────────────────────────────────

def _supabase_upsert(account_id: str, version: str, memo: dict, spec: dict, changelog):
    """
    Optionally sync to Supabase if SUPABASE_URL and SUPABASE_KEY are set.
    Uses only stdlib urllib — no pip installs required.
    """
    import urllib.request, urllib.error
    url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
    key = os.environ.get("SUPABASE_KEY", "").strip()
    if not url or not key:
        return  # Supabase not configured — skip silently

    table_url = f"{url}/rest/v1/clara_accounts"
    payload = json.dumps({
        "account_id":   account_id,
        "company_name": memo.get("company_name"),
        "version":      version,
        "memo":         memo,
        "agent_spec":   spec,
        "changelog":    changelog,
        "updated_at":   datetime.datetime.utcnow().isoformat() + "Z"
    }, ensure_ascii=False).encode("utf-8")

    try:
        req = urllib.request.Request(
            table_url,
            data=payload,
            headers={
                "Content-Type":  "application/json",
                "apikey":        key,
                "Authorization": f"Bearer {key}",
                "Prefer":        "resolution=merge-duplicates,return=minimal"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"  [SUPABASE] Upserted {account_id} v{version} → {resp.status}")
    except Exception as e:
        print(f"  [SUPABASE] Sync skipped: {e} (local JSON still saved)")
