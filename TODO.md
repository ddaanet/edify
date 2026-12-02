## Remaining

- Remove `fix_backtick_spaces`' double-backtick bail-out in
  `lib/edify_markdown/list_fixes.py`: `_quote_span` already skips spans opening
  with two backticks, and the bail-out stops an edge-spaced single span on the
  same line from being quoted. Add a test for a line mixing the two.
- When a real file is damaged by the fixer misjudging a fence's container: track
  list-item content columns in `lib/edify_markdown/parsing.py` (CommonMark §5.2)
  in place of the deep-fence pairing rule in `FenceOpeners`. Known cases: a
  stray 4-space ```` ``` ```` in a list pairs with a later fence, whose block's
  closer gets escaped, and `>     > ```` inside a quoted `~~~` block ends that
  block's closer search.
