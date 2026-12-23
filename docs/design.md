# edify — Living Design

edify is a harness for Claude Code: the set of skills and hooks a user puts
around the agent, installed as one plugin. History is git's; this document
states what is true now.

**Do not re-litigate** without new evidence: the name (D-1), the meta-plugin
shape (D-2), the member list (D-3) and what `edify` 0.5 installs receive (D-6).

**Status:** `Done` is implemented and re-checked by a test or a gate. `Done
(prose)` is text that nothing re-checks. `Partial` and `Planned` mean what they
say.

## 1. Functional requirements

- **FR-1, one install.** Installing `edify` installs every member plugin.
  `Partial`: declared, with no gate re-checking it. Where:
  `.claude-plugin/plugin.json` `dependencies`.
- **FR-2, members stand alone.** Each member installs and releases without
  `edify`. `Done (prose)`. Where: each member's own repository and its entry in
  the `ddaanet` marketplace (`ddaanet/plugins`).
- **FR-3, the story.** The README says what each member contributes and why they
  belong together. `Done (prose)`. Where: `README.md`.
- **FR-4, coming from `edify` 0.5.** The README names what moved to `drill` and
  how to keep only that. `Done (prose)`. Where: `README.md`, "Coming from edify
  0.5 or earlier".

## 2. Non-functional requirements

- **NFR-1, no code.** `edify` ships a manifest, a README and a licence.
  Behaviour belongs to a member. `Done (prose)`.
- **NFR-2, one marketplace.** Every member is listed in `ddaanet`, so no
  `allowCrossMarketplaceDependenciesOn` is needed. `Done (prose)`. Where: the
  marketplace's `marketplace.json`.

## 3. Architecture

`edify` is a meta-plugin: a `plugin.json` with a
[`dependencies` array](https://code.claude.com/docs/en/plugin-dependencies) of
bare plugin names, resolved within the same marketplace.

The members, in the order the README tells them:

1. **Session continuity:** `handoff`, including the flush step that makes memory
   reliable.
2. **Versioned, shared memory:** `gitlore`, with `ghmem` as the side entrance
   for importing history you did not write.
3. **Writing:** `craft`.
4. **Scripting:** `shell-scripting`, the bridge from prose rules to mechanism.
5. **Enforcement:** `prohibitions`, `sandbox-lies`, `onekeys`, `drill`, and
   `plugin-craft`, the toolkit for building this layer.

**Thesis.** Reliable memory lets lessons accumulate, and they move out of memory
by a natural evolution:

1. The memory index is capped, at 200 lines and a byte limit, so lessons cannot
   all stay there.
2. A lesson triggered by a tool's input or output goes to a hook, the mechanism
   for injecting context there (`prohibitions`, `sandbox-lies`, `onekeys`).
3. A lesson that no tool input or output triggers is triggered by a moment, the
   task being executed. A skill is the mechanism for that (`craft`, `drill`).

Triggers are usually apparent from the first instances; a moment often takes
several to identify, as `drill`'s dispatch rules and `craft`'s test discipline
did.

## 4. Design decisions

- **D-1: Edify names the whole system, and the category word is *harness*.** The
  word follows Fowler's outer (user) harness. No stacked label such as "learning
  outer harness". The discipline skills are one part of the system, so they are
  their own plugin, `drill`.
- **D-2: A meta-plugin over independent repositories.** Each member keeps its own
  repository and version, and someone who wants one part installs that part.
- **D-3: Members are what the story needs.** `onekeys` is the hook form of "c
  means continue, h means handoff", replacing an always-on directive.
  `shell-scripting` is partly memories, and shell is what procedures and hooks
  are scripted in. `ghmem` is the GitHub-import story. Left out: `candidature`
  (independent, with its own memory system), `gitmoji` (agnostic), the `ddaa*`
  collection (made for claude.ai) and `cwd-safety` (obsolete: a change of
  working directory no longer confuses agents).
- **D-4: Code-first.** `handoff` is a dependency, which settles its either-or
  with `ddaa-handoff` and `ddaa-passation` in its favour.
- **D-5: The session member is `handoff`, not `autodrive-handoff`.** It needs
  `SessionStart` hooks and prompt commands, so it is not a candidate for the
  Anthropic directory, and a directory-friendly name buys nothing.
- **D-6: Existing `edify` installs receive the bundle.** A user who installed the
  discipline skills under this name gets every member on update, hooks included,
  and the skills move to `drill:`. The README says so, and
  so must the first release note.
  The marketplace `renames` map cannot redirect `edify` to `drill` while `edify`
  stays listed (not probed against Claude Code).
- **D-7: Versions start at 0.7.0**, above every version published under the name
  `edify`.
- **D-8: No version constraints on members.** Pins are ceremony here; the bundle
  tracks the latest.

### Limitations

- A dependency added to `edify` reaches a user through marketplace auto-update
  where that is on (Claude Code 2.1.319 or later), otherwise only after `claude
  plugin update edify` and `/reload-plugins`.
- Uninstalling `edify` removes the members it pulled in only with `--prune`.

### Non-goals

- Language plugins (Python, Rust) stay out: they are per-project choices. No
  naming suffix (`-scripting`, `-coding`) is fixed until a second language
  plugin exists. A gotchas skill with a linter feedback hook per language is a
  possible later shape.

## 5. Rejected alternatives

- **"Software factory" as the category:** it means a throughput pipeline with no
  human review, the opposite of an operator-centric harness.
- **The marketplace itself as the umbrella:** it also holds plugins outside the
  system.
- **A last `edify` release announcing the change, then the bundle:** one more
  release of a plugin about to be replaced, and the notice reaches only those
  who update in between.
- **Another plugin name for the bundle**, so `renames` could move installs to
  `drill`: it avoids the silent change of meaning and gives up D-1.
