"""
versioning.py
-------------
Diffs v1 and v2 account memos.
Produces structured changelog JSON and human-readable Markdown.
Zero dependencies.
"""

import json
import datetime
from typing import Any


def diff_memos(v1: dict, v2: dict, account_id: str) -> dict:
    """
    Compare v1 and v2 memos field by field.
    Returns a changelog dict with:
      - changes: list of {field, old_value, new_value, reason}
      - resolved_unknowns
      - remaining_unknowns
      - summary
    """
    tracked = [
        "company_name", "business_hours", "office_address",
        "services_supported", "emergency_definition",
        "emergency_routing_rules", "non_emergency_routing_rules",
        "call_transfer_rules", "integration_constraints",
        "after_hours_flow_summary", "office_hours_flow_summary",
        "geographic_service_area", "special_rules", "notes"
    ]

    changes = []
    for field in tracked:
        old_val = v1.get(field)
        new_val = v2.get(field)
        if _differs(old_val, new_val):
            changes.append({
                "field": field,
                "old_value": old_val,
                "new_value": new_val,
                "reason": _reason(field, old_val, new_val)
            })

    resolved = v2.get("resolved_in_onboarding", [])
    remaining = v2.get("questions_or_unknowns", [])

    return {
        "account_id": account_id,
        "company_name": v2.get("company_name"),
        "updated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "version_from": "v1",
        "version_to": "v2",
        "summary": (
            f"{len(changes)} field(s) updated from onboarding. "
            f"{len(resolved)} previously unknown item(s) resolved."
        ),
        "changes": changes,
        "resolved_unknowns": resolved,
        "remaining_unknowns": remaining
    }


def render_changelog_md(changelog: dict) -> str:
    lines = [
        f"# Changelog — {changelog.get('company_name', changelog.get('account_id'))}",
        f"**Account:** {changelog.get('account_id')}",
        f"**Updated:** {changelog.get('updated_at', '')}",
        f"**Version:** {changelog.get('version_from')} → {changelog.get('version_to')}",
        "",
        "## Summary",
        changelog.get("summary", ""),
        "",
        "## Field Changes",
        ""
    ]
    for c in changelog.get("changes", []):
        lines += [
            f"### `{c['field']}`",
            f"- **v1 (demo):** `{_short(c['old_value'])}`",
            f"- **v2 (onboarding):** `{_short(c['new_value'])}`",
            f"- **Reason:** {c['reason']}",
            ""
        ]

    resolved = changelog.get("resolved_unknowns", [])
    if resolved:
        lines += ["## Resolved Unknowns", ""]
        for r in resolved:
            lines.append(f"- ✅ {r}")
        lines.append("")

    remaining = changelog.get("remaining_unknowns", [])
    if remaining:
        lines += ["## Still Open / Unknown", ""]
        for r in remaining:
            lines.append(f"- ❓ {r}")
        lines.append("")
    else:
        lines += ["## Still Open / Unknown", "", "*(none — all critical fields confirmed)*", ""]

    return "\n".join(lines)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _differs(a: Any, b: Any) -> bool:
    if a == b:
        return False
    if a is None and (b is None or b == [] or b == {}):
        return False
    if b is None and (a is None or a == [] or a == {}):
        return False
    if isinstance(a, (dict, list)) or isinstance(b, (dict, list)):
        return json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True)
    return True


def _reason(field: str, old: Any, new: Any) -> str:
    if old is None or old == [] or old == {}:
        return f"'{field}' was unknown from demo call — confirmed during onboarding."
    REASONS = {
        "business_hours":          "Exact hours confirmed and locked during onboarding.",
        "emergency_definition":    "Emergency triggers explicitly defined/expanded by client.",
        "emergency_routing_rules": "Routing contacts, phone numbers, and timeouts confirmed.",
        "call_transfer_rules":     "Transfer timeout and failure handling specified.",
        "integration_constraints": "Integration rules confirmed (e.g. job creation constraints).",
        "after_hours_flow_summary":"After-hours logic confirmed with specific details.",
        "office_hours_flow_summary":"Business hours call flow confirmed.",
        "non_emergency_routing_rules": "Non-emergency handling procedure confirmed.",
        "geographic_service_area": "Service area boundaries confirmed.",
        "special_rules":           "Additional special business rules confirmed during onboarding.",
        "office_address":          "Physical address confirmed during onboarding.",
    }
    return REASONS.get(field, f"Updated from onboarding data — value refined from demo assumption.")


def _short(val: Any) -> str:
    s = json.dumps(val) if not isinstance(val, str) else val
    return s[:120] + "..." if len(s) > 120 else s
