## Brief: replace edify with release, review loop and dispatch

2026-11-17. From a session in the gitlore repository, which mounts the
`ddaanet` memory tier at `memory/ddaanet/`. Nothing in this repository was
edited.

### The problem

`memory/ddaanet/shared-claude.md` is imported whole into every session of 16
repositories and weighs 32.8KB. About 10KB of it is procedure tied to one
moment: landing a commit, releasing, dispatching an agent. A session that does
none of those still pays for all of it. The tier's index lines (23KB) load
every session too, and five of them route to 17KB of facts about dispatching
and resuming agents. The procedure should load when its moment arrives, and
its home is this plugin: edify's `build` and `review` already cover those
moments, with a heavier process that the always-on rules now override.

### Direction from my human partner on 2026-11-17

Given as a hunch and as suggestions, then built on by asking for the work to
be tracked and done; confirm it before removing anything.

- All of edify is replaced. The name and the repository are reused.
- Removed as unneeded ceremony: `requirements`, `design`, `design-corrector`.
  Planning is as late and as little as possible, following
  `craft:plan-contracts`, with minimal formalism.
- Removed, replaced by the new low-ceremony process: `build`, `test-driver`,
  `corrector`, `artisan`.
- Report files are no longer written by default: that information lives in
  git, the session logs and the agent messages.
- The CrossHair experiment goes: `formalize`, `edify check`, and the
  `icontract` and `crosshair-tool` dependencies.
- The session scraper goes (`edify list`, `extract`, `collect`,
  `bin/triage-feedback.sh`): agents read session logs themselves.
- The markdown fixer stays (`edify markdown`): agent markdown still produces
  keyword lists without bullets and mis-quoted backticks and fence markers.
- Token counting becomes a script in the plugin's `bin/`, documented by a
  lightweight skill `edify:token-counting` that replaces the tier fact
  `memory/ddaanet/token-counting.md`.
- Model tiering is policy, not ritual. In principle it is a function from a
  task's attributes to a model (`decide-model`); no script is asked for.
- The `edify-cli` package on PyPI "could be archived or removed": not settled.

### Proposed by the sending session, not individually approved

Surface each choice before writing. Three skills:

- release: the body of `~/.claude/skills/release-ritual/SKILL.md`, moved; the
  stopgap is removed once this plugin is installed.
- per-commit review loop: the rules led "**Three review levels, three
  bases.**", "**Review every commit at medium, fix only high and medium.**",
  "**Triage first, then the reviewer fixes.**" and "**A fix lists cases only
  when the list is closed.**", minus what the release skill carries. Stub
  staying always-on: each content commit gets a delegated
  `/code-review medium` right after it lands; load the skill before triaging;
  release is the release skill; never ask whether to move `main`.
- dispatch: the rules led "**Directives emitted for a subagent must be
  self-contained**", "**Reviewer one rung above the implementer**", "**Pick
  the tier by how much the task leaves open.**", "**In a TDD run, split the
  work by kind.**", "**Reuse a loop's agents across slices; respawn only at
  ~150k tokens of context or a plan seam.**", "**Choose agent boundaries by
  batching, not by task.**", "**The main thread orchestrates; bulk edits go
  to a subagent.**", "**The full suite is the gate's to run, once, before the
  commit.**" and "**Leave the Agent tool's `name` unset**". Its references
  are the tier facts `cc-subagent-approval.md`,
  `cc-named-delegate-handback-lost.md`, `cc-nested-subagent-spawning.md`,
  `cc-async-task-notification-quirks.md` and
  `cc-bash-background-no-duration-cap.md`. Stub staying always-on: an edit
  touching three or more files, or any sweep, is dispatched; load the skill
  before an Agent call; leave `name` unset.
- The rule led "**A dispatch whose output matters names an output file.**"
  has its default reversed by the report-file decision. Proposed exception: a
  dispatch whose deliverable is itself a long document keeps a file, since
  `cc-subagent-approval.md` records agent replies cut near 4000 characters.
  The rule's other parts still move to the dispatch skill: an idle reply is
  not evidence the agent died, and the recovery of an executor idle on its
  own watcher.
- Model tiering as a decision table in a section of its own, or as `model:`
  in agent frontmatter, where `plugin-craft:skill-authoring` says model
  choice belongs.

What the removals leave, and a proposed fate:

- Dead with their input or consumer: `runbook`, `runbook-corrector`,
  `runbook-simplifier`, `outline-corrector`, `tdd-auditor`, the five
  `fragments/`, `scout` (it persists exploration to files).
- Superseded: `recall` (`gitlore:recall`), `proof` (`ddaa:proof`), `review`
  and `deliverable-review` (the review loop).
- `refactor` is a model-policy case (Sonnet, escalate to Opus); fold it into
  dispatch.
- `ground` and `brainstorm-name` stand alone: keep or drop is undecided.
- `inbox/` holds 15 older files, unread by the sending session. Triage them:
  those about the removed pipeline go with it, and
  `brief-unnamed-dispatches.md` bears on the dispatch skill by its name.

Packaging:

- Both kept tools move into the plugin's `bin/` so the Python package can go.
  The markdown fixer is 34KB in five modules and imports `pydantic` and
  `icontract`; make it standard-library only and keep its seven test files.
  The token counter is 14.6KB on the `anthropic` SDK, `pydantic` and a
  SQLAlchemy cache; a standard-library script posting to `count_tokens`,
  reading the key from `~/.config/edify/config.toml` as now, drops the cache.
- What invokes the markdown fixer is open: no scripted caller of
  `edify markdown` was found outside this repository's own documents, and a
  plugin's `bin/` is on PATH only in sessions where the plugin is enabled.
- Name the two scripts so the installed `~/.local/bin/edify` cannot shadow
  them, or say that `uv tool uninstall edify-cli` comes first.
- Keep the `edify:token-counting` description at or under the 263-byte index
  line it replaces; a longer one is a net increase in always-on context.
- Archive `edify-cli` on PyPI, do not delete it: deletion frees the name, and
  `uv tool install edify-cli` is written in documents outside this repository.
- With no PyPI step, vendor the `claude-plugin-dev` toolkit like the other
  plugins and retire `scripts/release.sh`, so the release skill applies to
  the plugin that ships it.

Tensions to settle while writing:

- Where a review's fix goes: back to its reviewer by `SendMessage` (the
  "Triage first" rule), or to fresh agents partitioned by file (the release
  wording and release-ritual §4). The release reviewers cannot take a fix,
  so the split may simply be per-commit against release; say so once.
- Whether a review fix gets its own commit (the per-commit rule) or amends
  (`memory/ddaanet/feedback-atomic-commits.md`, a small same-topic follow-up).
- release-ritual §6 says "skip step 2 and step 5's checkout and merge": items
  of §6's own list, but "step 2" also reads as section 2, `/simplify`. Reword.

### Constraint and report-back

A rule is cut from `shared-claude.md`, and a fact from the tier, only after
its destination is released and installed. The receiving session does not make
the cut. Report back by dropping a note in `/Users/david/code/gitlore/inbox/`
that names the released `edify` version and where each rule or fact landed; a
gitlore session then makes the cut and sweeps the tier files that describe the
old edify (`edify-release-flow.md`, `token-counting.md`, `claude-plugin-dev.md`,
`cc-nested-subagent-spawning.md`, `cc-project-dir-encoding.md`,
`cc-plugin-dir-edits-sensitive.md`, `owned-projects.md`).
