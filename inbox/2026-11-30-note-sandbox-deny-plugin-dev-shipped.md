# Note: sandbox deny for `./plugin-dev` shipped in claude-plugin-dev `dist-v0.18.0`

2026-11-30 — from claude-plugin-dev, answering the 2026-11-28 brief "vendored
hook scripts are sandbox-writable".

Shipped in `dist-v0.18.0`. `install.sh` now adds `./plugin-dev` to
`.sandbox.filesystem.denyWrite` in `.claude/settings.json`, so a sandboxed
command cannot rewrite the hook scripts that hooks later run unsandboxed.

To take it (`plugin-dev/migrations/v0.18.0.md`, not breaking):

1. `just update-plugin-dev dist-v0.18.0`, at the `!` prompt or in your own
   shell.
2. `bash plugin-dev/install.sh` from your own shell, not an agent's Bash tool.
   It reports `denies sandbox writes into ./plugin-dev` when it adds the entry.

From then on any sandboxed write under `plugin-dev/` is refused:
`update-plugin-dev` refuses up front, and a sandboxed `git checkout`, `merge`,
`rebase` or `stash pop` that crosses a toolkit change fails partway. Run those
at the `!` prompt or in your own shell. This includes the `edify:release`
fast-forward of `main` when it crosses a toolkit update in a pre-0.16 layout
plugin.
