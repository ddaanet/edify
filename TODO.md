## Open decisions

- macOS token-counter key: `bin/edify-count-tokens` reads only `~/.config/edify/config.toml` (or `$XDG_CONFIG_HOME`), while the retired CLI kept the key under `~/Library/Application Support/edify/`, and the error does not name the old location. Add one README line telling macOS users to move the file? Proposed: yes, with no fallback in the code. Evidence: `inbox/2026-11-20-brief-token-counter-config-path-macos.md`.
- Subagent cwd: whether `edify:dispatch` takes the rules in `inbox/2026-11-17-brief-subagent-cwd-follows-session.md` (a subagent's bare Bash call runs in the main session's current directory).
- Release review slicing: the size at which `edify:release` splits its Fable review by file, and how it slices. Evidence: `inbox/2026-11-18-brief-release-review-slicing.md`.
- Umbrella rename: whether and when this plugin becomes `drill` and `ddaanet/edify` a meta-plugin. Plan and constraints: `inbox/brief-edify-umbrella-rename.md`.
- Stale memory fact: `memory/feedback-build-delegate-legs.md` is filed under `/build`, which no longer exists. Proposed: move its rule about never stopping a delegate with a live dispatch into `edify:dispatch`, then delete the file.
- Handled briefs: whether to delete the untracked briefs already applied or overtaken. Applied: `brief-gitmoji-commit-prefix.md` and, in `inbox/`, the tier-links, codex-astra, mutation-step, narrow-async-review, dispatch-recall and release-handoff files. Overtaken: the replace-edify, hub-keeps-conclusions and sandbox-deny files. Git cannot restore them.

## Remaining

- When the release has pushed the https submodule urls: run the keyless clone check in `inbox/brief-https-submodule-urls.md`.
- When a real file is damaged by the fixer misjudging a fence's container: track list-item content columns in `lib/edify_markdown/parsing.py` (CommonMark §5.2) in place of the deep-fence pairing rule in `FenceOpeners`, and compare old and new output over every markdown blob in the git history, which caught damage the test suite missed. Known cases: a stray 4-space ```` ``` ```` in a list pairs with a later fence, whose block's closer gets escaped, and `>     > ```` inside a quoted `~~~` block ends that block's closer search.
