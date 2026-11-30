audience: public

### Changed

- **`SKILL.md` now holds only the always-needed core.** It keeps the telemetry header, the token rule,
  Must/Prefer/Avoid, the three worked examples, the three scope branches, the six-step flow and the
  routing menu, and drops procedure detail the guides already carry: 10,503 bytes where 13,714 loaded
  before.
- The pre-write checks and the saved-identity readback rules moved to the runtime guide, which owns
  build and update. The storage-context guide now names the reads of affected planner values before
  and after a storage-key change.
- `skill_markdown_max_bytes` records the load budget for the instruction file next to the guide limit
  it mirrors. The remaining floor is structural: the one-hop rule puts every guide link in this file,
  and 59 links account for about 3.6 KB on their own.
- The previous `SKILL.md` content was audited section by section so nothing in scope is lost with
  the leaner instruction file. Verified material now lives in the guide that owns each phase: dashboard
  composition and layout arithmetic, storage and measure defaults, Cube record fields, InfoBridge
  grain rules, forecast time boundaries, integrated variance field choice, roll-forward routing and
  the Power BI input contract.
- `assets/catalog/api-contract-gaps.json` gains two entries -- the bounded REST transaction phase as
  `library-only` and the rules-service save as `no-public-route` -- so an absent named command is
  reported through the route that does exist here instead of being inferred from a passing build.
