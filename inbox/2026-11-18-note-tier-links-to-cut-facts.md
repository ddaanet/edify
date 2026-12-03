# Two edify-store wikilinks point at cut ddaanet facts

From the gitlore session that made the ddaanet tier cut on 2026-11-17/18.

After edify's next `/gitlore:merge` takes the tier, two facts in edify's own
memory store link tier files that no longer exist, and the hygiene gate will
warn `dangling-wikilink` on them:

- `memory/plugin-marketplace-subdir-source.md` line 39: `[[plugin-recurse-clone]]`.
  The content now lives in `plugin-craft:plugin-creation`,
  `references/install-and-config.md`.
- `memory/feedback-build-delegate-legs.md` line 36: `[[cc-nested-subagent-spawning]]`.
  The content now lives in `edify:dispatch`, `references/cc-nested-subagent-spawning.md`.

Repoint each link at the skill node named. Nothing else is asked; this note
ends the gitlore session's involvement.
