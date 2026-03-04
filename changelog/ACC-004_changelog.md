# Changelog — Guardian Alarm & Security
**Account:** ACC-004
**Updated:** 2026-03-04T21:33:14.607453Z
**Version:** v1 → v2

## Summary
5 field(s) updated from onboarding. 1 previously unknown item(s) resolved.

## Field Changes

### `office_address`
- **v1 (demo):** `null`
- **v2 (onboarding):** `4500 East Camelback Road, Suite 150, Phoenix, Arizona 85018`
- **Reason:** 'office_address' was unknown from demo call — confirmed during onboarding.

### `emergency_definition`
- **v1 (demo):** `["Fire alarm activation", "Intruder or burglary in progress", "Visible smoke"]`
- **v2 (onboarding):** `["Fire alarm activation", "Intruder or burglary in progress", "Visible smoke", "Panic button triggered", "CO alarm activ...`
- **Reason:** Emergency triggers explicitly defined/expanded by client.

### `emergency_routing_rules`
- **v1 (demo):** `{"primary_contact": null, "primary_phone": "602-555-0188", "backup_contact": null, "backup_phone": null, "transfer_timeo...`
- **v2 (onboarding):** `{"primary_contact": null, "primary_phone": "602-555-0188", "backup_contact": null, "backup_phone": "602-555-0188", "tran...`
- **Reason:** Routing contacts, phone numbers, and timeouts confirmed.

### `call_transfer_rules`
- **v1 (demo):** `{"timeout_seconds": null, "retries": null, "fail_action": null}`
- **v2 (onboarding):** `{"timeout_seconds": 20, "retries": null, "fail_action": null}`
- **Reason:** Transfer timeout and failure handling specified.

### `special_rules`
- **v1 (demo):** `[]`
- **v2 (onboarding):** `["For panic button or intruder calls: tell caller to call 911 immediately before transfer"]`
- **Reason:** 'special_rules' was unknown from demo call — confirmed during onboarding.

## Resolved Unknowns

- ✅ Office address not provided (expected at onboarding)

## Still Open / Unknown

*(none — all critical fields confirmed)*
