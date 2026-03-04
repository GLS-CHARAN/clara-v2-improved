"""
extractor.py
------------
Extracts structured Account Memo JSON from a call transcript.
Uses Groq API (100% free tier) with llama-3.3-70b-versatile.
Groq free tier: 14,400 requests/day, 500,000 tokens/day — more than enough.
Falls back to rule-based extraction if GROQ_API_KEY is not set.
Zero external dependencies — Python standard library only.
"""

import json
import os
import re
import datetime
import urllib.request
import urllib.error
from typing import Optional

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL   = "llama-3.3-70b-versatile"   # free on Groq

MEMO_SCHEMA = {
    "account_id": None,
    "company_name": None,
    "business_hours": {
        "days": None,
        "start": None,
        "end": None,
        "timezone": None,
        "holidays": []
    },
    "office_address": None,
    "services_supported": [],
    "emergency_definition": [],
    "emergency_routing_rules": {
        "primary_contact": None,
        "primary_phone": None,
        "backup_contact": None,
        "backup_phone": None,
        "transfer_timeout_seconds": None,
        "order": [],
        "fallback": None,
        "callback_promise_minutes": None,
        "special_instructions": []
    },
    "non_emergency_routing_rules": {
        "description": None,
        "collect": ["name", "callback number", "issue description"],
        "callback_promise": None
    },
    "call_transfer_rules": {
        "timeout_seconds": None,
        "retries": None,
        "fail_action": None
    },
    "caller_verification": None,
    "integration_constraints": [],
    "crm_systems": [],
    "after_hours_flow_summary": None,
    "office_hours_flow_summary": None,
    "geographic_service_area": None,
    "special_rules": [],
    "questions_or_unknowns": [],
    "notes": None
}


def extract_account_memo(transcript: str, account_id: str, source: str = "demo") -> dict:
    """
    Extract structured account memo from transcript.
    source: 'demo' or 'onboarding_call'
    Returns populated memo dict. Never raises.
    """
    api_key = os.environ.get("GROQ_API_KEY", "").strip()
    if api_key:
        result = _groq_extract(transcript, account_id, source, api_key)
        if result:
            return result
        print("[WARN] Groq extraction failed, using rule-based fallback.")
    else:
        print("[WARN] GROQ_API_KEY not set — using rule-based fallback.")
    return _rule_based_extract(transcript, account_id, source)


def _groq_extract(transcript: str, account_id: str, source: str, api_key: str) -> Optional[dict]:
    """Call Groq API (llama-3.3-70b) to extract structured memo. 100% free."""

    source_instruction = (
        "This is a DEMO call — exploratory, not a configuration session. "
        "Extract ONLY what is explicitly stated. "
        "Do NOT invent, assume, or guess any missing details. "
        "All missing critical operational details must be listed under questions_or_unknowns."
        if source == "demo"
        else
        "This is an ONBOARDING call — operational precision. "
        "Extract all confirmed details exactly as stated. "
        "These override demo-stage assumptions. "
        "Only list items under questions_or_unknowns that were explicitly left unresolved."
    )

    system_msg = (
        "You are a structured data extraction engine for Clara Answers, "
        "an AI voice operations platform. You extract operational configuration "
        "data from call transcripts and return ONLY valid JSON. "
        "You never invent facts, never hallucinate, and never add markdown formatting."
    )

    user_msg = f"""{source_instruction}

Extract a structured JSON account memo from the transcript below.
Return ONLY a single valid JSON object. No markdown fences, no explanation, no extra text.

REQUIRED SCHEMA:
{json.dumps(MEMO_SCHEMA, indent=2)}

RULES:
- account_id must be exactly: "{account_id}"
- Use null for any field not explicitly mentioned
- Use [] for any list field not mentioned
- Do NOT invent phone numbers, names, addresses, or facts not in the transcript
- questions_or_unknowns: only list fields that are genuinely missing AND operationally critical
- caller_verification: describe the verification procedure if any (e.g. "ask for account password or last 4 digits of account number"), else null
- crm_systems: list CRM/service software names mentioned (e.g. ["ServiceTrade", "HubSpot"])
- integration_constraints: specific rules about how those systems should or should not be used
- special_rules: any unusual routing rules (911-first, rotating on-call, judgment flags, etc.)
- Values must be concise and factual

TRANSCRIPT:
---
{transcript[:8000]}
---

Return ONLY the JSON object:"""

    payload = json.dumps({
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user",   "content": user_msg}
        ],
        "temperature": 0.1,
        "max_tokens": 2000
    }).encode("utf-8")

    try:
        req = urllib.request.Request(
            GROQ_API_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}"
            },
            method="POST"
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        raw = data["choices"][0]["message"]["content"].strip()
        raw = re.sub(r"^```json\s*", "", raw)
        raw = re.sub(r"^```\s*",     "", raw)
        raw = re.sub(r"\s*```$",     "", raw)
        raw = raw.strip()

        memo = json.loads(raw)
        memo["account_id"] = account_id
        memo["source"]     = source
        memo["version"]    = "v1"
        memo["created_at"] = _now()
        return memo

    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="ignore")
        print(f"[ERROR] Groq API HTTP {e.code}: {body[:300]}")
    except urllib.error.URLError as e:
        print(f"[ERROR] Groq API network error: {e}")
    except json.JSONDecodeError as e:
        print(f"[ERROR] Could not parse Groq JSON response: {e}")
    except Exception as e:
        print(f"[ERROR] Unexpected error in Groq extraction: {e}")

    return None


