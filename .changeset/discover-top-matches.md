audience: public

### Changed

- `discover` returns the top 3 ranked matches by default and says how many more there are.
  `--limit N` shows N, and `--all` shows every match; the two cannot be combined. A named
  `--module` and the bare `--list` are not cut. Repeated guides, operations and callables are
  dropped, keeping catalog order. A broad request such as "build a budget plan with input and
  charts" now prints 3 modules (about 9 KB) instead of 20 (about 47 KB).
- SKILL.md no longer links the routing catalog (`module-routing.json`, 118 KB) or the Arial header
  metrics (31 KB): `discover` and header sizing read them directly, so an agent has no reason to
  load them.
- The description names Microsoft Fabric Planning and ends with trigger phrases (414 of 450
  characters); `apm.yml` keeps its matching prefix.
