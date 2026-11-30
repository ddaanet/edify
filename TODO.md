## Remaining

- Run /edify:release for the markdown fixer and plugin-dev sandbox deny commits
  on `dev` (`git log main..dev`).
- On the next markdown fixer change after that release: track list-item content
  columns in `lib/edify_markdown/parsing.py` so fence indentation is judged
  relative to its container (CommonMark §5.2), replacing the deep-fence pairing
  rule in `FenceOpeners`. Open cases: a stray 4-space ```` ``` ```` pairs with a
  later `    > ```python` opener in a list (its closer gets escaped), and
  `>     > ```` inside a quoted `~~~` block ends that block's closer search.
- After that release: drive the markdown fixer's pipeline test
  (`test_full_pipeline_remark`) through `rumdl fmt` instead of remark, like the
  other projects, and delete `package.json`, `.remarkrc.json`, the justfile's
  remark guard and the `npm install` lines in README.md and CLAUDE.md. Recheck
  that `fix_backtick_spaces`' double-backtick bail-out is still load-bearing.
