# Changelog — ProTech Fire Protection
**Account:** ACC-001
**Updated:** 2026-03-04T21:43:19.556525Z
**Version:** v1 → v2

## Summary
6 field(s) updated from onboarding. 2 previously unknown item(s) resolved.

## Field Changes

### `office_address`
- **v1 (demo):** `null`
- **v2 (onboarding):** `1420 Scioto Drive, Suite 200, Columbus, Ohio 43215`
- **Reason:** 'office_address' was unknown from demo call — confirmed during onboarding.

### `emergency_definition`
- **v1 (demo):** `["Suppression system activation", "Fire alarm activation", "Sprinkler discharge/activation"]`
- **v2 (onboarding):** `["Suppression system activation", "Fire alarm activation", "Sprinkler discharge/activation", "Visible smoke", "CO detect...`
- **Reason:** Emergency triggers explicitly defined/expanded by client.

### `emergency_routing_rules`
- **v1 (demo):** `{"primary_contact": null, "primary_phone": null, "backup_contact": null, "backup_phone": null, "transfer_timeout_seconds...`
- **v2 (onboarding):** `{"primary_contact": null, "primary_phone": "614-555-0182", "backup_contact": null, "backup_phone": "614-555-0199", "tran...`
- **Reason:** Routing contacts, phone numbers, and timeouts confirmed.

### `non_emergency_routing_rules`
- **v1 (demo):** `{"description": null, "collect": ["name", "callback number", "issue description"], "callback_promise": "the next busines...`
- **v2 (onboarding):** `{"description": null, "collect": ["name", "callback number", "issue description"], "callback_promise": "the next busines...`
- **Reason:** Non-emergency handling procedure confirmed.

### `call_transfer_rules`
- **v1 (demo):** `{"timeout_seconds": null, "retries": null, "fail_action": null}`
- **v2 (onboarding):** `{"timeout_seconds": 45, "retries": null, "fail_action": null}`
- **Reason:** Transfer timeout and failure handling specified.

### `integration_constraints`
- **v1 (demo):** `["Never auto-create sprinkler work orders in ServiceTrade \u2014 requires manual review"]`
- **v2 (onboarding):** `["Never auto-create sprinkler work orders in ServiceTrade \u2014 requires manual review", "Sync non-emergency after-hour...`
- **Reason:** Integration rules confirmed (e.g. job creation constraints).

## Resolved Unknowns

- ✅ Primary emergency phone number not found in transcript
- ✅ Office address not provided (expected at onboarding)

## Still Open / Unknown

*(none — all critical fields confirmed)*
