# Changelog — Arctic HVAC Solutions
**Account:** ACC-003
**Updated:** 2026-03-04T21:43:19.568156Z
**Version:** v1 → v2

## Summary
5 field(s) updated from onboarding. 2 previously unknown item(s) resolved.

## Field Changes

### `business_hours`
- **v1 (demo):** `{"days": null, "start": "7am", "end": "5pm", "timezone": "Central", "holidays": []}`
- **v2 (onboarding):** `{"days": null, "start": "7am", "end": "5pm", "timezone": "Central", "holidays": ["Christmas", "Thanksgiving", "New Year"...`
- **Reason:** Exact hours confirmed and locked during onboarding.

### `office_address`
- **v1 (demo):** `null`
- **v2 (onboarding):** `3340 Nicollet Avenue, Minneapolis, Minnesota 55408`
- **Reason:** 'office_address' was unknown from demo call — confirmed during onboarding.

### `emergency_definition`
- **v1 (demo):** `["Refrigeration failure at medical facility", "Gas leak or suspected leak", "Complete heating system failure", "Complete...`
- **v2 (onboarding):** `["Refrigeration failure at medical facility", "Gas leak or suspected leak", "Complete heating system failure", "Complete...`
- **Reason:** Emergency triggers explicitly defined/expanded by client.

### `emergency_routing_rules`
- **v1 (demo):** `{"primary_contact": null, "primary_phone": null, "backup_contact": null, "backup_phone": null, "transfer_timeout_seconds...`
- **v2 (onboarding):** `{"primary_contact": null, "primary_phone": "612-555-0244", "backup_contact": null, "backup_phone": "612-555-0244", "tran...`
- **Reason:** Routing contacts, phone numbers, and timeouts confirmed.

### `call_transfer_rules`
- **v1 (demo):** `{"timeout_seconds": null, "retries": null, "fail_action": null}`
- **v2 (onboarding):** `{"timeout_seconds": 60, "retries": null, "fail_action": null}`
- **Reason:** Transfer timeout and failure handling specified.

## Resolved Unknowns

- ✅ Primary emergency phone number not found in transcript
- ✅ Office address not provided (expected at onboarding)

## Still Open / Unknown

*(none — all critical fields confirmed)*
