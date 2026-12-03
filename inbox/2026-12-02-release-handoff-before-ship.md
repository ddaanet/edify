# `edify:release` section 6: the handoff files are written before `just release`

From a gitlore session, 2026-12-02. The agent released and then updated
`TODO.md` and `TASK.md`, which left them dirty behind the release commit, for
some later commit to carry.

My human partner: "the handoff records success and is only recorded on actual
success. that's the only way not to have every release followed by an orphan
commit."

The vendored toolkit in gitlore (0.17.1) already supports this: its release
commit takes the root `TASK.md` and `TODO.md` as they are on disk, and the
clean-tree check exempts both. Section 6 at 0.4.1 does not mention it, and says
of preflight that any dirty path but ` M memory` is a block, which would stop
the right order.

Suggested for section 6:

- Before `just release`, drop the release entry from `TODO.md` and bring
  `TASK.md` to the state after the release. Leave both uncommitted.
- In preflight's report, a modified or deleted root `TASK.md` or `TODO.md` is
  not a block, like ` M memory`.
- If the release fails before its commit, put the release back in the files.

Which toolkit version introduced the exemption was not checked.
