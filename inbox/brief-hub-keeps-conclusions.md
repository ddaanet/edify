## Brief: craft no longer recommends a `docs/decisions.md` split

2026-10-31. From a craft session. A change to the guidance this repo's design
doc follows; nothing here was edited and nothing is asked beyond a triage.

### Decisions

- craft's `design-doc-writing` skill, node
  `references/splitting-an-oversized-doc.md`, section "The hub has a floor, and
  it arrives early", no longer prescribes moving the conclusions out of the
  design hub into `docs/decisions.md` with pointer stubs left behind (craft
  commit "design-doc-writing: the hub keeps every conclusion at the floor").
- The rule now: the conclusions — one line per standing decision — are the
  system overview and stay in the hub. What moves out at the floor is the
  argument embedded in a conclusion bullet (the mechanism, the motivating bug,
  the "because" clause, the measurement), into the node that owns the decision.
  Each bullet keeps its conclusion, its invariant and its pointer.
- Why, in my human partner's words: "splitting decisions.md and reading it
  every time (it's the core of the design, right?) works around the intent of
  the cap", and "The logic was to keep the conclusions in the design doc,
  because that's all that has to be true." A decisions index read whole on the
  way to any decision is the hub under another name: the cut meets the cap
  without reducing what is read.
- A hub still over its cap at that floor has a decision group that has become
  a subsystem: one hub entry for the cluster, its sub-decisions concluding in
  its node.
- craft ruled that the guidance stops recommending the shape. It did not rule
  that existing adopters must migrate: whether and when this repo folds
  `docs/decisions.md` back is this repo's call.

### Constraints

- Folding back as-is overshoots: `docs/design.md` (343 lines, 17083 bytes) plus
  `docs/decisions.md` (216 lines, 10724 bytes) is about 559 lines. A fold only
  lands under the cap if the bullet audit above moves enough argument out
  first, so measure after the audit rather than estimating.
- `scripts/check_design_links.sh` (with `tests/test_design_links.py`) reads the
  conclusions from `docs/decisions.md`; a fold retargets it to the hub.

### Rejected approaches

- Demoting each conclusion into its node's opening summary — rejected in craft
  before this change and still: a reader weighing a new decision needs every
  conclusion in front of them.

### Additional context

- The measurement behind the rule: claude-plugin-dev moved the argument out of
  all 67 of its hub bullets into its `docs/references/` nodes and landed its
  hub under its cap without a decisions file.
- claude-plugin-dev's toolkit is moving the size cap from lines to bytes
  (`check-size.sh`, not yet in a dist release), so any measured fold should be
  re-checked against whichever cap this repo gates on.