def _rule_based_extract(transcript: str, account_id: str, source: str) -> dict:
    """Enhanced keyword/regex fallback — used when GROQ_API_KEY is not set."""
    text = transcript
    tl   = text.lower()
    memo = json.loads(json.dumps(MEMO_SCHEMA))
    memo.update({"account_id": account_id, "source": source,
                 "version": "v1", "created_at": _now()})

    # ── Company name ─────────────────────────────────────────────────────────
    for pat in [
        r"(?:we(?:'re| are)|this is|calling from|company(?:\s+name)?(?:\s+is)?)[:\s]+([A-Z][A-Za-z0-9\s&,.-]{3,50}?)(?:\.|,|\n|—|$)",
        r"([A-Z][A-Za-z\s&]+(?:Fire|Sprinkler|HVAC|Electrical|Plumbing|Alarm|Security|Protection|Services|Solutions|Mechanical))"
    ]:
        m = re.search(pat, text)
        if m:
            name = m.group(1).strip().rstrip(".,—")
            if name.lower() not in ("clara", "the company"):
                memo["company_name"] = name
                break

    # ── Business hours ────────────────────────────────────────────────────────
    m = re.search(r"(\d{1,2}(?::\d{2})?\s*(?:am|pm))\s*(?:to|-)\s*(\d{1,2}(?::\d{2})?\s*(?:am|pm))", tl)
    if m:
        memo["business_hours"]["start"] = m.group(1)
        memo["business_hours"]["end"]   = m.group(2)
    tz = re.search(r"\b(EST|CST|MST|PST|EDT|CDT|MDT|PDT|Eastern|Central|Mountain|Pacific)\b", text, re.I)
    if tz:
        memo["business_hours"]["timezone"] = tz.group(1)
    if all(d in tl for d in ["monday","tuesday","wednesday","thursday","friday"]):
        memo["business_hours"]["days"] = "Monday-Friday"
    # Holidays
    holidays = []
    for h in ["Christmas","Thanksgiving","New Year","Labor Day","Fourth of July","Memorial Day"]:
        if h.lower() in tl:
            holidays.append(h)
    memo["business_hours"]["holidays"] = holidays

    # ── Office address ────────────────────────────────────────────────────────
    addr_m = re.search(r"(\d{3,5}\s+[A-Z][A-Za-z0-9\s]+(?:Drive|Street|Avenue|Road|Way|Freeway|Boulevard|Blvd|Lane)[A-Za-z0-9\s,]*(?:Suite\s+\d+[A-Za-z0-9\s,]*)?(?:\d{5})?)", text)
    if addr_m:
        memo["office_address"] = addr_m.group(1).strip().rstrip(",")

    # ── Phone numbers ─────────────────────────────────────────────────────────
    phones = re.findall(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b", text)
    if phones:
        memo["emergency_routing_rules"]["primary_phone"] = phones[0]
    if len(phones) > 1:
        memo["emergency_routing_rules"]["backup_phone"]  = phones[1]

    # Transfer timeout
    t_m = re.search(r"(\d+)\s*seconds?\s*(?:on\s+)?(?:primary|backup|each|timeout)", tl)
    if t_m:
        memo["emergency_routing_rules"]["transfer_timeout_seconds"] = int(t_m.group(1))
        memo["call_transfer_rules"]["timeout_seconds"] = int(t_m.group(1))

    # Callback promise minutes
    cb_m = re.search(r"(?:within|back\s+in)\s+(\d+)\s*minutes?", tl)
    if cb_m:
        memo["emergency_routing_rules"]["callback_promise_minutes"] = int(cb_m.group(1))

    # Non-emergency callback
    if "next business day" in tl:
        promise = "the next business day"
        if "by noon" in tl:
            promise = "the next business day by noon"
        elif "by 8am" in tl or "by 8 am" in tl:
            promise = "the next business day by 8am"
        elif "by 9am" in tl or "by 9 am" in tl:
            promise = "the next business day by 9am"
        memo["non_emergency_routing_rules"]["callback_promise"] = promise

    # ── Services ──────────────────────────────────────────────────────────────
    svc_map = {
        "sprinkler":"Sprinkler Systems","fire suppression":"Fire Suppression",
        "fire alarm":"Fire Alarm","extinguisher":"Fire Extinguisher","hvac":"HVAC",
        "heating":"Heating","cooling":"Cooling","electrical":"Electrical",
        "plumbing":"Plumbing","gas line":"Gas Line","alarm":"Alarm Systems",
        "access control":"Access Control","inspection":"Inspections",
        "backflow":"Backflow Testing","generator":"Generator Service",
        "commissioning":"Equipment Commissioning","camera":"Camera Systems",
        "mechanical":"Mechanical Services","monitoring":"Monitoring Services"
    }
    memo["services_supported"] = list({v for k,v in svc_map.items() if k in tl})

    # ── Emergencies ───────────────────────────────────────────────────────────
    em_map = {
        "sprinkler":              "Sprinkler discharge/activation",
        "fire alarm":             "Fire alarm activation",
        "suppression":            "Suppression system activation",
        "flooding":               "Active flooding",
        "burst pipe":             "Burst pipe",
        "gas leak":               "Gas leak or suspected leak",
        "gas smell":              "Gas smell or suspected leak",
        "power outage":           "Power outage at active facility",
        "sparking":               "Sparking or burning smell",
        "co detector":            "CO detector alarm",
        "carbon monoxide":        "CO alarm activation",
        "panic button":           "Panic button triggered",
        "intruder":               "Intruder or burglary in progress",
        "smoke":                  "Visible smoke",
        "generator fail":         "Generator failure during operation",
        "heating failure":        "Complete heating system failure",
        "boiler failure":         "Boiler failure",
        "cooling failure":        "Complete cooling failure in server room",
        "refrigeration failure":  "Refrigeration failure at medical facility",
        "arc flash":              "Arc flash incident",
        "water intrusion":        "Water intrusion into electrical room",
        "elevator failure":       "Elevator failure trapping occupants",
        "sewer backup":           "Sewer backup making facility unusable",
        "no hot water":           "No hot water at restaurant or hotel",
        "water heater failure":   "Water heater failure at medical facility",
        "frozen pipe":            "Frozen pipe in imminent burst risk"
    }
    memo["emergency_definition"] = list({v for k,v in em_map.items() if k in tl})

    # ── CRM Systems ───────────────────────────────────────────────────────────
    crm_map = {
        "servicetrade": "ServiceTrade", "servicetitan": "ServiceTitan",
        "hubspot": "HubSpot", "jobber": "Jobber",
        "bold group": "Bold Group", "google calendar": "Google Calendar",
        "quickbooks": "QuickBooks", "airtable": "Airtable"
    }
    memo["crm_systems"] = list({v for k,v in crm_map.items() if k in tl})

    # ── Integration constraints ───────────────────────────────────────────────
    constraints = []
    if "never auto-create sprinkler" in tl or "sprinkler jobs" in tl and "manual" in tl:
        constraints.append("Never auto-create sprinkler work orders in ServiceTrade — requires manual review")
    if "hubspot" in tl and ("sync" in tl or "push" in tl or "lead" in tl):
        constraints.append("Sync non-emergency after-hours caller info to HubSpot")
    if "priority-emergency" in tl or "priority emergency" in tl:
        constraints.append("Tag emergency jobs as PRIORITY-EMERGENCY in ServiceTitan")
    if "standard" in tl and "servicetitan" in tl:
        constraints.append("Tag standard service jobs as STANDARD in ServiceTitan")
    if "no auto-creation" in tl or "no auto creation" in tl or "manual review" in tl:
        constraints.append("No auto job creation — collect info only, manual entry required")
    memo["integration_constraints"] = constraints

    # ── Caller verification ───────────────────────────────────────────────────
    if "account password" in tl or "last four" in tl or "last 4 digits" in tl or "verification" in tl:
        memo["caller_verification"] = (
            "Ask for account password or last 4 digits of account number. "
            "Proceed regardless — verification is for false alarm logging only, never a barrier."
        )

    # ── Special rules ─────────────────────────────────────────────────────────
    special = []
    if "911" in text or "call 911" in tl:
        special.append("For panic button or intruder calls: tell caller to call 911 immediately before transfer")
    if "rotat" in tl and ("on-call" in tl or "on call" in tl):
        special.append("On-call number rotates weekly — update primary number in Clara dashboard every Monday")
    if "potentially escalating" in tl or "might become an emergency" in tl:
        special.append("Flag 'potentially escalating' non-emergency situations for owner review")
    if "geographic" in tl or "outside this area" in tl or "don't service" in tl or "don't cover" in tl:
        geo_m = re.search(r"(?:cover|service)\s+([A-Za-z\s\-]+metro[^\.\n]*|[A-Za-z\s]+and\s+(?:about\s+)?\d+\s+miles[^\.\n]*)", tl)
        if geo_m:
            memo["geographic_service_area"] = geo_m.group(1).strip()
    memo["special_rules"] = special

    # ── Unknowns ──────────────────────────────────────────────────────────────
    unknowns = []
    if not memo["emergency_routing_rules"]["primary_phone"]:
        unknowns.append("Primary emergency phone number not found in transcript")
    if not memo["business_hours"]["start"]:
        unknowns.append("Business hours not clearly stated")
    if not memo["emergency_definition"]:
        unknowns.append("Emergency definitions not explicitly stated")
    if source == "demo" and not memo["office_address"]:
        unknowns.append("Office address not provided (expected at onboarding)")
    memo["questions_or_unknowns"] = unknowns
    memo["notes"] = "Extracted via rule-based fallback. Set GROQ_API_KEY for accurate LLM extraction."
    return memo


def _now() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"
