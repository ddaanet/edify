# edify

A harness for Claude Code, installed as one plugin. edify has no code of its own: it depends on the plugins below, and each of them keeps its own repository and versions and can be installed alone.

The idea: reliable memory lets lessons accumulate, and a lesson graduates according to its shape, not according to how often it is broken. A rule that triggers on a specific tool input or output becomes a hook. A rule that belongs to a moment no single tool call reveals becomes a skill whose description names that moment.

## Install

```sh
claude plugin marketplace add ddaanet/plugins
claude plugin install edify@ddaanet
```

gitlore is then set up per repository: run `/gitlore:install` in each one, and again in each new clone.

## What you get

### Session continuity

- [handoff](https://github.com/ddaanet/handoff): the current task and open decisions survive a `/clear` or `/compact`, and durable memory is flushed before the context goes.

### Versioned, shared memory

- [gitlore](https://github.com/ddaanet/gitlore): git-backed memory for Claude Code.
- [ghmem](https://github.com/ddaanet/ghmem): the side entrance, which imports history you did not write from a GitHub repository.

### Writing

- [craft](https://github.com/ddaanet/craft): design docs, plans and specs, test discipline, agent-facing directives.

### Scripting

- [shell-scripting](https://github.com/ddaanet/shell-scripting): shell, bats and just pitfalls, with shellcheck feedback on edits. This is the bridge from rules in prose to mechanism.

### Enforcement

- [prohibitions](https://github.com/ddaanet/prohibitions): hooks that enforce behavioural rules at the moment of action.
- [sandbox-lies](https://github.com/ddaanet/sandbox-lies): flags results that the command sandbox has distorted.
- [onekeys](https://github.com/ddaanet/onekeys): expands single-character prompts into full instructions.
- [drill](https://github.com/ddaanet/drill): release cascade, per-commit review and subagent dispatch.
- [plugin-craft](https://github.com/ddaanet/plugin-craft): the toolkit for building this layer yourself.

## Coming from edify 0.5 or earlier

The skills that used to ship as `edify` are now in `drill`, so `/edify:release` is `/drill:release`, and likewise for `review`, `dispatch`, `ground`, `markdown` and `token-counting`. An API key file at `~/.config/edify/config.toml` moves to `~/.config/drill/config.toml`.

Updating `edify` now installs the whole set above, including plugins that add hooks. If you only want the former skills:

```sh
claude plugin install drill@ddaanet
claude plugin uninstall edify@ddaanet --prune
```

If you use `ddaa-handoff` or `ddaa-passation`, disable it: run either that or `handoff`, not both.

## License

MIT
