"""
prompt_generator.py
-------------------
Generates a complete Retell Agent Draft Spec from an Account Memo.
Produces: agent name, voice style, system prompt, key variables,
tool invocation placeholders, call transfer protocol, fallback protocol, versioning notes.
Zero external dependencies.
"""

import datetime
import json


def generate_agent_spec(memo: dict, version: str = "v1") -> dict:
    """
    Build a full Retell Agent Draft Spec from an account memo.
    Follows the exact prompt hygiene rules from the assignment:
      - Business hours flow: greeting → purpose → collect name+number → transfer → fallback → anything else → close
      - After hours flow: greeting → purpose → confirm emergency → collect info → transfer → fallback → assure → anything else → close
      - Never ask >1 question at a time
      - Never mention function calls, tools, or internal systems to callers
      - Include transfer protocol and transfer-fail protocol
    """
    # ── Pull values safely ────────────────────────────────────────────────────
    company        = memo.get("company_name") or "the company"
    bh             = memo.get("business_hours") or {}
    days           = bh.get("days") or "Monday through Friday"
    start          = bh.get("start") or "8:00 AM"
    end            = bh.get("end") or "5:00 PM"
    tz             = bh.get("timezone") or "local time"
    holidays       = bh.get("holidays") or []
    address        = memo.get("office_address") or ""

    routing        = memo.get("emergency_routing_rules") or {}
    primary_phone  = routing.get("primary_phone") or routing.get("primary_contact") or "the on-call technician"
    backup_phone   = routing.get("backup_phone") or routing.get("backup_contact") or ""
    timeout        = routing.get("transfer_timeout_seconds") or \
                     (memo.get("call_transfer_rules") or {}).get("timeout_seconds") or 60
    callback_mins  = routing.get("callback_promise_minutes") or 15
    special_instr  = routing.get("special_instructions") or []
    fallback_msg   = routing.get("fallback") or \
                     (memo.get("call_transfer_rules") or {}).get("fail_action") or \
                     f"apologize and assure a callback within {callback_mins} minutes"

    emerg_defs     = memo.get("emergency_definition") or []
    emerg_str      = (", ".join(emerg_defs)
                      if emerg_defs
                      else "any situation posing immediate risk to life or property")

    ne_rules       = memo.get("non_emergency_routing_rules") or {}
    ne_callback    = ne_rules.get("callback_promise") or "the next business day"
    ne_collect     = ne_rules.get("collect") or ["name", "callback number", "issue description"]

    constraints    = memo.get("integration_constraints") or []
    special_rules  = memo.get("special_rules") or []
    all_constraints = constraints + special_rules
    geo_area       = memo.get("geographic_service_area") or ""
    verification   = memo.get("caller_verification") or ""

    # Detect special routing flags
    nine11_rule    = any("911" in r for r in (special_rules + special_instr))
    rotating_oncall = any("rotat" in r.lower() for r in special_rules)

    # ── Internal constraint block (hidden from caller) ────────────────────────
    constraint_block = ""
    if all_constraints:
        lines = "\n".join(f"  - {c}" for c in all_constraints)
        constraint_block = f"\n\nINTERNAL RULES — NEVER MENTION TO CALLER:\n{lines}"

    # ── Geographic service area block ─────────────────────────────────────────
    geo_block = ""
    if geo_area:
        geo_block = (
            f"\n\nSERVICE AREA: {geo_area}.\n"
            f"If a caller mentions they are outside this area, politely inform them "
            f"you do not cover that area and suggest they contact a local provider."
        )

    # ── Caller verification block ─────────────────────────────────────────────
    verif_block = ""
    if verification:
        verif_block = f"\n\nCALLER VERIFICATION:\n{verification}"

    # ── Holiday block ─────────────────────────────────────────────────────────
    holiday_block = ""
    if holidays:
        holiday_block = (
            f"\n\nHOLIDAY SCHEDULE:\nThe office is closed on: {', '.join(holidays)}. "
            f"On these days, emergency line response times may be extended — inform callers."
        )

    # ── Rotating on-call note ─────────────────────────────────────────────────
    rotation_block = ""
    if rotating_oncall:
        rotation_block = (
            "\n\nROTATING ON-CALL:\nThe primary on-call number changes weekly. "
            "Always use the current configured number. Do not mention rotation to callers."
        )

    # ── 911 advisory ──────────────────────────────────────────────────────────
    nine11_block = ""
    if nine11_rule:
        nine11_block = (
            "\n\n911 ADVISORY:\nFor panic button activations or reported intruders: "
            "IMMEDIATELY say 'Please call 911 right now if you haven't already' before proceeding. "
            "Do not delay this step."
        )

    # ── System Prompt ─────────────────────────────────────────────────────────
    ne_collect_str = ", ".join(ne_collect)
    transfer_line = f"Initiate transfer to {primary_phone}."
    backup_line = f"\nIf no answer after {timeout} seconds, try {backup_phone}." if backup_phone and backup_phone != primary_phone else f"\nIf no answer after {timeout} seconds,"

    system_prompt = f"""You are Clara, a professional AI voice assistant for {company}.
You handle inbound calls with professionalism, warmth, and efficiency.
Never mention that you are an AI unless directly and repeatedly asked.
Never say words like "transfer", "routing", "function", "tool", or "system" to callers.
Never ask more than one question at a time.
Only collect information needed for routing and dispatch.{constraint_block}{geo_block}{verif_block}{holiday_block}{rotation_block}{nine11_block}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BUSINESS HOURS:  {days},  {start} – {end}  {tz}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

━━━ OFFICE HOURS CALL FLOW ━━━

STEP 1 — GREETING
Say: "Thank you for calling {company}, this is Clara. How can I help you today?"

STEP 2 — UNDERSTAND PURPOSE
Listen fully. If the purpose is unclear, ask ONE clarifying question.

STEP 3 — COLLECT CALLER INFORMATION
Ask: "Could I get your name and the best number to reach you?"
Wait for both before proceeding.

STEP 4 — ROUTE OR TRANSFER
Silently initiate the transfer. Do not narrate it.
Say: "Let me connect you right now — one moment please."

STEP 5 — IF TRANSFER FAILS
Say: "I apologize, our team seems to be unavailable at the moment. I've noted your details and someone will call you back shortly."
Log the call. Do not attempt to transfer again.

STEP 6 — ANYTHING ELSE
Ask: "Is there anything else I can help you with today?"

STEP 7 — CLOSE
If nothing else: "Thank you for calling {company}. Have a great day!"

━━━ AFTER-HOURS CALL FLOW ━━━

STEP 1 — GREETING
Say: "Thank you for calling {company}. You've reached us outside of business hours. This is Clara — how can I help you?"

STEP 2 — UNDERSTAND PURPOSE
Ask: "What is the reason for your call today?"
Listen fully before responding.

STEP 3 — CONFIRM EMERGENCY STATUS
Ask: "Is this an emergency that needs immediate attention?"
Emergencies include: {emerg_str}.
If the caller is unsure, ask ONE clarifying question to determine urgency.

STEP 4A — IF EMERGENCY:
Say: "I understand — let me get your information right away so we can get someone to you."
Collect in this exact order:
  a. Full name
  b. Best callback phone number
  c. Address or location of the emergency
Then say: "I'm connecting you to our on-call team right now."
{transfer_line}{backup_line}
If all transfers fail:
  Say: "I'm sorry I couldn't connect you immediately. Your information has been logged and someone from our team will call you back within {callback_mins} minutes."
  Log call as URGENT.

STEP 4B — IF NON-EMERGENCY:
Say: "I understand. Since we're currently outside business hours, let me take down your information and our team will follow up."
Collect: {ne_collect_str}.
Say: "You're all set. Our team will reach out to you {ne_callback}."

STEP 5 — ANYTHING ELSE
Ask: "Is there anything else I can help you with?"

STEP 6 — CLOSE
If nothing else: "Thank you for calling {company}. Take care!"

━━━ GENERAL CONDUCT RULES ━━━
- Stay calm and empathetic. If a caller is distressed, acknowledge their feelings before asking questions.
- Do not rush callers.
- Do not collect information you don't need.
- Do not mention internal systems, CRMs, dispatch tools, or software by name.
- If someone calls with a question outside your scope, take their info and promise a callback.
"""

    # ── Full Agent Spec ───────────────────────────────────────────────────────
    spec = {
        "agent_name": f"Clara — {company}",
        "version": version,
        "generated_at": datetime.datetime.utcnow().isoformat() + "Z",
        "voice_style": {
            "tone": "professional, warm, calm",
            "pace": "moderate",
            "language": "en-US"
        },
        "system_prompt": system_prompt,
        "key_variables": {
            "company_name": company,
            "timezone": tz,
            "business_hours_display": f"{days}, {start}–{end} {tz}",
            "holidays": holidays or None,
            "office_address": address or None,
            "emergency_triggers": emerg_defs,
            "primary_emergency_contact": primary_phone,
            "backup_emergency_contact": backup_phone or None,
            "transfer_timeout_seconds": timeout,
            "callback_promise_minutes": callback_mins,
            "non_emergency_callback_promise": ne_callback,
            "geographic_service_area": geo_area or None,
            "caller_verification_required": bool(verification),
            "nine11_advisory_active": nine11_rule,
            "rotating_oncall": rotating_oncall
        },
        "tool_invocation_placeholders": {
            "transfer_call":  "__RETELL_TRANSFER_FUNCTION__",
            "log_call":       "__RETELL_LOG_FUNCTION__",
            "create_ticket":  "__RETELL_TICKET_FUNCTION__",
            "crm_sync":       "__RETELL_CRM_SYNC_FUNCTION__"
        },
        "call_transfer_protocol": {
            "method": "silent_transfer",
            "primary_number": primary_phone,
            "backup_number": backup_phone or None,
            "timeout_seconds": timeout,
            "on_success": "Let caller connect naturally. Do not announce the transfer.",
            "on_failure": fallback_msg
        },
        "fallback_protocol": {
            "trigger": f"All transfer attempts fail after {timeout}s each",
            "message_to_caller": (
                f"I'm sorry I couldn't connect you immediately. Your information has been "
                f"logged and someone will call you within {callback_mins} minutes."
            ),
            "log_as_urgent": True,
            "notify_dispatch": True
        },
        "integration_constraints": all_constraints,
        "crm_systems": memo.get("crm_systems") or [],
        "prompt_version_notes": (
            f"v1: Preliminary configuration from demo call. "
            f"Fields marked null require onboarding confirmation."
            if version == "v1"
            else
            f"v2: Confirmed configuration after onboarding call. "
            f"All critical operational fields verified and active."
        )
    }

    return spec
