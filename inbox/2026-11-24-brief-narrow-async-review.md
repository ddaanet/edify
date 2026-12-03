# Brief: the per-commit review runs in the background when the next slice is disjoint

2026-11-24. From a gitlore session. Decided by my human partner on 2026-11-24:
adopt the narrow asynchronous form of the per-commit review. Nothing in this
repo was edited; the change is `skills/review/SKILL.md` (`edify:review`), step 1
of "The loop", which today says the review "sits on the critical path, so it
runs before the next slice starts".

## Decision

- The `/code-review medium` of a commit may run in the background while the
  next slice starts, only when the next slice touches none of the files the
  reviewed commit touched.
- A review of a fix commit stays blocking: the next slice waits for it.
- A red (test) review stays blocking before green.
- Otherwise unchanged: triage, high and medium findings fixed in a commit of
  their own, lows declined, the loop until only lows remain.

## Evidence

Session-log study in gitlore: `plans/2026-11-24-report-async-commit-review.md`
(159 per-commit medium reviews in gitlore, 2026-10-26 to 11-24, plus counts
from sibling repositories). Fixed findings: 68% of reviews held a high or
medium; a late fix would have been independent of the next slice in 42% of
units, same file 15%, same lines 25%, and changed a contract or decision the
next slice built on in 18%. Red reviews: at least 11 of 36 found a blocker, 6
changed the next stage. The file-disjoint condition keeps the independent
share and excludes the same-file and same-line ones; the design-change share
is why fix-commit and red reviews stay blocking.

## Open for this repo

- How "touches none of the files" is checked (the next slice's planned file
  list against `git show --name-only` of the reviewed commit), and what the
  main thread does when a background review returns a high or medium after the
  next slice has landed: the fix is its own commit either way.
- `edify:release`'s medium loop is unaffected; it reviews fix commits, which
  stay blocking.
