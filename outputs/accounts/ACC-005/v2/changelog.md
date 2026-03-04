# Changelog — Summit Plumbing & Mechanical
**Account:** ACC-005
**Updated:** 2026-03-04T21:43:19.575468Z
**Version:** v1 → v2

## Summary
7 field(s) updated from onboarding. 2 previously unknown item(s) resolved.

## Field Changes

### `office_address`
- **v1 (demo):** `null`
- **v2 (onboarding):** `2240 South Trenton Way, Suite 105, Denver, Colorado 80231`
- **Reason:** 'office_address' was unknown from demo call — confirmed during onboarding.

### `emergency_definition`
- **v1 (demo):** `["Burst pipe", "Active flooding", "Sewer backup making facility unusable", "No hot water at restaurant or hotel"]`
- **v2 (onboarding):** `["Burst pipe", "Active flooding", "Sewer backup making facility unusable", "No hot water at restaurant or hotel", "Froze...`
- **Reason:** Emergency triggers explicitly defined/expanded by client.

### `emergency_routing_rules`
- **v1 (demo):** `{"primary_contact": null, "primary_phone": null, "backup_contact": null, "backup_phone": null, "transfer_timeout_seconds...`
- **v2 (onboarding):** `{"primary_contact": null, "primary_phone": "720-555-0133", "backup_contact": null, "backup_phone": "720-555-0178", "tran...`
- **Reason:** Routing contacts, phone numbers, and timeouts confirmed.

### `call_transfer_rules`
- **v1 (demo):** `{"timeout_seconds": null, "retries": null, "fail_action": null}`
- **v2 (onboarding):** `{"timeout_seconds": 40, "retries": null, "fail_action": null}`
- **Reason:** Transfer timeout and failure handling specified.

### `integration_constraints`
- **v1 (demo):** `[]`
- **v2 (onboarding):** `["No auto job creation \u2014 collect info only, manual entry required"]`
- **Reason:** 'integration_constraints' was unknown from demo call — confirmed during onboarding.

### `geographic_service_area`
- **v1 (demo):** `null`
- **v2 (onboarding):** `denver metro and about 50 miles out`
- **Reason:** 'geographic_service_area' was unknown from demo call — confirmed during onboarding.

### `special_rules`
- **v1 (demo):** `[]`
- **v2 (onboarding):** `["Flag 'potentially escalating' non-emergency situations for owner review"]`
- **Reason:** 'special_rules' was unknown from demo call — confirmed during onboarding.

## Resolved Unknowns

- ✅ Primary emergency phone number not found in transcript
- ✅ Office address not provided (expected at onboarding)

## Still Open / Unknown

*(none — all critical fields confirmed)*
