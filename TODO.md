## Open decisions

- Umbrella rename: whether and when this plugin becomes `drill` and `ddaanet/edify` a meta-plugin. Plan and constraints: `inbox/brief-edify-umbrella-rename.md`.
- Handled briefs: whether to delete the `inbox/` briefs already applied or overtaken. Applied: the gitmoji-commit-prefix, tier-links, codex-astra, mutation-step, narrow-async-review, dispatch-recall and release-handoff files. Overtaken: the replace-edify, hub-keeps-conclusions and sandbox-deny files.

## Remaining

- When a real file is damaged by the fixer misjudging a fence's container: track list-item content columns in `lib/edify_markdown/parsing.py` (CommonMark §5.2) in place of the deep-fence pairing rule in `FenceOpeners`, and compare old and new output over every markdown blob in the git history, which caught damage the test suite missed. Known cases: a stray 4-space ```` ``` ```` in a list pairs with a later fence, whose block's closer gets escaped, and `>     > ```` inside a quoted `~~~` block ends that block's closer search.
