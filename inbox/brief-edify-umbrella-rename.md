## Brief: Edify becomes the umbrella, current plugin becomes drill

2026-11-20

### Decisions

- **Edify** is now the name of the whole Claude Code system, not of the current plugin. Category word, when one is needed: a *harness* (Fowler's outer/user harness). No stacked label ("learning outer harness"); the blog comes later.
- The current `edify` plugin (release, review, dispatch, ground, markdown, token-counting, agent `brainstorm-name`) is renamed **drill**.
- `ddaanet/edify` becomes a **meta-plugin**: a `plugin.json` with only `name`, `version`, `description` and a `dependencies` array (supported by Claude Code: <https://code.claude.com/docs/en/plugin-dependencies>). Its README tells the story. Each member plugin keeps its own repo and versioning, and can still be installed alone.
- Bundle members (all in the `ddaanet` marketplace, so no `allowCrossMarketplaceDependenciesOn` needed): `drill`, `handoff`, `gitlore`, `craft`, `shell-scripting`, `prohibitions`, `sandbox-lies`, `plugin-craft`, `onekeys`, `ghmem`.
- Excluded: `candidature` (independent, has its own memory system), `gitmoji` (agnostic), `ddaa*` (the claude.ai collection), `cwd-safety` (obsolete: agents no longer get confused by a cwd change).
- `autodrive-handoff` goes back to **handoff** (repo `ddaanet/handoff`). It will never be listed in the Anthropic directory, because it needs SessionStart hooks and prompt commands, so the reason for the rename no longer applies. Reverse the marketplace's `"renames": {"handoff": "autodrive-handoff"}` entry; `onekeys`' `h` default already points to `/handoff:handoff`.
- Edify is code-first. Listing `handoff` as a dependency settles its either-or with `ddaa-handoff`/`ddaa-passation`. Accepted.
- New skill **`drill:brief`**: the Claude Code side of briefs, i.e. the cross-project mailbox (an agent in project A writes a brief into project B's `inbox/`). The claude.ai producer `/brief` stays in ddaa.
- `preflight` stays in the ddaa collection (valuable in claude.ai too). `drill:release` gets its own preflight step.
- `onekeys` belongs: it is the hook version of "c means continue, h means handoff", replacing an always-on directive with a hook.
- `shell-scripting` belongs: its gotchas are partly memories, and shell is what you need to script procedures and hooks.
- `ghmem` belongs: it is the GitHub-import story. It needs more work.

### Story (README spine)

1. Session continuity: `handoff`, plus the flush step that makes memory reliable.
2. Versioned, shared memory: `gitlore`. `ghmem` is the side entrance (importing history you did not write).
3. Writing: `craft` for design docs, plans, tests.
4. Scripting: `shell-scripting`, the bridge from prose rules to mechanism.
5. Enforcement: `prohibitions`, `sandbox-lies`, `onekeys`, `drill` (dispatch, review, release). `plugin-craft` is the toolkit for building this layer.

Thesis: reliable memory lets lessons accumulate, and a lesson graduates according to its shape, not according to how often it is broken. A hook-shaped rule triggers on a specific tool input or output, so it becomes a hook (`prohibitions`, `sandbox-lies`, `onekeys`). A moment-shaped rule belongs to a situation that no single tool call reveals, so it becomes a skill whose description names the moment (`craft`, `drill`). Triggers are usually apparent from the first instances. A moment often is not, and takes several instances to identify: `dispatch` and `test-discipline` are examples. This is gitlore's graduation policy applied to the system itself.

### Constraints

- Renaming the GitHub repo `edify` → `drill` creates a redirect that dies as soon as a new `ddaanet/edify` repo is created. Update every reference first: marketplace entry, `.gitmodules`, the `edify-memory` submodule (→ `drill-memory`?), `bin/edify-*` script names, `~/.config/edify/config.toml`, and `docs/design.md`.
- Adding a dependency to edify later only reaches users after `claude plugin update edify` and `/reload-plugins`.
- In the marketplace, `README.md` and `marketplace.json` must stay in sync: add sections for `drill` and the `edify` meta-plugin.

### Rejected approaches

- "Software factory": now means a throughput pipeline with no human review (StrongDM, Factory.ai). It is the opposite of an operator-centric harness.
- Plugin names: `foreman` (at least six Claude Code plugins already use it, all meaning a fleet control plane), `kata` (taken by a spec-driven development framework, i.e. the pipeline edify removed), `lead-craft` (`-craft` means markdown-only guidance, and drill ships procedures and scripts), `rote` (implies not thinking). `regimen` was the fallback. `drill`'s petrol association was judged weak next to `/drill:release`.
- The marketplace itself as the umbrella: it also holds non-system plugins.
- Version pins in the meta-plugin: ceremony. Track latest.
- Python, Rust or other language plugins in the bundle: per-project choices, so they stay out. Don't fix a naming suffix (`-scripting`, `-coding`…) until a second language plugin exists.

### Additional context

- Open, not decided: `markdown` and `token-counting` aren't orchestrator disciplines and could move out of drill (to plugin-craft or a tools plugin). Two options for drill's preflight step: copy the check (recommended, narrower than the general skill), or point to `ddaa:preflight` when it is installed.
- `cwd-safety`: retiring it falls under the `removing-cleanly` skill (craft), i.e. a final release explaining the retirement before archiving.
- Stale things found in `ddaanet/claude-plugins`: the README's edify section still describes the removed pipeline, `edify-cli` and the uv hook. The CLAUDE.md "Plugin Ecosystem" table points edify at the archived `ddaanet/edify-plugin` and `../claudeutils`. Candidature's `marketplace.json` description says Notion storage, but its README says local markdown files.
- Same pattern possible later: a gotchas skill plus a linter feedback hook per language (shellcheck → ruff/mypy → clippy).
