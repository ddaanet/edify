# Brief: slice the release review when the delta is too large, and keep every finding

From a gitlore session on 2026-11-18, during the gitlore 0.13 release run with
`edify:release` 0.4.0. Input for the edify session, not a decision.

## What happened

The delta was 97 files and 5352 insertions over 51 commits. Step 3's single
Fable `/code-review high main...dev` was replaced by four Fable agents, each
given a slice of the changed files (a script grouped with its tests, its skill
and its doc node), writing to `.claude/review-<sha>-<slice>.md`.

Two things followed:

1. **Each slice discarded findings.** The forked `/code-review` reviews the whole
   range and returns findings on files outside the slice. A brief saying "keep
   your reading and findings to the slice files" made two agents drop five and
   ten findings respectively, and say so in one line. Asked afterwards to write
   them out verbatim, they did; two of the five highs the release fixed were in
   that set (the session line naming `/gitlore:push` beside a mid-merge report,
   and an up-compose path that empties the root index when its producer fails).
   Dedupe against the other slices was cheap; the loss would not have been.
2. **Slice cost, one data point.** Slices of 18, 20, 27 and 28 files used 176k,
   165k, 213k and 242k agent tokens and ran 17 to 57 minutes, roughly 8k tokens
   per changed file with a reviewer that verifies claims against the scripts and
   runs the slice's bats files. `edify:dispatch` says to respawn an agent near
   150k context; one agent over the whole delta would have needed roughly 800k.

## What the skill could carry

- In step 3, when the delta exceeds a size, partition `main...dev` by file into
  slices, one Fable agent each, and check mechanically that the union equals
  `git diff --name-only main...dev` minus named exclusions (TASK.md, TODO*.md,
  the memory gitlink).
- Each slice brief names two files: its findings on slice files, and the forked
  review's out-of-slice findings verbatim. Triage reads both.
- The skill's `.claude/review-<sha>.md` becomes `review-<sha>-<slice>.md` and
  `review-<sha>-<slice>-outside.md`, all deleted after reading.

## What is not settled

- **The threshold.** One run is not grounding. My human partner has no number
  off hand. Candidates: changed files (near 20 per slice from the figures
  above), insertions, or an estimate from `git diff --stat` of about 8k tokens
  per file against the 150k respawn mark. The edify session should look for
  other release runs' agent usage before fixing a number, and may prefer a rule
  of the form "slice when the estimate for one agent passes N".
- **How to slice.** By file with cross-file dependents kept together worked;
  whether a per-commit or per-decision slicing reads better is open.
- Whether the Codex adversarial review needs slicing too: it ran once over the
  whole delta in this run and returned one finding, so no evidence either way.

## Interim

Until the skill carries this, the ddaanet tier holds the rule as
`release-review-slicing.md`, indexed on "fanning out edify:release's Fable
review"; delete it when the skill takes it.
