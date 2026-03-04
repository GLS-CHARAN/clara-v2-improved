"""
merger.py
---------
Merges an onboarding call's extracted data into an existing v1 memo → v2.
Rules:
  - Onboarding-confirmed values override demo assumptions.
  - Fields absent from onboarding are preserved from v1 (no silent deletion).
  - Lists are merged (union), not replaced, unless onboarding explicitly resets them.
  - Resolved unknowns are tracked.
  - Conflicts are logged explicitly.
Zero dependencies.
"""

import copy
import datetime
import json


OVERWRITE_FIELDS = [
    "company_name", "business_hours", "office_address",
    "emergency_routing_rules", "non_emergency_routing_rules",
    "call_transfer_rules", "after_hours_flow_summary",
    "office_hours_flow_summary", "geographic_service_area",
    "caller_verification", "notes"
]

MERGE_LIST_FIELDS = [
    "services_supported", "emergency_definition",
    "integration_constraints", "special_rules", "crm_systems"
]


def merge(v1: dict, updates: dict) -> dict:
    v2 = copy.deepcopy(v1)
    resolved = []
    conflicts = []
    v1_unknowns = list(v1.get("questions_or_unknowns", []))

    # Always preserve company name from v1 if onboarding extraction garbled it
    v1_company = v1.get("company_name")
    upd_company = updates.get("company_name")
    if v1_company and (not upd_company or len(str(upd_company)) < 4):
        updates["company_name"] = v1_company

    # Overwrite scalar/dict fields if onboarding provides non-empty values
    for field in OVERWRITE_FIELDS:
        new_val = updates.get(field)
        if new_val is not None and new_val != {} and new_val != "":
            old_val = v2.get(field)
            if old_val != new_val:
                # Log conflict if both had real values that differ
                if (old_val not in (None, {}, [], "") and
                    new_val not in (None, {}, [], "") and
                    old_val != new_val):
                    conflicts.append({
                        "field": field,
                        "v1_value": old_val,
                        "v2_value": new_val,
                        "resolution": "onboarding value applied"
                    })
                v2[field] = new_val

    # Merge sub-fields of business_hours explicitly (e.g. holidays)
    if updates.get("business_hours"):
        upd_bh = updates["business_hours"]
        v2_bh  = v2.setdefault("business_hours", {})
        for k, val in upd_bh.items():
            if val not in (None, [], ""):
                v2_bh[k] = val

    # Merge list fields (union — keep everything from v1, add new from onboarding)
    for field in MERGE_LIST_FIELDS:
        new_items = updates.get(field)
        if new_items and isinstance(new_items, list):
            existing = v2.get(field) or []
            combined = existing + [x for x in new_items if x not in existing]
            v2[field] = combined

    # Track resolved unknowns
    remaining_unknowns = []
    for q in v1_unknowns:
        q_lower = q.lower()
        was_resolved = False

        # Check overwrite fields
        for field in OVERWRITE_FIELDS + MERGE_LIST_FIELDS:
            if field.replace("_", " ") in q_lower:
                if updates.get(field) not in (None, [], {}, ""):
                    resolved.append(q)
                    was_resolved = True
                    break

        # Special-case: phone number unknowns
        if not was_resolved and ("phone" in q_lower or "number" in q_lower or "contact" in q_lower):
            routing = updates.get("emergency_routing_rules") or {}
            if routing.get("primary_phone") or routing.get("primary_contact"):
                resolved.append(q)
                was_resolved = True

        # Special-case: address unknowns
        if not was_resolved and "address" in q_lower:
            if updates.get("office_address"):
                resolved.append(q)
                was_resolved = True

        if not was_resolved:
            remaining_unknowns.append(q)

    new_unknowns = updates.get("questions_or_unknowns") or []
    v2["questions_or_unknowns"] = remaining_unknowns + new_unknowns
    v2["resolved_in_onboarding"] = resolved
    v2["merge_conflicts"] = conflicts
    v2["version"] = "v2"
    v2["source"] = "onboarding_call"
    v2["updated_at"] = datetime.datetime.utcnow().isoformat() + "Z"

    return v2
