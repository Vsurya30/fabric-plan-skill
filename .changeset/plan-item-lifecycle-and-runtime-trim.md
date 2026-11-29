audience: public

### Changed

- **Plan item lifecycle belongs to `plan-cli`.** `plan.py api` keeps `export`, definition-bearing `create`, `update`, `list` and `get`. Empty-item creation, renaming and deleting a Plan item are not offered by this package, so route those writes to the enterprise `plan-cli` skill.
- The package catalog lists Plan listing as read-only, and the ownership scope now matches the commands that ship.
- A chart theme is opt-in everywhere; see the IBCS chart theme entry for the default change.

### Removed

- `runtime.export_lineage` and `runtime.readback`, two modules that no shipped command reaches, plus internal helpers in the bridge, layout, rule and home-layout modules that no command calls.
- Six more unreachable/test-only helpers: bridge reconciliation, column-config reconciliation, the negative-variance fixture, Navigator target validation, Pivot selection and saved storage-link auditing. The runtime ratchet is now 72 modules, 9,751 lines and 49 subcommands.
- Maintainer session notes and the repository-local manifest generator are no longer part of this package; the contribution flow writes the manifest.
