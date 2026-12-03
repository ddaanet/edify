# Brief: the mutation step runs the tests that exercise the subject

From a gitlore session on 2026-11-17. My human partner decided the rule on
2026-11-17; the wording in `edify:dispatch` is this repository's to write.

## Problem

`edify:dispatch` gives a dispatched implementer or reviewer only the test files
it touches, and its mutants against those files, leaving the full suite to the
gate. `craft:test-discipline` (`references/genuine-red.md`,
`references/non-vacuous-negatives.md`) reads a surviving mutant as a guard doing
nothing and has the agent read the code first, then delete the guard.

Run narrowly, the two combine badly: a guard pinned by a test in a file the
agent did not touch survives the narrow run, the agent deletes a guard that is
real, and the gate catches it one slice later, at the cost of a full precommit
and a reverted edit.

## Decision

The mutation step runs the test files that exercise the subject, found by grep
for the function or symbol name, not only the files the agent touched. The full
suite stays the gate's to run, once, before the commit. craft's genuine-red node
is gaining the same exception in a follow-up commit released as craft 0.3.x.

## Proposed change

Where `edify:dispatch` states the touched-files scope, add the exception in one
sentence and name the grep as the way the files are found. Nothing else in the
rule changes: an agent still never runs the full suite, and a flip in an
unrelated suite still surfaces at the gate.

Release: `patch`.
