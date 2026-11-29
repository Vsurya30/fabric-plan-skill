audience: public

### Changed

- **Token set-up is self-contained.** `SKILL.md`, the README and the REST operations guide explain how to get a Fabric token with `az` or a service principal, with no links to other skills' documents.
- PowerTable SQL steps describe running approved catalog queries and DDL in a SQL client, without naming another skill.
- A chart theme is opt-in everywhere; see the IBCS chart theme entry for the default change.

### Removed

- `runtime.export_lineage` and `runtime.readback`, two modules that no shipped command reaches, plus internal helpers in the bridge, layout, rule and home-layout modules that no command calls.
- Six more unreachable/test-only helpers: bridge reconciliation, column-config reconciliation, the negative-variance fixture, Navigator target validation, Pivot selection and saved storage-link auditing. The runtime ratchet is now 72 modules, 9,751 lines and 49 subcommands.
- Maintainer session notes and the repository-local manifest generator are no longer part of this package; `apm.yml` is maintained by hand next to `SKILL.md`.
