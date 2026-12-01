audience: public

### Added

- **`fabric-plan-skill`** -- public-API-first skill for building, validating, repairing, and managing Microsoft Fabric Plan definitions.

### Fixed

- Ordinary Plans no longer include an unrequested empty InfoBridge graph; application publishing validates connected-planning definitions against the bundled public schema.
- Attribute registrations survive resumable provisioning, and application publishing rejects changed resume targets and requires write approval.
