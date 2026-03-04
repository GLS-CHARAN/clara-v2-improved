# Changelog — Apex Electrical Services
**Account:** ACC-002
**Updated:** 2026-03-04T21:33:14.599252Z
**Version:** v1 → v2

## Summary
7 field(s) updated from onboarding. 1 previously unknown item(s) resolved.

## Field Changes

### `business_hours`
- **v1 (demo):** `{"days": null, "start": "7am", "end": "6pm", "timezone": "Central", "holidays": []}`
- **v2 (onboarding):** `{"days": null, "start": "7am", "end": "6pm", "timezone": "Central", "holidays": ["Christmas", "Thanksgiving", "New Year"...`
- **Reason:** Exact hours confirmed and locked during onboarding.

### `office_address`
- **v1 (demo):** `null`
- **v2 (onboarding):** `8900 LBJ Freeway, Suite 400, Dallas, Texas 75243`
- **Reason:** 'office_address' was unknown from demo call — confirmed during onboarding.

### `emergency_definition`
- **v1 (demo):** `["Power outage at active facility", "Sparking or burning smell", "Arc flash incident", "Generator failure during operati...`
- **v2 (onboarding):** `["Power outage at active facility", "Sparking or burning smell", "Arc flash incident", "Generator failure during operati...`
- **Reason:** Emergency triggers explicitly defined/expanded by client.

### `emergency_routing_rules`
- **v1 (demo):** `{"primary_contact": null, "primary_phone": "972-555-0147", "backup_contact": null, "backup_phone": null, "transfer_timeo...`
- **v2 (onboarding):** `{"primary_contact": null, "primary_phone": "972-555-0147", "backup_contact": null, "backup_phone": "972-555-0203", "tran...`
- **Reason:** Routing contacts, phone numbers, and timeouts confirmed.

### `non_emergency_routing_rules`
- **v1 (demo):** `{"description": null, "collect": ["name", "callback number", "issue description"], "callback_promise": null}`
- **v2 (onboarding):** `{"description": null, "collect": ["name", "callback number", "issue description"], "callback_promise": "the next busines...`
- **Reason:** Non-emergency handling procedure confirmed.

### `call_transfer_rules`
- **v1 (demo):** `{"timeout_seconds": null, "retries": null, "fail_action": null}`
- **v2 (onboarding):** `{"timeout_seconds": 30, "retries": null, "fail_action": null}`
- **Reason:** Transfer timeout and failure handling specified.

### `integration_constraints`
- **v1 (demo):** `["Tag standard service jobs as STANDARD in ServiceTitan"]`
- **v2 (onboarding):** `["Tag standard service jobs as STANDARD in ServiceTitan", "Tag emergency jobs as PRIORITY-EMERGENCY in ServiceTitan"]`
- **Reason:** Integration rules confirmed (e.g. job creation constraints).

## Resolved Unknowns

- ✅ Office address not provided (expected at onboarding)

## Still Open / Unknown

*(none — all critical fields confirmed)*
