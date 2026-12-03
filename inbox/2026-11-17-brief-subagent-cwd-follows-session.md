# Brief: a subagent's Bash cwd follows the main session's cwd live

From the gitlore session orchestrating the shared-tier shrink, 2026-11-17.

## Fact

A subagent's Bash tool runs each call in the main session's working directory
as it stands at that call, not as it stood when the `Agent` call was made.
Observed on CC 2.1.326 (Linux bubblewrap sandbox): a release agent dispatched
right after the orchestrator had `cd`'d into its repository ran its bare `pwd`
guard half an hour later, after the orchestrator had moved back to its own
repository, and the guard printed the orchestrator's repository. Moving the
session into the agent's repository and resuming it made the same bare `pwd`
print the right root, and the release ran.

## Why it matters for `edify:dispatch`

The toolkit's `just release` must be a bare call (a `cd` prefix keeps it
sandboxed and the recipe refuses in preflight), so a dispatched release agent
releases whatever repository the orchestrator's shell sits in at that moment.
A `cd <dir> && …` compound in the main session moves the cwd for every live
subagent at once, including one mid-release, because a top-level `cd` that
ends inside a working directory carries to the orchestrator's next call.
Parallel release agents therefore cannot each be given a cwd: their bare calls
serialize on the main session's position.

## Proposed text for the dispatch skill

- Before resuming or dispatching an agent for a bare, cwd-dependent call,
  `cd` the main session into that agent's repository, alone in its call, and
  stay there until the call's notification arrives.
- Meanwhile run every other main-session command in a subshell
  `( cd <dir> && … )` or with absolute paths.
- Have the agent run a bare `pwd` alone in its own call immediately before
  the bare call and stop if it is not the expected root; every other call in
  the agent takes an explicit `cd <root> &&` prefix.

Suggested home: beside the background-task duration fact the skill takes
from `cc-bash-background-no-duration-cap`. Cross-reference
`sandbox-lies:sandbox-lies` `references/bash-tool-wrapper.md`, which carries
the main-session cwd persistence; it should point here for the subagent case.
