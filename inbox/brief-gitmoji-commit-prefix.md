# Brief: memory note tells agents to type emoji and misstates `🔥`

## Instruction

`memory/edify-commit-hook-gotchas.md:15-18`:

> commit-msg hook demands either a standard gitmoji or a conventional prefix
> (`build|chore|ci|docs|feat|fix|hotfix|perf|refactor|release|revert|style|test`,
> which it rewrites to emoji). `♻️` and `🔥` pass; **`🗑️` was rejected** ...
> Pick a recognized emoji or a conventional prefix.

## Conflict

The hook expects a conventional prefix and adds the emoji; there is no "standard
gitmoji" path. Hand-typed emoji are accepted only when they are in the hook's
mapping (`scripts/gitmoji.cfg` in the gitmoji plugin). `🔥` is not mapped:
probed with the plugin's `gitmoji.sh`, `🔥 x` exits 1 (rejected), `♻️ x` exits 0
(mapped, passes through), `refactor: x` exits 0 and is stored as `♻️ x`. So the
`🔥` claim is false, and "pick a recognized emoji" invites both rejections and
emoji-copying.

## Proposed replacement for the first paragraph's rule

> **gitmoji commit-msg rejects any subject that does not start with a
> conventional prefix.** Write `type[(scope)][!]: description` with type one of
> `build|chore|ci|docs|feat|fix|hotfix|perf|refactor|release|revert|style|test`
> and no emoji; the hook rewrites it to the emoji. A hand-typed emoji is
> rejected unless the hook maps it: `🔥` and `🗑️` were rejected ("Missing or
> malformed conventional commit prefix"). Never type the emoji. The `plugin`
> submodule has *no* gitmoji hook: any subject commits there.
